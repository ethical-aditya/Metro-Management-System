"""Safety-first nightly fleet allocation with explainable risk and resource checks."""
from datetime import datetime, timedelta
from typing import Dict, Any, Tuple, List
from . import models
from .iot import get_bulk_trainset_fitness
from .ml_models import MaintenanceUrgencyModel


def get_cleaning_complexity(mileage: float, existing: str = "medium") -> str:
    if mileage >= 5000:
        return "high"
    if mileage >= 3000:
        return "medium"
    return existing if existing in {"low", "medium", "high"} else "low"


def cleaning_requirements(complexity: str):
    return {"low": (2, 2), "medium": (4, 4), "high": (8, 6)}.get(complexity, (4, 4))


def priority_for(reasons: list, sensor: dict):
    text = " ".join(reasons).lower()
    if "fitness certificate invalid" in text or sensor.get("risk_level") == "CRITICAL":
        return 10, "CRITICAL"
    if "sensor feed unavailable" in text or sensor.get("risk_level") == "HIGH":
        return 8, "HIGH"
    if "open maximo work order" in text or "high mileage" in text:
        return 7, "HIGH"
    if "hvac" in text or "brake temperature elevated" in text:
        return 6, "MEDIUM"
    return 3, "LOW"


def build_plan(db, params: Dict[str, Any] | None = None) -> Tuple[List[Dict], List[Dict], List[Dict], List[str]]:
    params = params or {}
    trains = db.query(models.Trainset).order_by(models.Trainset.code).all()
    if not trains:
        return [], [], [], ["No trainsets exist in the database."]

    target_service = int(params.get("target_service", 18))
    target_standby = int(params.get("target_standby", 4))
    available_manpower = int(params.get("available_manpower", 12))
    available_bays = int(params.get("available_bays", 3))
    if target_service < 0 or target_standby < 0 or available_manpower < 0 or available_bays < 0:
        raise ValueError("Planning values cannot be negative")
    if target_service + target_standby > len(trains):
        raise ValueError(f"Service ({target_service}) + standby ({target_standby}) exceeds available trainsets ({len(trains)}).")

    telemetry = get_bulk_trainset_fitness([t.code for t in trains])
    candidates, maintenance, alerts = [], [], []
    for train in trains:
        sensor = telemetry[train.code]
        reasons = []
        # Hard safety/availability constraints always prevent service allocation.
        if not train.fitness_valid:
            reasons.append("Fitness certificate invalid — service allocation blocked")
        if train.job_card_open:
            reasons.append("Open Maximo work order — maintenance clearance required")
        if not sensor.get("sensor_online", True):
            reasons.append("Sensor feed unavailable — inspection required")
        if sensor.get("brake_temp", 0) >= 90:
            reasons.append("Brake temperature critical")
        elif sensor.get("brake_temp", 0) >= 80:
            reasons.append("Brake temperature elevated")
        if sensor.get("vibration_mm_s", 0) >= 7:
            reasons.append("Abnormal vibration detected")
        if sensor.get("hvac_status") != "ok":
            reasons.append("HVAC fault reported")
        if train.mileage >= float(params.get("high_mileage_threshold", 4000)):
            reasons.append(f"High mileage: {train.mileage:.0f} km")
        if train.needs_deep_clean:
            reasons.append("Deep cleaning required")

        risk_score = max(int(sensor.get("risk_score", 0)), 95 if not train.fitness_valid else 0)
        if train.job_card_open:
            risk_score = max(risk_score, 75)
        if train.mileage >= float(params.get("high_mileage_threshold", 4000)):
            risk_score = max(risk_score, 65)
        if train.needs_deep_clean:
            risk_score = max(risk_score, 30)

        row = {
            "trainset": train.code, "brand": train.branding, "mileage": float(train.mileage or 0),
            "needs_deep_clean": bool(train.needs_deep_clean),
            "fitness_status": "valid" if train.fitness_valid else "invalid",
            "risk_score": risk_score, "sensor_scenario": sensor.get("scenario"),
            "sensor_risk_level": sensor.get("risk_level")
        }
        if reasons:
            rule_score, level = priority_for(reasons, sensor)
            ml_assessment = None
            if train.last_workorder_description:
                ml_assessment = MaintenanceUrgencyModel.assess(train.last_workorder_description)
            row.update({"status": "maintenance", "reason": "; ".join(reasons),
                        "maintenance_priority": rule_score, "priority_level": level,
                        "urgency_score": ml_assessment["urgency"] if ml_assessment else None,
                        "maintenance_score": risk_score,
                        "ml_urgency_source": ml_assessment["source"] if ml_assessment else None,
                        "ml_explanation": ml_assessment["explanation"] if ml_assessment else None})
            if train.needs_deep_clean:
                complexity = get_cleaning_complexity(train.mileage, train.deep_clean_complexity)
                hours, manpower = cleaning_requirements(complexity)
                row.update({"complexity": complexity, "estimated_time": hours, "manpower": manpower})
            maintenance.append(row)
        else:
            row.update({"status": "candidate", "reason": "Passed current safety and maintenance checks"})
            candidates.append(row)

    # Branded units are preferred where requested; low mileage helps distribute utilization.
    candidates.sort(key=lambda x: (0 if x.get("brand") else 1, x["mileage"], x["trainset"]))
    service = candidates[:target_service]
    standby = candidates[target_service:target_service + target_standby]
    for row in service:
        row.update({"status": "service", "reason": "Passed configured checks; selected for planned service"})
    for row in standby:
        row.update({"status": "standby", "reason": "Passed configured checks; retained as operational standby"})
    for row in candidates[target_service + target_standby:]:
        score, level = 3, "LOW"
        row.update({"status": "maintenance", "reason": "Preventive inspection — excess fleet capacity",
                    "maintenance_priority": score, "priority_level": level,
                    "urgency_score": score, "maintenance_score": row["risk_score"]})
        maintenance.append(row)

    # Tentative allocations are made only in the plan. They do not reserve bays/teams until an operator approves them.
    free_bays = [b for b in db.query(models.CleaningBay).filter(models.CleaningBay.is_occupied.is_(False)).order_by(models.CleaningBay.bay_number).all()][:available_bays]
    free_teams = [t for t in db.query(models.CleaningTeam).filter(models.CleaningTeam.is_available.is_(True)).order_by(models.CleaningTeam.team_name).all()]
    manpower_left = available_manpower
    bay_index = 0
    for row in maintenance:
        if not row.get("needs_deep_clean"):
            continue
        needed = int(row.get("manpower") or 0)
        team = next((x for x in free_teams if x.team_size >= needed), None)
        bay = free_bays[bay_index] if bay_index < len(free_bays) else None
        if bay and team and needed <= manpower_left and bay.available_manpower >= needed:
            row.update({"assigned_bay": bay.bay_number, "assigned_team": team.team_name,
                        "estimated_completion": (datetime.utcnow() + timedelta(hours=int(row.get("estimated_time") or 4))).isoformat()})
            manpower_left -= needed
            bay_index += 1
            free_teams.remove(team)
        else:
            row["resource_status"] = "WAITING_FOR_RESOURCES"
            row["reason"] += "; cleaning resources unavailable — schedule manually"
            alerts.append(f"{row['trainset']} needs cleaning but no suitable bay/team/manpower is available.")

    for row in maintenance:
        if row.get("priority_level") == "CRITICAL":
            alerts.append(f"{row['trainset']} is CRITICAL and must remain out of service pending authorized clearance.")
    if len(service) < target_service:
        alerts.append(f"Only {len(service)} of {target_service} requested service trainsets are currently eligible.")
    if len(standby) < target_standby:
        alerts.append(f"Only {len(standby)} of {target_standby} requested standby trainsets are currently eligible.")

    return service, standby, maintenance, alerts
