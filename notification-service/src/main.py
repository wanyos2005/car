from fastapi import FastAPI
from routes.notifications import router as notifications_router

app = FastAPI(title="Notification Service")
app.include_router(notifications_router, prefix="/notifications")

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

