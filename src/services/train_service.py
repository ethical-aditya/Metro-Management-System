from datetime import date
from typing import List, Optional
from sqlalchemy.orm import Session
from src.database.models import Train

VALID_STATUSES = {"available", "in_service", "standby", "maintenance", "unavailable"}


def list_trains(db: Session, status: Optional[str] = None) -> List[Train]:
    q = db.query(Train)
    if status:
        q = q.filter(Train.operational_status == status)
    return q.order_by(Train.train_code).all()


def get_train_by_code(db: Session, train_code: str) -> Optional[Train]:
    return db.query(Train).filter(Train.train_code == train_code.strip().upper()).first()


def add_train(db: Session, data: dict) -> Train:
    code = data["train_code"].strip().upper()
    if get_train_by_code(db, code):
        raise ValueError(f"Train '{code}' already exists.")
    status = data.get("operational_status", "available").lower()
    if status not in VALID_STATUSES:
        raise ValueError(f"Invalid operational_status '{status}'. Choose from {sorted(VALID_STATUSES)}.")

    train = Train(
        train_code=code,
        model_name=data.get("model_name", "MetroSeries-400"),
        coach_count=int(data.get("coach_count", 4)),
        manufacturing_year=int(data.get("manufacturing_year", 2022)),
        depot_name=data.get("depot_name", "Central Depot"),
        mileage_km=float(data.get("mileage_km", 0.0)),
        operational_status=status,
        fitness_cert_valid=bool(data.get("fitness_cert_valid", True)),
        fitness_cert_expiry=data["fitness_cert_expiry"],
        last_inspection_date=data.get("last_inspection_date", date.today()),
        open_faults_count=int(data.get("open_faults_count", 0)),
    )
    db.add(train)
    db.flush()
    db.refresh(train)
    return train


def update_train(db: Session, train_code: str, updates: dict) -> Train:
    train = get_train_by_code(db, train_code)
    if not train:
        raise LookupError(f"Train '{train_code.upper()}' not found.")

    clean_updates = {k: v for k, v in updates.items() if v is not None}
    if "operational_status" in clean_updates:
        st = str(clean_updates["operational_status"]).lower()
        if st not in VALID_STATUSES:
            raise ValueError(f"Invalid operational_status '{st}'.")
        clean_updates["operational_status"] = st

    for field, val in clean_updates.items():
        if hasattr(train, field):
            setattr(train, field, val)
    db.flush()
    db.refresh(train)
    return train


def remove_train(db: Session, train_code: str) -> None:
    train = get_train_by_code(db, train_code)
    if not train:
        raise LookupError(f"Train '{train_code.upper()}' not found.")
    db.delete(train)
    db.flush()
