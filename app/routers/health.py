from datetime import datetime, timezone
from fastapi import APIRouter
from sqlalchemy import text
from ..database import engine

router = APIRouter(tags=["system"])

@router.get("/health")
def health():
    database_ok = False
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        database_ok = True
    except Exception:
        database_ok = False
    return {"status": "ok" if database_ok else "degraded", "database": "connected" if database_ok else "unavailable",
            "timestamp": datetime.now(timezone.utc).isoformat()}
