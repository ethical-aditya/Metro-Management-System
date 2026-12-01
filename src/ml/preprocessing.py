import pandas as pd
from sklearn.model_selection import train_test_split

# The input columns used by each model.
PASSENGER_FEATURES = [
    "hour_of_day", "day_of_week", "is_weekend", "is_holiday",
    "station_ridership_factor",
]
SPARE_PARTS_FEATURES = [
    "months_ahead", "monthly_usage_baseline", "planned_service_hours",
    "fleet_open_faults", "unit_cost",
]
FAILURE_KNN_FEATURES = [
    "motor_temp_c", "brake_temp_c", "vibration_mm_s",
    "battery_voltage_v", "mileage_thousand_km",
]
FITNESS_DT_FEATURES = [
    "cert_days_remaining", "days_since_inspection",
    "mileage_thousand_km", "open_faults",
]
PRIORITY_RF_FEATURES = [
    "mileage_thousand_km", "days_since_inspection",
    "open_faults", "sensor_severity_score",
]


def load_and_split(csv_path, feature_columns, target_column,
                   test_size=0.2, random_state=42, stratify=False):
    data = pd.read_csv(csv_path)
    data = data.dropna(subset=feature_columns + [target_column])

    X = data[feature_columns]
    y = data[target_column]

    if stratify:
        return train_test_split(
            X, y, test_size=test_size, random_state=random_state, stratify=y
        )

    return train_test_split(
        X, y, test_size=test_size, random_state=random_state
    )
