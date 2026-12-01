import random
from typing import List, Optional
from sqlalchemy.orm import Session, joinedload
from src.database.models import SensorReading, Train
from src.config import SENSOR_THRESHOLDS
from src.ml.predictor import predict_failure_knn, record_prediction_history


def _analyze_readings(motor_temp: float, brake_temp: float, vibration: float, battery_v: float):
    warnings = []
    if motor_temp >= SENSOR_THRESHOLDS["motor_temp_c"]["critical"]:
        warnings.append(f"CRITICAL motor temp: {motor_temp} C")
    elif motor_temp >= SENSOR_THRESHOLDS["motor_temp_c"]["warning"]:
        warnings.append(f"High motor temp warning: {motor_temp} C")

    if brake_temp >= SENSOR_THRESHOLDS["brake_temp_c"]["critical"]:
        warnings.append(f"CRITICAL brake temp: {brake_temp} C")
    elif brake_temp >= SENSOR_THRESHOLDS["brake_temp_c"]["warning"]:
        warnings.append(f"High brake temp warning: {brake_temp} C")

    if vibration >= SENSOR_THRESHOLDS["vibration_mm_s"]["critical"]:
        warnings.append(f"CRITICAL vibration: {vibration} mm/s")
    elif vibration >= SENSOR_THRESHOLDS["vibration_mm_s"]["warning"]:
        warnings.append(f"Elevated vibration warning: {vibration} mm/s")

    if battery_v < SENSOR_THRESHOLDS["battery_voltage_v"]["min_safe"] or battery_v > SENSOR_THRESHOLDS["battery_voltage_v"]["max_safe"]:
        warnings.append(f"Abnormal battery voltage: {battery_v} V")

    return len(warnings) > 0, "; ".join(warnings) if warnings else None


def record_or_simulate_sensor_reading(db: Session, payload: dict) -> dict:
    code = payload["train_code"].strip().upper()
    train = db.query(Train).filter(Train.train_code == code).first()
    if not train:
        raise LookupError(f"Train '{code}' not found.")

    motor_temp = payload.get("motor_temp_c")
    if motor_temp is None:
        motor_temp = round(random.uniform(55.0, 98.0), 1)

    brake_temp = payload.get("brake_temp_c")
    if brake_temp is None:
        brake_temp = round(random.uniform(75.0, 165.0), 1)

    vibration = payload.get("vibration_mm_s")
    if vibration is None:
        vibration = round(random.uniform(1.2, 6.2), 2)

    battery_v = payload.get("battery_voltage_v")
    if battery_v is None:
        battery_v = round(random.uniform(100.0, 118.0), 1)

    is_abnormal, alert_msg = _analyze_readings(float(motor_temp), float(brake_temp), float(vibration), float(battery_v))

    reading = SensorReading(
        train_id=train.id,
        motor_temp_c=float(motor_temp),
        brake_temp_c=float(brake_temp),
        vibration_mm_s=float(vibration),
        battery_voltage_v=float(battery_v),
        is_abnormal=is_abnormal,
        alert_message=alert_msg,
    )
    db.add(reading)
    db.flush()
    db.refresh(reading)

    knn_features = {
        "motor_temp_c": float(motor_temp),
        "brake_temp_c": float(brake_temp),
        "vibration_mm_s": float(vibration),
        "battery_voltage_v": float(battery_v),
        "mileage_thousand_km": round(train.mileage_km / 1000.0, 2),
    }
    knn_pred = predict_failure_knn(knn_features)
    record_prediction_history(
        module_name="Sensor Monitoring",
        algorithm="KNN",
        train_code=code,
        input_summary=knn_features,
        prediction_output=knn_pred,
    )

    return {
        "reading_id": reading.id,
        "train_code": code,
        "motor_temp_c": reading.motor_temp_c,
        "brake_temp_c": reading.brake_temp_c,
        "vibration_mm_s": reading.vibration_mm_s,
        "battery_voltage_v": reading.battery_voltage_v,
        "is_abnormal": reading.is_abnormal,
        "alert_message": reading.alert_message,
        "knn_failure_prediction": knn_pred,
        "recorded_at": reading.recorded_at,
    }


def list_sensor_readings(db: Session, train_code: Optional[str] = None, limit: int = 20) -> List[SensorReading]:
    safe_limit = max(1, min(int(limit), 500))
    q = db.query(SensorReading).options(joinedload(SensorReading.train))
    if train_code:
        t = db.query(Train).filter(Train.train_code == train_code.strip().upper()).first()
        if not t:
            return []
        q = q.filter(SensorReading.train_id == t.id)
    return q.order_by(SensorReading.recorded_at.desc(), SensorReading.id.desc()).limit(safe_limit).all()
