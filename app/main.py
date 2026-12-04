from fastapi import FastAPI

from app.api.routes.users import router as users_router
from app.api.routes.trains import router as trains_router
from app.api.routes.stations import router as stations_router
from app.api.routes.train_stops import router as train_stops_router
from app.api.routes.coaches import router as coaches_router
from app.api.routes.journeys import router as journeys_router
from app.api.routes.bookings import router as bookings_router
from app.api.routes.fare_rules import router as fare_rules_router


app = FastAPI(
    title="RailConnect",
    description="Railway Reservation Backend API",
    version="0.1.0",
)

app.include_router(users_router)
app.include_router(trains_router)
app.include_router(stations_router)
app.include_router(train_stops_router)
app.include_router(coaches_router)
app.include_router(journeys_router)
app.include_router(bookings_router)
app.include_router(fare_rules_router)



@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "RailConnect",
    }
