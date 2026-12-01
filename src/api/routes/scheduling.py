from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from src.database.db import get_db
from src.schemas.schemas import ScheduleRequest
from src.services import scheduling_service

router = APIRouter(prefix="/api/scheduling", tags=["scheduling"])


@router.post("/run")
def run_schedule(req: ScheduleRequest, db: Session = Depends(get_db)):
    res = scheduling_service.generate_schedule(
        db,
        plan_name=req.plan_name,
        target_service=req.target_service_trains,
        target_standby=req.target_standby_trains,
    )
    db.commit()
    return res
