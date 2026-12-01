from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from src.database.db import get_db
from src.schemas.schemas import TechnicianCreate
from src.services import technician_service

router = APIRouter(prefix="/api/technicians", tags=["technicians"])


@router.get("/")
def get_technicians(db: Session = Depends(get_db)):
    return technician_service.get_technician_workload(db)


@router.post("/", status_code=201)
def create_tech(payload: TechnicianCreate, db: Session = Depends(get_db)):
    t = technician_service.add_or_update_technician(db, payload.model_dump())
    db.commit()
    return {"emp_code": t.emp_code, "full_name": t.full_name, "is_available": t.is_available}


@router.post("/assign")
def assign_tech(maintenance_id: int, emp_code: str, db: Session = Depends(get_db)):
    try:
        rec = technician_service.assign_technician_to_maintenance(db, maintenance_id, emp_code)
        db.commit()
        return {"maintenance_id": rec.id, "assigned_technician": rec.technician.emp_code, "status": rec.status}
    except LookupError as exc:
        db.rollback()
        raise HTTPException(status_code=404, detail=str(exc))
