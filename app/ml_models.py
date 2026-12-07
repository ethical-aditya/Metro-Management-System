"""Model inference helpers with deterministic, explainable fallbacks."""
from pathlib import Path
import re
import joblib
import numpy as np
import pandas as pd
import sklearn

BASE_DIR = Path(__file__).resolve().parent.parent / "models"
FEATURE_COLS = ["sensor_aggregate", "days_since_inspection", "open_job_card_count", "age_months"]
EXPECTED_SKLEARN_VERSION = "1.7.1"  # Version used to serialize the bundled model artifacts.

def artifacts_compatible():
    return sklearn.__version__ == EXPECTED_SKLEARN_VERSION

class FitnessExpiryModel:
    _model = None
    _feature_cols = FEATURE_COLS
    _load_attempted = False

    @classmethod
    def load(cls):
        if cls._load_attempted:
            return cls._model
        cls._load_attempted = True
        model_path = BASE_DIR / "certificate_expiry_predictor.joblib"
        columns_path = BASE_DIR / "certificate_expiry_feature_columns.pkl"
        if model_path.exists() and artifacts_compatible():
            try:
                cls._model = joblib.load(model_path)
                if columns_path.exists():
                    cls._feature_cols = list(joblib.load(columns_path))
            except Exception:
                cls._model = None
        return cls._model

    @classmethod
    def assess(cls, features: dict):
        values = {name: float(features.get(name, 0) or 0) for name in FEATURE_COLS}
        model = cls.load()
        if model is not None:
            try:
                df = pd.DataFrame([{name: values.get(name, 0) for name in cls._feature_cols}], columns=cls._feature_cols)
                if hasattr(model, "predict_proba"):
                    probability = float(model.predict_proba(df)[0][1])
                else:
                    probability = float(bool(model.predict(df)[0]))
                return {"risk_score": round(max(0, min(100, probability * 100))), "will_expire_soon": probability >= 0.5, "model_source": "trained_model", "confidence": round(max(probability, 1-probability), 3)}
            except Exception:
                pass
        # This fallback is an advisory score only, not a certificate expiry-date calculation.
        risk = min(100, round(
            min(values["sensor_aggregate"], 100) * 0.35
            + min(values["days_since_inspection"] / 365, 1) * 30
            + min(values["open_job_card_count"] / 3, 1) * 15
            + min(values["age_months"] / 120, 1) * 20
        ))
        return {"risk_score": risk, "will_expire_soon": risk >= 60, "model_source": "deterministic_rules", "confidence": None}

    @classmethod
    def predict(cls, features: dict):
        return bool(cls.assess(features)["will_expire_soon"])

    @classmethod
    def predict_days_until_expiry(cls, features: dict):
        """Legacy compatibility only; this is a rough risk indicator, not a predicted expiry date."""
        score = cls.assess(features)["risk_score"]
        return max(0, int((100 - score) * 1.8))


class MaintenanceUrgencyModel:
    _model = None
    _load_attempted = False

    @classmethod
    def load(cls):
        if cls._load_attempted:
            return cls._model
        cls._load_attempted = True
        path = BASE_DIR / "maintenance_urgency_scorer.joblib"
        if path.exists() and artifacts_compatible():
            try:
                cls._model = joblib.load(path)
            except Exception:
                cls._model = None
        return cls._model

    @classmethod
    def assess(cls, description: str):
        text = (description or "").strip()
        model = cls.load()
        if model is not None:
            try:
                pred = int(model.predict([text])[0])
                classes = [int(x) for x in getattr(model, "classes_", [])]
                class_note = "The packaged training artifact uses classes 0, 1 and 2; confirm their business meaning against the original labelling guide." if classes and set(classes).issubset({0, 1, 2}) else "Prediction returned using the model's original target label."
                return {"urgency": pred, "raw_class": pred, "source": "trained_model", "explanation": f"{class_note} Prediction came from the trainset's synced work-order description."}
            except Exception:
                pass
        lower = text.lower()
        rules = [
            (2, ("fire", "smoke", "brake failure", "brake overheating", "overheat", "derail", "emergency")),
            (1, ("vibration", "bearing", "electrical fault", "power failure", "signal failure", "hvac", "air conditioning", "leak", "door failure")),
            (0, ("inspection", "scheduled", "cleaning", "preventive", "routine"))
        ]
        for class_id, keywords in rules:
            match = next((word for word in keywords if word in lower), None)
            if match:
                return {"urgency": class_id, "raw_class": class_id, "source": "explainable_rules", "explanation": f"Rule fallback matched '{match}' and returned class {class_id}. Exact class meaning must follow the training labels."}
        return {"urgency": 1, "raw_class": 1, "source": "explainable_rules", "explanation": "No known keyword matched; neutral class 1 returned for manual review."}

    @classmethod
    def predict(cls, description: str):
        return cls.assess(description)["urgency"]
