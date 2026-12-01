import pickle

from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier

from src.config import MODELS_DIR, MODEL_FILES, DATASET_FILES
from src.database.db import ensure_db_ready
from src.ml.dataset_generator import generate_all_datasets
from src.ml.preprocessing import (
    PASSENGER_FEATURES, SPARE_PARTS_FEATURES, FAILURE_KNN_FEATURES,
    FITNESS_DT_FEATURES, PRIORITY_RF_FEATURES, load_and_split,
)
from src.ml.evaluate import evaluate_regression, evaluate_classification, save_metrics_to_db
from src.ml.predictor import clear_model_cache


def save_model(model, file_path):
    """Save a trained model using Python's built-in pickle."""
    with open(file_path, "wb") as file:
        pickle.dump(model, file)


def train_all_models():
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    ensure_db_ready(seed=True)

    # Create datasets if they are missing.
    for path in DATASET_FILES.values():
        if not path.exists():
            generate_all_datasets()
            break

    results = {}

    # 1. Linear Regression: passenger demand
    X_train, X_test, y_train, y_test = load_and_split(
        DATASET_FILES["passenger_demand"], PASSENGER_FEATURES, "passenger_count"
    )
    model = LinearRegression()
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)
    metrics = evaluate_regression(y_test, predictions)
    save_model(model, MODEL_FILES["passenger_linear"])
    save_metrics_to_db("passenger_demand_linear", "Linear Regression", "regression", metrics)
    results["passenger_demand_linear"] = metrics

    # 2. Polynomial Regression: passenger demand (degree 2)
    model = Pipeline([
        ("polynomial", PolynomialFeatures(degree=2)),
        ("linear", LinearRegression()),
    ])
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)
    metrics = evaluate_regression(y_test, predictions)
    save_model(model, MODEL_FILES["passenger_poly"])
    save_metrics_to_db("passenger_demand_poly", "Polynomial Regression (deg=2)", "regression", metrics)
    results["passenger_demand_poly"] = metrics

    # 3. Linear Regression: spare parts demand
    X_train, X_test, y_train, y_test = load_and_split(
        DATASET_FILES["spare_parts_demand"], SPARE_PARTS_FEATURES, "predicted_units_needed"
    )
    model = LinearRegression()
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)
    metrics = evaluate_regression(y_test, predictions)
    save_model(model, MODEL_FILES["spare_parts_linear"])
    save_metrics_to_db("spare_parts_linear", "Linear Regression", "regression", metrics)
    results["spare_parts_linear"] = metrics

    # 4. KNN: train failure prediction
    X_train, X_test, y_train, y_test = load_and_split(
        DATASET_FILES["train_failure_history"], FAILURE_KNN_FEATURES,
        "failure_likely", stratify=True
    )
    model = Pipeline([
        ("scaler", StandardScaler()),
        ("knn", KNeighborsClassifier(n_neighbors=7)),
    ])
    model.fit(X_train, y_train)
    metrics = evaluate_classification(y_test, model.predict(X_test), average="binary")
    save_model(model, MODEL_FILES["failure_knn"])
    save_metrics_to_db("train_failure_knn", "K-Nearest Neighbors (k=7)", "classification", metrics)
    results["train_failure_knn"] = metrics

    # 5. Decision Tree: train fitness prediction
    X_train, X_test, y_train, y_test = load_and_split(
        DATASET_FILES["train_fitness_records"], FITNESS_DT_FEATURES,
        "fit_for_service", stratify=True
    )
    model = DecisionTreeClassifier(max_depth=5, random_state=42)
    model.fit(X_train, y_train)
    metrics = evaluate_classification(y_test, model.predict(X_test), average="binary")
    save_model(model, MODEL_FILES["fitness_dt"])
    save_metrics_to_db("train_fitness_dt", "Decision Tree (max_depth=5)", "classification", metrics)
    results["train_fitness_dt"] = metrics

    # 6. Random Forest: maintenance priority
    X_train, X_test, y_train, y_test = load_and_split(
        DATASET_FILES["maintenance_priority"], PRIORITY_RF_FEATURES,
        "priority_label", stratify=True
    )
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)
    metrics = evaluate_classification(y_test, model.predict(X_test), average="weighted")
    save_model(model, MODEL_FILES["priority_rf"])
    save_metrics_to_db("maintenance_priority_rf", "Random Forest (n_estimators=100)", "classification", metrics)
    results["maintenance_priority_rf"] = metrics

    clear_model_cache()
    return results


if __name__ == "__main__":
    results = train_all_models()
    for name, metrics in results.items():
        print(name, ":", metrics)
