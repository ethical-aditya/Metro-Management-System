from typing import List
from sqlalchemy import func, case
from sqlalchemy.orm import Session
from src.database.models import Technician, MaintenanceRecord


def list_technicians(db: Session) -> List[Technician]:
    return db.query(Technician).order_by(Technician.emp_code).all()


def add_or_update_technician(db: Session, data: dict) -> Technician:
    code = data["emp_code"].strip().upper()
    tech = db.query(Technician).filter(Technician.emp_code == code).first()
    if tech:
        if "full_name" in data and data["full_name"]:
            tech.full_name = data["full_name"].strip()
        if "specialization" in data and data["specialization"]:
            tech.specialization = data["specialization"].strip().lower()
        if "shift" in data and data["shift"]:
            tech.shift = data["shift"].strip().lower()
        if "is_available" in data and data["is_available"] is not None:
            tech.is_available = bool(data["is_available"])
    else:
        tech = Technician(
            emp_code=code,
            full_name=data["full_name"].strip(),
            specialization=data.get("specialization", "general").strip().lower(),
            shift=data.get("shift", "morning").strip().lower(),
            is_available=bool(data.get("is_available", True)),
        )
        db.add(tech)
    db.flush()
    db.refresh(tech)
    return tech


def assign_technician_to_maintenance(db: Session, maintenance_id: int, emp_code: str) -> MaintenanceRecord:
    rec = db.query(MaintenanceRecord).filter(MaintenanceRecord.id == maintenance_id).first()
    if not rec:
        raise LookupError(f"Maintenance record #{maintenance_id} not found.")

    tech = db.query(Technician).filter(Technician.emp_code == emp_code.strip().upper()).first()
    if not tech:
        raise LookupError(f"Technician '{emp_code.upper()}' not found.")

    rec.technician_id = tech.id
    if rec.status == "Pending":
        rec.status = "In Progress"
    tech.is_available = False
    db.flush()
    db.refresh(rec)
    return rec


def get_technician_workload(db: Session) -> List[dict]:
    counts = dict(
        db.query(
            MaintenanceRecord.technician_id,
            func.coalesce(func.sum(case((MaintenanceRecord.status != "Completed", 1), else_=0)), 0),
            func.coalesce(func.sum(case((MaintenanceRecord.status == "Completed", 1), else_=0)), 0),
        )
        .filter(MaintenanceRecord.technician_id.isnot(None))
        .group_by(MaintenanceRecord.technician_id)
        .all()
    )
    techs = list_technicians(db)
    return [
        {
            "emp_code": t.emp_code,
            "full_name": t.full_name,
            "specialization": t.specialization,
            "shift": t.shift,
            "is_available": t.is_available,
            "pending_assignments": int(counts.get(t.id, (0, 0))[0]),
            "completed_assignments": int(counts.get(t.id, (0, 0))[1]),
        }
        for t in techs
    ]
