"""
Application State Management
Handles persistence and recovery of application state
"""

import json
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Optional, List, Dict
import aiofiles


STATE_FILE = Path(__file__).parent / "session.json"


@dataclass
class AppState:
    """Application state - replaces global variables from original app"""
    serial_port: Optional[str] = None
    led_brightness: int = 0
    sweep_type: str = "TR"
    experiment_params: Dict = None
    timestamps: List[str] = None
    datasaved: List[List[float]] = None

    def __post_init__(self):
        if self.experiment_params is None:
            self.experiment_params = {
                "TMin": 200,
                "TMax": 400,
                "VMin": 0.5,
                "VMax": 1.5,
                "Steps": 21,
                "Cycles": 4
            }
        if self.timestamps is None:
            self.timestamps = []
        if self.datasaved is None:
            self.datasaved = [[] for _ in range(47)]


async def save_state(state: AppState):
    """Save application state to JSON file"""
    try:
        state_dict = {
            "serial_port": state.serial_port,
            "led_brightness": state.led_brightness,
            "sweep_type": state.sweep_type,
            "experiment_params": state.experiment_params,
            "data_points": len(state.timestamps)  # Don't save full data, too large
        }

        async with aiofiles.open(STATE_FILE, 'w') as f:
            await f.write(json.dumps(state_dict, indent=2))

    except Exception as e:
        print(f"Error saving state: {e}")


async def load_state() -> AppState:
    """Load application state from JSON file"""
    try:
        if STATE_FILE.exists():
            async with aiofiles.open(STATE_FILE, 'r') as f:
                content = await f.read()
                state_dict = json.loads(content)

                return AppState(
                    serial_port=state_dict.get("serial_port"),
                    led_brightness=state_dict.get("led_brightness", 0),
                    sweep_type=state_dict.get("sweep_type", "TR"),
                    experiment_params=state_dict.get("experiment_params")
                )
    except Exception as e:
        print(f"Error loading state: {e}")

    # Return default state
    return AppState()
