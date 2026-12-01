from datetime import date
from sqlalchemy.orm import Session
from src.database.models import Train, SchedulePlan, ScheduleAllocation
from src.config import MAX_SAFE_INSPECTION_DAYS, MAX_SAFE_OPEN_FAULTS


def generate_schedule(db: Session, plan_name: str, target_service: int, target_standby: int) -> dict:
    today = date.today()
    trains = db.query(Train).order_by(Train.mileage_km.asc(), Train.train_code.asc()).all()

    eligible = []
    to_maintenance = []

    for t in trains:
        days_to_expiry = (t.fitness_cert_expiry - today).days
        days_since_insp = max(0, (today - t.last_inspection_date).days)
        reasons = []

        if t.operational_status in {"maintenance", "unavailable"}:
            reasons.append(f"Status is '{t.operational_status}'")
        if not t.fitness_cert_valid or days_to_expiry < 0:
            reasons.append("Fitness certificate invalid or expired")
        if days_since_insp > MAX_SAFE_INSPECTION_DAYS:
            reasons.append(f"Inspection overdue ({days_since_insp}d)")
        if t.open_faults_count > MAX_SAFE_OPEN_FAULTS:
            reasons.append(f"Too many open faults ({t.open_faults_count})")

        if reasons:
            to_maintenance.append((t, "; ".join(reasons)))
        else:
            eligible.append(t)

    service_trains = []
    standby_trains = []

    for t in eligible:
        if len(service_trains) < target_service:
            service_trains.append((t, "Eligible train assigned to revenue service"))
        elif len(standby_trains) < target_standby:
            standby_trains.append((t, "Eligible train held in standby reserve"))
        else:
            to_maintenance.append((t, "Preventive inspection / fleet rotation beyond target service & standby"))

    plan = SchedulePlan(
        plan_name=plan_name.strip() or "Daily Operations Plan",
        target_service_trains=int(target_service),
        target_standby_trains=int(target_standby),
    )
    db.add(plan)
    db.flush()

    allocations_out = []
    for t, reason in service_trains:
        t.operational_status = "in_service"
        db.add(ScheduleAllocation(plan_id=plan.id, train_id=t.id, allocated_category="service", reason=reason))
        allocations_out.append({"train_code": t.train_code, "category": "service", "reason": reason})

    for t, reason in standby_trains:
        t.operational_status = "standby"
        db.add(ScheduleAllocation(plan_id=plan.id, train_id=t.id, allocated_category="standby", reason=reason))
        allocations_out.append({"train_code": t.train_code, "category": "standby", "reason": reason})

    for t, reason in to_maintenance:
        if t.operational_status != "unavailable":
            t.operational_status = "maintenance"
        db.add(ScheduleAllocation(plan_id=plan.id, train_id=t.id, allocated_category="maintenance", reason=reason))
        allocations_out.append({"train_code": t.train_code, "category": "maintenance", "reason": reason})

    db.flush()
    return {
        "plan_id": plan.id,
        "plan_name": plan.plan_name,
        "service_count": len(service_trains),
        "standby_count": len(standby_trains),
        "maintenance_count": len(to_maintenance),
        "allocations": allocations_out,
    }
