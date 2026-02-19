/**
 * Chart.js Configuration and Real-Time Plotting
 * Manages 6 real-time sensor plots
 */

// Chart instances
const charts = {};

// Data names for the 6 channels we're plotting (indices 0, 2, 8, 9, 10, 11)
const chartConfig = {
    0: { name: 'SGP40_Res', color: 'rgb(75, 192, 192)' },
    2: { name: 'BME_Res', color: 'rgb(255, 99, 132)' },
    8: { name: 'ENS_R1', color: 'rgb(54, 162, 235)' },
    9: { name: 'ENS_R2', color: 'rgb(255, 206, 86)' },
    10: { name: 'ENS_R3', color: 'rgb(153, 102, 255)' },
    11: { name: 'ENS_R4', color: 'rgb(255, 159, 64)' }
};

/**
 * Initialize all charts
 */
function initializeCharts() {
    for (const [index, config] of Object.entries(chartConfig)) {
        const ctx = document.getElementById(`chart-${index}`).getContext('2d');

        charts[index] = new Chart(ctx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [{
                    label: config.name,
                    data: [],
                    borderColor: config.color,
                    backgroundColor: config.color.replace('rgb', 'rgba').replace(')', ', 0.1)'),
                    borderWidth: 2,
                    pointRadius: 0,
                    tension: 0.1,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                animation: false, // Disable animations for performance
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    },
                    title: {
                        display: true,
                        text: config.name,
                        font: {
                            size: 14,
                            weight: 'bold'
                        }
                    }
                },
                scales: {
                    x: {
                        display: false, // Hide x-axis labels for cleaner look
                        grid: {
                            display: false
                        }
                    },
                    y: {
                        beginAtZero: false,
                        grid: {
                            color: 'rgba(0, 0, 0, 0.05)'
                        }
                    }
                },
                interaction: {
                    intersect: false,
                    mode: 'index'
                }
            }
        });
    }

    console.log('✓ Charts initialized');
}

/**
 * Update chart with new data
 * @param {string} channelIndex - Channel index (0, 2, 8, 9, 10, 11)
 * @param {Array} newData - Array of data points (max 100)
 */
function updateChart(channelIndex, newData) {
    const chart = charts[channelIndex];
    if (!chart) return;

    // Update data
    chart.data.datasets[0].data = newData;

    // Update labels (just index numbers for x-axis)
    chart.data.labels = Array.from({ length: newData.length }, (_, i) => i);

    // Update chart without animation
    chart.update('none');
}

/**
 * Handle incoming plot data from WebSocket
 * @param {Object} plotData - Object with channel indices as keys and data arrays as values
 */
function handlePlotData(plotData) {
    for (const [channelIndex, data] of Object.entries(plotData)) {
        if (charts[channelIndex] && Array.isArray(data)) {
            updateChart(channelIndex, data);
        }
    }
}

/**
 * Clear all charts
 */
function clearAllCharts() {
    for (const chart of Object.values(charts)) {
        chart.data.datasets[0].data = [];
        chart.data.labels = [];
        chart.update('none');
    }
    console.log('✓ Charts cleared');
}

// Initialize charts when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeCharts);
} else {
    initializeCharts();
}
