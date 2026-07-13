document.addEventListener('DOMContentLoaded', async () => {
    const ctxSarima = document.getElementById('sarima-analytics-chart')?.getContext('2d');
    const ctxSarimax = document.getElementById('sarimax-analytics-chart')?.getContext('2d');
    const ctxMapeComparison = document.getElementById('mape-comparison-chart')?.getContext('2d');
    const monthFilter = document.getElementById('categoryFilter');
    const refreshButton = document.getElementById('refresh-forecast-btn');
    let sarimaChart, sarimaxChart, mapeChart;
    let forecastingData = [];

    const setRefreshStatus = (text) => {
        const el = document.getElementById('refresh-status');
        if (el) el.innerText = text;
    };

    const fetchForecast = async () => {
        try {
            const response = await fetch(`${API_BASE_URL}/api/forecast`);
            if (!response.ok) throw new Error(`API error: ${response.status}`);
            const report = await response.json();
            // history already carries SARIMA_Prediction/SARIMAX_Prediction/MAPE per row
            return report.history;
        } catch (error) {
            console.error('Error fetching forecast from API:', error);
            return [];
        }
    };

    const getLastValidMAPE = (data, mapeColumnName) => {
        for (let i = data.length - 1; i >= 0; i--) {
            const val = parseFloat(data[i][mapeColumnName]);
            if (!isNaN(val)) return val;
        }
        return 0;
    };

    const createChart = (ctx, type, labels, datasets) => {
        return new Chart(ctx, {
            type: type,
            data: { labels: labels, datasets: datasets },
            options: {
                responsive: true,
                plugins: { legend: { position: 'top' } },
                scales: {
                    x: { grid: { display: false }, ticks: { maxTicksLimit: 10 } },
                    y: { beginAtZero: true }
                },
                elements: {
                    point: { radius: 0 },
                    line: { tension: 0.2 }
                }
            }
        });
    };

    const updateCharts = (dataSubset) => {
        const labels = dataSubset.map(item => item['Day/Date']);
        const actual = dataSubset.map(item => item['Turnover'] || 0);
        const sarima = dataSubset.map(item => item['SARIMA_Prediction'] || 0);
        const sarimax = dataSubset.map(item => item['SARIMAX_Prediction'] || 0);

        const sarimaMape = getLastValidMAPE(dataSubset, 'SARIMA_MAPE').toFixed(2);
        const sarimaxMape = getLastValidMAPE(dataSubset, 'SARIMAX_MAPE').toFixed(2);

        document.getElementById('sarima-mape').innerText = sarimaMape;
        document.getElementById('sarimax-mape').innerText = sarimaxMape;

        if (sarimaChart) sarimaChart.destroy();
        if (sarimaxChart) sarimaxChart.destroy();
        if (mapeChart) mapeChart.destroy();

        sarimaChart = createChart(ctxSarima, 'line', labels, [
            { label: 'SARIMA Prediction', data: sarima, borderColor: '#FF5733', backgroundColor: '#FF5733', borderWidth: 3 },
            { label: 'Actual Data', data: actual, borderColor: '#023253', backgroundColor: '#023253', borderWidth: 3 }
        ]);

        sarimaxChart = createChart(ctxSarimax, 'line', labels, [
            { label: 'SARIMAX Prediction', data: sarimax, borderColor: '#16A085', backgroundColor: '#16A085', borderWidth: 3 },
            { label: 'Actual Data', data: actual, borderColor: '#023253', backgroundColor: '#023253', borderWidth: 3 }
        ]);

        mapeChart = createChart(ctxMapeComparison, 'bar', ['SARIMA', 'SARIMAX'], [
            { label: 'MAPE (%)', data: [sarimaMape, sarimaxMape], backgroundColor: ['#FF5733', '#16A085'], barPercentage: 0.4, categoryPercentage: 0.5 }
        ]);
    };

    const populateFilters = () => {
        const uniqueMonthYears = new Set();
        forecastingData.forEach(item => {
            const dateParts = item['Day/Date']?.split('/');
            if (dateParts && dateParts.length === 3) {
                uniqueMonthYears.add(`${dateParts[2]}-${dateParts[0].padStart(2, '0')}`);
            }
        });

        const sortedMonthYears = Array.from(uniqueMonthYears).sort();

        monthFilter.innerHTML = `<option value="" disabled selected>Choose a month</option>`;
        monthFilter.innerHTML += `<option value="clear">Clear</option>`;

        sortedMonthYears.forEach(ym => {
            const [year, month] = ym.split('-');
            const monthName = new Date(0, parseInt(month) - 1).toLocaleString('en-US', { month: 'long' });
            const option = document.createElement('option');
            option.value = ym;
            option.text = `${monthName} ${year}`;
            monthFilter.appendChild(option);
        });
    };

    monthFilter.addEventListener('change', () => {
        const selectedValue = monthFilter.value;
        if (selectedValue === 'clear') {
            monthFilter.selectedIndex = 0;
            updateCharts(forecastingData);
        } else {
            const filteredData = forecastingData.filter(item => {
                const [m, , y] = item['Day/Date'].split('/');
                if (!m || !y) return false;
                return `${y}-${m.padStart(2, '0')}` === selectedValue;
            });
            updateCharts(filteredData);
        }
    });

    if (refreshButton) {
        refreshButton.addEventListener('click', async () => {
            refreshButton.disabled = true;
            setRefreshStatus('Recomputing forecast, this can take up to a minute...');
            try {
                const response = await fetch(`${API_BASE_URL}/api/forecast/refresh`, { method: 'POST' });
                if (!response.ok) throw new Error(`API error: ${response.status}`);
                const report = await response.json();
                forecastingData = report.history;
                populateFilters();
                updateCharts(forecastingData);
                setRefreshStatus(`Forecast refreshed at ${new Date(report.generated_at).toLocaleString()}`);
            } catch (error) {
                console.error('Error refreshing forecast:', error);
                setRefreshStatus('Failed to refresh forecast. Check the API server.');
            } finally {
                refreshButton.disabled = false;
            }
        });
    }

    forecastingData = await fetchForecast();
    if (!forecastingData.length) {
        console.error('Forecasting data is empty.');
        return;
    }
    populateFilters();
    updateCharts(forecastingData);
});
