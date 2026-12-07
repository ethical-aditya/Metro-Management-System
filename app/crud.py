from datetime import datetime
from sqlalchemy.orm import Session
from . import models


def ensure_seed_trainsets(db: Session):
    """Seed a fresh demo database only; never overwrite existing operational data."""
    if db.query(models.Trainset).count():
        return
    brands = ["Alstom", "Bombardier", "Siemens", None, None]
    for i in range(1, 26):
        db.add(models.Trainset(
            code=f"KM{i:02d}", fitness_valid=True, job_card_open=False,
            branding=brands[(i - 1) % len(brands)], mileage=900 + i * 85,
            needs_deep_clean=(i % 7 == 0), deep_clean_complexity="medium"
        ))
    db.commit()


def ensure_cleaning_bays(db: Session):
    if db.query(models.CleaningBay).count() == 0:
        for bay, manpower, spec in [("Bay-1", 4, "interior"), ("Bay-2", 6, "exterior"), ("Bay-3", 4, "general")]:
            db.add(models.CleaningBay(bay_number=bay, capacity=1, available_manpower=manpower, specialization=spec))
        db.commit()


def ensure_cleaning_teams(db: Session):
    if db.query(models.CleaningTeam).count() == 0:
        for name, size, spec in [("Team-A", 4, "interior"), ("Team-B", 6, "exterior"), ("Team-C", 4, "general")]:
            db.add(models.CleaningTeam(team_name=name, team_size=size, specialization=spec))
        db.commit()


def log_audit(db: Session, action: str, entity_type: str, entity_id=None, details=None, actor="demo-operator"):
    db.add(models.AuditLog(actor=actor, action=action, entity_type=entity_type,
                           entity_id=str(entity_id) if entity_id is not None else None,
                           details=details or {}))
    db.commit()


def create_plan(db: Session, params: dict, items: list):
    plan = models.Plan(params=params or {}, created_at=datetime.utcnow())
    db.add(plan)
    db.flush()
    for item in items:
        row = models.PlanItem(
            plan_id=plan.id,
            trainset_code=item["trainset"], status=item["status"],
            reason=item.get("reason"), brand=item.get("brand"),
            mileage=float(item.get("mileage", 0) or 0),
            needs_deep_clean=bool(item.get("needs_deep_clean", False)),
            maintenance_priority=item.get("maintenance_priority"),
            priority_level=item.get("priority_level"),
            urgency_score=item.get("urgency_score"),
            maintenance_score=item.get("maintenance_score"),
            fitness_status=item.get("fitness_status"),
            assigned_bay=item.get("assigned_bay"), assigned_team=item.get("assigned_team"),
            estimated_time=item.get("estimated_time"), manpower=item.get("manpower"),
            complexity=item.get("complexity"), risk_score=item.get("risk_score"),
            ml_urgency_source=item.get("ml_urgency_source"), ml_explanation=item.get("ml_explanation")
        )
        completion = item.get("estimated_completion")
        if completion:
            try:
                row.estimated_completion = datetime.fromisoformat(str(completion).replace("Z", "+00:00")).replace(tzinfo=None)
            except ValueError:
                row.estimated_completion = None
        db.add(row)
    db.commit()
    db.refresh(plan)
    return plan


def plan_to_payload(plan: models.Plan, db: Session):
    sections = {"revenue": [], "standby": [], "ibl": []}
    rows = db.query(models.PlanItem).filter(models.PlanItem.plan_id == plan.id).order_by(models.PlanItem.trainset_code).all()
    for item in rows:
        row = {
            "trainset": item.trainset_code, "status": item.status,
            "reason": item.reason, "brand": item.brand, "mileage": item.mileage,
            "needs_deep_clean": item.needs_deep_clean,
            "fitness_status": item.fitness_status,
            "maintenance_priority": item.maintenance_priority,
            "priority_level": item.priority_level,
            "urgency_score": item.urgency_score,
            "risk_score": item.risk_score,
            "ml_urgency_source": item.ml_urgency_source,
            "ml_explanation": item.ml_explanation,
            "assigned_bay": item.assigned_bay, "assigned_team": item.assigned_team,
            "estimated_time": item.estimated_time, "manpower": item.manpower,
            "complexity": item.complexity,
            "estimated_completion": item.estimated_completion.isoformat() if item.estimated_completion else None
        }
        target = "revenue" if item.status == "service" else "standby" if item.status == "standby" else "ibl"
        sections[target].append(row)
    return {
        "id": plan.id, "generated_at": plan.created_at.isoformat(),
        **sections, "service": sections["revenue"], "maintenance": sections["ibl"],
        "alerts": [], "params": plan.params or {}
    }


def latest_plan(db: Session):
    return db.query(models.Plan).order_by(models.Plan.created_at.desc()).first()


def get_stats(db: Session):
    plan = latest_plan(db)
    if not plan:
        return {"counts": {"service": 0, "standby": 0, "maintenance": 0}, "mileage_distribution": [], "latest_plan_at": None}
    payload = plan_to_payload(plan, db)
    service, standby, maintenance = payload["revenue"], payload["standby"], payload["ibl"]
    all_items = service + standby + maintenance
    return {
        "plan_id": plan.id,
        "latest_plan_at": plan.created_at.isoformat(),
        "counts": {"service": len(service), "standby": len(standby), "maintenance": len(maintenance)},
        "mileage_distribution": [{"trainset": x["trainset"], "mileage": x["mileage"], "status": x["status"]} for x in all_items],
        "maintenance_priority": {level: sum(1 for x in maintenance if x.get("priority_level") == level) for level in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]},
        "average_mileage": round(sum(float(x.get("mileage") or 0) for x in all_items) / len(all_items), 1) if all_items else 0
    }


def get_history(db: Session, limit: int = 20):
    limit = max(1, min(int(limit), 100))
    plans = db.query(models.Plan).order_by(models.Plan.created_at.desc()).limit(limit).all()
    history = []
    for plan in plans:
        counts = {"service": 0, "standby": 0, "maintenance": 0}
        for item in db.query(models.PlanItem).filter(models.PlanItem.plan_id == plan.id).all():
            counts[item.status if item.status in counts else "maintenance"] += 1
        history.append({"id": plan.id, "created_at": plan.created_at.isoformat(), "counts": counts})
    return history


def get_available_bays(db: Session):
    return db.query(models.CleaningBay).filter(models.CleaningBay.is_occupied.is_(False)).order_by(models.CleaningBay.bay_number).all()


def get_available_teams(db: Session):
    return db.query(models.CleaningTeam).filter(models.CleaningTeam.is_available.is_(True)).order_by(models.CleaningTeam.team_name).all()
