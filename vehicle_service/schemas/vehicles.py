# services/vehicle_service/schemas/vehicles.py
from pydantic import BaseModel
from typing import Optional

class VehicleBase(BaseModel):
    make: str
    model: str
    plate: str
    mileage: Optional[int] = 0

class VehicleCreate(VehicleBase):
    pass

class VehicleUpdate(BaseModel):
    make: Optional[str] = None
    model: Optional[str] = None
    plate: Optional[str] = None
    mileage: Optional[int] = None

class VehicleRead(VehicleBase):
    id: str
    owner_id: str

    class Config:
        from_attributes = True  # replaces orm_mode in Pydantic v2
