"""
Serial Communication Handler
Async replacement for PySide6 serial thread-based communication
"""

import asyncio
from datetime import datetime
from typing import Optional, Callable, List
import serial
import serial.tools.list_ports


class SerialHandler:
    """Handles async serial communication with VeggieNose device"""

    def __init__(self, broadcast_callback: Optional[Callable] = None):
        self.ser: Optional[serial.Serial] = None
        self.is_connected = False
        self.broadcast_callback = broadcast_callback
        self.read_task: Optional[asyncio.Task] = None
        self.baud_rate = 9600

        # Data buffers (same as original app)
        self.data = [[] for _ in range(47)]  # Last 100 points for plotting
        self.datasaved = [[] for _ in range(47)]  # Full history
        self.timestamps = []

        # Data names (from original VeggienosePyside.py)
        self.data_names = [
            "SGP40_Res", "VOC_SGP40", "BME_Res", "BME_Temp", "BME_HR", "AQI",
            "ENS_eCO2", "ENS_TVOC", "ENS_R1", "ENS_R2", "ENS_R3", "ENS_R4",
            "Violet", "Dark blue", "Blue", "Light blue", "Green",
            "Yellow", "Orange", "Red", "Clear", "NIR", "MICS_CO2", "MICS_VOC", "MICS_R",
            "ZMOD_R1", "ZMOD_R2", "ZMOD_R3", "ZMOD_R4", "ZMOD_R5", "ZMOD_R6",
            "ZMOD_R7", "ZMOD_R8", "ZMOD_R9", "ZMOD_R10", "ZMOD_R11", "ZMOD_R12",
            "ZMOD_R13", "ZMOD_RCDA", "ZMOD_ETOH", "ZMOD_TVOC", "ZMOD_ECO2", "ZMOD_IAQ",
            "ZMOD_REL_IAQ", "TEMPINDX", "TEMP", "VOLT"
        ]

    async def list_ports(self) -> List[str]:
        """List available COM ports"""
        ports = serial.tools.list_ports.comports()
        return [port.device for port in ports]

    async def connect(self, port: str) -> bool:
        """Connect to serial port"""
        try:
            # Close existing connection if any
            if self.ser and self.ser.is_open:
                self.ser.close()

            # Open new connection
            self.ser = serial.Serial(port, self.baud_rate, timeout=0.01)
            self.is_connected = True

            # Start read loop
            self.read_task = asyncio.create_task(self._read_loop())

            await self._log(f"Connected to {port} at {self.baud_rate} baud")
            return True

        except Exception as e:
            await self._log(f"Error connecting to {port}: {e}")
            self.is_connected = False
            return False

    async def disconnect(self):
        """Disconnect from serial port"""
        self.is_connected = False

        # Cancel read task
        if self.read_task:
            self.read_task.cancel()
            try:
                await self.read_task
            except asyncio.CancelledError:
                pass

        # Close serial port
        if self.ser and self.ser.is_open:
            self.ser.close()

        await self._log("Disconnected from serial port")

    async def _read_loop(self):
        """Main async read loop - replaces read_serial() thread from original"""
        try:
            while self.is_connected and self.ser and self.ser.is_open:
                # Read line (blocking with timeout in thread pool)
                line = await asyncio.get_event_loop().run_in_executor(
                    None,
                    self.ser.readline
                )

                if line:
                    line_str = line.decode('utf-8').strip()

                    if line_str:
                        # Parse data
                        await self._parse_data(line_str)

                # Small delay to prevent CPU spinning
                await asyncio.sleep(0.001)

        except asyncio.CancelledError:
            pass
        except Exception as e:
            await self._log(f"Error in read loop: {e}")
            self.is_connected = False
            # Broadcast spontaneous disconnection
            if self.broadcast_callback:
                await self.broadcast_callback({
                    "type": "serial_disconnected",
                    "message": f"Serial port disconnected unexpectedly: {e}"
                })

    async def _parse_data(self, line: str):
        """Parse incoming data line - replaces lines 365-383 from original"""
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        self.timestamps.append(current_time)

        # Log received data (truncate if too long)
        log_msg = f"Recibido: {line[:50]}..." if len(line) > 50 else f"Recibido: {line}"
        await self._log(log_msg)

        # Split and validate
        values = line.split('_')
        if len(values) == 47:
            # Update buffers
            for i in range(47):
                try:
                    value = float(values[i])
                    self.data[i].append(value)
                    self.datasaved[i].append(value)

                    # Keep only last 100 points in plot buffer
                    if len(self.data[i]) > 100:
                        self.data[i].pop(0)
                except ValueError:
                    pass

            # Broadcast to connected clients
            if self.broadcast_callback:
                # Send data for the 6 channels we're plotting (indices 0, 2, 8, 9, 10, 11)
                plot_indices = [0, 2, 8, 9, 10, 11]
                plot_data = {
                    str(idx): self.data[idx].copy() for idx in plot_indices
                }

                await self.broadcast_callback({
                    "type": "data",
                    "timestamp": current_time,
                    "plot_data": plot_data,
                    "latest_values": {
                        str(i): values[i] for i in range(47)
                    }
                })

    async def send_led_command(self, brightness: int):
        """Send LED brightness command - replaces lines 420-423"""
        if not self.is_connected or not self.ser:
            return

        command = f"LED{int(brightness)}\n"
        await self._send_command(command)

    async def send_experiment_params(self, params: dict):
        """Send experiment parameters - replaces lines 426-433"""
        if not self.is_connected or not self.ser:
            return

        # Map field names to device protocol
        campo_map = {
            "TMin": "TMA",
            "TMax": "TMI",
            "VMin": "VMA",
            "VMax": "VMI",
            "Steps": "NTEM",
            "Cycles": "NRE"
        }

        # Build command string
        command_parts = []
        for key, device_key in campo_map.items():
            value = params.get(key, "")
            command_parts.append(f"{device_key}{value}")

        command = ";".join(command_parts)
        await self._send_command(command)

    async def send_sweep_type(self, sweep_type: str):
        """Send sweep type command - replaces lines 435-436"""
        if not self.is_connected or not self.ser:
            return

        command = f"{sweep_type}\n"
        await self._send_command(command)

    async def send_exper_command(self):
        """Send EXPER command to start experiment - from line 481-482"""
        if not self.is_connected or not self.ser:
            return

        command = "EXPER\n"
        await self._send_command(command)
        await self._log("Sent EXPER command")

    async def _send_command(self, command: str):
        """Send command via serial port"""
        if not self.ser or not self.ser.is_open:
            return

        try:
            # Write in thread pool to avoid blocking
            await asyncio.get_event_loop().run_in_executor(
                None,
                self.ser.write,
                command.encode()
            )
            await self._log(f"Enviado: {command.strip()}")
        except Exception as e:
            await self._log(f"Error sending command: {e}")

    async def _log(self, message: str):
        """Send log message to connected clients"""
        if self.broadcast_callback:
            await self.broadcast_callback({
                "type": "log",
                "message": message,
                "timestamp": datetime.now().isoformat()
            })

    def clear_data_buffers(self):
        """Clear data buffers - called when starting new experiment"""
        self.datasaved = [[] for _ in range(47)]
        self.timestamps = []
