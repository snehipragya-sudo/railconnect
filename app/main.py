
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes.users import router as users_router
from app.db.init_db import create_db_and_tables


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield


app = FastAPI(
    title="RailConnect",
    description="Railway Reservation Backend API",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(users_router)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "RailConnect",
    }
