from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from .database import Base

class Trainset(Base):
    __tablename__ = "trainsets"
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, unique=True, index=True, nullable=False)
    fitness_valid = Column(Boolean, default=True, nullable=False)
    job_card_open = Column(Boolean, default=False, nullable=False)
    branding = Column(String, nullable=True)
    mileage = Column(Float, default=0.0, nullable=False)
    needs_deep_clean = Column(Boolean, default=False, nullable=False)
    deep_clean_complexity = Column(String, default="medium")
    estimated_clean_time = Column(Integer, default=4)
    required_manpower = Column(Integer, default=2)
    last_workorder_description = Column(Text, nullable=True)

class Plan(Base):
    __tablename__ = "plans"
    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    params = Column(JSON, nullable=True)
    items = relationship("PlanItem", back_populates="plan", cascade="all, delete-orphan")

class PlanItem(Base):
    __tablename__ = "plan_items"
    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("plans.id"), nullable=False)
    trainset_code = Column(String, index=True)
    status = Column(String, nullable=False)
    reason = Column(Text, nullable=True)
    brand = Column(String, nullable=True)
    mileage = Column(Float, default=0.0)
    needs_deep_clean = Column(Boolean, default=False)
    maintenance_priority = Column(Integer, nullable=True)
    priority_level = Column(String, nullable=True)
    urgency_score = Column(Integer, nullable=True)
    maintenance_score = Column(Float, nullable=True)
    fitness_status = Column(String, nullable=True)
    assigned_bay = Column(String, nullable=True)
    assigned_team = Column(String, nullable=True)
    estimated_completion = Column(DateTime, nullable=True)
    estimated_time = Column(Integer, nullable=True)
    manpower = Column(Integer, nullable=True)
    complexity = Column(String, nullable=True)
    risk_score = Column(Integer, nullable=True)
    ml_urgency_source = Column(String, nullable=True)
    ml_explanation = Column(Text, nullable=True)
    plan = relationship("Plan", back_populates="items")

class CleaningBay(Base):
    __tablename__ = "cleaning_bays"
    id = Column(Integer, primary_key=True, index=True)
    bay_number = Column(String, unique=True, index=True)
    capacity = Column(Integer, default=1)
    is_occupied = Column(Boolean, default=False)
    current_trainset = Column(String, nullable=True)
    available_manpower = Column(Integer, default=4)
    specialization = Column(String, default="general")

class CleaningTeam(Base):
    __tablename__ = "cleaning_teams"
    id = Column(Integer, primary_key=True, index=True)
    team_name = Column(String, unique=True, index=True)
    team_size = Column(Integer, default=4)
    current_assignment = Column(String, nullable=True)
    is_available = Column(Boolean, default=True)
    specialization = Column(String, default="general")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True, nullable=False)
    actor = Column(String, default="demo-operator", nullable=False)
    action = Column(String, nullable=False)
    entity_type = Column(String, nullable=False)
    entity_id = Column(String, nullable=True)
    details = Column(JSON, nullable=True)
