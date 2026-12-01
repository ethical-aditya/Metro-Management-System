from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
DB_PATH = DATA_DIR / "metro_management.db"
DATABASE_URL = f"sqlite:///{DB_PATH}"

SENSOR_THRESHOLDS = {
    "motor_temp_c": {"warning": 85.0, "critical": 105.0},
    "brake_temp_c": {"warning": 140.0, "critical": 190.0},
    "vibration_mm_s": {"warning": 4.5, "critical": 7.5},
    "battery_voltage_v": {"min_safe": 96.0, "max_safe": 126.0},
}

MAX_SAFE_INSPECTION_DAYS = 60
MAX_SAFE_OPEN_FAULTS = 2
MAX_MILEAGE_SERVICE_LIMIT_KM = 120000.0

MODEL_FILES = {
    "passenger_linear": MODELS_DIR / "passenger_demand_linear.pkl",
    "passenger_poly": MODELS_DIR / "passenger_demand_poly.pkl",
    "spare_parts_linear": MODELS_DIR / "spare_parts_linear.pkl",
    "failure_knn": MODELS_DIR / "train_failure_knn.pkl",
    "fitness_dt": MODELS_DIR / "train_fitness_dt.pkl",
    "priority_rf": MODELS_DIR / "maintenance_priority_rf.pkl",
}

DATASET_FILES = {
    "passenger_demand": DATA_DIR / "passenger_demand.csv",
    "spare_parts_demand": DATA_DIR / "spare_parts_demand.csv",
    "train_failure_history": DATA_DIR / "train_failure_history.csv",
    "train_fitness_records": DATA_DIR / "train_fitness_records.csv",
    "maintenance_priority": DATA_DIR / "maintenance_priority.csv",
}
