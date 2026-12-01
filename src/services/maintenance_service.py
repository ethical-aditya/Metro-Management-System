from datetime import datetime, date, timezone
from typing import List, Optional
from sqlalchemy.orm import Session, joinedload
from src.database.models import MaintenanceRecord, Train, Technician
from src.ml.predictor import predict_priority_rf, record_prediction_history

PRIORITY_COST_MULTIPLIER = {
    "Low": 1.0,
    "Medium": 1.25,
    "High": 1.6,
    "Critical": 2.1,
}


def estimate_maintenance_cost(labor_hours: float, priority: str, open_faults: int = 0) -> float:
    base = labor_hours * 65.0 + max(0, open_faults) * 45.0
    mult = PRIORITY_COST_MULTIPLIER.get(priority, 1.25)
    return round(base * mult, 2)


def create_maintenance_record(db: Session, payload: dict) -> MaintenanceRecord:
    code = payload["train_code"].strip().upper()
    train = db.query(Train).filter(Train.train_code == code).first()
    if not train:
        raise LookupError(f"Train '{code}' not found.")

    tech = None
    emp_code = payload.get("technician_emp_code")
    if emp_code:
        tech = db.query(Technician).filter(Technician.emp_code == emp_code.strip().upper()).first()
        if not tech:
            raise LookupError(f"Technician '{emp_code.upper()}' not found.")

    days_since_insp = payload.get("days_since_inspection")
    if days_since_insp is None:
        days_since_insp = max(0, (date.today() - train.last_inspection_date).days)

    mileage_km = payload.get("mileage_km") if payload.get("mileage_km") is not None else train.mileage_km
    open_faults = payload.get("open_faults") if payload.get("open_faults") is not None else train.open_faults_count
    severity = payload.get("sensor_severity_score")
    if severity is None:
        severity = min(10.0, 3.0 + open_faults * 1.8 + (2.0 if not train.fitness_cert_valid else 0.0))

    features = {
        "mileage_thousand_km": round(float(mileage_km) / 1000.0, 2),
        "days_since_inspection": int(days_since_insp),
        "open_faults": int(open_faults),
        "sensor_severity_score": float(severity),
    }
    pred_info = predict_priority_rf(features)
    priority = pred_info["predicted_priority"]
    labor_hours = float(payload.get("estimated_labor_hours", 4.0))
    est_cost = estimate_maintenance_cost(labor_hours, priority, int(open_faults))

    record = MaintenanceRecord(
        train_id=train.id,
        technician_id=tech.id if tech else None,
        component_failed=payload["component_failed"].strip(),
        description=payload["description"].strip(),
        predicted_priority=priority,
        estimated_cost=est_cost,
        status="Pending",
    )
    db.add(record)

    # Keep train fault count consistent: if caller didn't explicitly pass open_faults, increment by 1
    if payload.get("open_faults") is None:
        train.open_faults_count = int(train.open_faults_count) + 1
    else:
        train.open_faults_count = max(int(train.open_faults_count), int(open_faults))

    if train.operational_status != "unavailable":
        train.operational_status = "maintenance"

    db.flush()
    db.refresh(record)

    record_prediction_history(
        module_name="Predictive Maintenance",
        algorithm="Random Forest",
        train_code=code,
        input_summary=features,
        prediction_output={"priority": priority, "estimated_cost": est_cost},
    )
    return record


def update_maintenance_status(db: Session, record_id: int, new_status: str) -> MaintenanceRecord:
    allowed = {"Pending", "In Progress", "Completed"}
    raw = new_status.strip().lower().replace("_", " ")
    normalized = "In Progress" if raw == "in progress" else raw.title()
    if normalized not in allowed:
        raise ValueError(f"Invalid status '{new_status}'. Choose from Pending, In Progress, Completed.")

    rec = (
        db.query(MaintenanceRecord)
        .options(joinedload(MaintenanceRecord.train), joinedload(MaintenanceRecord.technician))
        .filter(MaintenanceRecord.id == record_id)
        .first()
    )
    if not rec:
        raise LookupError(f"Maintenance record #{record_id} not found.")

    prev_status = rec.status
    rec.status = normalized
    if normalized == "Completed" and prev_status != "Completed":
        rec.completed_at = datetime.now(timezone.utc)
        if rec.train and rec.train.open_faults_count > 0:
            rec.train.open_faults_count -= 1
        if (
            rec.train
            and rec.train.fitness_cert_valid
            and rec.train.open_faults_count == 0
            and rec.train.operational_status == "maintenance"
        ):
            rec.train.operational_status = "available"
        if rec.technician:
            remaining_active = (
                db.query(MaintenanceRecord)
                .filter(
                    MaintenanceRecord.technician_id == rec.technician.id,
                    MaintenanceRecord.id != rec.id,
                    MaintenanceRecord.status != "Completed",
                )
                .count()
            )
            if remaining_active == 0:
                rec.technician.is_available = True

    db.flush()
    db.refresh(rec)
    return rec


def list_maintenance_records(db: Session, train_code: Optional[str] = None) -> List[MaintenanceRecord]:
    q = db.query(MaintenanceRecord).options(
        joinedload(MaintenanceRecord.train),
        joinedload(MaintenanceRecord.technician),
    )
    if train_code:
        t = db.query(Train).filter(Train.train_code == train_code.strip().upper()).first()
        if not t:
            return []
        q = q.filter(MaintenanceRecord.train_id == t.id)
    return q.order_by(MaintenanceRecord.created_at.desc(), MaintenanceRecord.id.desc()).all()
