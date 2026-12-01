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
