from datetime import date
from sqlalchemy.orm import Session
from src.database.models import Train
from src.config import MAX_SAFE_INSPECTION_DAYS, MAX_SAFE_OPEN_FAULTS, MAX_MILEAGE_SERVICE_LIMIT_KM
from src.ml.predictor import predict_fitness_dt, record_prediction_history


def evaluate_train_fitness(db: Session, train_code: str) -> dict:
    code = train_code.strip().upper()
    train = db.query(Train).filter(Train.train_code == code).first()
    if not train:
        raise LookupError(f"Train '{code}' not found.")

    today = date.today()
    days_to_expiry = (train.fitness_cert_expiry - today).days
    days_since_insp = max(0, (today - train.last_inspection_date).days)
    mileage_k = round(train.mileage_km / 1000.0, 2)

    safety_violations = []
    if not train.fitness_cert_valid:
        safety_violations.append("Fitness certificate flag is marked invalid.")
    if days_to_expiry < 0:
        safety_violations.append(f"Fitness certificate expired {abs(days_to_expiry)} day(s) ago.")
    if days_since_insp > MAX_SAFE_INSPECTION_DAYS:
        safety_violations.append(f"Last inspection was {days_since_insp} days ago (limit: {MAX_SAFE_INSPECTION_DAYS} days).")
    if train.open_faults_count > MAX_SAFE_OPEN_FAULTS:
        safety_violations.append(f"Open faults ({train.open_faults_count}) exceed limit ({MAX_SAFE_OPEN_FAULTS}).")
    if train.mileage_km > MAX_MILEAGE_SERVICE_LIMIT_KM:
        safety_violations.append(f"Mileage ({train.mileage_km:.0f} km) exceeds service limit ({MAX_MILEAGE_SERVICE_LIMIT_KM:.0f} km).")

    ml_features = {
        "cert_days_remaining": int(days_to_expiry),
        "days_since_inspection": int(days_since_insp),
        "mileage_thousand_km": float(mileage_k),
        "open_faults": int(train.open_faults_count),
    }
    ml_result = predict_fitness_dt(ml_features)

    hard_safety_passed = len(safety_violations) == 0
    final_fit_for_service = hard_safety_passed and ml_result["ml_fit_candidate"]

    if not hard_safety_passed:
        explanation = "UNFIT FOR SERVICE (Hard Safety Rule Override): " + " | ".join(safety_violations)
    elif not ml_result["ml_fit_candidate"]:
        explanation = "CAUTION / NOT RECOMMENDED BY ML: Hard safety rules passed, but Decision Tree flagged elevated risk."
    else:
        explanation = "FIT FOR SERVICE: Hard safety checks passed and Decision Tree indicates healthy status."

    output = {
        "train_code": code,
        "fit_for_service": final_fit_for_service,
        "hard_safety_passed": hard_safety_passed,
        "safety_violations": safety_violations,
        "cert_days_remaining": days_to_expiry,
        "days_since_inspection": days_since_insp,
        **ml_result,
        "explanation": explanation,
    }
    record_prediction_history(
        module_name="Train Fitness Prediction",
        algorithm="Decision Tree + Hard Safety Rules",
        train_code=code,
        input_summary=ml_features,
        prediction_output={"fit_for_service": final_fit_for_service, "hard_safety_passed": hard_safety_passed},
    )
    return output
