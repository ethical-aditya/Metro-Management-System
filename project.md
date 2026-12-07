# Metro Management System — Technical Project Guide

## 1. Purpose

This prototype supports nightly fleet planning for a 25-trainset metro fleet. It consolidates trainset master data, Maximo work-order status, simulated telemetry, maintenance risk signals, cleaning facilities, and operational service/standby targets into an explainable planning output.

It is a decision-support application. It does not dispatch trains, certify fitness, or authorise a train to return to service.

## 2. System layout

```text
React + Vite frontend
  ├── Operations Dashboard
  ├── Fleet Administration
  ├── Scenario controls
  ├── Plan view + CSV export
  └── Audit/history views
          │ HTTP/JSON
          ▼
FastAPI backend
  ├── routers/                 REST interface
  ├── connectors_maximo.py     Maximo demo/REST connector
  ├── iot.py                   deterministic telemetry simulator
  ├── planner.py               exclusion rules + fleet allocation
  ├── optimizer.py             plan orchestration and response
  ├── ml_models.py             advisory model inference/fallbacks
  └── crud.py / models.py      persistence and data access
          │ SQLAlchemy
          ▼
SQLite (default; DATABASE_URL configurable)
  ├── trainsets
  ├── plans / plan_items
  ├── cleaning_bays / cleaning_teams
  └── audit_logs
```

## 3. Backend modules

| Module | Responsibility |
|---|---|
| `app/main.py` | FastAPI app, CORS, database initialization and backward-compatible SQLite column additions |
| `app/database.py` | SQLAlchemy engine and database sessions |
| `app/models.py` | ORM tables for trainsets, plans, cleaning resources and audit logs |
| `app/crud.py` | Seeding, plan persistence, KPIs, history and audit writes |
| `app/connectors_maximo.py` | Local JSON work-order source and configurable Maximo REST client |
| `app/iot.py` | Deterministic fault scenarios and batch telemetry response |
| `app/planner.py` | Safety-first candidate filtering, priority rules and tentative cleaning allocation |
| `app/optimizer.py` | Plan response structure and summary metrics |
| `app/ml_models.py` | Certificate risk assessment and maintenance text-classifier inference |
| `app/csv_predictor.py` | CSV batch inference with column validation |
| `app/routers/` | HTTP endpoint modules |

## 4. Planning flow

1. Read the trainset records from the database.
2. Read one telemetry snapshot per trainset from the configured provider (the current provider is a deterministic simulator).
3. Apply exclusion checks. Invalid fitness, open work orders, unavailable sensor feed, brake-temperature exceptions, excessive vibration, HVAC faults, high mileage, and deep-clean requirements are considered.
4. Excluded candidates are routed to maintenance with a reason and priority. The rule-based safety gates cannot be overridden by the ML result.
5. Remaining candidates are sorted with branded units first (when a brand is present), then lower mileage, then trainset code. The first configured number are allocated to service, and the next configured number to standby.
6. Extra eligible trainsets are placed in low-priority preventive maintenance.
7. Cleaning jobs are assigned tentatively to available bays and teams when bay manpower, team size, total manpower, and requested bay count permit.
8. Persist the plan and record a plan-generation audit event.

The default targets are 18 service and 4 standby. If there are not enough eligible trainsets, the API returns a shortfall alert rather than silently placing held trains into the service group.

## 5. Maximo connector

`MaximoConnector` supports three modes:

- `demo`: reads `app/dummy_maximo.json` and marks matched trainsets according to sample work-order status.
- `real`: performs an authenticated HTTP GET to the configured REST endpoint.
- `auto`: uses the real endpoint when `MAXIMO_BASE_URL` is present; otherwise uses the demo source.

Configuration:

- `MAXIMO_BASE_URL` (or legacy `MAXIMO_URL`)
- `MAXIMO_APIKEY` (sent as the `apikey` header)
- `MAXIMO_USER` / `MAXIMO_PASS` (optional basic authentication)
- `MAXIMO_WO_ENDPOINT` (default `/api/os/mxapiwodetail`)
- `MAXIMO_TIMEOUT_SECONDS`

The response adapter recognises common work-order collection wrappers and fields such as `assetnum`, `status`, `wonum`, `workorderid`, `train_id`, and `description`. Exact object structures, query syntax, field names, site filters, paging and auth must be confirmed against the target IBM Maximo tenant. Live sync has not been validated against a customer tenant as part of this project change.

## 6. Telemetry simulator

`app/iot.py` currently uses deterministic, in-memory scenarios by trainset code:

- `normal`
- `brake_overheat`
- `vibration_spike`
- `hvac_fault`
- `sensor_offline`

Each response returns brake temperature, vibration, HVAC status, signal state, telemetry availability, risk score/level, alerts, scenario name and source. The source is labelled `DEMO_SIMULATOR`. Scenario settings reset when the backend process restarts. No MQTT, onboard gateway or physical sensor is currently connected.

## 7. Predictive model handling

The repository contains serialized scikit-learn model artifacts under `models/`. They were serialized with scikit-learn `1.7.1`; `requirements.txt` pins that runtime. The loader checks the installed version before unpickling. If the runtime does not match, deterministic rule-based inference is used instead of loading a model across versions.

The maintenance urgency classifier is only used in the planner when a trainset has a synced work-order description. The original model target classes are returned unchanged. The precise operational meaning of classes 0/1/2 must be confirmed from the original training-label guide before operational interpretation. The current rules are advisory and cannot override hard exclusion checks.

The certificate endpoint returns a risk assessment. It is not an expiry-date regressor, and its risk score must not replace the authoritative certificate date/record.

## 8. Database entities

- **Trainset:** code, fitness flag, work-order flag, branding, mileage, deep-clean fields and latest work-order description.
- **Plan:** generated timestamp and input parameters.
- **PlanItem:** trainset allocation, reason, maintenance priority, ML class, risk, cleaning team/bay and estimated cleaning details.
- **CleaningBay:** occupancy, capacity, available manpower and specialization.
- **CleaningTeam:** team size, availability, current assignment and specialization.
- **AuditLog:** timestamp, actor label, action, entity reference and JSON details.

For older SQLite databases, startup adds newly introduced nullable columns using `ALTER TABLE`; it does not drop existing data.

## 9. Frontend features

- Dashboard KPIs for trainset count, fitness validity, open work orders and telemetry alerts.
- Maximo connector configuration status and explicit demo sync / live sync actions.
- Service/standby/manpower/bay planning controls.
- Trainset telemetry table with repeatable scenario controls.
- Latest plan tabs, reasons, priority, risk score, AI note, tentative cleaning assignment, operator alerts and CSV export.
- Cleaning bay/team administration and trainset master-data editing.
- Recent plan history and audit log.

## 10. Running and testing

See `README.md` for the full Mac/Linux setup and environment configuration. Quick commands:

```bash
cp .env.example .env
./start_backend.sh
```

In another terminal:

```bash
./start_frontend.sh
```

Backend smoke test (uses a temporary database copy):

```bash
python backend_test.py
```

## 11. Production-readiness gaps

Before a real operational pilot, the project still requires enterprise identity/SSO and role-based authorization, approved maintenance/dispatch workflows, validated Maximo object structure and mappings, real telemetry adapters and data-quality monitoring, representative labelled training data and model evaluation, integration tests against a Maximo sandbox, high-availability deployment, observability, backup/restore, and a formal safety and cybersecurity review.
