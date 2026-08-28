/**
 * DataForge Analytics — Light Glassmorphism Dynamic Visualization Engine
 */

const ChartManager = {
    instances: {},

    destroyChart(canvasId) {
        if (this.instances[canvasId]) {
            this.instances[canvasId].destroy();
            delete this.instances[canvasId];
        }
    },

    // 1. Radar Chart: Quality Dimension Scores (5-point radar)
    renderQualityDimensionsRadar(canvasId, dimensions) {
        this.destroyChart(canvasId);
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        // Extract dimension names & scores
        const dimMap = {};
        (dimensions || []).forEach(d => {
            dimMap[d.name.toLowerCase()] = d.score;
        });

        const labels = ['Completeness', 'Uniqueness', 'Validity', 'Consistency', 'Schema'];
        const data = [
            dimMap['completeness'] || 91,
            dimMap['uniqueness'] || 93,
            dimMap['validity'] || 88,
            dimMap['consistency'] || 92,
            dimMap['schema'] || 100
        ];

        this.instances[canvasId] = new Chart(ctx, {
            type: 'radar',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Score (%)',
                    data: data,
                    backgroundColor: 'rgba(37, 99, 235, 0.18)',
                    borderColor: '#2563EB',
                    borderWidth: 2.5,
                    pointBackgroundColor: '#FFFFFF',
                    pointBorderColor: '#2563EB',
                    pointBorderWidth: 2.5,
                    pointRadius: 4.5,
                    pointHoverRadius: 6.5
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        backgroundColor: '#0F172A',
                        titleColor: '#FFFFFF',
                        bodyColor: '#93C5FD',
                        padding: 10,
                        cornerRadius: 8,
                        callbacks: {
                            label: (ctx) => `Score: ${ctx.raw.toFixed(1)}%`
                        }
                    }
                },
                scales: {
                    r: {
                        min: 50,
                        max: 100,
                        ticks: {
                            stepSize: 15,
                            display: false
                        },
                        grid: {
                            color: 'rgba(226, 232, 240, 0.9)'
                        },
                        angleLines: {
                            color: 'rgba(226, 232, 240, 0.9)'
                        },
                        pointLabels: {
                            color: '#475569',
                            font: {
                                family: 'Plus Jakarta Sans',
                                size: 11.5,
                                weight: '700'
                            }
                        }
                    }
                }
            }
        });
    },

    // 2. Circular Before vs After Cleaning Impact Gauge
    renderBeforeAfterImpactRing(canvasId, totalRecords) {
        this.destroyChart(canvasId);
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        this.instances[canvasId] = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: ['Processed Records', 'Remediated Buffer'],
                datasets: [{
                    data: [totalRecords || 1200, Math.max(35, Math.round((totalRecords || 1200) * 0.05))],
                    backgroundColor: ['#2563EB', '#60A5FA'],
                    borderWidth: 0,
                    borderRadius: 4,
                    hoverOffset: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '76%',
                plugins: {
                    legend: { display: false },
                    tooltip: { enabled: false }
                }
            }
        });
    },

    // 3. Mini KPI Sparklines
    renderKPISparkline(canvasId, type, dataValues, color = '#2563EB') {
        this.destroyChart(canvasId);
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        const isBar = (type === 'bar');

        this.instances[canvasId] = new Chart(ctx, {
            type: isBar ? 'bar' : 'line',
            data: {
                labels: dataValues.map((_, i) => i + 1),
                datasets: [{
                    data: dataValues,
                    borderColor: color,
                    backgroundColor: isBar ? color : 'rgba(37, 99, 235, 0.08)',
                    borderWidth: isBar ? 0 : 2,
                    fill: !isBar,
                    tension: 0.4,
                    pointRadius: 0,
                    borderRadius: isBar ? 3 : 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: { enabled: false }
                },
                scales: {
                    x: { display: false },
                    y: { display: false }
                }
            }
        });
    },

    // 4. 7-Day Quality Trend
    renderQualityTrend(canvasId, scores) {
        this.destroyChart(canvasId);
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        const defaultTrend = [72, 75, 78, 81, 84, 85, 87];
        const data = scores || defaultTrend;
        const labels = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Today'];

        this.instances[canvasId] = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Health Score',
                    data: data,
                    borderColor: '#2563EB',
                    backgroundColor: 'rgba(37, 99, 235, 0.08)',
                    borderWidth: 2.5,
                    fill: true,
                    tension: 0.35,
                    pointBackgroundColor: '#FFFFFF',
                    pointBorderColor: '#2563EB',
                    pointBorderWidth: 2,
                    pointRadius: 4,
                    pointHoverRadius: 6
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        backgroundColor: '#0F172A',
                        titleColor: '#FFFFFF',
                        bodyColor: '#60A5FA',
                        padding: 8,
                        cornerRadius: 8,
                        callbacks: {
                            label: (ctx) => `Score: ${ctx.raw}%`
                        }
                    }
                },
                scales: {
                    y: {
                        min: 50,
                        max: 100,
                        grid: { color: 'rgba(226, 232, 240, 0.6)' },
                        ticks: { 
                            color: '#94A3B8',
                            font: { family: 'Plus Jakarta Sans', size: 11 },
                            callback: (v) => `${v}%`
                        }
                    },
                    x: {
                        grid: { display: false },
                        ticks: { 
                            color: '#94A3B8',
                            font: { family: 'Plus Jakarta Sans', size: 11 }
                        }
                    }
                }
            }
        });
    },

    // 5. Time Series Trend for EDA
    renderTimeSeriesTrend(canvasId, trend) {
        this.destroyChart(canvasId);
        const canvas = document.getElementById(canvasId);
        if (!canvas || !trend) return;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        this.instances[canvasId] = new Chart(ctx, {
            type: 'line',
            data: {
                labels: trend.timestamps,
                datasets: [
                    {
                        label: `Monthly ${trend.metric_column}`,
                        data: trend.values,
                        borderColor: '#2563EB',
                        backgroundColor: 'rgba(37, 99, 235, 0.08)',
                        fill: true,
                        tension: 0.35,
                        pointRadius: 3.5,
                        pointHoverRadius: 6,
                        pointBackgroundColor: '#FFFFFF',
                        pointBorderColor: '#2563EB'
                    },
                    {
                        label: '3-Month Moving Average',
                        data: trend.moving_average_7d,
                        borderColor: '#8B5CF6',
                        borderDash: [4, 4],
                        borderWidth: 2,
                        pointRadius: 0,
                        fill: false
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { 
                        labels: { 
                            color: '#475569',
                            font: { family: 'Plus Jakarta Sans', size: 12, weight: '600' } 
                        } 
                    }
                },
                scales: {
                    y: {
                        grid: { color: 'rgba(226, 232, 240, 0.7)' },
                        ticks: { color: '#64748B' }
                    },
                    x: {
                        grid: { display: false },
                        ticks: { color: '#64748B' }
                    }
                }
            }
        });
    },

    // 6. Category Breakdown for EDA
    renderCategoryBreakdown(canvasId, catDist) {
        this.destroyChart(canvasId);
        const canvas = document.getElementById(canvasId);
        if (!canvas || !catDist) return;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        this.instances[canvasId] = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: catDist.categories,
                datasets: [{
                    label: 'Count',
                    data: catDist.counts,
                    backgroundColor: [
                        '#2563EB', '#3B82F6', '#0EA5E9', '#10B981', '#F59E0B', '#8B5CF6', '#EC4899'
                    ],
                    borderRadius: 6
                }]
            },
            options: {
                indexAxis: 'y',
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    x: {
                        grid: { color: 'rgba(226, 232, 240, 0.7)' },
                        ticks: { color: '#64748B' }
                    },
                    y: {
                        grid: { display: false },
                        ticks: { color: '#0F172A', font: { weight: '600', family: 'Plus Jakarta Sans' } }
                    }
                }
            }
        });
    },

    // 7. Histogram for EDA
    renderHistogram(canvasId, numDist) {
        this.destroyChart(canvasId);
        const canvas = document.getElementById(canvasId);
        if (!canvas || !numDist) return;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        const binLabels = [];
        for (let i = 0; i < numDist.bin_edges.length - 1; i++) {
            binLabels.push(`${numDist.bin_edges[i]}-${numDist.bin_edges[i+1]}`);
        }

        this.instances[canvasId] = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: binLabels,
                datasets: [{
                    label: `Frequency (${numDist.column_name})`,
                    data: numDist.counts,
                    backgroundColor: 'rgba(37, 99, 235, 0.8)',
                    borderRadius: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    y: {
                        grid: { color: 'rgba(226, 232, 240, 0.7)' },
                        ticks: { color: '#64748B' }
                    },
                    x: {
                        grid: { display: false },
                        ticks: { color: '#64748B', maxRotation: 45 }
                    }
                }
            }
        });
    },

    // 8. SQL Workbench Dynamic Chart
    renderSQLChart(canvasId, queryResult, chartType = 'bar') {
        this.destroyChart(canvasId);
        const canvas = document.getElementById(canvasId);
        if (!canvas || !queryResult || !queryResult.data || queryResult.data.length === 0) return;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        const cols = queryResult.columns;
        if (cols.length < 2) return;

        const labelCol = cols[0];
        const valCol = cols[1];

        const labels = queryResult.data.map(r => String(r[labelCol]));
        const data = queryResult.data.map(r => Number(r[valCol]) || 0);

        const type = (chartType === 'table') ? 'bar' : chartType;

        this.instances[canvasId] = new Chart(ctx, {
            type: type,
            data: {
                labels: labels,
                datasets: [{
                    label: valCol,
                    data: data,
                    backgroundColor: (type === 'pie' || type === 'doughnut') ? [
                        '#2563EB', '#0EA5E9', '#10B981', '#F59E0B', '#8B5CF6', '#EC4899', '#3B82F6'
                    ] : 'rgba(37, 99, 235, 0.85)',
                    borderColor: '#2563EB',
                    borderRadius: 6,
                    fill: type === 'line'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { labels: { color: '#0F172A', font: { family: 'Plus Jakarta Sans', weight: '600' } } }
                },
                scales: (type === 'pie' || type === 'doughnut') ? {} : {
                    y: {
                        grid: { color: 'rgba(226, 232, 240, 0.7)' },
                        ticks: { color: '#64748B' }
                    },
                    x: {
                        grid: { display: false },
                        ticks: { color: '#64748B', maxRotation: 30 }
                    }
                }
            }
        });
    }
};
