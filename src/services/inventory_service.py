from typing import List
from sqlalchemy.orm import Session
from src.database.models import SparePart, MaintenanceRecord, MaintenancePartUsage
from src.ml.predictor import predict_spare_parts_linear, record_prediction_history


def list_spare_parts(db: Session) -> List[SparePart]:
    return db.query(SparePart).order_by(SparePart.part_code).all()


def get_low_stock_parts(db: Session) -> List[SparePart]:
    parts = db.query(SparePart).order_by(SparePart.part_code).all()
    return [p for p in parts if p.quantity_available <= p.min_stock_level]


def add_or_update_spare_part(db: Session, data: dict) -> SparePart:
    code = data["part_code"].strip().upper()
    part = db.query(SparePart).filter(SparePart.part_code == code).first()
    if part:
        if "part_name" in data and data["part_name"]:
            part.part_name = data["part_name"].strip()
        if "category" in data and data["category"]:
            part.category = data["category"].strip()
        if "quantity_available" in data and data["quantity_available"] is not None:
            part.quantity_available = int(data["quantity_available"])
        if "min_stock_level" in data and data["min_stock_level"] is not None:
            part.min_stock_level = int(data["min_stock_level"])
        if "unit_cost" in data and data["unit_cost"] is not None:
            part.unit_cost = float(data["unit_cost"])
        if "monthly_usage_baseline" in data and data["monthly_usage_baseline"] is not None:
            part.monthly_usage_baseline = float(data["monthly_usage_baseline"])
    else:
        part = SparePart(
            part_code=code,
            part_name=data["part_name"].strip(),
            category=data.get("category", "general").strip(),
            quantity_available=int(data["quantity_available"]),
            min_stock_level=int(data["min_stock_level"]),
            unit_cost=float(data["unit_cost"]),
            monthly_usage_baseline=float(data.get("monthly_usage_baseline", 10.0)),
        )
        db.add(part)
    db.flush()
    db.refresh(part)
    return part


def consume_spare_part(db: Session, maintenance_id: int, part_code: str, quantity_used: int) -> dict:
    rec = db.query(MaintenanceRecord).filter(MaintenanceRecord.id == maintenance_id).first()
    if not rec:
        raise LookupError(f"Maintenance record #{maintenance_id} not found.")

    code = part_code.strip().upper()
    part = db.query(SparePart).filter(SparePart.part_code == code).first()
    if not part:
        raise LookupError(f"Spare part '{code}' not found.")

    qty = int(quantity_used)
    if qty <= 0:
        raise ValueError("Quantity used must be greater than 0.")
    if part.quantity_available < qty:
        raise ValueError(f"Insufficient stock for '{code}': available={part.quantity_available}, requested={qty}.")

    part.quantity_available -= qty
    rec.estimated_cost = round(rec.estimated_cost + (part.unit_cost * qty), 2)

    usage = MaintenancePartUsage(
        maintenance_id=rec.id,
        part_id=part.id,
        quantity_used=qty,
    )
    db.add(usage)
    db.flush()

    low_stock_warning = part.quantity_available <= part.min_stock_level
    return {
        "maintenance_id": rec.id,
        "part_code": part.part_code,
        "part_name": part.part_name,
        "quantity_used": qty,
        "remaining_quantity": part.quantity_available,
        "min_stock_level": part.min_stock_level,
        "low_stock_alert": low_stock_warning,
        "updated_maintenance_cost": rec.estimated_cost,
    }


def forecast_spare_part_demand(db: Session, req: dict) -> dict:
    code = req["part_code"].strip().upper()
    part = db.query(SparePart).filter(SparePart.part_code == code).first()
    if not part:
        raise LookupError(f"Spare part '{code}' not found.")

    features = {
        "months_ahead": int(req.get("months_ahead", 3)),
        "monthly_usage_baseline": float(part.monthly_usage_baseline),
        "planned_service_hours": float(req.get("planned_service_hours", 420.0)),
        "fleet_open_faults": int(req.get("fleet_open_faults", 3)),
        "unit_cost": float(part.unit_cost),
    }
    predicted_units = predict_spare_parts_linear(features)
    recommended_reorder_qty = max(0, int(round(predicted_units + part.min_stock_level - part.quantity_available)))

    result = {
        "part_code": part.part_code,
        "part_name": part.part_name,
        "current_stock": part.quantity_available,
        "min_stock_level": part.min_stock_level,
        "predicted_units_needed": predicted_units,
        "recommended_reorder_units": recommended_reorder_qty,
    }
    record_prediction_history(
        module_name="Inventory Forecasting",
        algorithm="Linear Regression",
        train_code=None,
        input_summary={"part_code": part.part_code, **features},
        prediction_output=result,
    )
    return result
