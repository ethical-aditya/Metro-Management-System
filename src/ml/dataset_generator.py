import numpy as np
import pandas as pd
from src.config import DATA_DIR, DATASET_FILES


def generate_all_datasets(seed: int = 42) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)

    stations = [
        ("Central Station", 1.35),
        ("Tech Park", 1.25),
        ("City Market", 1.15),
        ("University Hub", 1.05),
        ("Airport Link", 1.20),
        ("Suburb North", 0.85),
    ]
    rows = []
    for _ in range(900):
        station_name, base_factor = stations[int(rng.integers(0, len(stations)))]
        hour = int(rng.integers(5, 24))
        dow = int(rng.integers(0, 7))
        is_weekend = 1 if dow >= 5 else 0
        is_holiday = 1 if rng.random() < 0.08 else 0

        morning_peak = np.exp(-0.5 * ((hour - 9.0) / 1.4) ** 2) * (0.45 if not is_weekend else 0.15)
        evening_peak = np.exp(-0.5 * ((hour - 18.0) / 1.6) ** 2) * (0.55 if not is_weekend else 0.20)
        base_hourly = 420.0 * base_factor
        mult = 1.0 + morning_peak + evening_peak
        if is_weekend:
            mult *= 0.78
        if is_holiday:
            mult *= 0.65

        noise = rng.normal(0, 35.0)
        passengers = max(40.0, round(base_hourly * mult + noise, 1))
        rows.append({
            "station_name": station_name,
            "hour_of_day": hour,
            "day_of_week": dow,
            "is_weekend": is_weekend,
            "is_holiday": is_holiday,
            "station_ridership_factor": base_factor,
            "passenger_count": passengers,
        })
    pd.DataFrame(rows).to_csv(DATASET_FILES["passenger_demand"], index=False)

    sp_rows = []
    for _ in range(500):
        months_ahead = int(rng.integers(1, 7))
        baseline = round(float(rng.uniform(5.0, 20.0)), 2)
        service_hours = round(float(rng.uniform(200.0, 900.0)), 1)
        open_faults = int(rng.integers(0, 12))
        part_cost = round(float(rng.uniform(60.0, 400.0)), 2)

        demand = (
            baseline * 0.85
            + service_hours * 0.018
            + open_faults * 1.45
            + months_ahead * 0.6
            + rng.normal(0, 2.2)
        )
        sp_rows.append({
            "months_ahead": months_ahead,
            "monthly_usage_baseline": baseline,
            "planned_service_hours": service_hours,
            "fleet_open_faults": open_faults,
            "unit_cost": part_cost,
            "predicted_units_needed": round(max(1.0, demand), 2),
        })
    pd.DataFrame(sp_rows).to_csv(DATASET_FILES["spare_parts_demand"], index=False)

    fail_rows = []
    for _ in range(600):
        motor_temp = round(float(rng.uniform(45.0, 118.0)), 1)
        brake_temp = round(float(rng.uniform(60.0, 220.0)), 1)
        vibration = round(float(rng.uniform(0.8, 9.5)), 2)
        battery_v = round(float(rng.uniform(90.0, 130.0)), 1)
        mileage_k = round(float(rng.uniform(5.0, 140.0)), 1)

        risk_score = (
            max(0.0, (motor_temp - 82.0) / 25.0)
            + max(0.0, (brake_temp - 135.0) / 55.0)
            + max(0.0, (vibration - 4.2) / 3.5)
            + (0.8 if (battery_v < 96.0 or battery_v > 126.0) else 0.0)
            + (0.35 if mileage_k > 100.0 else 0.0)
        )
        failure_likely = 1 if (risk_score + rng.normal(0, 0.25)) >= 1.0 else 0
        fail_rows.append({
            "motor_temp_c": motor_temp,
            "brake_temp_c": brake_temp,
            "vibration_mm_s": vibration,
            "battery_voltage_v": battery_v,
            "mileage_thousand_km": mileage_k,
            "failure_likely": failure_likely,
        })
    pd.DataFrame(fail_rows).to_csv(DATASET_FILES["train_failure_history"], index=False)

    fit_rows = []
    for _ in range(600):
        days_to_expiry = int(rng.integers(-15, 240))
        days_since_insp = int(rng.integers(1, 95))
        mileage_k = round(float(rng.uniform(5.0, 140.0)), 1)
        open_faults = int(rng.integers(0, 5))

        is_fit = 1 if (
            days_to_expiry > 10
            and days_since_insp <= 60
            and open_faults <= 1
            and mileage_k <= 120.0
        ) else 0
        if rng.random() < 0.04:
            is_fit = 1 - is_fit

        fit_rows.append({
            "cert_days_remaining": days_to_expiry,
            "days_since_inspection": days_since_insp,
            "mileage_thousand_km": mileage_k,
            "open_faults": open_faults,
            "fit_for_service": is_fit,
        })
    pd.DataFrame(fit_rows).to_csv(DATASET_FILES["train_fitness_records"], index=False)

    prio_rows = []
    for _ in range(600):
        mileage_k = round(float(rng.uniform(5.0, 140.0)), 1)
        days_since_insp = int(rng.integers(1, 90))
        open_faults = int(rng.integers(0, 5))
        severity = round(float(rng.uniform(1.0, 10.0)), 1)

        score = severity * 0.55 + open_faults * 1.4 + (days_since_insp / 30.0) + (mileage_k / 60.0)
        if score >= 8.5 or open_faults >= 3 or severity >= 9.0:
            prio = "Critical"
        elif score >= 6.2 or open_faults == 2 or severity >= 7.0:
            prio = "High"
        elif score >= 3.8 or severity >= 4.5:
            prio = "Medium"
        else:
            prio = "Low"

        prio_rows.append({
            "mileage_thousand_km": mileage_k,
            "days_since_inspection": days_since_insp,
            "open_faults": open_faults,
            "sensor_severity_score": severity,
            "priority_label": prio,
        })
    pd.DataFrame(prio_rows).to_csv(DATASET_FILES["maintenance_priority"], index=False)


if __name__ == "__main__":
    generate_all_datasets()
    print("Generated all starter CSV datasets in data/.")
