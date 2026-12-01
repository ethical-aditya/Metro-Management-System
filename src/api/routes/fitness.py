from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from src.database.db import get_db
from src.services import fitness_service

router = APIRouter(prefix="/api/fitness", tags=["fitness"])


@router.get("/{train_code}")
def check_fitness(train_code: str, db: Session = Depends(get_db)):
    try:
        return fitness_service.evaluate_train_fitness(db, train_code)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
