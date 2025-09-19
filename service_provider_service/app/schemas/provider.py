#backend/service_provider_service/app/schemas/provider.py

from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime
from uuid import UUID

# -----------------------
# Service Schemas
# -----------------------
class ServiceBase(BaseModel):
    name: str
    description: Optional[str] = None
    price_range: Optional[str] = None


class ServiceCreate(ServiceBase):
    pass


class Service(ServiceBase):  # ✅ Now inherits name, description, price_range
    id: UUID
    created_at: Optional[datetime]

    class Config:
        from_attributes = True


# -----------------------
# Provider Schemas
# -----------------------
class ProviderBase(BaseModel):
    name: str
    category: str
    description: Optional[str] = None
    contact_info: Optional[Dict] = None
    location: Optional[Dict] = None


class ProviderCreate(ProviderBase):
    services: Optional[List[ServiceCreate]] = []


class ProviderUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    contact_info: Optional[Dict] = None
    location: Optional[Dict] = None


class Provider(ProviderBase):  # ✅ Include full provider data
    id: UUID
    rating: Optional[float]
    created_at: Optional[datetime]
    services: List[Service] = []

    class Config:
        from_attributes = True
