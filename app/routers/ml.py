import os
import tempfile
from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel, Field
from app import ml_models
from app.csv_predictor import predict_certificate_expiry_csv, predict_maintenance_urgency_csv
from app.ml_models import BASE_DIR, EXPECTED_SKLEARN_VERSION, artifacts_compatible
import sklearn

router = APIRouter(prefix="/ml", tags=["ml"])

@router.get("/status")
def model_status():
    certificate = (BASE_DIR / "certificate_expiry_predictor.joblib").exists()
    urgency = (BASE_DIR / "maintenance_urgency_scorer.joblib").exists()
    compatible = artifacts_compatible()
    return {"certificate_model_artifact": certificate, "urgency_model_artifact": urgency,
            "artifact_compatibility": compatible,
            "runtime_scikit_learn": sklearn.__version__, "artifact_scikit_learn": EXPECTED_SKLEARN_VERSION,
            "active_inference": "packaged_model" if compatible else "deterministic_rules_version_mismatch",
            "planner": "Packaged maintenance urgency model is used only with its pinned scikit-learn version; deterministic rules are the fallback.",
            "safety_policy": "Rule-based exclusion gates are authoritative and ML cannot override an exclusion."}

class FitnessFeatures(BaseModel):
    sensor_aggregate: float = Field(ge=0, le=100)
    days_since_inspection: int = Field(ge=0, le=5000)
    open_job_card_count: int = Field(ge=0, le=100)
    age_months: int = Field(default=12, ge=0, le=1000)

class JobCardDescription(BaseModel):
    description: str = Field(min_length=3, max_length=2000)

async def _save_upload(file: UploadFile):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(400, "Only CSV files are accepted.")
    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(413, "CSV upload must be 10 MB or smaller.")
    handle = tempfile.NamedTemporaryFile(delete=False, suffix=".csv")
    try:
        handle.write(content)
        handle.close()
        return handle.name
    except Exception:
        handle.close()
        try: os.unlink(handle.name)
        except OSError: pass
        raise

@router.post("/predict_fitness_expiry")
def predict_fitness_expiry(features: FitnessFeatures):
    result = ml_models.FitnessExpiryModel.assess(features.model_dump())
    return {"certificate_expiry_pred": result["will_expire_soon"], **result,
            "disclaimer": "Advisory risk score only; it does not replace the recorded certificate expiry date or statutory inspection."}

@router.post("/maintenance_urgency")
def predict_maintenance_urgency(data: JobCardDescription):
    result = ml_models.MaintenanceUrgencyModel.assess(data.description)
    return {"maintenance_urgency": result["urgency"], **result}

@router.post("/csv/certificate_expiry/")
async def csv_certificate_expiry(file: UploadFile = File(...)):
    path = await _save_upload(file)
    try:
        return {"results": predict_certificate_expiry_csv(path)}
    except Exception as exc:
        raise HTTPException(422, f"Could not process certificate CSV: {exc}")
    finally:
        try: os.unlink(path)
        except OSError: pass

@router.post("/csv/maintenance_urgency/")
async def csv_maintenance_urgency(file: UploadFile = File(...)):
    path = await _save_upload(file)
    try:
        return {"results": predict_maintenance_urgency_csv(path)}
    except Exception as exc:
        raise HTTPException(422, f"Could not process maintenance CSV: {exc}")
    finally:
        try: os.unlink(path)
        except OSError: pass
