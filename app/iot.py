"""Repeatable IoT telemetry simulator. Replace the provider with MQTT/HTTP adapters for field sensors."""
import time
from typing import Dict, List

SCENARIOS = {"normal", "brake_overheat", "vibration_spike", "hvac_fault", "sensor_offline"}
_scenario_by_trainset: Dict[str, str] = {}


def set_scenario(code: str, scenario: str):
    scenario = (scenario or "normal").lower()
    if scenario not in SCENARIOS:
        raise ValueError(f"scenario must be one of: {', '.join(sorted(SCENARIOS))}")
    _scenario_by_trainset[code.upper()] = scenario
    return get_trainset_fitness(code)


def get_scenario(code: str):
    return _scenario_by_trainset.get(code.upper(), "normal")


def _base_values(code: str):
    seed = sum((idx + 1) * ord(char) for idx, char in enumerate(code.upper()))
    return 38 + seed % 13, round(2.0 + (seed % 12) / 10, 1)


def get_trainset_fitness(code: str) -> dict:
    brake, vibration = _base_values(code)
    scenario = get_scenario(code)
    hvac = "ok"
    signal = True
    sensor_online = True
    alerts = []
    if scenario == "brake_overheat":
        brake = 96.5
        alerts.append("Brake temperature is above the demonstration threshold (90°C)")
    elif scenario == "vibration_spike":
        vibration = 8.7
        alerts.append("Vibration is above the demonstration threshold (7 mm/s)")
    elif scenario == "hvac_fault":
        hvac = "fault"
        alerts.append("HVAC subsystem reports a simulated fault")
    elif scenario == "sensor_offline":
        sensor_online = False
        signal = False
        alerts.append("Sensor feed unavailable; telemetry cannot confirm asset condition")
    if brake >= 90:
        risk = 95
        level = "CRITICAL"
    elif vibration >= 7 or not signal:
        risk = 82
        level = "HIGH"
    elif hvac != "ok" or brake >= 80:
        risk = 58
        level = "MEDIUM"
    else:
        risk = 12
        level = "LOW"
    return {
        "trainset": code.upper(), "brake_temp": round(float(brake), 1),
        "vibration_mm_s": float(vibration), "hvac_status": hvac,
        "signal_comm_ok": signal, "sensor_online": sensor_online,
        "sensor_status": "online" if sensor_online else "offline",
        "risk_score": risk, "risk_level": level, "alerts": alerts,
        "scenario": scenario, "source": "DEMO_SIMULATOR",
        "last_updated": time.time()
    }


def get_bulk_trainset_fitness(codes: List[str]) -> Dict[str, dict]:
    return {code: get_trainset_fitness(code) for code in codes}


def get_bulk_summary(codes: List[str]) -> dict:
    items = get_bulk_trainset_fitness(codes)
    levels = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for reading in items.values():
        levels[reading["risk_level"]] += 1
    return {"source": "DEMO_SIMULATOR", "count": len(items), "risk_counts": levels, "trainsets": items}
