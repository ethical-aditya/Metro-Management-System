"""IBM Maximo work-order connector plus a transparent local demo data source."""
import json
import os
from pathlib import Path
from datetime import datetime, timezone
import requests

from . import models
from .crud import log_audit

BASE_DIR = Path(__file__).resolve().parent
DEMO_FILE = BASE_DIR / "dummy_maximo.json"
OPEN_STATUSES = {"WAPPR", "APPR", "INPRG", "INPROG", "WSCH", "WMATL", "OPEN", "QUEUED"}


class MaximoConfigurationError(RuntimeError):
    pass


class MaximoConnector:
    def __init__(self):
        self.base_url = (os.getenv("MAXIMO_BASE_URL") or os.getenv("MAXIMO_URL") or "").strip().rstrip("/")
        self.api_key = os.getenv("MAXIMO_APIKEY", "").strip()
        self.username = os.getenv("MAXIMO_USER", "").strip()
        self.password = os.getenv("MAXIMO_PASS", "")
        self.endpoint = os.getenv("MAXIMO_WO_ENDPOINT", "/api/os/mxapiwodetail").strip()
        self.timeout = int(os.getenv("MAXIMO_TIMEOUT_SECONDS", "20"))

    def configured(self):
        return bool(self.base_url)

    def status(self):
        return {
            "configured": self.configured(),
            "mode_available": "real" if self.configured() else "demo",
            "base_url": self.base_url if self.configured() else None,
            "endpoint": self.endpoint if self.configured() else None,
            "credentials_present": bool(self.api_key or (self.username and self.password)),
            "note": "Real Maximo connection is configured; use a test object structure before production sync." if self.configured() else "No MAXIMO_BASE_URL configured. Local sample work orders are used for demonstrations."
        }

    def fetch_real_workorders(self):
        if not self.configured():
            raise MaximoConfigurationError("MAXIMO_BASE_URL is not configured")
        endpoint = self.endpoint if self.endpoint.startswith("/") else f"/{self.endpoint}"
        url = f"{self.base_url}{endpoint}"
        headers = {"Accept": "application/json"}
        if self.api_key:
            headers["apikey"] = self.api_key
        auth = (self.username, self.password) if self.username and self.password else None
        response = requests.get(url, headers=headers, auth=auth, timeout=self.timeout,
                                params={"lean": 1, "oslc.select": "assetnum,status,wonum,workorderid,description"})
        response.raise_for_status()
        payload = response.json()
        records = payload if isinstance(payload, list) else None
        if records is None:
            for key in ("member", "members", "responseInfo", "results"):
                value = payload.get(key) if isinstance(payload, dict) else None
                if isinstance(value, list):
                    records = value
                    break
                if isinstance(value, dict):
                    records = value.get("member") or value.get("members")
                    if isinstance(records, list):
                        break
        if records is None:
            raise ValueError("Maximo response did not contain a recognizable work-order list. Check MAXIMO_WO_ENDPOINT and object structure.")
        return [self.normalize_record(x) for x in records if isinstance(x, dict)]

    @staticmethod
    def normalize_record(record):
        asset = record.get("assetnum") or record.get("asset") or record.get("train_id") or record.get("trainset")
        status = str(record.get("status") or record.get("job_card_status") or "").upper()
        return {
            "train_id": str(asset).strip().upper() if asset else None,
            "job_card_status": status,
            "work_order_id": record.get("wonum") or record.get("workorderid") or record.get("work_order_id"),
            "description": record.get("description") or ""
        }

    @staticmethod
    def load_demo_workorders():
        with DEMO_FILE.open("r", encoding="utf-8") as handle:
            raw = json.load(handle)
        return [MaximoConnector.normalize_record(x) for x in raw]

    def sync(self, db, mode="demo"):
        mode = (mode or "demo").lower()
        if mode == "real":
            records = self.fetch_real_workorders()
            source = "IBM Maximo REST API"
        elif mode == "demo":
            records = self.load_demo_workorders()
            source = "Local demo work-order dataset"
        elif mode == "auto":
            if self.configured():
                records = self.fetch_real_workorders()
                source = "IBM Maximo REST API"
                mode = "real"
            else:
                records = self.load_demo_workorders()
                source = "Local demo work-order dataset"
                mode = "demo"
        else:
            raise ValueError("mode must be 'demo', 'real', or 'auto'")

        by_asset = {}
        for record in records:
            code = record.get("train_id")
            if code:
                by_asset.setdefault(code, []).append(record)

        updated, matched, unmatched = [], 0, []
        for train in db.query(models.Trainset).all():
            workorders = by_asset.get(train.code.upper())
            if workorders is None:
                continue
            matched += 1
            open_orders = [wo for wo in workorders if wo.get("job_card_status") in OPEN_STATUSES]
            new_value = bool(open_orders)
            description = next((wo.get("description") for wo in open_orders if wo.get("description")), None)
            if train.job_card_open != new_value or train.last_workorder_description != description:
                train.job_card_open = new_value
                train.last_workorder_description = description
                updated.append(train.code)
        known_codes = {t.code.upper() for t in db.query(models.Trainset.code).all()}
        unmatched = sorted(code for code in by_asset if code not in known_codes)
        db.commit()
        log_audit(db, "MAXIMO_SYNC", "integration", source, {
            "mode": mode, "records_received": len(records), "trainsets_matched": matched,
            "trainsets_changed": updated, "unmatched_assets": unmatched
        })
        return {
            "success": True, "mode": mode, "source": source,
            "synced_at": datetime.now(timezone.utc).isoformat(),
            "records_received": len(records), "trainsets_matched": matched,
            "trainsets_changed": updated, "changed_count": len(updated),
            "unmatched_assets": unmatched,
            "note": "Demo records are sample data, not a live connection to the target organization's Maximo environment." if mode == "demo" else "Live API response received; confirm object structure and site filters with the Maximo administrator."
        }
