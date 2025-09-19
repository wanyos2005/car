#main server
from fastapi import FastAPI
from routes.payments import router as payments_router

app = FastAPI(title="Payment Service")
app.include_router(payments_router, prefix="/payments")

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

