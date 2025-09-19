# backend/service_provider_service/app/crud/provider.py
from sqlalchemy.orm import Session
from app.models.provider import Provider, Service
from app.schemas.provider import ProviderCreate, ServiceCreate, ProviderUpdate
from typing import List, Optional
from uuid import UUID

def create_provider(db: Session, provider_in: ProviderCreate) -> Provider:
    provider = Provider(
        name=provider_in.name,
        category=provider_in.category,
        description=provider_in.description,
        contact_info=provider_in.contact_info,
        location=provider_in.location
    )
    db.add(provider)
    db.flush()  # ensures provider.id is available

    # create child services if any
    for sv in provider_in.services or []:
        service = Service(
            provider_id=provider.id,
            name=sv.name,
            description=sv.description,
            price_range=sv.price_range
        )
        db.add(service)

    db.commit()
    db.refresh(provider)
    return provider


def get_provider(db: Session, provider_id: UUID) -> Optional[Provider]:
    return db.query(Provider).filter(Provider.id == provider_id).first()


def list_providers(db: Session, category: Optional[str] = None, limit: int = 50, offset: int = 0):
    q = db.query(Provider)
    if category:
        q = q.filter(Provider.category == category)
    return q.offset(offset).limit(limit).all()


def delete_provider(db: Session, provider_id: UUID):
    p = db.query(Provider).filter(Provider.id == provider_id).first()
    if not p:
        return False
    db.delete(p)
    db.commit()
    return True


def update_provider(db: Session, provider_id: UUID, updates: ProviderUpdate):
    p = db.query(Provider).filter(Provider.id == provider_id).first()
    if not p:
        return None
    for k, v in updates.dict(exclude_unset=True).items():
        setattr(p, k, v)
    db.commit()
    db.refresh(p)
    return p
