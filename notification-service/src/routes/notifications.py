from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import psycopg2
import redis.asyncio as redis
from dotenv import load_dotenv
import os
import uuid
from datetime import datetime

# Optional Firebase Messaging
try:
    import firebase_admin
    from firebase_admin import credentials, messaging
    FIREBASE_AVAILABLE = True
except Exception:
    FIREBASE_AVAILABLE = False

load_dotenv()
router = APIRouter()

# Initialize Firebase Admin if credentials provided
if FIREBASE_AVAILABLE:
    fb_path = os.getenv("FIREBASE_CREDENTIALS_PATH", "/app/service-account.json")
    try:
        cred = credentials.Certificate(fb_path)
        firebase_admin.initialize_app(cred)
    except Exception:
        # do not crash if firebase not configured
        FIREBASE_AVAILABLE = False

# DB connection (blocking)
db_conn = psycopg2.connect(
    dbname=os.getenv("DB_NAME", "car_platform"),
    user=os.getenv("DB_USER", "user"),
    password=os.getenv("DB_PASSWORD", "password"),
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", 5432))
)

# Redis (async)
redis_client = redis.Redis(host=os.getenv("REDIS_HOST", "localhost"), port=int(os.getenv("REDIS_PORT", 6379)), decode_responses=True)

class NotificationCreate(BaseModel):
    user_id: str
    title: str
    body: str
    token: str | None = None   # optional device token for push

class NotificationResponse(BaseModel):
    id: str
    user_id: str
    title: str
    body: str
    status: str
    created_at: str

@router.post("/send", response_model=NotificationResponse)
async def send_notification(payload: NotificationCreate):
    notif_id = uuid.uuid4().hex
    created_at = datetime.utcnow().isoformat()
    status = "queued"

    try:
        with db_conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO notifications (id, user_id, title, body, status, created_at)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (notif_id, payload.user_id, payload.title, payload.body, status, created_at)
            )
            db_conn.commit()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DB error: {e}")

    # cache status
    try:
        await redis_client.setex(f"notification:{notif_id}:status", 3600, status)
    except Exception:
        pass

    # Try to send immediately via Firebase if available and token provided
    final_status = "sent"
    if FIREBASE_AVAILABLE and payload.token:
        try:
            message = messaging.Message(
                notification=messaging.Notification(title=payload.title, body=payload.body),
                token=payload.token
            )
            messaging.send(message)
            final_status = "sent"
        except Exception:
            final_status = "failed"
    else:
        # If firebase not available treat as queued (simulate background worker)
        final_status = "queued"

    try:
        with db_conn.cursor() as cur:
            cur.execute("UPDATE notifications SET status=%s WHERE id=%s", (final_status, notif_id))
            db_conn.commit()
        try:
            await redis_client.setex(f"notification:{notif_id}:status", 3600, final_status)
        except Exception:
            pass
    except Exception:
        pass

    return NotificationResponse(
        id=notif_id,
        user_id=payload.user_id,
        title=payload.title,
        body=payload.body,
        status=final_status,
        created_at=created_at
    )

@router.get("/{notification_id}", response_model=NotificationResponse)
async def get_notification(notification_id: str):
    # try cache
    try:
        cached = await redis_client.get(f"notification:{notification_id}:status")
        if cached:
            with db_conn.cursor() as cur:
                cur.execute("SELECT user_id, title, body, created_at FROM notifications WHERE id=%s", (notification_id,))
                row = cur.fetchone()
                if not row:
                    raise HTTPException(status_code=404, detail="Notification not found")
                user_id, title, body, created_at = row
            return NotificationResponse(id=notification_id, user_id=user_id, title=title, body=body, status=cached, created_at=str(created_at))
    except Exception:
        pass

    try:
        with db_conn.cursor() as cur:
            cur.execute("SELECT user_id, title, body, status, created_at FROM notifications WHERE id=%s", (notification_id,))
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Notification not found")
            user_id, title, body, status, created_at = row
            try:
                await redis_client.setex(f"notification:{notification_id}:status", 3600, status)
            except Exception:
                pass
            return NotificationResponse(id=notification_id, user_id=user_id, title=title, body=body, status=status, created_at=str(created_at))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DB error: {e}")

@router.get("/user/{user_id}")
async def list_user_notifications(user_id: str, limit: int = 20):
    try:
        with db_conn.cursor() as cur:
            cur.execute("SELECT id, title, body, status, created_at FROM notifications WHERE user_id=%s ORDER BY created_at DESC LIMIT %s", (user_id, limit))
            rows = cur.fetchall()
            return [{"id": r[0], "title": r[1], "body": r[2], "status": r[3], "created_at": str(r[4])} for r in rows]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DB error: {e}")