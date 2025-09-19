# backend/service_provider_service/app/routers/providers.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from app.core.db import get_db
from app.schemas.provider import ProviderCreate, Provider, ProviderUpdate
from app.crud import provider as crud_provider

router = APIRouter(tags=["providers"])


@router.post("/", response_model=Provider)
def create_provider(payload: ProviderCreate, db: Session = Depends(get_db)):
    return crud_provider.create_provider(db, payload)


@router.get("/", response_model=List[Provider])
def list_providers(
    category: Optional[str] = Query(None),
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    return crud_provider.list_providers(db=db, category=category, limit=limit, offset=offset)


@router.get("/{provider_id}", response_model=Provider)
def get_provider(provider_id: UUID, db: Session = Depends(get_db)):
    p = crud_provider.get_provider(db, provider_id)
    if not p:
        raise HTTPException(status_code=404, detail="Provider not found")
    return p


@router.put("/{provider_id}", response_model=Provider)
def update_provider(provider_id: UUID, updates: ProviderUpdate, db: Session = Depends(get_db)):
    p = crud_provider.update_provider(db, provider_id, updates)
    if not p:
        raise HTTPException(status_code=404, detail="Provider not found")
    return p


@router.delete("/{provider_id}", status_code=204)
def delete_provider(provider_id: UUID, db: Session = Depends(get_db)):
    ok = crud_provider.delete_provider(db, provider_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Provider not found")
    return {}
