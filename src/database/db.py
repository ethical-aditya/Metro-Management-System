from datetime import date, timedelta
from contextlib import contextmanager
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, declarative_base
from src.config import DATABASE_URL, DATA_DIR

DATA_DIR.mkdir(parents=True, exist_ok=True)

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False, "timeout": 30},
)


@event.listens_for(engine, "connect")
def _set_sqlite_pragmas(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA busy_timeout=30000")
    cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

_DB_INITIALIZED = False


@contextmanager
def get_db_session():
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(seed: bool = True) -> None:
    global _DB_INITIALIZED
    from src.database import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    if seed:
        seed_sample_data()
    _DB_INITIALIZED = True


def ensure_db_ready(seed: bool = True) -> None:
    if not _DB_INITIALIZED:
        init_db(seed=seed)


def seed_sample_data() -> None:
    from src.database.models import (
        Train, Technician, SparePart, MaintenanceRecord, SensorReading
    )

    today = date.today()
    with get_db_session() as db:
        if db.query(Train).count() == 0:
            sample_trains = [
                Train(
                    train_code="METRO001", model_name="MetroSeries-400", coach_count=4,
                    manufacturing_year=2021, depot_name="North Depot", mileage_km=28400.0,
                    operational_status="available", fitness_cert_valid=True,
                    fitness_cert_expiry=today + timedelta(days=140),
                    last_inspection_date=today - timedelta(days=10), open_faults_count=0,
                ),
                Train(
                    train_code="METRO002", model_name="MetroSeries-400", coach_count=4,
                    manufacturing_year=2021, depot_name="North Depot", mileage_km=34200.0,
                    operational_status="available", fitness_cert_valid=True,
                    fitness_cert_expiry=today + timedelta(days=95),
                    last_inspection_date=today - timedelta(days=18), open_faults_count=0,
                ),
                Train(
                    train_code="METRO003", model_name="MetroSeries-600", coach_count=6,
                    manufacturing_year=2023, depot_name="South Depot", mileage_km=16500.0,
                    operational_status="available", fitness_cert_valid=True,
                    fitness_cert_expiry=today + timedelta(days=210),
                    last_inspection_date=today - timedelta(days=5), open_faults_count=0,
                ),
                Train(
                    train_code="METRO004", model_name="MetroSeries-400", coach_count=4,
                    manufacturing_year=2020, depot_name="North Depot", mileage_km=58900.0,
                    operational_status="standby", fitness_cert_valid=True,
                    fitness_cert_expiry=today + timedelta(days=60),
                    last_inspection_date=today - timedelta(days=25), open_faults_count=1,
                ),
                Train(
                    train_code="METRO005", model_name="MetroSeries-600", coach_count=6,
                    manufacturing_year=2022, depot_name="South Depot", mileage_km=47100.0,
                    operational_status="maintenance", fitness_cert_valid=True,
                    fitness_cert_expiry=today + timedelta(days=45),
                    last_inspection_date=today - timedelta(days=40), open_faults_count=2,
                ),
                Train(
                    train_code="METRO006", model_name="MetroSeries-400", coach_count=4,
                    manufacturing_year=2019, depot_name="Central Depot", mileage_km=84500.0,
                    operational_status="unavailable", fitness_cert_valid=False,
                    fitness_cert_expiry=today - timedelta(days=5),
                    last_inspection_date=today - timedelta(days=75), open_faults_count=3,
                ),
                Train(
                    train_code="METRO007", model_name="MetroSeries-600", coach_count=6,
                    manufacturing_year=2023, depot_name="Central Depot", mileage_km=19800.0,
                    operational_status="available", fitness_cert_valid=True,
                    fitness_cert_expiry=today + timedelta(days=180),
                    last_inspection_date=today - timedelta(days=8), open_faults_count=0,
                ),
                Train(
                    train_code="METRO008", model_name="MetroSeries-400", coach_count=4,
                    manufacturing_year=2022, depot_name="South Depot", mileage_km=41300.0,
                    operational_status="available", fitness_cert_valid=True,
                    fitness_cert_expiry=today + timedelta(days=120),
                    last_inspection_date=today - timedelta(days=14), open_faults_count=1,
                ),
            ]
            db.add_all(sample_trains)
            db.flush()

        if db.query(Technician).count() == 0:
            sample_techs = [
                Technician(emp_code="TECH001", full_name="Arjun Nair", specialization="braking", is_available=True, shift="morning"),
                Technician(emp_code="TECH002", full_name="Priya Sharma", specialization="electrical", is_available=True, shift="morning"),
                Technician(emp_code="TECH003", full_name="Rohan Verma", specialization="hvac", is_available=True, shift="evening"),
                Technician(emp_code="TECH004", full_name="Meera Krishnan", specialization="signaling", is_available=False, shift="night"),
                Technician(emp_code="TECH005", full_name="Vikram Patel", specialization="mechanical", is_available=True, shift="general"),
            ]
            db.add_all(sample_techs)

        if db.query(SparePart).count() == 0:
            sample_parts = [
                SparePart(part_code="SP-BRK-01", part_name="Brake Pad Assembly", category="braking", quantity_available=35, min_stock_level=12, unit_cost=180.0, monthly_usage_baseline=14.0),
                SparePart(part_code="SP-HVC-02", part_name="HVAC Blower Motor", category="hvac", quantity_available=8, min_stock_level=10, unit_cost=340.0, monthly_usage_baseline=9.0),
                SparePart(part_code="SP-ELC-03", part_name="Pantograph Carbon Strip", category="electrical", quantity_available=24, min_stock_level=8, unit_cost=125.0, monthly_usage_baseline=10.0),
                SparePart(part_code="SP-DOR-04", part_name="Door Actuator Cylinder", category="mechanical", quantity_available=6, min_stock_level=8, unit_cost=260.0, monthly_usage_baseline=7.0),
                SparePart(part_code="SP-SIG-05", part_name="ATC Speed Sensor", category="signaling", quantity_available=18, min_stock_level=6, unit_cost=210.0, monthly_usage_baseline=5.0),
            ]
            db.add_all(sample_parts)

        db.flush()
        t5 = db.query(Train).filter(Train.train_code == "METRO005").first()
        tech4 = db.query(Technician).filter(Technician.emp_code == "TECH004").first()
        if t5 and db.query(MaintenanceRecord).count() == 0:
            rec = MaintenanceRecord(
                train_id=t5.id,
                technician_id=tech4.id if tech4 else None,
                component_failed="HVAC Compressor",
                description="Cabin cooling capacity dropped during peak load; compressor relay fault",
                predicted_priority="High",
                estimated_cost=620.0,
                status="In Progress",
            )
            db.add(rec)

        t1 = db.query(Train).filter(Train.train_code == "METRO001").first()
        if t1 and db.query(SensorReading).count() == 0:
            db.add(
                SensorReading(
                    train_id=t1.id,
                    motor_temp_c=68.5,
                    brake_temp_c=102.0,
                    vibration_mm_s=2.4,
                    battery_voltage_v=110.5,
                    is_abnormal=False,
                    alert_message=None,
                )
            )
