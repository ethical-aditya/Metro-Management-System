from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional
import os
from ..dependencies import get_db
from .. import models, crud

router = APIRouter(prefix="/admin", tags=["admin"])

class TrainsetUpdate(BaseModel):
    fitness_valid: Optional[bool] = None
    job_card_open: Optional[bool] = None
    branding: Optional[str] = Field(default=None, max_length=80)
    mileage: Optional[float] = Field(default=None, ge=0)
    needs_deep_clean: Optional[bool] = None
    deep_clean_complexity: Optional[str] = Field(default=None, pattern="^(low|medium|high)$")
    estimated_clean_time: Optional[int] = Field(default=None, ge=1, le=72)
    required_manpower: Optional[int] = Field(default=None, ge=1, le=50)
    last_workorder_description: Optional[str] = Field(default=None, max_length=2000)

class TeamUpdate(BaseModel):
    team_size: Optional[int] = Field(default=None, ge=1, le=100)
    current_assignment: Optional[str] = Field(default=None, max_length=20)
    is_available: Optional[bool] = None
    specialization: Optional[str] = Field(default=None, max_length=40)

class BayUpdate(BaseModel):
    capacity: Optional[int] = Field(default=None, ge=1, le=20)
    is_occupied: Optional[bool] = None
    current_trainset: Optional[str] = Field(default=None, max_length=20)
    available_manpower: Optional[int] = Field(default=None, ge=0, le=100)
    specialization: Optional[str] = Field(default=None, max_length=40)

@router.get("/trainsets")
def get_all_trainsets(db: Session = Depends(get_db)):
    return db.query(models.Trainset).order_by(models.Trainset.code).all()

@router.get("/trainsets/{code}")
def get_trainset(code: str, db: Session = Depends(get_db)):
    train = db.query(models.Trainset).filter(models.Trainset.code == code.upper()).first()
    if not train:
        raise HTTPException(status_code=404, detail="Trainset not found")
    return train

@router.put("/trainsets/{code}")
def update_trainset(code: str, update_data: TrainsetUpdate, db: Session = Depends(get_db)):
    train = db.query(models.Trainset).filter(models.Trainset.code == code.upper()).first()
    if not train:
        raise HTTPException(status_code=404, detail="Trainset not found")
    changes = update_data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(train, field, value)
    db.commit()
    db.refresh(train)
    crud.log_audit(db, "TRAINSET_UPDATED", "trainset", code, changes)
    return {"message": "Trainset updated successfully", "trainset": train}

@router.get("/bays")
def get_all_bays(db: Session = Depends(get_db)):
    return db.query(models.CleaningBay).order_by(models.CleaningBay.bay_number).all()

@router.put("/bays/{bay_number}")
def update_bay(bay_number: str, update_data: BayUpdate, db: Session = Depends(get_db)):
    bay = db.query(models.CleaningBay).filter(models.CleaningBay.bay_number == bay_number).first()
    if not bay:
        raise HTTPException(status_code=404, detail="Bay not found")
    changes = update_data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(bay, field, value)
    if bay.is_occupied and not bay.current_trainset:
        raise HTTPException(status_code=422, detail="An occupied bay must have a current trainset code")
    if not bay.is_occupied:
        bay.current_trainset = None
    db.commit()
    db.refresh(bay)
    crud.log_audit(db, "CLEANING_BAY_UPDATED", "cleaning_bay", bay_number, changes)
    return {"message": "Bay updated successfully", "bay": bay}

@router.get("/teams")
def get_all_teams(db: Session = Depends(get_db)):
    return db.query(models.CleaningTeam).order_by(models.CleaningTeam.team_name).all()

@router.put("/teams/{team_name}")
def update_team(team_name: str, update_data: TeamUpdate, db: Session = Depends(get_db)):
    team = db.query(models.CleaningTeam).filter(models.CleaningTeam.team_name == team_name).first()
    if not team:
        raise HTTPException(status_code=404, detail="Cleaning team not found")
    changes = update_data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(team, field, value)
    if team.is_available:
        team.current_assignment = None
    db.commit()
    db.refresh(team)
    crud.log_audit(db, "CLEANING_TEAM_UPDATED", "cleaning_team", team_name, changes)
    return {"message": "Cleaning team updated successfully", "team": team}

@router.post("/config/reset-bays")
def reset_all_bays(db: Session = Depends(get_db)):
    bays = db.query(models.CleaningBay).all()
    for bay in bays:
        bay.is_occupied = False
        bay.current_trainset = None
    db.commit()
    crud.log_audit(db, "CLEANING_BAYS_RESET", "cleaning_bays", details={"count": len(bays)})
    return {"message": "All bays reset to available", "reset_count": len(bays)}

@router.post("/config/reset-teams")
def reset_all_teams(db: Session = Depends(get_db)):
    teams = db.query(models.CleaningTeam).all()
    for team in teams:
        team.is_available = True
        team.current_assignment = None
    db.commit()
    crud.log_audit(db, "CLEANING_TEAMS_RESET", "cleaning_teams", details={"count": len(teams)})
    return {"message": "All cleaning teams reset to available", "reset_count": len(teams)}

@router.get("/audit")
def audit_history(limit: int = Query(50, ge=1, le=200), db: Session = Depends(get_db)):
    rows = db.query(models.AuditLog).order_by(models.AuditLog.created_at.desc()).limit(limit).all()
    return [{"id": x.id, "created_at": x.created_at.isoformat(), "actor": x.actor,
             "action": x.action, "entity_type": x.entity_type,
             "entity_id": x.entity_id, "details": x.details or {}} for x in rows]
@router.post("/demo/load-balanced-sample")
def load_balanced_demo_sample(db: Session = Depends(get_db)):
    """Load a reproducible synthetic fleet state for demos; disabled when DEMO_MODE=false."""
    if os.getenv("DEMO_MODE", "false").lower() not in {"1", "true", "yes", "on"}:
        raise HTTPException(status_code=403, detail="Demo data loading is disabled by DEMO_MODE.")
    trains = db.query(models.Trainset).order_by(models.Trainset.code).all()
    if len(trains) < 25:
        raise HTTPException(status_code=409, detail="Balanced demo dataset requires at least 25 trainsets.")
    for index, train in enumerate(trains):
        train.fitness_valid = index != 22
        train.job_card_open = index == 23
        train.needs_deep_clean = index == 24
        train.deep_clean_complexity = "medium" if index == 24 else "low"
        train.mileage = float(1200 + index * 95)
        train.branding = ["Alstom", "Bombardier", "Siemens", None][index % 4]
        train.last_workorder_description = "Brake overheating inspection" if index == 23 else None
    db.commit()
    crud.log_audit(db, "BALANCED_DEMO_DATA_LOADED", "fleet", "all", {
        "trainsets": len(trains), "synthetic": True, "expected_plan": "18 service / 4 standby / 3 maintenance with default settings"
    })
    return {"message": "Balanced synthetic demo fleet loaded.", "trainsets": len(trains),
            "synthetic": True, "warning": "This overwrites fitness, work-order, mileage, branding and cleaning demo fields in the local database."}

