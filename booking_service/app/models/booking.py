# backend/booking_service/app/models/booking.py

from sqlalchemy import Column, String, JSON, TIMESTAMP, func
from sqlalchemy.dialects.postgresql import UUID
import uuid

from app.core.db import Base

class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = {"schema": "bookings"}

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        unique=True,
        nullable=False,
    )

    # Foreign IDs stored as UUID (not plain strings)
    user_id = Column(UUID(as_uuid=True), nullable=False)
    vehicle_id = Column(UUID(as_uuid=True), nullable=False)
    provider_id = Column(UUID(as_uuid=True), nullable=False)
    service_id = Column(UUID(as_uuid=True), nullable=True)

    status = Column(String(50), default="pending")
    scheduled_at = Column(TIMESTAMP(timezone=True), nullable=True)
    location = Column(JSON, nullable=True)
    meta = Column(JSON, nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
