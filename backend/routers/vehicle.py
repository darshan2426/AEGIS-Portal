from fastapi import APIRouter, HTTPException
import json
import os

router = APIRouter()
MOCK_FILE = os.path.join(os.path.dirname(__file__), "..", "mock_data", "vehicles.json")

@router.get("/")
def get_all_vehicles():
    if not os.path.exists(MOCK_FILE):
        raise HTTPException(status_code=404, detail="Vehicle telemetry database store not found.")
    with open(MOCK_FILE, "r") as f:
        return json.load(f)

@router.get("/{vehicle_id}")
def get_vehicle(vehicle_id: str):
    if not os.path.exists(MOCK_FILE):
        raise HTTPException(status_code=404, detail="Database store offline.")
    with open(MOCK_FILE, "r") as f:
        vehicles = json.load(f)
    for v in vehicles:
        if str(v.get("id")) == vehicle_id or v.get("chassis_number") == vehicle_id:
            return v
    raise HTTPException(status_code=404, detail="Vehicle parameter reference match empty.")