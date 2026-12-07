import os
from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text
from .database import Base, engine, SessionLocal
from .routers import health, trainsets, plans, iot, ml, admin, integrations
from . import crud

app = FastAPI(
    title="Metro Management System API",
    description="Decision-support prototype for metro trainset allocation, maintenance visibility and resource planning.",
    version="2.0.0",
    openapi_tags=[
        {"name": "trainsets", "description": "Fleet asset information and Maximo refresh"},
        {"name": "plans", "description": "Safety-first service, standby and maintenance planning"},
        {"name": "iot", "description": "Demo telemetry and repeatable fault scenarios"},
        {"name": "integrations", "description": "Maximo connector status and synchronization"},
        {"name": "admin", "description": "Fleet administration and audit history"},
        {"name": "ml", "description": "Predictive and urgency model endpoints"}
    ]
)

origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if x.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True,
                   allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"], allow_headers=["*"])

Base.metadata.create_all(bind=engine)

def ensure_sqlite_compatibility():
    """Add newly introduced optional columns to older SQLite copies without dropping data."""
    if not str(engine.url).startswith("sqlite"):
        return
    inspector = inspect(engine)
    if "plan_items" not in inspector.get_table_names():
        return
    existing = {col["name"] for col in inspector.get_columns("plan_items")}
    additions = {
        "estimated_time": "INTEGER", "manpower": "INTEGER", "complexity": "VARCHAR",
        "risk_score": "INTEGER", "ml_urgency_source": "VARCHAR", "ml_explanation": "TEXT"
    }
    with engine.begin() as conn:
        for name, sql_type in additions.items():
            if name not in existing:
                conn.execute(text(f"ALTER TABLE plan_items ADD COLUMN {name} {sql_type}"))
        trainset_columns = {col["name"] for col in inspector.get_columns("trainsets")}
        if "last_workorder_description" not in trainset_columns:
            conn.execute(text("ALTER TABLE trainsets ADD COLUMN last_workorder_description TEXT"))

ensure_sqlite_compatibility()
with SessionLocal() as db:
    crud.ensure_seed_trainsets(db)
    crud.ensure_cleaning_bays(db)
    crud.ensure_cleaning_teams(db)

@app.get("/")
def read_root():
    return {"message": "Metro Management System API is running", "version": app.version,
            "docs": "/docs", "health": "/health", "frontend": "http://localhost:5173"}

app.include_router(health.router)
app.include_router(trainsets.router)
app.include_router(plans.router)
app.include_router(iot.router)
app.include_router(ml.router)
app.include_router(admin.router)
app.include_router(integrations.router)
