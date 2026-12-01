from contextlib import asynccontextmanager
from fastapi import FastAPI
from src.database.db import init_db
from src.api.routes import (
    trains,
    maintenance,
    demand,
    fitness,
    sensors,
    inventory,
    technicians,
    scheduling,
    analytics,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db(seed=True)
    yield


app = FastAPI(
    title="Metro Management System API",
    description="Backend API for Metro Fleet, Predictive Maintenance, Demand, Fitness, Sensors, Inventory, Technicians, and Scheduling.",
    version="2.0.0",
    lifespan=lifespan,
)


@app.get("/")
def root():
    return {
        "system": "Metro Management System",
        "interface": "Console CLI (primary) + FastAPI REST API",
        "docs": "/docs",
    }


app.include_router(trains.router)
app.include_router(maintenance.router)
app.include_router(demand.router)
app.include_router(fitness.router)
app.include_router(sensors.router)
app.include_router(inventory.router)
app.include_router(technicians.router)
app.include_router(scheduling.router)
app.include_router(analytics.router)
