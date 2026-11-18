
from fastapi import FastAPI

app = FastAPI(
    title="RailConnect",
    description="Railway Reservation Backend API",
    version="0.1.0",
)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "RailConnect",
    }
