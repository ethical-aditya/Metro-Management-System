from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from fastapi.encoders import jsonable_encoder
from ..dependencies import get_db
from .. import optimizer, crud
from .. import models

router = APIRouter(prefix="/plans", tags=["plans"])

@router.post("/run")
def run_plan(params: dict = None, db: Session = Depends(get_db)):
    params = params or {}
    try:
        payload = optimizer.run(db, params)
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    items = payload["revenue"] + payload["standby"] + payload["ibl"]
    plan = crud.create_plan(db, params, items)
    crud.log_audit(db, "PLAN_GENERATED", "plan", plan.id, payload.get("metrics", {}))
    saved = crud.plan_to_payload(plan, db)
    saved.update({"alerts": payload["alerts"], "metrics": payload["metrics"],
                  "planning_mode": payload["planning_mode"], "safety_note": payload["safety_note"]})
    return jsonable_encoder(saved)

@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    return crud.get_stats(db)

@router.get("/history")
def history(limit: int = 20, db: Session = Depends(get_db)):
    return crud.get_history(db, limit)

@router.get("/latest")
def latest(db: Session = Depends(get_db)):
    plan = crud.latest_plan(db)
    if not plan:
        raise HTTPException(status_code=404, detail="No plan has been generated yet")
    return crud.plan_to_payload(plan, db)
