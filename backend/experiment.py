"""
Experiment Controller
Manages experiment timing and workflow
"""

import asyncio
from datetime import datetime
from typing import Optional, Callable


class ExperimentController:
    """Controls experiment timing and execution - replaces timer logic from original"""

    def __init__(self, serial_handler, broadcast_callback: Optional[Callable] = None):
        self.serial_handler = serial_handler
        self.broadcast_callback = broadcast_callback
        self.experiment_running = False
        self.timer_task: Optional[asyncio.Task] = None
        self.experiment_params = {}

    async def start_experiment(self, params: dict):
        """Start experiment with 5-minute pre-delay - replaces StartExperiment() line 464-475"""
        if self.experiment_running:
            await self._log("Experiment already running")
            return

        # Store params
        self.experiment_params = params

        # Cancel any existing timer
        if self.timer_task:
            self.timer_task.cancel()
            try:
                await self.timer_task
            except asyncio.CancelledError:
                pass

        # Clear serial handler data buffers
        self.serial_handler.clear_data_buffers()

        # Mark as running
        self.experiment_running = True

        # Start timer task
        self.timer_task = asyncio.create_task(self._experiment_sequence())

        await self._log("Iniciando espera de 5 minutos para experimento...")

    async def stop_experiment(self):
        """Stop running experiment"""
        self.experiment_running = False

        if self.timer_task:
            self.timer_task.cancel()
            try:
                await self.timer_task
            except asyncio.CancelledError:
                pass

        await self._log("Experiment stopped by user")

    async def _experiment_sequence(self):
        """Main experiment sequence with timers"""
        try:
            # Phase 1: 5-minute (300s) pre-delay
            await self._countdown_phase("pre_experiment", 300, "Pre-experiment delay")

            if not self.experiment_running:
                return

            # Send EXPER command - replaces send_experiment_command() line 477-488
            await self.serial_handler.send_exper_command()
            await self._log("EXPER command sent - experiment running")

            # Phase 2: Experiment duration
            # Duration = 2 * Steps * Cycles * 3 seconds + 60 seconds
            steps = int(self.experiment_params.get("Steps", 21))
            cycles = int(self.experiment_params.get("Cycles", 4))
            step_time = 3  # seconds per step
            duration = 2 * steps * cycles * step_time + 60

            await self._log(f"El experimento durará aproximadamente {duration} segundos.")

            await self._countdown_phase("experiment", duration, "Experiment running")

            if not self.experiment_running:
                return

            # Phase 3: Experiment complete
            await self._log("El experimento está finalizando.")

            # Broadcast completion
            if self.broadcast_callback:
                await self.broadcast_callback({
                    "type": "experiment_complete",
                    "message": "Experiment completed successfully"
                })

            self.experiment_running = False

        except asyncio.CancelledError:
            self.experiment_running = False
            await self._log("Experiment cancelled")
        except Exception as e:
            self.experiment_running = False
            await self._log(f"Experiment error: {e}")

    async def _countdown_phase(self, phase: str, total_seconds: int, description: str):
        """Countdown phase with regular updates to clients"""
        start_time = asyncio.get_event_loop().time()

        # Broadcast phase start
        if self.broadcast_callback:
            await self.broadcast_callback({
                "type": "timer_start",
                "phase": phase,
                "total_seconds": total_seconds,
                "description": description
            })

        # Countdown loop - update every 5 seconds
        while self.experiment_running:
            elapsed = asyncio.get_event_loop().time() - start_time
            remaining = max(0, total_seconds - int(elapsed))

            # Broadcast timer update
            if self.broadcast_callback:
                await self.broadcast_callback({
                    "type": "timer_update",
                    "phase": phase,
                    "remaining": remaining,
                    "total": total_seconds,
                    "elapsed": int(elapsed)
                })

            # Check if done
            if remaining <= 0:
                break

            # Wait 5 seconds or until done
            await asyncio.sleep(min(5, remaining))

    async def _log(self, message: str):
        """Send log message"""
        if self.broadcast_callback:
            await self.broadcast_callback({
                "type": "log",
                "message": message,
                "timestamp": datetime.now().isoformat()
            })
