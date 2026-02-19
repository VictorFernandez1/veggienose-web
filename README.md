# VeggieNose Web App

Web-based interface for VeggieNose electronic nose system with real-time sensor monitoring and experiment control.

## Features

✨ **Real-time Data Visualization** - 6 sensor channels plotted live with Chart.js
🔌 **Serial Communication** - Direct communication with VeggieNose device
⏱️ **Experiment Control** - Automated experiment sequences with timers
📊 **CSV Export** - Export all 47 sensor channels with timestamps


```
Browser (Frontend)          FastAPI (Backend)           Device
   HTML/CSS/JS    ←WebSocket→  Python + asyncio  ←Serial→  VeggieNose
   Chart.js plots             Serial handler              47 sensors
```

## Installation

### 1. Prerequisites

- Python 3.8 or higher
- VeggieNose device connected via USB

### 2. Create Virtual Environment

```bash
# Navigate to project directory
cd veggienose-web

# Create virtual environment
python -m venv veggiehtmlvenv

# Activate it
# Windows:
veggiehtmlvenv\Scripts\activate
# Linux/Mac:
source veggiehtmlvenv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r backend/requirements.txt
```

## Usage

### Quick Start (Local Only)

**Windows:**
```bash
#Desde la ventana de cmd(escribir cmd en powershell para acceder):
start_server.bat
```

**Linux/Mac:**
```bash
chmod +x start_server.sh
./start_server.sh
```

Then open your browser to: **http://localhost:8000**

### Manual Start

```bash
cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### Open to internet
On another terminal run:

```bash
ngrok http 8000
```

## How to Use

### 1. Connect Device

- Click "Refresh Ports" to scan for COM ports
- Select your VeggieNose device port
- Click "Connect"

### 2. Configure Experiment

- Set parameters (TMin, TMax, VMin, VMax, Steps, Cycles)
- Select sweep type (TR, SQ, SWT, SN)
- Click "Send Parameters"

### 3. Run Experiment

- Click "Start Experiment"
- Wait 5 minutes for pre-delay
- Experiment runs automatically
- Click "Export Data (CSV)" to save results

### 4. Monitor Data

- Real-time plots update automatically
- Communication log shows all serial activity
- LED brightness control available

## Project Structure

```
veggienose-web/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── serial_handler.py    # Async serial communication
│   ├── experiment.py        # Experiment timing control
│   ├── state.py            # State persistence
│   ├── requirements.txt    # Python dependencies
│   └── exports/            # CSV export directory
├── frontend/
│   ├── index.html          # Main UI
│   ├── app.js             # WebSocket client & logic
│   ├── charts.js          # Chart.js plotting
│   └── style.css          # Styles
├── start_server.bat       # Windows startup script
├── start_server.sh        # Linux/Mac startup script
└── README.md             # This file
```

## API Endpoints

### REST API

- `GET /` - Main web interface
- `GET /health` - Health check
- `GET /api/state` - Get current application state
- `GET /api/ports` - List available COM ports
- `POST /api/export` - Export data to CSV
- `GET /api/download/{filename}` - Download exported CSV

### WebSocket

- `WS /ws` - Real-time bidirectional communication

**Client → Server Messages:**
```json
{"type": "connect_serial", "port": "COM3"}
{"type": "led", "brightness": 50}
{"type": "config_params", "TMin": 200, ...}
{"type": "sweep_type", "mode": "TR"}
{"type": "start_experiment"}
{"type": "stop_experiment"}
{"type": "clear_log"}
```

**Server → Client Messages:**
```json
{"type": "data", "plot_data": {...}, "timestamp": "..."}
{"type": "log", "message": "...", "timestamp": "..."}
{"type": "timer_update", "remaining": 295, "phase": "..."}
{"type": "experiment_complete"}
```

## Serial Protocol

**Connection:** 9600 baud, 8N1

**Incoming Data:** 47 underscore-separated floats
```
1234.5_678.9_345.1_...\n
```

**Outgoing Commands:**
- LED: `LED50\n` (0-100)
- Parameters: `TMA200;TMI400;VMI0.5;VMA1.5;NTEM21;NRE4`
- Sweep: `TR\n`, `SQ\n`, `SWT\n`, `SN\n`
- Experiment: `EXPER\n`

## Troubleshooting

### "Virtual environment not found"
Create venv: `python -m venv veggiehtmlvenv`

### "Dependencies not installed"
Install: `pip install -r backend/requirements.txt`

### "Port already in use"
Change port in `main.py` or kill process using port 8000

### Serial port not found
- Check device is connected
- Try different USB port
- Check Device Manager (Windows) or `ls /dev/tty*` (Linux)

### Plots not updating
- Check WebSocket connection status (top right)
- Verify serial connection is established
- Check browser console for errors (F12)

### Cannot export data
- Ensure experiment has collected data
- Check `backend/exports/` directory permissions
- Verify pandas is installed

## Development

### Running in Development Mode

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The `--reload` flag auto-restarts server on code changes.

### Adding New Sensor Channels to Plots

Edit `frontend/charts.js`:
```javascript
const chartConfig = {
    0: { name: 'SGP40_Res', color: 'rgb(75, 192, 192)' },
    // Add your channel here
    5: { name: 'AQI', color: 'rgb(255, 99, 132)' }
};
```

Then add canvas in `frontend/index.html`:
```html
<canvas id="chart-5"></canvas>
```

## Differences from Desktop App

### Removed Features
❌ Radial thermometer gauges
❌ Characteristic values display
❌ PCA/Neural network features (commented in original)

### New Features
✅ Mobile responsive design
✅ WebSocket reconnection with state recovery
✅ Browser-based (no installation for users)
✅ Modern Bootstrap UI

### Maintained Features
✅ All 47 sensor channels
✅ Real-time plotting (6 channels)
✅ Experiment control with timers
✅ CSV export with timestamps
✅ Serial communication protocol
✅ LED brightness control
✅ Communication log

## License

Same as original VeggieNose application.

## Credits

**Original Desktop App:** VeggienosePyside (PySide6)
**Web Conversion:** FastAPI + asyncio + Chart.js
**Author:** V. Fernández

---

For issues or questions, check the log terminal in the web interface or review backend console output.
