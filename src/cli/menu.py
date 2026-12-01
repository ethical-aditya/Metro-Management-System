from datetime import date, timedelta
from src.database.db import init_db, get_db_session
from src.services import (
    train_service,
    maintenance_service,
    demand_service,
    fitness_service,
    sensor_service,
    inventory_service,
    technician_service,
    scheduling_service,
    analytics_service,
)
from src.ml.train_models import train_all_models
from src.ml.predictor import ModelNotTrainedError
from src.cli.formatters import (
    print_header,
    print_table,
    prompt_str,
    prompt_int,
    prompt_float,
    prompt_bool,
    prompt_date,
)


def _optional_float(label: str):
    while True:
        raw = input(f"  {label} (or Enter to skip): ").strip()
        if not raw:
            return None
        try:
            return float(raw)
        except ValueError:
            print("  Please enter a valid number or press Enter to skip.")


def _optional_int(label: str):
    while True:
        raw = input(f"  {label} (or Enter to skip): ").strip()
        if not raw:
            return None
        try:
            return int(raw)
        except ValueError:
            print("  Please enter a valid integer or press Enter to skip.")


def _optional_bool(label: str):
    while True:
        raw = input(f"  {label} (true/false or Enter to skip): ").strip().lower()
        if not raw:
            return None
        if raw in {"true", "1", "yes", "y"}:
            return True
        if raw in {"false", "0", "no", "n"}:
            return False
        print("  Please enter true/false or press Enter to skip.")


def train_menu() -> None:
    while True:
        print_header("1. TRAIN MANAGEMENT")
        print("  1. Add New Metro Train")
        print("  2. Update Train Details")
        print("  3. Remove Train")
        print("  4. Search Train by ID")
        print("  5. View All Trains")
        print("  0. Back to Main Menu")
        choice = prompt_str("Select option")
        try:
            with get_db_session() as db:
                if choice == "1":
                    today = date.today()
                    data = {
                        "train_code": prompt_str("Train ID (e.g. METRO009)"),
                        "model_name": prompt_str("Model Name", default="MetroSeries-400"),
                        "coach_count": prompt_int("Coach Count", default=4, min_val=2, max_val=10),
                        "manufacturing_year": prompt_int("Manufacturing Year", default=2022, min_val=1995, max_val=2030),
                        "depot_name": prompt_str("Depot Name", default="Central Depot"),
                        "mileage_km": prompt_float("Mileage (km)", default=12000.0, min_val=0.0, max_val=5000000.0),
                        "operational_status": prompt_str("Status (available/standby/maintenance/unavailable)", default="available"),
                        "fitness_cert_valid": prompt_bool("Fitness Certificate Valid?", default=True),
                        "fitness_cert_expiry": prompt_date("Fitness Cert Expiry", default=today + timedelta(days=180)),
                        "last_inspection_date": prompt_date("Last Inspection Date", default=today - timedelta(days=7)),
                        "open_faults_count": prompt_int("Open Faults Count", default=0, min_val=0, max_val=100),
                    }
                    t = train_service.add_train(db, data)
                    print(f"  [OK] Added train {t.train_code}.")
                elif choice == "2":
                    code = prompt_str("Train ID to update")
                    status = prompt_str("New Operational Status (or press Enter to skip)", allow_empty=True)
                    mileage = _optional_float("New Mileage km")
                    faults = _optional_int("New Open Faults Count")
                    cert_valid = _optional_bool("Fitness Cert Valid")
                    updates = {}
                    if status:
                        updates["operational_status"] = status
                    if mileage is not None:
                        updates["mileage_km"] = mileage
                    if faults is not None:
                        updates["open_faults_count"] = faults
                    if cert_valid is not None:
                        updates["fitness_cert_valid"] = cert_valid
                    t = train_service.update_train(db, code, updates)
                    print(f"  [OK] Updated train {t.train_code} (status={t.operational_status}).")
                elif choice == "3":
                    code = prompt_str("Train ID to remove")
                    train_service.remove_train(db, code)
                    print(f"  [OK] Removed train {code.upper()}.")
                elif choice == "4":
                    code = prompt_str("Enter Train ID")
                    t = train_service.get_train_by_code(db, code)
                    if not t:
                        print(f"  Train '{code.upper()}' not found.")
                    else:
                        print_table(
                            ["Code", "Model", "Coaches", "Year", "Depot", "Mileage", "Status", "CertValid", "Expiry", "Faults"],
                            [[t.train_code, t.model_name, t.coach_count, t.manufacturing_year, t.depot_name, t.mileage_km, t.operational_status, t.fitness_cert_valid, t.fitness_cert_expiry, t.open_faults_count]],
                        )
                elif choice == "5":
                    trains = train_service.list_trains(db)
                    print_table(
                        ["Code", "Model", "Coaches", "Year", "Depot", "Mileage", "Status", "CertValid", "Expiry", "Faults"],
                        [[t.train_code, t.model_name, t.coach_count, t.manufacturing_year, t.depot_name, t.mileage_km, t.operational_status, t.fitness_cert_valid, t.fitness_cert_expiry, t.open_faults_count] for t in trains],
                    )
                elif choice == "0":
                    return
                else:
                    print("  Invalid choice.")
        except Exception as exc:
            print(f"  [ERROR] {exc}")


def maintenance_menu() -> None:
    while True:
        print_header("2. PREDICTIVE MAINTENANCE MANAGEMENT")
        print("  1. Record Component Failure & Predict Priority (Random Forest)")
        print("  2. Update Maintenance Record Status")
        print("  3. View Maintenance History")
        print("  0. Back to Main Menu")
        choice = prompt_str("Select option")
        try:
            with get_db_session() as db:
                if choice == "1":
                    payload = {
                        "train_code": prompt_str("Train ID (e.g. METRO001)"),
                        "component_failed": prompt_str("Failed Component (e.g. Brake Disc, HVAC, Door)"),
                        "description": prompt_str("Failure Description"),
                        "technician_emp_code": prompt_str("Assign Technician Emp Code (optional)", allow_empty=True) or None,
                        "estimated_labor_hours": prompt_float("Estimated Labor Hours", default=4.0, min_val=0.5, max_val=200.0),
                    }
                    rec = maintenance_service.create_maintenance_record(db, payload)
                    print(
                        f"  [OK] Logged Maintenance #{rec.id} for {rec.train.train_code} | "
                        f"Priority: {rec.predicted_priority} | Est. Cost: ${rec.estimated_cost:.2f}"
                    )
                elif choice == "2":
                    rec_id = prompt_int("Maintenance Record ID", min_val=1)
                    st = prompt_str("New Status (Pending / In Progress / Completed)")
                    rec = maintenance_service.update_maintenance_status(db, rec_id, st)
                    print(f"  [OK] Maintenance #{rec.id} status updated to '{rec.status}'.")
                elif choice == "3":
                    code = prompt_str("Filter by Train ID (or Enter for all)", allow_empty=True) or None
                    recs = maintenance_service.list_maintenance_records(db, code)
                    print_table(
                        ["ID", "Train", "Component", "Priority", "Est. Cost", "Status", "Tech"],
                        [[r.id, r.train.train_code if r.train else "-", r.component_failed, r.predicted_priority, f"${r.estimated_cost:.2f}", r.status, r.technician.emp_code if r.technician else "-"] for r in recs],
                    )
                elif choice == "0":
                    return
                else:
                    print("  Invalid choice.")
        except ModelNotTrainedError as exc:
            print(f"  [ML MODEL MISSING] {exc}")
        except Exception as exc:
            print(f"  [ERROR] {exc}")


def demand_menu() -> None:
    print_header("3. PASSENGER DEMAND PREDICTION (LINEAR VS POLYNOMIAL REGRESSION)")
    try:
        req = {
            "station_name": prompt_str("Station Name", default="Central Station"),
            "hour_of_day": prompt_int("Hour of Day (0-23)", default=9, min_val=0, max_val=23),
            "day_of_week": prompt_int("Day of Week (0=Mon..6=Sun)", default=1, min_val=0, max_val=6),
            "is_weekend": prompt_bool("Is Weekend?", default=False),
            "is_holiday": prompt_bool("Is Public Holiday?", default=False),
            "station_ridership_factor": prompt_float("Station Ridership Factor (0.3-2.5)", default=1.25, min_val=0.3, max_val=2.5),
        }
        res = demand_service.predict_passenger_demand(req)
        print_table(
            ["Station", "Linear Reg", "Polynomial Reg", "Diff", "Headway (min)", "Trains/Hr"],
            [[res["station_name"], res["linear_regression_passengers"], res["polynomial_regression_passengers"], res["difference"], res["recommended_headway_minutes"], res["recommended_trains_per_hour"]]],
        )
        print(f"  Note: {res['comparison_note']}")
    except ModelNotTrainedError as exc:
        print(f"  [ML MODEL MISSING] {exc}")
    except Exception as exc:
        print(f"  [ERROR] {exc}")
    prompt_str("Press Enter to return to Main Menu", default="", allow_empty=True)


def fitness_menu() -> None:
    print_header("4. TRAIN FITNESS PREDICTION (DECISION TREE + SAFETY RULES)")
    try:
        code = prompt_str("Enter Train ID (e.g. METRO001)")
        with get_db_session() as db:
            res = fitness_service.evaluate_train_fitness(db, code)
        print(f"  Train: {res['train_code']} | Final Fit for Service: {res['fit_for_service']} | Hard Safety Passed: {res['hard_safety_passed']}")
        print(f"  ML Decision Tree Candidate: {res['ml_fit_candidate']} (prob={res['ml_fit_probability']})")
        print(f"  Cert Days Remaining: {res['cert_days_remaining']} | Days Since Inspection: {res['days_since_inspection']}")
        if res["safety_violations"]:
            print("  Safety Violations:")
            for v in res["safety_violations"]:
                print(f"    - {v}")
        print(f"  Summary: {res['explanation']}")
    except ModelNotTrainedError as exc:
        print(f"  [ML MODEL MISSING] {exc}")
    except Exception as exc:
        print(f"  [ERROR] {exc}")
    prompt_str("Press Enter to return to Main Menu", default="", allow_empty=True)


def sensor_menu() -> None:
    while True:
        print_header("5. SENSOR MONITORING & FAILURE LIKELIHOOD (KNN)")
        print("  1. Simulate or Enter Sensor Reading for a Train")
        print("  2. View Recent Sensor Readings")
        print("  0. Back to Main Menu")
        choice = prompt_str("Select option")
        try:
            with get_db_session() as db:
                if choice == "1":
                    code = prompt_str("Train ID (e.g. METRO001)")
                    custom = prompt_bool("Enter manual sensor values? (No = auto-simulate)", default=False)
                    payload = {"train_code": code}
                    if custom:
                        payload["motor_temp_c"] = prompt_float("Motor Temp (C)", default=75.0, min_val=0.0, max_val=250.0)
                        payload["brake_temp_c"] = prompt_float("Brake Temp (C)", default=110.0, min_val=0.0, max_val=500.0)
                        payload["vibration_mm_s"] = prompt_float("Vibration (mm/s)", default=2.5, min_val=0.0, max_val=50.0)
                        payload["battery_voltage_v"] = prompt_float("Battery Voltage (V)", default=110.0, min_val=0.0, max_val=300.0)
                    res = sensor_service.record_or_simulate_sensor_reading(db, payload)
                    print_table(
                        ["Train", "Motor C", "Brake C", "Vib mm/s", "Batt V", "Abnormal", "KNN Fail Risk"],
                        [[res["train_code"], res["motor_temp_c"], res["brake_temp_c"], res["vibration_mm_s"], res["battery_voltage_v"], res["is_abnormal"], res["knn_failure_prediction"]["failure_likely"]]],
                    )
                    if res["alert_message"]:
                        print(f"  [WARNING] {res['alert_message']}")
                elif choice == "2":
                    code = prompt_str("Filter by Train ID (or Enter for all)", allow_empty=True) or None
                    rows = sensor_service.list_sensor_readings(db, code, limit=15)
                    print_table(
                        ["ID", "Train", "Motor C", "Brake C", "Vib mm/s", "Batt V", "Abnormal", "Alert"],
                        [[r.id, r.train.train_code if r.train else "-", r.motor_temp_c, r.brake_temp_c, r.vibration_mm_s, r.battery_voltage_v, r.is_abnormal, r.alert_message or "-"] for r in rows],
                    )
                elif choice == "0":
                    return
                else:
                    print("  Invalid choice.")
        except ModelNotTrainedError as exc:
            print(f"  [ML MODEL MISSING] {exc}")
        except Exception as exc:
            print(f"  [ERROR] {exc}")


def inventory_menu() -> None:
    while True:
        print_header("6. SPARE PARTS INVENTORY & DEMAND FORECAST (LINEAR REGRESSION)")
        print("  1. View All Spare Parts")
        print("  2. Add or Update Spare Part")
        print("  3. Record Spare Part Consumption in Maintenance")
        print("  4. View Low-Stock Alerts")
        print("  5. Forecast Future Spare-Parts Demand (Linear Regression)")
        print("  0. Back to Main Menu")
        choice = prompt_str("Select option")
        try:
            with get_db_session() as db:
                if choice == "1":
                    parts = inventory_service.list_spare_parts(db)
                    print_table(
                        ["Code", "Name", "Category", "Qty", "MinStock", "UnitCost", "Baseline/Mo"],
                        [[p.part_code, p.part_name, p.category, p.quantity_available, p.min_stock_level, f"${p.unit_cost:.2f}", p.monthly_usage_baseline] for p in parts],
                    )
                elif choice == "2":
                    data = {
                        "part_code": prompt_str("Part Code (e.g. SP-BRK-01)"),
                        "part_name": prompt_str("Part Name"),
                        "category": prompt_str("Category", default="general"),
                        "quantity_available": prompt_int("Quantity Available", default=20, min_val=0, max_val=1000000),
                        "min_stock_level": prompt_int("Minimum Stock Level", default=8, min_val=0, max_val=1000000),
                        "unit_cost": prompt_float("Unit Cost ($)", default=100.0, min_val=0.0, max_val=1000000.0),
                        "monthly_usage_baseline": prompt_float("Monthly Usage Baseline", default=10.0, min_val=0.0, max_val=100000.0),
                    }
                    p = inventory_service.add_or_update_spare_part(db, data)
                    print(f"  [OK] Saved part {p.part_code} (qty={p.quantity_available}).")
                elif choice == "3":
                    m_id = prompt_int("Maintenance Record ID", min_val=1)
                    p_code = prompt_str("Spare Part Code")
                    qty = prompt_int("Quantity Used", min_val=1, max_val=100000)
                    out = inventory_service.consume_spare_part(db, m_id, p_code, qty)
                    print(f"  [OK] Consumed {out['quantity_used']} x {out['part_code']}. Remaining: {out['remaining_quantity']}")
                    if out["low_stock_alert"]:
                        print(f"  [LOW STOCK ALERT] {out['part_code']} is at/below minimum stock ({out['min_stock_level']})!")
                elif choice == "4":
                    low = inventory_service.get_low_stock_parts(db)
                    print_table(
                        ["Code", "Name", "Available", "MinStock"],
                        [[p.part_code, p.part_name, p.quantity_available, p.min_stock_level] for p in low],
                    )
                elif choice == "5":
                    req = {
                        "part_code": prompt_str("Spare Part Code (e.g. SP-BRK-01)"),
                        "months_ahead": prompt_int("Months Ahead", default=3, min_val=1, max_val=12),
                        "planned_service_hours": prompt_float("Planned Service Hours", default=420.0, min_val=50.0, max_val=5000.0),
                        "fleet_open_faults": prompt_int("Fleet Open Faults", default=3, min_val=0, max_val=100),
                    }
                    fc = inventory_service.forecast_spare_part_demand(db, req)
                    print(
                        f"  Forecast for {fc['part_code']}: Predicted Units Needed = {fc['predicted_units_needed']} | "
                        f"Recommended Reorder = {fc['recommended_reorder_units']}"
                    )
                elif choice == "0":
                    return
                else:
                    print("  Invalid choice.")
        except ModelNotTrainedError as exc:
            print(f"  [ML MODEL MISSING] {exc}")
        except Exception as exc:
            print(f"  [ERROR] {exc}")


def technician_menu() -> None:
    while True:
        print_header("7. TECHNICIAN MANAGEMENT")
        print("  1. View Technicians & Workload")
        print("  2. Add or Update Technician")
        print("  3. Assign Technician to Maintenance Record")
        print("  0. Back to Main Menu")
        choice = prompt_str("Select option")
        try:
            with get_db_session() as db:
                if choice == "1":
                    wl = technician_service.get_technician_workload(db)
                    print_table(
                        ["EmpCode", "Name", "Specialization", "Shift", "Available", "Pending", "Completed"],
                        [[w["emp_code"], w["full_name"], w["specialization"], w["shift"], w["is_available"], w["pending_assignments"], w["completed_assignments"]] for w in wl],
                    )
                elif choice == "2":
                    data = {
                        "emp_code": prompt_str("Employee Code (e.g. TECH006)"),
                        "full_name": prompt_str("Full Name"),
                        "specialization": prompt_str("Specialization (mechanical/electrical/braking/signaling/hvac/general)", default="general"),
                        "shift": prompt_str("Shift (morning/evening/night/general)", default="morning"),
                        "is_available": prompt_bool("Available?", default=True),
                    }
                    t = technician_service.add_or_update_technician(db, data)
                    print(f"  [OK] Saved technician {t.emp_code} - {t.full_name}.")
                elif choice == "3":
                    m_id = prompt_int("Maintenance Record ID", min_val=1)
                    emp = prompt_str("Technician Employee Code")
                    rec = technician_service.assign_technician_to_maintenance(db, m_id, emp)
                    print(f"  [OK] Assigned {rec.technician.emp_code} to Maintenance #{rec.id}.")
                elif choice == "0":
                    return
                else:
                    print("  Invalid choice.")
        except Exception as exc:
            print(f"  [ERROR] {exc}")


def scheduling_menu() -> None:
    print_header("8. RULE-BASED TRAIN SCHEDULING & ALLOCATION")
    try:
        name = prompt_str("Schedule Plan Name", default="Shift Allocation Plan")
        svc = prompt_int("Target Service Trains", default=4, min_val=1, max_val=100)
        stb = prompt_int("Target Standby Trains", default=2, min_val=0, max_val=50)
        with get_db_session() as db:
            res = scheduling_service.generate_schedule(db, name, svc, stb)
        print(
            f"  Plan #{res['plan_id']} '{res['plan_name']}' -> "
            f"Service: {res['service_count']}, Standby: {res['standby_count']}, Maintenance: {res['maintenance_count']}"
        )
        print_table(
            ["Train", "Category", "Reason"],
            [[a["train_code"], a["category"], a["reason"]] for a in res["allocations"]],
        )
    except Exception as exc:
        print(f"  [ERROR] {exc}")
    prompt_str("Press Enter to return to Main Menu", default="", allow_empty=True)


def ml_evaluation_menu() -> None:
    while True:
        print_header("9. ML MODEL EVALUATION & TRAINING")
        print("  1. Train / Retrain All Five ML Algorithms")
        print("  2. View Saved Evaluation Metrics")
        print("  0. Back to Main Menu")
        choice = prompt_str("Select option")
        try:
            if choice == "1":
                res = train_all_models()
                print(f"  [OK] Trained {len(res)} model pipelines successfully.")
            elif choice == "2":
                with get_db_session() as db:
                    evals = analytics_service.get_ml_evaluations(db)
                print_table(
                    ["Model", "Algorithm", "Task", "Metrics"],
                    [[e["model_name"], e["algorithm"], e["task_type"], str(e["metrics"])] for e in evals],
                )
            elif choice == "0":
                return
            else:
                print("  Invalid choice.")
        except Exception as exc:
            print(f"  [ERROR] {exc}")


def analytics_menu() -> None:
    print_header("10. REPORTS, ANALYTICS & PREDICTION HISTORY")
    try:
        with get_db_session() as db:
            summary = analytics_service.get_system_summary(db)
            history = analytics_service.get_prediction_history(db, limit=10)
        print("  Fleet Summary:", summary["fleet"])
        print("  Maintenance Summary:", summary["maintenance"])
        print("  Inventory Summary:", summary["inventory"])
        print("\n  Recent ML Prediction History:")
        print_table(
            ["ID", "Module", "Algorithm", "Train", "Prediction"],
            [[h["id"], h["module_name"], h["algorithm"], h["train_code"] or "-", h["prediction_output"]] for h in history],
        )
    except Exception as exc:
        print(f"  [ERROR] {exc}")
    prompt_str("Press Enter to return to Main Menu", default="", allow_empty=True)


def run_console_app() -> None:
    init_db(seed=True)
    try:
        while True:
            print("\n" + "=" * 50)
            print("           METRO MANAGEMENT SYSTEM")
            print("=" * 50)
            print("  1. Train Management")
            print("  2. Maintenance Management")
            print("  3. Passenger Demand Prediction")
            print("  4. Train Fitness Prediction")
            print("  5. Sensor Monitoring")
            print("  6. Inventory Management")
            print("  7. Technician Management")
            print("  8. Train Scheduling")
            print("  9. ML Model Evaluation")
            print("  10. Reports and Analytics")
            print("  11. Exit")
            print("=" * 50)
            choice = prompt_str("Enter choice (1-11)")
            if choice == "1":
                train_menu()
            elif choice == "2":
                maintenance_menu()
            elif choice == "3":
                demand_menu()
            elif choice == "4":
                fitness_menu()
            elif choice == "5":
                sensor_menu()
            elif choice == "6":
                inventory_menu()
            elif choice == "7":
                technician_menu()
            elif choice == "8":
                scheduling_menu()
            elif choice == "9":
                ml_evaluation_menu()
            elif choice == "10":
                analytics_menu()
            elif choice == "11":
                print("  Exiting Metro Management System. Goodbye!")
                break
            else:
                print("  Please enter a number between 1 and 11.")
    except (KeyboardInterrupt, EOFError):
        print("\n  Exiting Metro Management System. Goodbye!")
