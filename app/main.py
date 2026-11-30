from fastapi import FastAPI

from app.api.routes.users import router as users_router
from app.api.routes.trains import router as trains_router
from app.api.routes.stations import router as stations_router
from app.api.routes.train_stops import router as train_stops_router


app = FastAPI(
    title="RailConnect",
    description="Railway Reservation Backend API",
    version="0.1.0",
)

app.include_router(users_router)
app.include_router(trains_router)
app.include_router(stations_router)
app.include_router(train_stops_router)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "RailConnect",
    }
