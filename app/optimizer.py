from datetime import datetime, timezone
from .planner import build_plan


def run(db, params=None):
    service, standby, maintenance, alerts = build_plan(db, params or {})
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "revenue": service, "service": service,
        "standby": standby,
        "ibl": maintenance, "maintenance": maintenance,
        "alerts": alerts,
        "metrics": {
            "service_count": len(service), "standby_count": len(standby),
            "maintenance_count": len(maintenance),
            "critical_count": sum(1 for item in maintenance if item.get("priority_level") == "CRITICAL"),
            "eligible_count": len(service) + len(standby)
        },
        "planning_mode": "RULES_SENSOR_RISK_AND_ML_URGENCY",
        "safety_note": "Decision support only. Dispatch and return-to-service decisions require authorized railway personnel."
    }
