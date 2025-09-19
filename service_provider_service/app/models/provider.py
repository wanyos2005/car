# backend/service_provider_service/app/models/provider.py
from sqlalchemy import Column, Integer, String, Text, JSON, Numeric, TIMESTAMP, func, ForeignKey
from sqlalchemy.orm import relationship
from app.core.db import Base
from sqlalchemy.dialects.postgresql import UUID
import uuid


class Provider(Base):
    __tablename__ = "providers"
    __table_args__ = {"schema": "service_providers"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    category = Column(String(100), nullable=False)
    description = Column(Text)
    contact_info = Column(JSON)
    location = Column(JSON)  # {lat, lng, address}
    rating = Column(Numeric(2,1), default=0.0)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())

    services = relationship("Service", back_populates="provider", cascade="all, delete-orphan")


class Service(Base):
    __tablename__ = "services"
    __table_args__ = {"schema": "service_providers"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider_id = Column(UUID(as_uuid=True),
                         ForeignKey("service_providers.providers.id", ondelete="CASCADE"),
                         nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    price_range = Column(String(50))
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())

    provider = relationship("Provider", back_populates="services")
