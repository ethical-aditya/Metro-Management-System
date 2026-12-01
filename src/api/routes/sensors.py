from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from src.database.db import get_db
from src.schemas.schemas import SensorReadingInput
from src.services import sensor_service

router = APIRouter(prefix="/api/sensors", tags=["sensors"])


@router.post("/readings", status_code=201)
def add_reading(payload: SensorReadingInput, db: Session = Depends(get_db)):
    try:
        res = sensor_service.record_or_simulate_sensor_reading(db, payload.model_dump())
        db.commit()
        return res
    except LookupError as exc:
        db.rollback()
        raise HTTPException(status_code=404, detail=str(exc))
    except FileNotFoundError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/readings")
def get_readings(train_code: Optional[str] = None, limit: int = 20, db: Session = Depends(get_db)):
    rows = sensor_service.list_sensor_readings(db, train_code=train_code, limit=limit)
    return [
        {
            "id": r.id,
            "train_code": r.train.train_code if r.train else None,
            "motor_temp_c": r.motor_temp_c,
            "brake_temp_c": r.brake_temp_c,
            "vibration_mm_s": r.vibration_mm_s,
            "battery_voltage_v": r.battery_voltage_v,
            "is_abnormal": r.is_abnormal,
            "alert_message": r.alert_message,
        }
        for r in rows
    ]
