from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
import psycopg2
import redis.asyncio as redis
import os
from dotenv import load_dotenv
import uuid
from datetime import datetime

load_dotenv()
router = APIRouter()

# DB connection (blocking; keep same pattern as other services)
db_conn = psycopg2.connect(
    dbname=os.getenv("DB_NAME", "car_platform"),
    user=os.getenv("DB_USER", "user"),
    password=os.getenv("DB_PASSWORD", "password"),
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", 5432))
)

# Redis (async)
redis_client = redis.Redis(host=os.getenv("REDIS_HOST", "localhost"), port=int(os.getenv("REDIS_PORT", 6379)), decode_responses=True)

class PaymentCreate(BaseModel):
    user_id: str
    amount: float
    currency: str = "USD"
    method: str = "card"  # e.g., card, wallet

class PaymentResponse(BaseModel):
    id: str
    user_id: str
    amount: float
    currency: str
    status: str
    created_at: str

@router.post("/charge", response_model=PaymentResponse)
async def create_charge(payload: PaymentCreate):
    payment_id = uuid.uuid4().hex
    created_at = datetime.utcnow().isoformat()
    status = "processing"

    try:
        with db_conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO payments (id, user_id, amount, currency, method, status, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (payment_id, payload.user_id, payload.amount, payload.currency, payload.method, status, created_at)
            )
            db_conn.commit()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DB error: {e}")

    # Cache status in Redis
    try:
        await redis_client.setex(f"payment:{payment_id}:status", 3600, status)
    except Exception:
        # non-fatal: continue even if redis unavailable
        pass

    # Simulate immediate processing (in real app this would be async/background)
    final_status = "succeeded"
    try:
        with db_conn.cursor() as cur:
            cur.execute("UPDATE payments SET status=%s WHERE id=%s", (final_status, payment_id))
            db_conn.commit()
        await redis_client.setex(f"payment:{payment_id}:status", 3600, final_status)
    except Exception:
        # ignore; status will remain 'processing' in worst case
        pass

    return PaymentResponse(
        id=payment_id,
        user_id=payload.user_id,
        amount=payload.amount,
        currency=payload.currency,
        status=final_status,
        created_at=created_at
    )

@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(payment_id: str):
    # Try cache first
    try:
        cached = await redis_client.get(f"payment:{payment_id}:status")
        if cached:
            # fetch minimal data from DB for full response
            with db_conn.cursor() as cur:
                cur.execute("SELECT user_id, amount, currency, method, created_at FROM payments WHERE id=%s", (payment_id,))
                row = cur.fetchone()
                if not row:
                    raise HTTPException(status_code=404, detail="Payment not found")
                user_id, amount, currency, method, created_at = row
            return PaymentResponse(id=payment_id, user_id=user_id, amount=float(amount), currency=currency, status=cached, created_at=str(created_at))
    except Exception:
        # fall through to DB read
        pass

    try:
        with db_conn.cursor() as cur:
            cur.execute("SELECT user_id, amount, currency, status, created_at FROM payments WHERE id=%s", (payment_id,))
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Payment not found")
            user_id, amount, currency, status, created_at = row
            # update cache
            try:
                await redis_client.setex(f"payment:{payment_id}:status", 3600, status)
            except Exception:
                pass
            return PaymentResponse(id=payment_id, user_id=user_id, amount=float(amount), currency=currency, status=status, created_at=str(created_at))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DB error: {e}")

@router.post("/webhook")
async def provider_webhook(request: Request):
    # Accept webhooks from payment provider (signature verification omitted for brevity)
    payload = await request.json()
    payment_id = payload.get("payment_id")
    new_status = payload.get("status")
    if not payment_id or not new_status:
        raise HTTPException(status_code=400, detail="invalid webhook payload")

    try:
        with db_conn.cursor() as cur:
            cur.execute("UPDATE payments SET status=%s WHERE id=%s", (new_status, payment_id))