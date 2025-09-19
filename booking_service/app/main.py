# backend/booking_service/main.py
from fastapi import FastAPI, Request
from app.routers import bookings
from app.core.db import engine
from app.models import booking as booking_models
import sqlalchemy
import logging

app = FastAPI(title="Booking Service")

@app.middleware("http")
async def log_requests(request: Request, call_next):
    body = await request.body()
    logging.getLogger("uvicorn").info(f"Incoming {request.method} {request.url}: {body.decode()}")
    response = await call_next(request)
    return response

app.include_router(bookings.router)

@app.on_event("startup")
def startup():
    conn = engine.connect()
    conn.execute(sqlalchemy.text("CREATE SCHEMA IF NOT EXISTS bookings"))
    conn.commit()
    conn.close()

@app.get("/")
def root():
    return {"service": "booking_service", "status": "ok"}

@app.get("/health")
def health():
    return {"status": "healthy", "service": "booking_service"}
