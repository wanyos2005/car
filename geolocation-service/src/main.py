from fastapi import FastAPI
from routes.geolocations import router as geolocations_router

app = FastAPI(title="Geolocation Service")
app.include_router(geolocations_router, prefix="/geolocations")

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
#main server
from fastapi import FastAPI
from routes.users import router as users_router

app = FastAPI(title="User Service")
app.include_router(users_router, prefix="/users")

@app.get("/health")
async def health_check():
    return {"status": "healthy"}