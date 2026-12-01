from fastapi import APIRouter, HTTPException
from src.schemas.schemas import DemandRequest
from src.services import demand_service

router = APIRouter(prefix="/api/demand", tags=["demand"])


@router.post("/predict")
def predict_demand(req: DemandRequest):
    try:
        return demand_service.predict_passenger_demand(req.model_dump())
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
