from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import json
import asyncio

app = FastAPI(title="AEGIS Production Telemetry Core")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global memory state to cache the latest true hardware reads
latest_hardware_telemetry = {
    "soc": 72.0,
    "range_km: 226.8,
    "odometer_km": 14232.57,
    "speed": 0.0,
    "health_score": 95.0
}

@app.post("/api/telemetry/update")
async def update_hardware_data(payload: dict):
    """
    HTTP Post endpoint for physical hardware arrays (RTUs, Raspberry Pi CAN loggers, 
    or OBD modules) to push true vehicle matrix packets.
    """
    global latest_hardware_telemetry
    
    # Map raw hardware keys to application parameters safely
    latest_hardware_telemetry["soc"] = float(payload.get("soc", latest_hardware_telemetry["soc"]))
    latest_hardware_telemetry["range_km"] = float(payload.get("range_km", latest_hardware_telemetry["range_km"]))
    latest_hardware_telemetry["odometer_km"] = float(payload.get("odometer_km", latest_hardware_telemetry["odometer_km"]))
    latest_hardware_telemetry["speed"] = float(payload.get("speed", latest_hardware_telemetry["speed"]))
    latest_hardware_telemetry["health_score"] = float(payload.get("health_score", latest_hardware_telemetry["health_score"]))
    
    return {"status": "success", "message": "ECU pipeline synchronized."}

@app.websocket("/ws/telemetry")
async def production_stream(websocket: WebSocket):
    """
    WebSocket pipeline that broadcasts true vehicle metrics to the frontend
    in absolute real-time (100ms refresh window).
    """
    await websocket.accept()
    try:
        while True:
            # Broadcast cached hardware registry data straight up the socket
            await websocket.send_json(latest_hardware_telemetry)
            await asyncio.sleep(0.1)
    except WebSocketDisconnect:
        print("Production telemetry node pipeline disconnected.")