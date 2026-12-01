from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from src.database.db import get_db
from src.schemas.schemas import SparePartCreate, SparePartUsageRequest, SparePartForecastRequest
from src.services import inventory_service

router = APIRouter(prefix="/api/inventory", tags=["inventory"])


@router.get("/parts")
def get_parts(db: Session = Depends(get_db)):
    parts = inventory_service.list_spare_parts(db)
    return [
        {
            "part_code": p.part_code,
            "part_name": p.part_name,
            "category": p.category,
            "quantity_available": p.quantity_available,
            "min_stock_level": p.min_stock_level,
            "unit_cost": p.unit_cost,
            "low_stock": p.quantity_available <= p.min_stock_level,
        }
        for p in parts
    ]


@router.post("/parts", status_code=201)
def upsert_part(payload: SparePartCreate, db: Session = Depends(get_db)):
    p = inventory_service.add_or_update_spare_part(db, payload.model_dump())
    db.commit()
    return {"part_code": p.part_code, "quantity_available": p.quantity_available}


@router.post("/consume")
def consume_part(payload: SparePartUsageRequest, db: Session = Depends(get_db)):
    try:
        res = inventory_service.consume_spare_part(db, payload.maintenance_id, payload.part_code, payload.quantity_used)
        db.commit()
        return res
    except LookupError as exc:
        db.rollback()
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/forecast")
def forecast_part(payload: SparePartForecastRequest, db: Session = Depends(get_db)):
    try:
        return inventory_service.forecast_spare_part_demand(db, payload.model_dump())
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
