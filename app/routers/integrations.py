from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from ..dependencies import get_db
from ..connectors_maximo import MaximoConnector, MaximoConfigurationError
from .. import crud, models

router = APIRouter(prefix="/integrations", tags=["integrations"])

@router.get("/maximo/status")
def maximo_status():
    return MaximoConnector().status()

@router.post("/maximo/sync")
def maximo_sync(mode: str = Query("demo", pattern="^(demo|real|auto)$"), db: Session = Depends(get_db)):
    connector = MaximoConnector()
    try:
        return connector.sync(db, mode=mode)
    except MaximoConfigurationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        crud.log_audit(db, "MAXIMO_SYNC_FAILED", "integration", mode, {"error": str(exc)})
        raise HTTPException(status_code=502, detail=f"Maximo synchronization failed: {exc}")

@router.get("/overview")
def system_overview(db: Session = Depends(get_db)):
    trains = db.query(models.Trainset).all()
    stats = crud.get_stats(db)
    return {
        "fleet": {"total": len(trains), "fitness_valid": sum(1 for t in trains if t.fitness_valid),
                  "fitness_invalid": sum(1 for t in trains if not t.fitness_valid),
                  "open_work_orders": sum(1 for t in trains if t.job_card_open),
                  "deep_clean_required": sum(1 for t in trains if t.needs_deep_clean)},
        "plan": stats,
        "maximo": MaximoConnector().status()
    }
