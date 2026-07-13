document.addEventListener('DOMContentLoaded', async () => {
    const monthFilter = document.getElementById('categoryFilter');

    const ctxProfit = document.getElementById('profit-sales-chart')?.getContext('2d');
    const ctxTurnover = document.getElementById('turnover-sales-chart')?.getContext('2d');
    const ctxOperationalCost = document.getElementById('operational-cost-sales-chart')?.getContext('2d');
    const ctxProduction = document.getElementById('production-sales-chart')?.getContext('2d');

    let profitChart, turnoverChart, operationalCostChart, productionChart;
    let data = [];

    const fetchData = async () => {
        try {
            const response = await fetch(`${API_BASE_URL}/api/data`);
            if (!response.ok) throw new Error(`API error: ${response.status}`);
            const records = await response.json();
            return records.map(item => {
                const parts = item['Day/Date'].split('/');
                return {
                    ...item,
                    Month: parseInt(parts[0]),
                    Year: parseInt(parts[2])
                };
            });
        } catch (error) {
            console.error('Error fetching data from API:', error);
            return [];
        }
    };

    data = await fetchData();

    const calculateAndDisplayTotals = (filteredData) => {
        const totalProfit = filteredData.reduce((sum, item) => sum + (item.Profit || 0), 0);
        const totalTurnover = filteredData.reduce((sum, item) => sum + (item.Turnover || 0), 0);
        const totalOperationalCost = filteredData.reduce((sum, item) => sum + (item.OperationalCost || 0), 0);
        const totalProduction = filteredData.reduce((sum, item) => sum + (item.Production || 0), 0);

        document.getElementById('total-profit-report').innerText = `IDR ${totalProfit.toLocaleString()}`;
        document.getElementById('total-turnover-report').innerText = `IDR ${totalTurnover.toLocaleString()}`;
        document.getElementById('total-cost-report').innerText = `IDR ${totalOperationalCost.toLocaleString()}`;
        document.getElementById('total-production-report').innerText = `IDR ${totalProduction.toLocaleString()}`;
    };

    const createChart = (ctx, type, labels, datasets) => {
        return new Chart(ctx, {
            type,
            data: { labels, datasets },
            options: {
                responsive: true,
                plugins: {
                    legend: { display: true, position: 'top' }
                },
                elements: {
                    point: { radius: 0 },
                    line: { tension: 0.2 }
                },
                scales: {
                    x: {
                        grid: { display: false },
                        ticks: { maxTicksLimit: 10, autoSkip: true }
                    },
                    y: {
                        grid: { display: true, color: '#ddd' },
                        beginAtZero: true
                    }
                }
            }
        });
    };

    const updateCharts = (filteredData) => {
        const labels = filteredData.map(item => item['Day/Date']);
        const profit = filteredData.map(item => item.Profit || 0);
        const turnover = filteredData.map(item => item.Turnover || 0);
        const operationalCost = filteredData.map(item => item.OperationalCost || 0);
        const production = filteredData.map(item => item.Production || 0);

        if (profitChart) profitChart.destroy();
        profitChart = createChart(ctxProfit, 'line', labels, [{
            label: 'Profit', data: profit, borderColor: '#023253', backgroundColor: '#023253', borderWidth: 3
        }]);

        if (turnoverChart) turnoverChart.destroy();
        turnoverChart = createChart(ctxTurnover, 'line', labels, [{
            label: 'Turnover', data: turnover, borderColor: '#61AEE7', backgroundColor: '#61AEE7', borderWidth: 3
        }]);

        if (operationalCostChart) operationalCostChart.destroy();
        operationalCostChart = createChart(ctxOperationalCost, 'line', labels, [{
            label: 'Operational Cost', data: operationalCost, borderColor: '#FF5733', backgroundColor: '#FF5733', borderWidth: 3
        }]);

        if (productionChart) productionChart.destroy();
        productionChart = createChart(ctxProduction, 'line', labels, [{
            label: 'Production', data: production, borderColor: '#FFC107', backgroundColor: '#FFC107', borderWidth: 3
        }]);
    };

    const populateFilters = () => {
        const monthNames = [
            'January', 'February', 'March', 'April', 'May', 'June',
            'July', 'August', 'September', 'October', 'November', 'December'
        ];

        const uniqueMonthYear = [...new Set(data.map(item => `${item.Month}-${item.Year}`))]
            .filter(val => val !== 'NaN-NaN')
            .sort((a, b) => {
                const [mA, yA] = a.split('-').map(Number);
                const [mB, yB] = b.split('-').map(Number);
                return yA === yB ? mA - mB : yA - yB;
            });

        monthFilter.innerHTML = `<option value="" disabled selected>Choose a month</option>`;
        monthFilter.innerHTML += `<option value="clear">Clear</option>`;

        uniqueMonthYear.forEach(key => {
            const [month, year] = key.split('-').map(Number);
            if (month >= 1 && month <= 12) {
                const option = document.createElement('option');
                option.value = key;
                option.text = `${monthNames[month - 1]} ${year}`;
                monthFilter.appendChild(option);
            }
        });
    };

    monthFilter.addEventListener('change', () => {
        const selected = monthFilter.value;
        if (selected === 'clear') {
            monthFilter.selectedIndex = 0;
            calculateAndDisplayTotals(data);
            updateCharts(data);
        } else {
            const [month, year] = selected.split('-').map(Number);
            const filteredData = data.filter(item => item.Month === month && item.Year === year);
            calculateAndDisplayTotals(filteredData);
            updateCharts(filteredData);
        }
    });

    populateFilters();
    calculateAndDisplayTotals(data);
    updateCharts(data);
});
