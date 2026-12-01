from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, Date, DateTime, ForeignKey, Text
)
from sqlalchemy.orm import relationship
from src.database.db import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Train(Base):
    __tablename__ = "trains"

    id = Column(Integer, primary_key=True, index=True)
    train_code = Column(String(20), unique=True, nullable=False, index=True)
    model_name = Column(String(60), nullable=False, default="MetroSeries-400")
    coach_count = Column(Integer, nullable=False, default=4)
    manufacturing_year = Column(Integer, nullable=False, default=2021)
    depot_name = Column(String(60), nullable=False, default="Central Depot")
    mileage_km = Column(Float, nullable=False, default=15000.0)
    operational_status = Column(String(30), nullable=False, default="available", index=True)
    fitness_cert_valid = Column(Boolean, nullable=False, default=True)
    fitness_cert_expiry = Column(Date, nullable=False)
    last_inspection_date = Column(Date, nullable=False)
    open_faults_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    maintenance_records = relationship("MaintenanceRecord", back_populates="train", cascade="all, delete-orphan")
    sensor_readings = relationship("SensorReading", back_populates="train", cascade="all, delete-orphan")
    schedule_allocations = relationship("ScheduleAllocation", back_populates="train", cascade="all, delete-orphan")


class Technician(Base):
    __tablename__ = "technicians"

    id = Column(Integer, primary_key=True, index=True)
    emp_code = Column(String(20), unique=True, nullable=False, index=True)
    full_name = Column(String(100), nullable=False)
    specialization = Column(String(40), nullable=False, default="general")
    is_available = Column(Boolean, nullable=False, default=True)
    shift = Column(String(20), nullable=False, default="morning")

    maintenance_records = relationship("MaintenanceRecord", back_populates="technician")


class SparePart(Base):
    __tablename__ = "spare_parts"

    id = Column(Integer, primary_key=True, index=True)
    part_code = Column(String(30), unique=True, nullable=False, index=True)
    part_name = Column(String(100), nullable=False)
    category = Column(String(40), nullable=False, default="general")
    quantity_available = Column(Integer, nullable=False, default=0)
    min_stock_level = Column(Integer, nullable=False, default=10)
    unit_cost = Column(Float, nullable=False, default=50.0)
    monthly_usage_baseline = Column(Float, nullable=False, default=12.0)

    usages = relationship("MaintenancePartUsage", back_populates="part")


class MaintenanceRecord(Base):
    __tablename__ = "maintenance_records"

    id = Column(Integer, primary_key=True, index=True)
    train_id = Column(Integer, ForeignKey("trains.id"), nullable=False, index=True)
    technician_id = Column(Integer, ForeignKey("technicians.id"), nullable=True, index=True)
    component_failed = Column(String(80), nullable=False)
    description = Column(Text, nullable=False)
    predicted_priority = Column(String(20), nullable=False, default="Medium")
    estimated_cost = Column(Float, nullable=False, default=250.0)
    status = Column(String(20), nullable=False, default="Pending", index=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    completed_at = Column(DateTime, nullable=True)

    train = relationship("Train", back_populates="maintenance_records")
    technician = relationship("Technician", back_populates="maintenance_records")
    parts_used = relationship("MaintenancePartUsage", back_populates="maintenance_record", cascade="all, delete-orphan")


class MaintenancePartUsage(Base):
    __tablename__ = "maintenance_part_usage"

    id = Column(Integer, primary_key=True, index=True)
    maintenance_id = Column(Integer, ForeignKey("maintenance_records.id"), nullable=False, index=True)
    part_id = Column(Integer, ForeignKey("spare_parts.id"), nullable=False, index=True)
    quantity_used = Column(Integer, nullable=False)
    used_at = Column(DateTime, default=utc_now, nullable=False)

    maintenance_record = relationship("MaintenanceRecord", back_populates="parts_used")
    part = relationship("SparePart", back_populates="usages")


class SensorReading(Base):
    __tablename__ = "sensor_readings"

    id = Column(Integer, primary_key=True, index=True)
    train_id = Column(Integer, ForeignKey("trains.id"), nullable=False, index=True)
    motor_temp_c = Column(Float, nullable=False)
    brake_temp_c = Column(Float, nullable=False)
    vibration_mm_s = Column(Float, nullable=False)
    battery_voltage_v = Column(Float, nullable=False)
    is_abnormal = Column(Boolean, nullable=False, default=False)
    alert_message = Column(Text, nullable=True)
    recorded_at = Column(DateTime, default=utc_now, nullable=False, index=True)

    train = relationship("Train", back_populates="sensor_readings")


class SchedulePlan(Base):
    __tablename__ = "schedule_plans"

    id = Column(Integer, primary_key=True, index=True)
    plan_name = Column(String(100), nullable=False)
    target_service_trains = Column(Integer, nullable=False)
    target_standby_trains = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    allocations = relationship("ScheduleAllocation", back_populates="plan", cascade="all, delete-orphan")


class ScheduleAllocation(Base):
    __tablename__ = "schedule_allocations"

    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("schedule_plans.id"), nullable=False, index=True)
    train_id = Column(Integer, ForeignKey("trains.id"), nullable=False, index=True)
    allocated_category = Column(String(20), nullable=False)
    reason = Column(Text, nullable=False)

    plan = relationship("SchedulePlan", back_populates="allocations")
    train = relationship("Train", back_populates="schedule_allocations")


class MLEvaluationMetric(Base):
    __tablename__ = "ml_evaluation_metrics"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(80), unique=True, nullable=False, index=True)
    algorithm = Column(String(80), nullable=False)
    task_type = Column(String(30), nullable=False)
    metrics_json = Column(Text, nullable=False)
    evaluated_at = Column(DateTime, default=utc_now, nullable=False)


class PredictionHistory(Base):
    __tablename__ = "prediction_history"

    id = Column(Integer, primary_key=True, index=True)
    module_name = Column(String(60), nullable=False, index=True)
    algorithm = Column(String(80), nullable=False)
    train_code = Column(String(20), nullable=True, index=True)
    input_summary = Column(Text, nullable=False)
    prediction_output = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False, index=True)
