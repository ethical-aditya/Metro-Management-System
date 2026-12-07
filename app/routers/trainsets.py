from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from ..dependencies import get_db
from .. import models
from ..connectors_maximo import MaximoConnector

router = APIRouter(prefix="/trainsets", tags=["trainsets"])

@router.get("/")
def list_trainsets(db: Session = Depends(get_db)):
    rows = db.query(models.Trainset).order_by(models.Trainset.code).all()
    return [{"id": r.id, "code": r.code, "fitness_valid": bool(r.fitness_valid),
             "job_card_open": bool(r.job_card_open), "branding": r.branding,
             "mileage": float(r.mileage or 0), "needs_deep_clean": bool(r.needs_deep_clean),
             "deep_clean_complexity": r.deep_clean_complexity,
             "estimated_clean_time": r.estimated_clean_time, "required_manpower": r.required_manpower,
             "last_workorder_description": r.last_workorder_description}
            for r in rows]

@router.post("/refresh/maximo")
def refresh_from_maximo(mode: str = Query("demo", pattern="^(demo|real|auto)$"), db: Session = Depends(get_db)):
    try:
        return MaximoConnector().sync(db, mode=mode)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Maximo refresh failed: {exc}")
