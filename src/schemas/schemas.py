from datetime import date
from typing import Optional
from pydantic import BaseModel, Field


class TrainCreate(BaseModel):
    train_code: str = Field(..., min_length=2, max_length=20)
    model_name: str = Field(default="MetroSeries-400", max_length=60)
    coach_count: int = Field(default=4, ge=2, le=10)
    manufacturing_year: int = Field(default=2022, ge=1995, le=2030)
    depot_name: str = Field(default="Central Depot", max_length=60)
    mileage_km: float = Field(default=10000.0, ge=0.0, le=5000000.0)
    operational_status: str = Field(default="available", max_length=30)
    fitness_cert_valid: bool = Field(default=True)
    fitness_cert_expiry: date
    last_inspection_date: date
    open_faults_count: int = Field(default=0, ge=0, le=100)


class TrainUpdate(BaseModel):
    model_name: Optional[str] = Field(default=None, max_length=60)
    coach_count: Optional[int] = Field(default=None, ge=2, le=10)
    manufacturing_year: Optional[int] = Field(default=None, ge=1995, le=2030)
    depot_name: Optional[str] = Field(default=None, max_length=60)
    mileage_km: Optional[float] = Field(default=None, ge=0.0, le=5000000.0)
    operational_status: Optional[str] = Field(default=None, max_length=30)
    fitness_cert_valid: Optional[bool] = None
    fitness_cert_expiry: Optional[date] = None
    last_inspection_date: Optional[date] = None
    open_faults_count: Optional[int] = Field(default=None, ge=0, le=100)


class TrainResponse(BaseModel):
    id: int
    train_code: str
    model_name: str
    coach_count: int
    manufacturing_year: int
    depot_name: str
    mileage_km: float
    operational_status: str
    fitness_cert_valid: bool
    fitness_cert_expiry: date
    last_inspection_date: date
    open_faults_count: int

    class Config:
        from_attributes = True


class MaintenanceCreate(BaseModel):
    train_code: str = Field(..., min_length=2, max_length=20)
    component_failed: str = Field(..., min_length=2, max_length=80)
    description: str = Field(..., min_length=3, max_length=1000)
    technician_emp_code: Optional[str] = Field(default=None, max_length=20)
    estimated_labor_hours: float = Field(default=4.0, ge=0.5, le=200.0)
    mileage_km: Optional[float] = Field(default=None, ge=0.0, le=5000000.0)
    days_since_inspection: Optional[int] = Field(default=None, ge=0, le=3650)
    open_faults: Optional[int] = Field(default=None, ge=0, le=100)
    sensor_severity_score: Optional[float] = Field(default=None, ge=0.0, le=10.0)


class DemandRequest(BaseModel):
    station_name: str = Field(default="Central Station", min_length=1, max_length=100)
    hour_of_day: int = Field(..., ge=0, le=23)
    day_of_week: int = Field(..., ge=0, le=6)
    is_weekend: bool = Field(default=False)
    is_holiday: bool = Field(default=False)
    station_ridership_factor: float = Field(default=1.0, ge=0.3, le=2.5)


class SensorReadingInput(BaseModel):
    train_code: str = Field(..., min_length=2, max_length=20)
    motor_temp_c: Optional[float] = Field(default=None, ge=0.0, le=250.0)
    brake_temp_c: Optional[float] = Field(default=None, ge=0.0, le=500.0)
    vibration_mm_s: Optional[float] = Field(default=None, ge=0.0, le=50.0)
    battery_voltage_v: Optional[float] = Field(default=None, ge=0.0, le=300.0)


class SparePartCreate(BaseModel):
    part_code: str = Field(..., min_length=2, max_length=30)
    part_name: str = Field(..., min_length=2, max_length=100)
    category: str = Field(default="general", max_length=40)
    quantity_available: int = Field(..., ge=0, le=1000000)
    min_stock_level: int = Field(..., ge=0, le=1000000)
    unit_cost: float = Field(..., ge=0.0, le=1000000.0)
    monthly_usage_baseline: float = Field(default=10.0, ge=0.0, le=100000.0)


class SparePartUsageRequest(BaseModel):
    maintenance_id: int = Field(..., ge=1)
    part_code: str = Field(..., min_length=2, max_length=30)
    quantity_used: int = Field(..., ge=1, le=100000)


class SparePartForecastRequest(BaseModel):
    part_code: str = Field(..., min_length=2, max_length=30)
    months_ahead: int = Field(default=3, ge=1, le=12)
    planned_service_hours: float = Field(default=420.0, ge=50.0, le=5000.0)
    fleet_open_faults: int = Field(default=3, ge=0, le=100)


class TechnicianCreate(BaseModel):
    emp_code: str = Field(..., min_length=2, max_length=20)
    full_name: str = Field(..., min_length=2, max_length=100)
    specialization: str = Field(default="general", max_length=40)
    shift: str = Field(default="morning", max_length=20)
    is_available: bool = Field(default=True)


class ScheduleRequest(BaseModel):
    plan_name: str = Field(default="Daily Operations Plan", min_length=1, max_length=100)
    target_service_trains: int = Field(default=4, ge=1, le=100)
    target_standby_trains: int = Field(default=2, ge=0, le=50)
