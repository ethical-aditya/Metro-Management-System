from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from ..dependencies import get_db
from .. import models
from ..iot import get_trainset_fitness, get_bulk_summary, set_scenario, SCENARIOS

router = APIRouter(prefix="/iot", tags=["iot"])

class ScenarioRequest(BaseModel):
    scenario: str = Field(default="normal", min_length=1, max_length=40)

@router.get("/trainsets/{code}")
def trainset_fitness(code: str, db: Session = Depends(get_db)):
    if not db.query(models.Trainset).filter(models.Trainset.code == code.upper()).first():
        raise HTTPException(status_code=404, detail="Trainset not found")
    return get_trainset_fitness(code)

@router.post("/trainsets/{code}/scenario")
def update_scenario(code: str, payload: ScenarioRequest, db: Session = Depends(get_db)):
    if not db.query(models.Trainset).filter(models.Trainset.code == code.upper()).first():
        raise HTTPException(status_code=404, detail="Trainset not found")
    try:
        return set_scenario(code, payload.scenario)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

@router.get("/summary")
def iot_summary(db: Session = Depends(get_db)):
    codes = [x[0] for x in db.query(models.Trainset.code).order_by(models.Trainset.code).all()]
    return get_bulk_summary(codes)

@router.get("/scenarios")
def available_scenarios():
    return {"scenarios": sorted(SCENARIOS), "source": "DEMO_SIMULATOR", "warning": "Simulated telemetry only; not connected to onboard train sensors."}
