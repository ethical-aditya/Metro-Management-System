import json
from sqlalchemy import func, case
from sqlalchemy.orm import Session, joinedload
from src.database.models import (
    Train, MaintenanceRecord, SparePart, MLEvaluationMetric, PredictionHistory
)


def get_system_summary(db: Session) -> dict:
    unavailable_statuses = ("maintenance", "unavailable")
    total_trains, unavailable_trains = db.query(
        func.count(Train.id),
        func.coalesce(
            func.sum(case((Train.operational_status.in_(unavailable_statuses), 1), else_=0)),
            0,
        ),
    ).one()
    total_trains = int(total_trains or 0)
    unavailable_trains = int(unavailable_trains or 0)
    available_trains = max(0, total_trains - unavailable_trains)

    total_maint, pending_maint, completed_maint, total_est_cost = db.query(
        func.count(MaintenanceRecord.id),
        func.coalesce(func.sum(case((MaintenanceRecord.status != "Completed", 1), else_=0)), 0),
        func.coalesce(func.sum(case((MaintenanceRecord.status == "Completed", 1), else_=0)), 0),
        func.coalesce(func.sum(MaintenanceRecord.estimated_cost), 0.0),
    ).one()

    total_parts, low_stock_count = db.query(
        func.count(SparePart.id),
        func.coalesce(
            func.sum(case((SparePart.quantity_available <= SparePart.min_stock_level, 1), else_=0)),
            0,
        ),
    ).one()
    low_stock_rows = (
        db.query(SparePart.part_code)
        .filter(SparePart.quantity_available <= SparePart.min_stock_level)
        .order_by(SparePart.part_code)
        .all()
    )
    low_stock = [r[0] for r in low_stock_rows]

    return {
        "fleet": {
            "total_trains": total_trains,
            "available_trains": available_trains,
            "unavailable_or_maintenance_trains": unavailable_trains,
        },
        "maintenance": {
            "total_records": int(total_maint or 0),
            "pending_or_in_progress": int(pending_maint or 0),
            "completed": int(completed_maint or 0),
            "total_estimated_cost": round(float(total_est_cost or 0.0), 2),
        },
        "inventory": {
            "total_part_types": int(total_parts or 0),
            "low_stock_parts": low_stock,
            "low_stock_count": int(low_stock_count or 0),
        },
    }


def get_ml_evaluations(db: Session) -> list:
    rows = db.query(MLEvaluationMetric).order_by(MLEvaluationMetric.id).all()
    return [
        {
            "model_name": r.model_name,
            "algorithm": r.algorithm,
            "task_type": r.task_type,
            "metrics": json.loads(r.metrics_json),
            "evaluated_at": r.evaluated_at.isoformat(),
        }
        for r in rows
    ]


def get_prediction_history(db: Session, limit: int = 25) -> list:
    safe_limit = max(1, min(int(limit), 500))
    rows = (
        db.query(PredictionHistory)
        .order_by(PredictionHistory.created_at.desc(), PredictionHistory.id.desc())
        .limit(safe_limit)
        .all()
    )
    return [
        {
            "id": r.id,
            "module_name": r.module_name,
            "algorithm": r.algorithm,
            "train_code": r.train_code,
            "input_summary": r.input_summary,
            "prediction_output": r.prediction_output,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
