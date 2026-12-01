import math
from src.ml.predictor import predict_passenger_demand_both, record_prediction_history


def recommend_train_frequency(predicted_passengers: float) -> dict:
    if predicted_passengers >= 750:
        headway_min = 4
    elif predicted_passengers >= 550:
        headway_min = 6
    elif predicted_passengers >= 350:
        headway_min = 10
    else:
        headway_min = 15

    trains_per_hour = max(4, int(math.ceil(60.0 / headway_min)))
    return {
        "recommended_headway_minutes": headway_min,
        "recommended_trains_per_hour": trains_per_hour,
    }


def predict_passenger_demand(req: dict) -> dict:
    features = {
        "hour_of_day": int(req["hour_of_day"]),
        "day_of_week": int(req["day_of_week"]),
        "is_weekend": 1 if req.get("is_weekend") else 0,
        "is_holiday": 1 if req.get("is_holiday") else 0,
        "station_ridership_factor": float(req.get("station_ridership_factor", 1.0)),
    }
    comp = predict_passenger_demand_both(features)
    better_val = max(comp["linear_regression_passengers"], comp["polynomial_regression_passengers"])
    freq = recommend_train_frequency(better_val)

    result = {
        "station_name": req.get("station_name", "Central Station"),
        **comp,
        **freq,
        "comparison_note": (
            "Polynomial Regression captures non-linear morning/evening rush-hour curves better "
            "than a straight line from Linear Regression."
        ),
    }
    record_prediction_history(
        module_name="Passenger Demand Prediction",
        algorithm="Linear vs Polynomial Regression",
        train_code=None,
        input_summary={"station": result["station_name"], **features},
        prediction_output=result,
    )
    return result
