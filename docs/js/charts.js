/**
 * Price history Chart.js renderer.
 */
const PriceChart = (() => {
    let chartInstance = null;

    function render(hotelName, historyEntry, currency) {
        const canvas = document.getElementById("price-chart");
        if (chartInstance) {
            chartInstance.destroy();
            chartInstance = null;
        }

        if (!hotelName || !historyEntry || !historyEntry.history || historyEntry.history.length === 0) {
            return;
        }

        const labels = historyEntry.history.map(item => {
            const d = new Date(item.timestamp);
            return isNaN(d.getTime()) ? item.timestamp : d.toLocaleString();
        });
        const values = historyEntry.history.map(item => item.price);

        chartInstance = new Chart(canvas, {
            type: "line",
            data: {
                labels,
                datasets: [{
                    label: `${hotelName} (${currency})`,
                    data: values,
                    borderColor: "#006ce4",
                    backgroundColor: "rgba(0, 108, 228, 0.12)",
                    borderWidth: 2,
                    tension: 0.25,
                    fill: true,
                    pointRadius: 4,
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: true },
                },
                scales: {
                    y: {
                        beginAtZero: false,
                    },
                },
            },
        });
    }

    return { render };
})();
