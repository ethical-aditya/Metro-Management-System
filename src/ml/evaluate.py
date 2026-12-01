import json
import numpy as np
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)


def evaluate_regression(y_true, y_pred) -> dict:
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    r2 = float(r2_score(y_true, y_pred))
    return {
        "mae": round(mae, 3),
        "rmse": round(rmse, 3),
        "r2": round(r2, 4),
    }


def evaluate_classification(y_true, y_pred, average: str = "weighted") -> dict:
    acc = float(accuracy_score(y_true, y_pred))
    prec = float(precision_score(y_true, y_pred, average=average, zero_division=0))
    rec = float(recall_score(y_true, y_pred, average=average, zero_division=0))
    f1 = float(f1_score(y_true, y_pred, average=average, zero_division=0))
    cm = confusion_matrix(y_true, y_pred).tolist()
    return {
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1_score": round(f1, 4),
        "confusion_matrix": cm,
    }


def save_metrics_to_db(model_name: str, algorithm: str, task_type: str, metrics: dict) -> None:
    from src.database.db import ensure_db_ready, get_db_session
    from src.database.models import MLEvaluationMetric

    ensure_db_ready(seed=True)
    payload_str = json.dumps(metrics)
    with get_db_session() as db:
        existing = db.query(MLEvaluationMetric).filter(MLEvaluationMetric.model_name == model_name).first()
        if existing:
            existing.algorithm = algorithm
            existing.task_type = task_type
            existing.metrics_json = payload_str
        else:
            db.add(
                MLEvaluationMetric(
                    model_name=model_name,
                    algorithm=algorithm,
                    task_type=task_type,
                    metrics_json=payload_str,
                )
            )
