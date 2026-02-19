/**
 * VeggieNose Web App - Main Application Logic
 * Handles WebSocket communication, UI interactions, and state management
 */

// WebSocket connection
let ws = null;
let reconnectAttempts = 0;
const MAX_RECONNECT_ATTEMPTS = 10;
const RECONNECT_DELAY_BASE = 1000; // 1 second

// Application state
let isConnectedToSerial = false;
let isExperimentRunning = false;

/**
 * Initialize application
 */
function init() {
    console.log('VeggieNose Web App starting...');

    // Connect to WebSocket
    connectWebSocket();

    // Setup event listeners
    setupEventListeners();

    // Load initial ports
    setTimeout(() => refreshPorts(), 500);
}

/**
 * Connect to WebSocket server
 */
function connectWebSocket() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws`;

    console.log(`Connecting to ${wsUrl}...`);
    updateConnectionStatus('connecting');

    ws = new WebSocket(wsUrl);

    ws.onopen = () => {
        console.log('✓ WebSocket connected');
        updateConnectionStatus('connected');
        reconnectAttempts = 0;
    };

    ws.onmessage = (event) => {
        try {
            const message = JSON.parse(event.data);
            handleWebSocketMessage(message);
        } catch (error) {
            console.error('Error parsing WebSocket message:', error);
        }
    };

    ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        updateConnectionStatus('error');
    };

    ws.onclose = () => {
        console.log('WebSocket disconnected');
        updateConnectionStatus('disconnected');

        // Attempt to reconnect
        if (reconnectAttempts < MAX_RECONNECT_ATTEMPTS) {
            const delay = RECONNECT_DELAY_BASE * Math.pow(1.5, reconnectAttempts);
            reconnectAttempts++;
            console.log(`Reconnecting in ${delay}ms (attempt ${reconnectAttempts}/${MAX_RECONNECT_ATTEMPTS})`);
            setTimeout(() => connectWebSocket(), delay);
        } else {
            showAlert('Connection lost. Please refresh the page.', 'danger');
        }
    };
}

/**
 * Handle incoming WebSocket messages
 */
function handleWebSocketMessage(message) {
    switch (message.type) {
        case 'connected':
            appendLog('Connected to server', 'success');
            break;

        case 'state_sync':
            syncState(message.state);
            break;

        case 'data':
            handlePlotData(message.plot_data);
            break;

        case 'log':
            appendLog(message.message);
            break;

        case 'log_cleared':
            clearLog();
            break;

        case 'timer_start':
            startTimerDisplay(message.phase, message.total_seconds, message.description);
            break;

        case 'timer_update':
            updateTimerDisplay(message.remaining, message.total, message.phase);
            break;

        case 'experiment_complete':
            handleExperimentComplete();
            break;

        case 'serial_disconnected':
            handleSerialDisconnection(message);
            break;

        case 'error':
            appendLog(`ERROR: ${message.message}`, 'error');
            showAlert(message.message, 'danger');
            break;

        default:
            console.log('Unknown message type:', message.type);
    }
}

/**
 * Send WebSocket message
 */
function sendMessage(message) {
    if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify(message));
    } else {
        showAlert('Not connected to server', 'warning');
    }
}

/**
 * Update connection status indicator
 */
function updateConnectionStatus(status) {
    const statusElement = document.getElementById('connection-status');
    const statusMap = {
        'connecting': { text: 'Connecting...', class: 'bg-warning', icon: 'circle-fill' },
        'connected': { text: 'Connected', class: 'bg-success', icon: 'check-circle-fill' },
        'disconnected': { text: 'Disconnected', class: 'bg-danger', icon: 'x-circle-fill' },
        'error': { text: 'Error', class: 'bg-danger', icon: 'exclamation-triangle-fill' }
    };

    const config = statusMap[status] || statusMap['disconnected'];
    statusElement.className = `badge ${config.class}`;
    statusElement.innerHTML = `<i class="bi bi-${config.icon}"></i> ${config.text}`;
}

/**
 * Sync state from server
 */
function syncState(state) {
    if (state.serial_connected) {
        isConnectedToSerial = true;
        document.getElementById('btn-connect').style.display = 'none';
        document.getElementById('btn-disconnect').style.display = 'block';
    }

    if (state.experiment_params) {
        document.getElementById('param-tmin').value = state.experiment_params.TMin;
        document.getElementById('param-tmax').value = state.experiment_params.TMax;
        document.getElementById('param-vmin').value = state.experiment_params.VMin;
        document.getElementById('param-vmax').value = state.experiment_params.VMax;
        document.getElementById('param-steps').value = state.experiment_params.Steps;
        document.getElementById('param-cycles').value = state.experiment_params.Cycles;
    }

    if (state.led_brightness !== undefined) {
        document.getElementById('led-slider').value = state.led_brightness;
        document.getElementById('led-value').textContent = state.led_brightness;
    }

    if (state.sweep_type) {
        document.getElementById('sweep-type').value = state.sweep_type;
    }
}

/**
 * Setup all event listeners
 */
function setupEventListeners() {
    // Port management
    document.getElementById('btn-refresh-ports').addEventListener('click', refreshPorts);
    document.getElementById('btn-connect').addEventListener('click', connectSerial);
    document.getElementById('btn-disconnect').addEventListener('click', disconnectSerial);

    // LED control
    document.getElementById('led-slider').addEventListener('input', (e) => {
        document.getElementById('led-value').textContent = e.target.value;
    });
    document.getElementById('btn-send-led').addEventListener('click', sendLED);

    // Parameters
    document.getElementById('btn-send-params').addEventListener('click', sendParameters);
    document.getElementById('sweep-type').addEventListener('change', sendSweepType);

    // Experiment control
    document.getElementById('btn-start-exper').addEventListener('click', startExperiment);
    document.getElementById('btn-stop-exper').addEventListener('click', stopExperiment);
    document.getElementById('btn-export').addEventListener('click', exportData);

    // Log control
    document.getElementById('btn-clear-log').addEventListener('click', () => {
        sendMessage({ type: 'clear_log' });
    });
}

/**
 * Refresh available COM ports
 */
async function refreshPorts() {
    try {
        const response = await fetch('/api/ports');
        const data = await response.json();

        const select = document.getElementById('port-select');
        select.innerHTML = '<option value="">Select port...</option>';

        data.ports.forEach(port => {
            const option = document.createElement('option');
            option.value = port;
            option.textContent = port;
            select.appendChild(option);
        });

        appendLog(`Found ${data.ports.length} COM ports`);
    } catch (error) {
        appendLog(`Error refreshing ports: ${error.message}`, 'error');
    }
}

/**
 * Connect to serial port
 */
function connectSerial() {
    const port = document.getElementById('port-select').value;
    if (!port) {
        showAlert('Please select a COM port', 'warning');
        return;
    }

    sendMessage({ type: 'connect_serial', port });
    isConnectedToSerial = true;
    document.getElementById('btn-connect').style.display = 'none';
    document.getElementById('btn-disconnect').style.display = 'block';
}

/**
 * Disconnect from serial port
 */
function disconnectSerial() {
    sendMessage({ type: 'disconnect_serial' });
    isConnectedToSerial = false;
    document.getElementById('btn-connect').style.display = 'block';
    document.getElementById('btn-disconnect').style.display = 'none';
}

/**
 * Send LED brightness command
 */
function sendLED() {
    const brightness = parseInt(document.getElementById('led-slider').value);
    sendMessage({ type: 'led', brightness });
}

/**
 * Send experiment parameters (without sweep type)
 */
function sendParameters() {
    const params = {
        type: 'config_params',
        TMin: parseFloat(document.getElementById('param-tmin').value),
        TMax: parseFloat(document.getElementById('param-tmax').value),
        VMin: parseFloat(document.getElementById('param-vmin').value),
        VMax: parseFloat(document.getElementById('param-vmax').value),
        Steps: parseInt(document.getElementById('param-steps').value),
        Cycles: parseInt(document.getElementById('param-cycles').value)
    };
    sendMessage(params);
}

/**
 * Send sweep type
 */
function sendSweepType() {
    const mode = document.getElementById('sweep-type').value;
    sendMessage({ type: 'sweep_type', mode });
}

/**
 * Start experiment
 */
function startExperiment() {
    if (!isConnectedToSerial) {
        showAlert('Please connect to serial port first', 'warning');
        return;
    }

    sendMessage({ type: 'start_experiment' });
    isExperimentRunning = true;
    document.getElementById('btn-start-exper').style.display = 'none';
    document.getElementById('btn-stop-exper').style.display = 'block';
}

/**
 * Stop experiment
 */
function stopExperiment() {
    sendMessage({ type: 'stop_experiment' });
    isExperimentRunning = false;
    document.getElementById('btn-start-exper').style.display = 'block';
    document.getElementById('btn-stop-exper').style.display = 'none';
    document.getElementById('timer-container').style.display = 'none';
}

/**
 * Export data to CSV
 */
async function exportData() {
    try {
        const response = await fetch('/api/export', { method: 'POST' });
        const data = await response.json();

        if (data.success) {
            // Trigger download
            const link = document.createElement('a');
            link.href = data.download_url;
            link.download = data.filename;
            link.click();

            showAlert(`Data exported successfully! ${data.rows} rows, ${data.columns} columns`, 'success');
        } else {
            showAlert('Export failed', 'danger');
        }
    } catch (error) {
        appendLog(`Export error: ${error.message}`, 'error');
        showAlert(`Export error: ${error.message}`, 'danger');
    }
}

/**
 * Start timer display
 */
function startTimerDisplay(phase, totalSeconds, description) {
    document.getElementById('timer-container').style.display = 'block';
    document.getElementById('timer-phase').textContent = description;
}

/**
 * Update timer display
 */
function updateTimerDisplay(remaining, total, phase) {
    const minutes = Math.floor(remaining / 60);
    const seconds = remaining % 60;
    const timeStr = `${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;

    document.getElementById('timer-text').textContent = `Remaining: ${timeStr}`;

    const progress = ((total - remaining) / total) * 100;
    document.getElementById('timer-progress').style.width = `${progress}%`;
}

/**
 * Handle spontaneous serial disconnection
 */
function handleSerialDisconnection(message) {
    isConnectedToSerial = false;
    document.getElementById('btn-connect').style.display = 'block';
    document.getElementById('btn-disconnect').style.display = 'none';

    // Show modal popup
    if (typeof bootstrap !== 'undefined') {
        const modalHtml = `
            <div class="modal fade" id="disconnectionModal" tabindex="-1" data-bs-backdrop="static" data-bs-keyboard="false">
                <div class="modal-dialog modal-dialog-centered">
                    <div class="modal-content">
                        <div class="modal-header bg-danger text-white">
                            <h5 class="modal-title">
                                <i class="bi bi-exclamation-triangle-fill"></i> Serial Port Disconnected
                            </h5>
                            <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body">
                            <p><strong>The serial port connection was lost unexpectedly.</strong></p>
                            <p>Possible causes:</p>
                            <ul>
                                <li>Device was unplugged</li>
                                <li>USB cable disconnected</li>
                                <li>Device power failure</li>
                                <li>Driver issue</li>
                            </ul>
                            <p class="mb-0">Please reconnect the device and click "Connect" again.</p>
                        </div>
                        <div class="modal-footer">
                            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Close</button>
                            <button type="button" class="btn btn-primary" onclick="document.getElementById('btn-refresh-ports').click(); bootstrap.Modal.getInstance(document.getElementById('disconnectionModal')).hide();">
                                <i class="bi bi-arrow-clockwise"></i> Refresh Ports
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `;

        // Remove existing modal if present
        const existingModal = document.getElementById('disconnectionModal');
        if (existingModal) {
            existingModal.remove();
        }

        // Add modal to body
        document.body.insertAdjacentHTML('beforeend', modalHtml);

        // Show modal
        const modalElement = document.getElementById('disconnectionModal');
        const modal = new bootstrap.Modal(modalElement);
        modal.show();

        // Clean up after modal is hidden
        modalElement.addEventListener('hidden.bs.modal', () => {
            modalElement.remove();
        });
    } else {
        // Fallback to alert if Bootstrap is not loaded
        alert('Serial port disconnected unexpectedly! Please reconnect the device.');
    }

    appendLog('⚠️ SERIAL DISCONNECTED: Connection lost unexpectedly', 'error');
}

/**
 * Handle experiment completion
 */
function handleExperimentComplete() {
    isExperimentRunning = false;
    document.getElementById('btn-start-exper').style.display = 'block';
    document.getElementById('btn-stop-exper').style.display = 'none';
    document.getElementById('timer-container').style.display = 'none';

    // Show modal popup
    if (typeof bootstrap !== 'undefined') {
        const modalHtml = `
            <div class="modal fade" id="completionModal" tabindex="-1" data-bs-backdrop="static" data-bs-keyboard="false">
                <div class="modal-dialog modal-dialog-centered">
                    <div class="modal-content">
                        <div class="modal-header bg-success text-white">
                            <h5 class="modal-title">
                                <i class="bi bi-check-circle-fill"></i> Experiment Complete
                            </h5>
                            <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body text-center">
                            <h4 class="mb-3">🎉 Experiment Finished Successfully!</h4>
                            <p class="lead">The experiment has completed.</p>
                            <p class="mb-3"><strong>Please save your data now to avoid losing the results.</strong></p>
                            <div class="alert alert-info">
                                <i class="bi bi-info-circle"></i> Click "Export Data (CSV)" to download your experiment data.
                            </div>
                        </div>
                        <div class="modal-footer justify-content-center">
                            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Close</button>
                            <button type="button" class="btn btn-primary btn-lg" onclick="document.getElementById('btn-export').click(); bootstrap.Modal.getInstance(document.getElementById('completionModal')).hide();">
                                <i class="bi bi-download"></i> Export Data (CSV)
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `;

        // Remove existing modal if present
        const existingModal = document.getElementById('completionModal');
        if (existingModal) {
            existingModal.remove();
        }

        // Add modal to body
        document.body.insertAdjacentHTML('beforeend', modalHtml);

        // Show modal
        const modalElement = document.getElementById('completionModal');
        const modal = new bootstrap.Modal(modalElement);
        modal.show();

        // Clean up after modal is hidden
        modalElement.addEventListener('hidden.bs.modal', () => {
            modalElement.remove();
        });
    } else {
        // Fallback to alert if Bootstrap is not loaded
        alert('Experiment completed successfully! Please export your data.');
    }

    appendLog('✓ EXPERIMENT COMPLETE: All data collected', 'success');

    // Browser notification if supported and page not focused
    if ('Notification' in window && document.hidden) {
        if (Notification.permission === 'granted') {
            new Notification('VeggieNose', {
                body: 'Experiment completed successfully!',
                icon: '/static/icon.png'
            });
        } else if (Notification.permission !== 'denied') {
            Notification.requestPermission();
        }
    }
}

/**
 * Append message to log terminal
 */
function appendLog(message, type = 'info') {
    const logTerminal = document.getElementById('log-terminal');
    const entry = document.createElement('div');
    entry.className = 'log-entry';

    const timestamp = new Date().toLocaleTimeString();
    const timestampSpan = document.createElement('span');
    timestampSpan.className = 'log-timestamp';
    timestampSpan.textContent = `[${timestamp}]`;

    const messageSpan = document.createElement('span');
    messageSpan.className = `log-message ${type === 'error' ? 'log-error' : ''} ${type === 'success' ? 'log-success' : ''}`;
    messageSpan.textContent = message;

    entry.appendChild(timestampSpan);
    entry.appendChild(messageSpan);
    logTerminal.appendChild(entry);

    // Auto-scroll to bottom
    logTerminal.scrollTop = logTerminal.scrollHeight;

    // Keep only last 1000 lines
    while (logTerminal.children.length > 1000) {
        logTerminal.removeChild(logTerminal.firstChild);
    }
}

/**
 * Clear log terminal
 */
function clearLog() {
    document.getElementById('log-terminal').innerHTML = '';
    appendLog('Log cleared');
}

/**
 * Show Bootstrap alert
 */
function showAlert(message, type = 'info') {
    // Create alert element
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show position-fixed top-0 start-50 translate-middle-x mt-3`;
    alertDiv.style.zIndex = '9999';
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;

    document.body.appendChild(alertDiv);

    // Auto-dismiss after 5 seconds
    setTimeout(() => {
        alertDiv.remove();
    }, 5000);
}

// Initialize when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
} else {
    init();
}
