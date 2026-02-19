"""
VeggieNose Web App - Main FastAPI Application
Converts PySide6 desktop app to web interface with WebSocket real-time communication
"""

import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Set

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from serial_handler import SerialHandler
from experiment import ExperimentController
from state import AppState, save_state, load_state

# Initialize FastAPI app
app = FastAPI(title="VeggieNose Web Interface", version="1.0.0")

# CORS Configuration - Allow all origins for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances
serial_handler: SerialHandler = None
experiment_controller: ExperimentController = None
app_state: AppState = None
connected_clients: Set[WebSocket] = set()

# Paths
FRONTEND_DIR = Path(__file__).parent.parent / "frontend"
EXPORTS_DIR = Path(__file__).parent / "exports"
EXPORTS_DIR.mkdir(exist_ok=True)


class ConnectionManager:
    """Manages WebSocket connections and broadcasts"""

    def __init__(self):
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.discard(websocket)

    async def broadcast(self, message: dict):
        """Send message to all connected clients"""
        disconnected = set()
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                disconnected.add(connection)

        # Remove disconnected clients
        for conn in disconnected:
            self.active_connections.discard(conn)


manager = ConnectionManager()


@app.on_event("startup")
async def startup_event():
    """Initialize application on startup"""
    global serial_handler, experiment_controller, app_state

    # Load previous state if exists
    app_state = await load_state()

    # Initialize handlers
    serial_handler = SerialHandler(broadcast_callback=manager.broadcast)
    experiment_controller = ExperimentController(
        serial_handler=serial_handler,
        broadcast_callback=manager.broadcast
    )

    print("✓ VeggieNose Web App started successfully")
    print(f"✓ Frontend directory: {FRONTEND_DIR}")
    print(f"✓ Exports directory: {EXPORTS_DIR}")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global serial_handler, experiment_controller

    # Save current state
    if app_state:
        await save_state(app_state)

    # Stop experiment if running
    if experiment_controller and experiment_controller.experiment_running:
        await experiment_controller.stop_experiment()

    # Close serial connection
    if serial_handler and serial_handler.is_connected:
        await serial_handler.disconnect()

    print("✓ VeggieNose Web App shutdown complete")


@app.get("/")
async def read_root():
    """Serve the main HTML page"""
    index_file = FRONTEND_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Frontend not found")
    return FileResponse(index_file)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "ok",
        "timestamp": datetime.now().isoformat(),
        "serial_connected": serial_handler.is_connected if serial_handler else False,
        "experiment_running": experiment_controller.experiment_running if experiment_controller else False
    }


@app.get("/api/state")
async def get_state():
    """Get current application state"""
    if not app_state:
        return {"error": "State not initialized"}

    return {
        "serial_port": app_state.serial_port,
        "serial_connected": serial_handler.is_connected if serial_handler else False,
        "experiment_params": app_state.experiment_params,
        "experiment_running": experiment_controller.experiment_running if experiment_controller else False,
        "led_brightness": app_state.led_brightness,
        "sweep_type": app_state.sweep_type,
        "data_points": len(serial_handler.timestamps) if serial_handler else 0
    }


@app.get("/api/ports")
async def list_ports():
    """List available COM ports"""
    if not serial_handler:
        return {"error": "Serial handler not initialized"}

    ports = await serial_handler.list_ports()
    return {"ports": ports}


@app.post("/api/export")
async def export_data():
    """Export data to CSV file"""
    if not serial_handler:
        raise HTTPException(status_code=500, detail="Serial handler not initialized")

    if len(serial_handler.timestamps) == 0:
        raise HTTPException(status_code=400, detail="No data to export")

    # Generate filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"Veggienose_File_{timestamp}.csv"
    filepath = EXPORTS_DIR / filename

    # Create DataFrame and export
    import pandas as pd

    # Ensure all arrays have same length
    min_len = min(len(serial_handler.timestamps),
                  *[len(serial_handler.datasaved[i]) for i in range(47)])

    data_dict = {'Fecha': serial_handler.timestamps[:min_len]}

    # Data names from original app
    data_names = [
        "SGP40_Res", "VOC_SGP40", "BME_Res", "BME_Temp", "BME_HR", "AQI",
        "ENS_eCO2", "ENS_TVOC", "ENS_R1", "ENS_R2", "ENS_R3", "ENS_R4",
        "Violet", "Dark blue", "Blue", "Light blue", "Green",
        "Yellow", "Orange", "Red", "Clear", "NIR", "MICS_CO2", "MICS_VOC", "MICS_R",
        "ZMOD_R1", "ZMOD_R2", "ZMOD_R3", "ZMOD_R4", "ZMOD_R5", "ZMOD_R6",
        "ZMOD_R7", "ZMOD_R8", "ZMOD_R9", "ZMOD_R10", "ZMOD_R11", "ZMOD_R12",
        "ZMOD_R13", "ZMOD_RCDA", "ZMOD_ETOH", "ZMOD_TVOC", "ZMOD_ECO2", "ZMOD_IAQ",
        "ZMOD_REL_IAQ", "TEMPINDX", "TEMP", "VOLT"
    ]

    for i in range(47):
        data_dict[data_names[i]] = serial_handler.datasaved[i][:min_len]

    df = pd.DataFrame(data_dict)
    df.to_csv(filepath, index=False)

    return {
        "success": True,
        "filename": filename,
        "download_url": f"/api/download/{filename}",
        "rows": len(df),
        "columns": len(df.columns)
    }


@app.get("/api/download/{filename}")
async def download_file(filename: str):
    """Download exported CSV file"""
    filepath = EXPORTS_DIR / filename

    if not filepath.exists():
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(
        filepath,
        media_type="text/csv",
        filename=filename
    )


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Main WebSocket endpoint for real-time communication"""
    await manager.connect(websocket)

    try:
        # Send initial state
        await websocket.send_json({
            "type": "connected",
            "message": "Connected to VeggieNose server"
        })

        # Send current state if available
        if app_state:
            await websocket.send_json({
                "type": "state_sync",
                "state": {
                    "serial_connected": serial_handler.is_connected if serial_handler else False,
                    "serial_port": app_state.serial_port,
                    "experiment_params": app_state.experiment_params,
                    "led_brightness": app_state.led_brightness,
                    "sweep_type": app_state.sweep_type
                }
            })

        # Handle incoming messages
        while True:
            data = await websocket.receive_json()
            await handle_websocket_message(data, websocket)

    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print("Client disconnected")
    except Exception as e:
        print(f"WebSocket error: {e}")
        manager.disconnect(websocket)


async def handle_websocket_message(data: dict, websocket: WebSocket):
    """Handle incoming WebSocket messages"""
    msg_type = data.get("type")

    try:
        if msg_type == "connect_serial":
            port = data.get("port")
            success = await serial_handler.connect(port)
            if success:
                app_state.serial_port = port
                await save_state(app_state)
                await manager.broadcast({
                    "type": "log",
                    "message": f"Connected to {port} at 9600 baud",
                    "timestamp": datetime.now().isoformat()
                })
            else:
                await websocket.send_json({
                    "type": "error",
                    "message": f"Failed to connect to {port}"
                })

        elif msg_type == "disconnect_serial":
            await serial_handler.disconnect()
            await manager.broadcast({
                "type": "log",
                "message": "Disconnected from serial port",
                "timestamp": datetime.now().isoformat()
            })

        elif msg_type == "led":
            brightness = data.get("brightness", 0)
            app_state.led_brightness = brightness
            await serial_handler.send_led_command(brightness)
            await manager.broadcast({
                "type": "log",
                "message": f"Sent LED{brightness}",
                "timestamp": datetime.now().isoformat()
            })

        elif msg_type == "config_params":
            params = {
                "TMin": data.get("TMin", 200),
                "TMax": data.get("TMax", 400),
                "VMin": data.get("VMin", 0.5),
                "VMax": data.get("VMax", 1.5),
                "Steps": data.get("Steps", 21),
                "Cycles": data.get("Cycles", 4)
            }
            app_state.experiment_params = params
            await serial_handler.send_experiment_params(params)
            await save_state(app_state)
            await manager.broadcast({
                "type": "log",
                "message": f"Sent experiment parameters",
                "timestamp": datetime.now().isoformat()
            })

        elif msg_type == "sweep_type":
            sweep = data.get("mode", "TR")
            app_state.sweep_type = sweep
            await serial_handler.send_sweep_type(sweep)
            await manager.broadcast({
                "type": "log",
                "message": f"Sent sweep type: {sweep}",
                "timestamp": datetime.now().isoformat()
            })

        elif msg_type == "start_experiment":
            # Clear data buffers in serial handler
            serial_handler.clear_data_buffers()

            # Start experiment controller
            await experiment_controller.start_experiment(app_state.experiment_params)
            await manager.broadcast({
                "type": "log",
                "message": "Experiment started - 5 minute pre-delay",
                "timestamp": datetime.now().isoformat()
            })

        elif msg_type == "stop_experiment":
            await experiment_controller.stop_experiment()
            await manager.broadcast({
                "type": "log",
                "message": "Experiment stopped",
                "timestamp": datetime.now().isoformat()
            })

        elif msg_type == "clear_log":
            await manager.broadcast({
                "type": "log_cleared"
            })

        else:
            await websocket.send_json({
                "type": "error",
                "message": f"Unknown message type: {msg_type}"
            })

    except Exception as e:
        await websocket.send_json({
            "type": "error",
            "message": f"Error handling {msg_type}: {str(e)}"
        })


# Mount static files (CSS, JS, audio)
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
