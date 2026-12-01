# Metro Management System

A beginner-friendly, console-first **Metro Management System** in Python with a **FastAPI** backend, **SQLite** database (`data/metro_management.db`), and **five scikit-learn Machine Learning algorithms**.

All legacy KMRL references, IBM Maximo connectors, and web/React frontend files have been completely removed.

## Dataset Provenance & Limitations
- Starter CSV files in `data/` use a **hybrid approach**: synthetic telemetry, maintenance, fitness, and spare-parts records combined with commuter peak/off-peak/weekend/holiday demand curves modeled on typical urban metro ridership patterns.
- **Disclaimer**: Metrics trained/evaluated on synthetic/starter datasets are for educational demonstration and project evaluation only—they do **not** represent real-world metro operational accuracy.

## Machine Learning Algorithms Used
1. **Linear Regression** — Passenger demand prediction & spare-parts demand forecasting (`MAE`, `RMSE`, `R²`).
2. **Polynomial Regression** — Passenger demand prediction & side-by-side comparison with Linear Regression (`MAE`, `RMSE`, `R²`).
3. **K-Nearest Neighbors (KNN)** — Train failure likelihood classification (`Accuracy`, `Precision`, `Recall`, `F1-score`, `Confusion Matrix`).
4. **Decision Tree** — Train fitness candidate prediction paired with strict hard safety rule checks (`Accuracy`, `Precision`, `Recall`, `F1-score`, `Confusion Matrix`).
5. **Random Forest** — Maintenance priority classification (`Accuracy`, `Precision`, `Recall`, `F1-score`, `Confusion Matrix`).
# Metro Management System

## How to Run

### 1. Install Dependencies
```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Generate Datasets, Initialize Database & Train ML Models
```bash
python -m src.ml.dataset_generator
python -c "from src.database.db import init_db; init_db(seed=True)"
python -m src.ml.train_models
```

### 3. Run the Interactive Console Application (Primary Interface)
```bash
python run_console.py
```

### 4. Start the FastAPI Backend Server
```bash
python run_api.py
```

### 5. Run Tests
```bash
pytest -v
```
