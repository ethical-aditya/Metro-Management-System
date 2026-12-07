"""Offline API smoke test. Uses a temporary copy of the bundled database and never edits it."""
import os
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent

with tempfile.TemporaryDirectory(prefix="kmrl-smoke-") as temp_dir:
    test_db = Path(temp_dir) / "kmrl_test.db"
    bundled_db = ROOT / "kmrl_real_maximo.db"
    if bundled_db.exists():
        shutil.copy2(bundled_db, test_db)
    os.environ["DATABASE_URL"] = f"sqlite:///{test_db}"
    os.environ["DEMO_MODE"] = "true"

    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)

    def expect(method, url, **kwargs):
        response = getattr(client, method)(url, **kwargs)
        if response.status_code >= 400:
            raise AssertionError(f"{method.upper()} {url}: {response.status_code} {response.text}")
        return response.json()

    health = expect("get", "/health")
    assert health["database"] == "connected"
    trainsets = expect("get", "/trainsets/")
    assert len(trainsets) >= 25
    expect("get", "/integrations/maximo/status")
    sync = expect("post", "/integrations/maximo/sync?mode=demo")
    assert sync["mode"] == "demo"
    real_response = client.post("/integrations/maximo/sync?mode=real")
    assert real_response.status_code == 400, "Real sync without MAXIMO_BASE_URL should fail clearly"
    expect("post", "/admin/demo/load-balanced-sample")

    plan = expect("post", "/plans/run", json={})
    split = (len(plan["revenue"]), len(plan["standby"]), len(plan["ibl"]))
    assert split == (18, 4, 3), f"Unexpected balanced demo split: {split}"

    expect("post", "/iot/trainsets/KM01/scenario", json={"scenario": "brake_overheat"})
    fault_plan = expect("post", "/plans/run", json={})
    held = [x for x in fault_plan["ibl"] if x["trainset"] == "KM01"]
    assert held and held[0]["priority_level"] == "CRITICAL"
    assert not any(x["trainset"] == "KM01" for x in fault_plan["revenue"])

    # Each fault mode must remove its trainset from the service pool.
    for scenario in ("vibration_spike", "hvac_fault", "sensor_offline"):
        expect("post", "/iot/trainsets/KM02/scenario", json={"scenario": scenario})
        scenario_plan = expect("post", "/plans/run", json={})
        assert not any(x["trainset"] == "KM02" for x in scenario_plan["revenue"]), scenario
    expect("post", "/iot/trainsets/KM02/scenario", json={"scenario": "normal"})
    expect("post", "/iot/trainsets/KM01/scenario", json={"scenario": "normal"})
    expect("get", "/plans/latest")
    expect("get", "/plans/stats")
    expect("get", "/plans/history")
    expect("get", "/iot/summary")
    expect("get", "/admin/audit")
    assert len(expect("get", "/admin/teams")) >= 1
    expect("get", "/ml/status")
    maintenance = next(x for x in plan["ibl"] if x["trainset"] == "KM24")
    assert maintenance.get("ml_explanation"), "Maximo work-order description should feed the packaged urgency classifier"
    expect("post", "/ml/maintenance_urgency", json={"description": "brake overheating detected at bogie 3"})
    expect("post", "/ml/predict_fitness_expiry", json={"sensor_aggregate": 55, "days_since_inspection": 10, "open_job_card_count": 1, "age_months": 12})
    with (ROOT / "test_data" / "test_certificate_expiry.csv").open("rb") as file_handle:
        expect("post", "/ml/csv/certificate_expiry/", files={"file": ("certificate.csv", file_handle, "text/csv")})
    with (ROOT / "test_data" / "test_jobcard_urgency.csv").open("rb") as file_handle:
        expect("post", "/ml/csv/maintenance_urgency/", files={"file": ("urgency.csv", file_handle, "text/csv")})

    print("PASS: backend routes, demo Maximo sync, 18/4/3 plan, all telemetry fault holds, ML inference/CSV, workforce admin, and audit history.")
    print("The bundled project database was not modified by this test.")
