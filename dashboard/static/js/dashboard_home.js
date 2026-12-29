(function () {
    const dataEl = document.getElementById('erpChartData');
    const canvas = document.getElementById('cashflowChart');

    if (!dataEl || !canvas || typeof window.Chart === 'undefined') {
        return;
    }

    let payload = { labels: [], income: [], expense: [] };
    try {
        payload = JSON.parse(dataEl.textContent || '{}');
    } catch (e) {
        return;
    }

    new window.Chart(canvas.getContext('2d'), {
        type: 'bar',
        data: {
            labels: payload.labels || [],
            datasets: [
                {
                    label: 'Income',
                    data: payload.income || [],
                    backgroundColor: 'rgba(16, 185, 129, 0.82)',
                    borderRadius: 6,
                },
                {
                    label: 'Expense',
                    data: payload.expense || [],
                    backgroundColor: 'rgba(239, 68, 68, 0.82)',
                    borderRadius: 6,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'top' },
            },
            scales: {
                y: {
                    beginAtZero: true,
                    grid: { color: '#f1f5f9' },
                },
                x: {
                    grid: { display: false },
                },
            },
        },
    });
})();