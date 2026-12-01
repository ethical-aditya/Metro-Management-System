from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from src.database.db import get_db
from src.schemas.schemas import TrainCreate, TrainUpdate, TrainResponse
from src.services import train_service

router = APIRouter(prefix="/api/trains", tags=["trains"])


@router.get("/", response_model=List[TrainResponse])
def get_trains(status: Optional[str] = None, db: Session = Depends(get_db)):
    return train_service.list_trains(db, status=status)


@router.get("/{train_code}", response_model=TrainResponse)
def get_train(train_code: str, db: Session = Depends(get_db)):
    t = train_service.get_train_by_code(db, train_code)
    if not t:
        raise HTTPException(status_code=404, detail=f"Train '{train_code}' not found")
    return t


@router.post("/", response_model=TrainResponse, status_code=201)
def create_train(payload: TrainCreate, db: Session = Depends(get_db)):
    try:
        t = train_service.add_train(db, payload.model_dump())
        db.commit()
        return t
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/{train_code}", response_model=TrainResponse)
def edit_train(train_code: str, payload: TrainUpdate, db: Session = Depends(get_db)):
    try:
        t = train_service.update_train(db, train_code, payload.model_dump(exclude_unset=True))
        db.commit()
        return t
    except LookupError as exc:
        db.rollback()
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/{train_code}")
def delete_train(train_code: str, db: Session = Depends(get_db)):
    try:
        train_service.remove_train(db, train_code)
        db.commit()
        return {"deleted": train_code.upper()}
    except LookupError as exc:
        db.rollback()
        raise HTTPException(status_code=404, detail=str(exc))
