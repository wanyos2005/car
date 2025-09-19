# backend/booking_service/app/schemas/booking.py
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from uuid import UUID

class BookingCreate(BaseModel):
    user_id: UUID
    vehicle_id: UUID
    provider_id: UUID
    service_id: Optional[UUID] = None
    scheduled_at: Optional[datetime] = None
    location: Optional[dict] = None
    meta: Optional[dict] = None

class BookingUpdate(BaseModel):
    status: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    location: Optional[dict] = None
    meta: Optional[dict] = None

class BookingOut(BookingCreate):
    id: UUID   # 🔄 fix: should be UUID, not int
    status: str
    created_at: Optional[datetime]

    class Config:
        from_attributes = True
