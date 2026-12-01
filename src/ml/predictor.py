import json
import pickle
from pathlib import Path
import pandas as pd

from src.config import MODEL_FILES
from src.ml.preprocessing import (
    PASSENGER_FEATURES, SPARE_PARTS_FEATURES, FAILURE_KNN_FEATURES,
    FITNESS_DT_FEATURES, PRIORITY_RF_FEATURES,
)

MODEL_CACHE = {}


class ModelNotTrainedError(FileNotFoundError):
    pass


def clear_model_cache():
    MODEL_CACHE.clear()


def load_model(model_key):
    path = MODEL_FILES.get(model_key)

    if path is None or not path.exists():
        raise ModelNotTrainedError(
            "Model is not trained. Run: python -m src.ml.train_models"
        )

    # Load the model once and keep it in memory.
    if model_key not in MODEL_CACHE:
        with open(path, "rb") as file:
            MODEL_CACHE[model_key] = pickle.load(file)

    return MODEL_CACHE[model_key]


def record_prediction_history(module_name, algorithm, input_summary,
                             prediction_output, train_code=None):
    from src.database.db import ensure_db_ready, get_db_session
    from src.database.models import PredictionHistory

    ensure_db_ready(seed=True)

    if isinstance(input_summary, dict):
        input_summary = json.dumps(input_summary)
    if isinstance(prediction_output, dict):
        prediction_output = json.dumps(prediction_output)

    with get_db_session() as db:
        record = PredictionHistory(
            module_name=module_name,
            algorithm=algorithm,
            train_code=train_code,
            input_summary=str(input_summary),
            prediction_output=str(prediction_output),
        )
        db.add(record)


def predict_passenger_demand_both(features):
    data = pd.DataFrame([features], columns=PASSENGER_FEATURES)

    linear_model = load_model("passenger_linear")
    polynomial_model = load_model("passenger_poly")

    linear_prediction = max(0, linear_model.predict(data)[0])
    polynomial_prediction = max(0, polynomial_model.predict(data)[0])

    return {
        "linear_regression_passengers": round(float(linear_prediction), 1),
        "polynomial_regression_passengers": round(float(polynomial_prediction), 1),
        "difference": round(float(polynomial_prediction - linear_prediction), 1),
    }


def predict_spare_parts_linear(features):
    data = pd.DataFrame([features], columns=SPARE_PARTS_FEATURES)
    model = load_model("spare_parts_linear")
    prediction = model.predict(data)[0]
    return round(max(0, float(prediction)), 2)


def predict_failure_knn(features):
    data = pd.DataFrame([features], columns=FAILURE_KNN_FEATURES)
    model = load_model("failure_knn")

    label = int(model.predict(data)[0])
    probability = model.predict_proba(data)[0][1]

    return {
        "failure_likely": label == 1,
        "failure_label": label,
        "failure_probability": round(float(probability), 4),
    }


def predict_fitness_dt(features):
    data = pd.DataFrame([features], columns=FITNESS_DT_FEATURES)
    model = load_model("fitness_dt")

    label = int(model.predict(data)[0])
    probability = model.predict_proba(data)[0][1]

    return {
        "ml_fit_candidate": label == 1,
        "ml_fit_label": label,
        "ml_fit_probability": round(float(probability), 4),
    }


def predict_priority_rf(features):
    data = pd.DataFrame([features], columns=PRIORITY_RF_FEATURES)
    model = load_model("priority_rf")

    label = str(model.predict(data)[0])
    probabilities = model.predict_proba(data)[0]
    confidence = round(float(max(probabilities)), 4)

    return {
        "predicted_priority": label,
        "confidence": confidence,
    }
