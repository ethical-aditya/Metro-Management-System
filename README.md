# Metro Management System

A metro fleet operations and trainset induction planning application. It retains the FastAPI + SQLAlchemy + SQLite backend and React/Vite frontend while improving the Maximo connector, telemetry demonstrations, explainable allocation rules, plan history, and auditability.

> **Important prototype boundary:** the bundled Maximo dataset and IoT feed are local demo inputs. The application does not claim to be connected to the target organization's live Maximo tenant or physical train sensors. Real Maximo access requires credentials, network access, and confirmation of the target object structure by the Maximo administrator. This is a decision-support prototype, not a train dispatch or safety certification system.

## Highlights

- 25-trainset fleet register and editable admin panel.
- Maximo connector with `demo`, `real`, and `auto` modes, configurable API endpoint, API key/basic authentication, timeout, and sync audit record.
- Repeatable telemetry scenarios: normal, brake overheat, vibration spike, HVAC fault, and sensor offline.
- Safety-first nightly plan: invalid fitness, open work order, unavailable telemetry, abnormal brake/vibration/HVAC signals, and high mileage prevent a train from being allocated to service.
- Explainable maintenance priorities, packaged urgency-model inference using a synced work-order description (with original class values retained), and resource-aware tentative cleaning allocations.
- Plan history, KPI summary, CSV export, health check, and audit log.
- Demo dataset loader for a reproducible 18 service / 4 standby / 3 maintenance presentation scenario. It overwrites local demo readiness fields only after explicit confirmation and can be disabled with `DEMO_MODE=false`.

> **Database compatibility note:** the supplied SQLite database retains its original filename (`kmrl_real_maximo.db`) so the existing dataset and configuration continue to work. This is an internal file name; the application branding is Metro Management System.

## Requirements

- Python 3.10+
- Node.js 18+ (Node 20+ recommended)
- npm

## Quick start (macOS / Linux)

1. Open Terminal and enter the project directory.
2. Create local environment configuration:

   ```bash
   cp .env.example .env
   ```

3. Start the backend (creates `.venv`, installs dependencies, and starts FastAPI):

   ```bash
   ./start_backend.sh
   ```

4. In a second terminal, start the frontend:

   ```bash
   ./start_frontend.sh
   ```

5. Open the Vite URL shown in the terminal (normally `http://127.0.0.1:5173`). FastAPI docs are at `http://127.0.0.1:8000/docs`.

### Manual start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Run the offline backend checks (uses a temporary database copy):

```bash
python backend_test.py
```

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

## Suggested IBM demo sequence

1. Open the Operations dashboard and show the 25 trainsets.
2. Go to Fleet administration and choose **Load balanced demo data**. Confirm only when you intend to overwrite the local synthetic fleet fields. Expected allocation with default parameters: 18 service, 4 standby, 3 maintenance.
3. Show the Maximo integration card and explain that **Sync demo work orders** reads a local sample dataset, not a live Maximo tenant. For the balanced 18/4/3 run, load the balanced demo data again after the sync because the sample work orders intentionally change job-card flags.
4. For a chosen trainset, set a telemetry scenario such as **Brake overheat** or **Vibration spike**.
5. Generate a new induction plan. Show the affected trainset held in maintenance, the explanation, risk score, and priority.
6. Reset the trainset telemetry scenario to **Normal** and generate another plan.
7. Export the plan CSV and show the plan history and administrative audit log.

## Maximo configuration

The actual API endpoint and object structure vary by Maximo configuration/version. Confirm the endpoint and field mappings with the Maximo administrator before testing a real instance. Set these in `.env`:

```dotenv
MAXIMO_BASE_URL=https://your-maximo-host/maximo
MAXIMO_APIKEY=your-api-key
# Optional alternative to API key authentication:
MAXIMO_USER=your-user
MAXIMO_PASS=your-password
MAXIMO_WO_ENDPOINT=/api/os/mxapiwodetail
MAXIMO_TIMEOUT_SECONDS=20
```

Then use **Sync live Maximo** or call:

```bash
curl -X POST 'http://127.0.0.1:8000/integrations/maximo/sync?mode=real'
```

The connector understands common asset/status fields such as `assetnum`, `status`, `wonum`, and `workorderid`. The `MAXIMO_WO_ENDPOINT` may need to point to an object structure exposed by your IBM Maximo environment. Test with a non-production account first. API keys/passwords are never returned by the status endpoint.

## API map

| Endpoint | Purpose |
|---|---|
| `GET /health` | API + database health |
| `GET /trainsets/` | Fleet register |
| `POST /integrations/maximo/sync?mode=demo\|real\|auto` | Sync work-order status |
| `GET /integrations/maximo/status` | Connector configuration (no secrets) |
| `GET /integrations/overview` | Fleet and plan overview |
| `GET /iot/summary` | All simulated telemetry and risk levels |
| `GET /iot/trainsets/{code}` | One trainset's telemetry |
| `POST /iot/trainsets/{code}/scenario` | Set a repeatable demo fault |
| `GET /iot/scenarios` | Available demo scenarios |
| `POST /plans/run` | Generate and persist a new plan |
| `GET /plans/latest` | Latest saved plan |
| `GET /plans/stats` | Latest plan KPIs |
| `GET /plans/history` | Recent plan counts |
| `GET /ml/status` | Model artifact availability and inference policy |
| `POST /ml/predict_fitness_expiry` | Advisory certificate-risk assessment |
| `POST /ml/maintenance_urgency` | Work-order urgency assessment |
| `GET /admin/teams` / `PUT /admin/teams/{team_name}` | Cleaning team administration |
| `GET /admin/audit` | Recent audit events |
| `POST /admin/demo/load-balanced-sample` | Load synthetic demo fleet values |

## Configuration notes

- `DATABASE_URL` defaults to `sqlite:///./kmrl_real_maximo.db`. A PostgreSQL URL can be supplied for a deployment environment where a PostgreSQL driver is installed.
- `CORS_ORIGINS` is a comma-separated allowlist.
- `DEMO_MODE=true` enables the balanced demo-data loader; the code default is disabled unless explicitly enabled. Set it to `false` for any environment where demo overwrites must be prohibited.
- The bundled scikit-learn artifacts were serialized with version `1.7.1`. The application checks the runtime version before unpickling; when it differs, it safely uses deterministic rule fallbacks. `requirements.txt` pins the matching version.
- The default IoT provider is deterministic and in-memory. A real sensor adapter should replace this provider behind `app/iot.py` without changing the route contract.
- The planner makes tentative cleaning assignments; it does not reserve physical bays or authorise dispatch.
- Fitness certificate validity comes from the registered asset data. A model risk score must never be treated as an official certificate date or a safety clearance.

## Troubleshooting

- **Frontend says backend unavailable:** start `./start_backend.sh`; check `http://127.0.0.1:8000/health`.
- **CORS error:** verify the frontend origin is included in `CORS_ORIGINS` in `.env`, then restart FastAPI.
- **Live Maximo sync returns 400:** set `MAXIMO_BASE_URL` and review the endpoint configuration.
- **Live Maximo sync returns 502:** check network/VPN access, API key or credentials, endpoint, object structure permissions, and Maximo server logs.
- **Plan says fewer service trains are eligible:** inspect invalid fitness, open job cards, telemetry scenarios, and mileage. The planner reports a shortfall rather than silently sending held trains into service.

## Technical limitations to state clearly

1. Telemetry shown in this project is generated by a local deterministic simulator, not collected from actual trainset sensors.
2. Maximo `demo` mode reads the bundled `app/dummy_maximo.json`. `real` mode only becomes a true integration after the target IBM Maximo endpoint, credentials, network path and data mapping have been configured and successfully tested.
3. The urgency and certificate risk endpoints are advisory. Where a serialized model is usable it is attempted; deterministic explainable rules are the fallback. The bundled urgency model retains its original class labels (0/1/2); confirm the business interpretation against its training-label documentation. Model accuracy must be measured on representative, labelled maintenance history from the target operator before operational use.
4. The current prototype does not implement enterprise identity, SSO, authorization roles, formal change approval, safety case validation, or production deployment hardening.
