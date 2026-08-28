/**
 * DataForge Analytics — Dynamic Visualization Manager
 */

const ChartManager = {
    instances: {},

    destroyChart(canvasId) {
        if (this.instances[canvasId]) {
            this.instances[canvasId].destroy();
            delete this.instances[canvasId];
        }
    },

    renderQualityDimensions(canvasId, dimensions) {
        this.destroyChart(canvasId);
        const ctx = document.getElementById(canvasId)?.getContext('2d');
        if (!ctx) return;

        const labels = dimensions.map(d => d.name);
        const data = dimensions.map(d => d.score);
        const colors = data.map(score => {
            if (score >= 90) return 'rgba(16, 185, 129, 0.85)';
            if (score >= 75) return 'rgba(245, 158, 11, 0.85)';
            return 'rgba(239, 68, 68, 0.85)';
        });

        this.instances[canvasId] = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Quality Score (%)',
                    data: data,
                    backgroundColor: colors,
                    borderRadius: 6,
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            afterLabel: (ctx) => dimensions[ctx.dataIndex]?.impact_factor || ''
                        }
                    }
                },
                scales: {
                    y: {
                        min: 0,
                        max: 100,
                        grid: { color: 'rgba(255, 255, 255, 0.05)' },
                        ticks: { color: '#94a3b8' }
                    },
                    x: {
                        grid: { display: false },
                        ticks: { color: '#94a3b8', font: { weight: '600' } }
                    }
                }
            }
        });
    },

    renderBeforeAfterChart(canvasId, beforeRows, afterRows, beforeMissing, afterMissing, beforeDups, afterDups) {
        this.destroyChart(canvasId);
        const ctx = document.getElementById(canvasId)?.getContext('2d');
        if (!ctx) return;

        this.instances[canvasId] = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: ['Missing Cells', 'Duplicate Rows'],
                datasets: [
                    {
                        label: 'Before Cleaning (Raw)',
                        data: [beforeMissing, beforeDups],
                        backgroundColor: 'rgba(239, 68, 68, 0.8)',
                        borderRadius: 6
                    },
                    {
                        label: 'After Cleaning (Processed)',
                        data: [afterMissing, afterDups],
                        backgroundColor: 'rgba(16, 185, 129, 0.8)',
                        borderRadius: 6
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { labels: { color: '#f8fafc', font: { family: 'Plus Jakarta Sans' } } }
                },
                scales: {
                    y: {
                        grid: { color: 'rgba(255, 255, 255, 0.05)' },
                        ticks: { color: '#94a3b8' }
                    },
                    x: {
                        grid: { display: false },
                        ticks: { color: '#94a3b8' }
                    }
                }
            }
        });
    },

    renderTimeSeriesTrend(canvasId, trend) {
        this.destroyChart(canvasId);
        const ctx = document.getElementById(canvasId)?.getContext('2d');
        if (!ctx || !trend) return;

        this.instances[canvasId] = new Chart(ctx, {
            type: 'line',
            data: {
                labels: trend.timestamps,
                datasets: [
                    {
                        label: `Monthly ${trend.metric_column}`,
                        data: trend.values,
                        borderColor: '#06b6d4',
                        backgroundColor: 'rgba(6, 182, 212, 0.12)',
                        fill: true,
                        tension: 0.35,
                        pointRadius: 4,
                        pointHoverRadius: 6
                    },
                    {
                        label: '3-Month Moving Average',
                        data: trend.moving_average_7d,
                        borderColor: '#8b5cf6',
                        borderDash: [5, 5],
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
                    legend: { labels: { color: '#f8fafc' } }
                },
                scales: {
                    y: {
                        grid: { color: 'rgba(255, 255, 255, 0.05)' },
                        ticks: { color: '#94a3b8' }
                    },
                    x: {
                        grid: { color: 'rgba(255, 255, 255, 0.03)' },
                        ticks: { color: '#94a3b8' }
                    }
                }
            }
        });
    },

    renderCategoryBreakdown(canvasId, catDist) {
        this.destroyChart(canvasId);
        const ctx = document.getElementById(canvasId)?.getContext('2d');
        if (!ctx || !catDist) return;

        this.instances[canvasId] = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: catDist.categories,
                datasets: [{
                    label: 'Count',
                    data: catDist.counts,
                    backgroundColor: [
                        '#3b82f6', '#06b6d4', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899', '#6366f1'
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
                        grid: { color: 'rgba(255, 255, 255, 0.05)' },
                        ticks: { color: '#94a3b8' }
                    },
                    y: {
                        grid: { display: false },
                        ticks: { color: '#94a3b8', font: { weight: '600' } }
                    }
                }
            }
        });
    },

    renderHistogram(canvasId, numDist) {
        this.destroyChart(canvasId);
        const ctx = document.getElementById(canvasId)?.getContext('2d');
        if (!ctx || !numDist) return;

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
                    backgroundColor: 'rgba(59, 130, 246, 0.75)',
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
                        grid: { color: 'rgba(255, 255, 255, 0.05)' },
                        ticks: { color: '#94a3b8' }
                    },
                    x: {
                        grid: { display: false },
                        ticks: { color: '#94a3b8', maxRotation: 45 }
                    }
                }
            }
        });
    },

    renderSQLChart(canvasId, queryResult, chartType = 'bar') {
        this.destroyChart(canvasId);
        const ctx = document.getElementById(canvasId)?.getContext('2d');
        if (!ctx || !queryResult || !queryResult.data || queryResult.data.length === 0) return;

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
                        '#3b82f6', '#06b6d4', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899', '#14b8a6'
                    ] : 'rgba(59, 130, 246, 0.8)',
                    borderColor: '#3b82f6',
                    borderRadius: 6,
                    fill: type === 'line'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { labels: { color: '#f8fafc' } }
                },
                scales: (type === 'pie' || type === 'doughnut') ? {} : {
                    y: {
                        grid: { color: 'rgba(255, 255, 255, 0.05)' },
                        ticks: { color: '#94a3b8' }
                    },
                    x: {
                        grid: { display: false },
                        ticks: { color: '#94a3b8', maxRotation: 30 }
                    }
                }
            }
        });
    }
};
