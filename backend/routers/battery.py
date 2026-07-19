from fastapi import APIRouter, HTTPException
import json
import os

router = APIRouter()
MOCK_FILE = os.path.join(os.path.dirname(__file__), "..", "mock_data", "battery_passport.json")

@router.get("/{vehicle_id}")
def get_battery_metrics(vehicle_id: str):
    if not os.path.exists(MOCK_FILE):
        raise HTTPException(status_code=404, detail="Battery passport registry unmapped.")
    with open(MOCK_FILE, "r") as f:
        passports = json.load(f)
    for p in passports:
        if str(p.get("vehicle_id")) == vehicle_id:
            return p
    return passports[0] if passports else {"status": "No structured cell array metrics mapping available"}