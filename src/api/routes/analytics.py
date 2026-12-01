from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from src.database.db import get_db
from src.services import analytics_service
from src.ml.train_models import train_all_models

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/summary")
def summary(db: Session = Depends(get_db)):
    return analytics_service.get_system_summary(db)


@router.get("/ml-evaluations")
def ml_evaluations(db: Session = Depends(get_db)):
    return analytics_service.get_ml_evaluations(db)


@router.post("/ml-train")
def ml_train():
    return train_all_models()


@router.get("/prediction-history")
def prediction_history(limit: int = 25, db: Session = Depends(get_db)):
    return analytics_service.get_prediction_history(db, limit=limit)
