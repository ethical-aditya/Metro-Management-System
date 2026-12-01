from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from src.database.db import get_db
from src.schemas.schemas import MaintenanceCreate
from src.services import maintenance_service

router = APIRouter(prefix="/api/maintenance", tags=["maintenance"])


@router.get("/")
def get_maintenance(train_code: Optional[str] = None, db: Session = Depends(get_db)):
    rows = maintenance_service.list_maintenance_records(db, train_code=train_code)
    return [
        {
            "id": r.id,
            "train_code": r.train.train_code if r.train else None,
            "technician_emp_code": r.technician.emp_code if r.technician else None,
            "component_failed": r.component_failed,
            "description": r.description,
            "predicted_priority": r.predicted_priority,
            "estimated_cost": r.estimated_cost,
            "status": r.status,
        }
        for r in rows
    ]


@router.post("/", status_code=201)
def create_maintenance(payload: MaintenanceCreate, db: Session = Depends(get_db)):
    try:
        rec = maintenance_service.create_maintenance_record(db, payload.model_dump())
        db.commit()
        return {
            "id": rec.id,
            "train_code": rec.train.train_code,
            "predicted_priority": rec.predicted_priority,
            "estimated_cost": rec.estimated_cost,
            "status": rec.status,
        }
    except LookupError as exc:
        db.rollback()
        raise HTTPException(status_code=404, detail=str(exc))
    except FileNotFoundError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))


@router.patch("/{record_id}/status")
def set_status(record_id: int, status: str, db: Session = Depends(get_db)):
    try:
        rec = maintenance_service.update_maintenance_status(db, record_id, status)
        db.commit()
        return {"id": rec.id, "status": rec.status}
    except LookupError as exc:
        db.rollback()
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))
