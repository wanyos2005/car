from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
import psycopg2
import redis.asyncio as redis
from dotenv import load_dotenv
import os
from jose import jwt, JWTError

load_dotenv()
router = APIRouter()

# PostgreSQL connection
db_conn = psycopg2.connect(
    dbname=os.getenv("DB_NAME", "car_platform"),
    user=os.getenv("DB_USER", "user"),
    password=os.getenv("DB_PASSWORD", "password"),
    host=os.getenv("DB_HOST", "localhost"),
    port=5432
)

# Redis connection
redis_client = redis.Redis(host=os.getenv("REDIS_HOST", "localhost"), port=6379, decode_responses=True)

# JWT Configuration (reuse pattern)
SECRET_KEY = os.getenv("JWT_SECRET", "your-secure-secret-key")
ALGORITHM = "HS256"

class LocationCreate(BaseModel):
    user_id: str
    lat: float
    lon: float
    description: str = ""

class LocationResponse(BaseModel):
    id: int
    user_id: str
    lat: float
    lon: float
    description: str

def get_current_user(token: str = Depends(lambda x: x)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return user_id
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


@router.post("/report")
async def report_location(loc: LocationCreate):
    try:
        with db_conn.cursor() as cur:
            cur.execute(
                "INSERT INTO geolocations (user_id, lat, lon, description) VALUES (%s, %s, %s, %s) RETURNING id",
                (loc.user_id, loc.lat, loc.lon, loc.description)
            )
            new_id = cur.fetchone()[0]
            db_conn.commit()
        # cache latest location per user
        await redis_client.setex(f"user:{loc.user_id}:location", 3600, f"{loc.lat},{loc.lon}")
        return {"success": True, "id": new_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/latest/{user_id}", response_model=LocationResponse)
async def latest_location(user_id: str):
    # try redis first
    try:
        cached = await redis_client.get(f"user:{user_id}:location")
        if cached:
            lat, lon = cached.split(",")
            return LocationResponse(id=0, user_id=user_id, lat=float(lat), lon=float(lon), description="cached")
    except Exception:
        pass

    try:
        with db_conn.cursor() as cur:
            cur.execute("SELECT id, lat, lon, description FROM geolocations WHERE user_id=%s ORDER BY id DESC LIMIT 1", (user_id,))
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="No location found")
            _id, lat, lon, description = row
            # update cache
            try:
                await redis_client.setex(f"user:{user_id}:location", 3600, f"{lat},{lon}")
            except Exception:
                pass
            return LocationResponse(id=_id, user_id=user_id, lat=float(lat), lon=float(lon), description=description or "")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
from fastapi import APIRouter, HTTPException, Depends
from firebase_admin import auth, credentials
import firebase_admin
import psycopg2
import redis.asyncio as redis
from pydantic import BaseModel
from dotenv import load_dotenv
import os
from jose import jwt, JWTError

load_dotenv()
router = APIRouter()

# Initialize Firebase Admin
cred = credentials.Certificate(os.getenv("FIREBASE_CREDENTIALS_PATH", "service-account.json"))
firebase_admin.initialize_app(cred)

# PostgreSQL connection
db_conn = psycopg2.connect(
    dbname=os.getenv("DB_NAME", "car_platform"),
    user=os.getenv("DB_USER", "user"),
    password=os.getenv("DB_PASSWORD", "password"),
    host=os.getenv("DB_HOST", "localhost"),
    port=5432
)

# Redis connection
redis_client = redis.Redis(host=os.getenv("REDIS_HOST", "localhost"), port=6379, decode_responses=True)

# JWT Configuration
SECRET_KEY = os.getenv("JWT_SECRET", "your-secure-secret-key")  # Replace with a strong key
ALGORITHM = "HS256"

class UserCreate(BaseModel):
    email: str
    password: str
    role: str = "user"  # e.g., "user", "mechanic"

class UserLogin(BaseModel):
    email: str
    password: str

def get_current_user(token: str = Depends(lambda x: x)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return user_id
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

@router.post("/register")
async def register_user(user: UserCreate):
    try:
        # Create user in Firebase
        firebase_user = auth.create_user(
            email=user.email,
            password=user.password,
            display_name=user.email.split('@')[0]
        )
        # Store in PostgreSQL
        with db_conn.cursor() as cur:
            cur.execute(
                "INSERT INTO users (id, email, role) VALUES (%s, %s, %s)",
                (firebase_user.uid, user.email, user.role)
            )
            db_conn.commit()
        await redis_client.setex(f"user:{firebase_user.uid}", 3600, user.email)
        return {"success": True, "user_id": firebase_user.uid, "role": user.role}
    except auth.AuthError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/login")
async def login_user(user: UserLogin):
    try:
        # Verify user (client-side SDK typically handles this)
        firebase_user = auth.get_user_by_email(user.email)
        # Generate JWT token (simplified; use Firebase ID token in production)
        token = jwt.encode({"sub": firebase_user.uid, "email": user.email}, SECRET_KEY, algorithm=ALGORITHM)
        await redis_client.setex(f"user:{firebase_user.uid}:session", 3600, token)
        return {"success": True, "token": token, "user_id": firebase_user.uid}
    except auth.AuthError as e:
        raise HTTPException(status_code=401, detail="Invalid credentials")

@router.get("/me")
async def get_user_details(user_id: str = Depends(get_current_user)):
    try:
        user = auth.get_user(user_id)
        return {"email": user.email, "uid": user.uid, "role": "user"}  # Fetch role from DB if needed
    except auth.AuthError as e:
        raise HTTPException(status_code=404, detail="User not found")