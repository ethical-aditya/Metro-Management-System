import pandas as pd
import joblib
from pathlib import Path
from .ml_models import FitnessExpiryModel, MaintenanceUrgencyModel, BASE_DIR


def predict_certificate_expiry_csv(csv_file_path: str):
    df = pd.read_csv(csv_file_path)
    required = ["sensor_aggregate", "days_since_inspection", "open_job_card_count"]
    missing = [x for x in required if x not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")
    results = []
    for index, row in df.iterrows():
        features = {name: float(row[name]) for name in required}
        features["age_months"] = float(row.get("age_months", 12))
        assessment = FitnessExpiryModel.assess(features)
        actual = row.get("certificate_expired")
        results.append({"index": int(index), "predicted": assessment["will_expire_soon"],
                        "risk_score": assessment["risk_score"],
                        "actual": bool(actual) if pd.notna(actual) else None, "inputs": features,
                        "model_source": assessment["model_source"]})
    return results


def predict_maintenance_urgency_csv(csv_file_path: str):
    df = pd.read_csv(csv_file_path)
    if "description" not in df.columns:
        raise ValueError("Missing required column: description")
    results = []
    for index, row in df.iterrows():
        assessment = MaintenanceUrgencyModel.assess(str(row["description"]))
        actual = row.get("urgency")
        results.append({"index": int(index), "predicted": assessment["urgency"],
                        "actual": int(actual) if pd.notna(actual) else None,
                        "description": str(row["description"]), "model_source": assessment["source"]})
    return results
