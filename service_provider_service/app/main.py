# backend/service_provider_service/app/main.py
from fastapi import FastAPI
from app.routers import providers
from app.core.db import engine
from app.models import provider as provider_models
import sqlalchemy

app = FastAPI(title="Service Provider Service")

app.include_router(providers.router)

@app.on_event("startup")
def startup():
    conn = engine.connect()
    conn.execute(sqlalchemy.text("CREATE SCHEMA IF NOT EXISTS service_providers"))
    conn.commit()
    conn.close()
    provider_models.Base.metadata.create_all(bind=engine, checkfirst=True)

@app.get("/")
def root():
    return {"service": "service_provider_service", "status": "ok"}
@app.get("/health")
def health():
    return {"status": "healthy", "service": "service_provider_service"}