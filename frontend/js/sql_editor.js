/**
 * DataForge Analytics — SQL Workbench Manager
 */

const SQLEditor = {
    currentResult: null,

    async runQuery() {
        if (!AppState.datasetId) {
            App.showToast('Please upload or load a dataset first.', 'warning');
            return;
        }

        const queryInput = document.getElementById('sqlQueryInput');
        const queryText = queryInput ? queryInput.value : '';
        if (!queryText || !queryText.trim()) {
            App.showToast('Please enter an SQL query.', 'warning');
            return;
        }

        const datasetTypeSelect = document.getElementById('sqlDatasetTypeSelect');
        const datasetType = datasetTypeSelect ? datasetTypeSelect.value : 'cleaned';
        
        const runBtn = document.getElementById('runSqlBtn');
        if (runBtn) {
            runBtn.disabled = true;
            runBtn.innerHTML = '⏳ Running...';
        }

        try {
            const url = typeof getApiUrl === 'function' ? getApiUrl(`/api/sql/${AppState.datasetId}/execute`) : `/api/sql/${AppState.datasetId}/execute`;
            const res = await fetch(url, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query: queryText, dataset_type: datasetType, limit: 500 })
            });
            const data = await res.json();
            this.currentResult = data;

            const headerEl = document.getElementById('sqlResultHeader');

            if (data.success) {
                if (headerEl) {
                    headerEl.innerHTML = `
                        <div style="display:flex; justify-content:space-between; align-items:center; width:100%;">
                            <span>Query Results <span style="font-weight:normal; font-size:12px; color:var(--accent-bright); margin-left:8px;">✓ Executed in ${data.execution_time_ms} ms &bull; ${data.row_count} rows returned</span></span>
                        </div>
                    `;
                }

                this.renderResultsTable(data);

                if (data.suggested_chart_type && data.suggested_chart_type !== 'table') {
                    this.setVisualView(data.suggested_chart_type);
                } else {
                    this.setVisualView('table');
                }
            } else {
                if (headerEl) {
                    headerEl.innerHTML = `
                        <div style="color:var(--accent-danger); font-size:12px; font-weight:600;">
                            ✕ SQL Execution Error: ${data.error}
                        </div>
                    `;
                }
                const thead = document.getElementById('sqlTableHead');
                const tbody = document.getElementById('sqlTableBody');
                if (thead) thead.innerHTML = '';
                if (tbody) tbody.innerHTML = `<tr><td style="color:var(--accent-danger); padding:16px;">Error: ${data.error}</td></tr>`;
                this.setVisualView('table');
            }
        } catch (err) {
            App.showToast(`Execution failed: ${err.message}`, 'danger');
        } finally {
            if (runBtn) {
                runBtn.disabled = false;
                runBtn.innerHTML = '▶ Run Query (Ctrl+Enter)';
            }
        }
    },

    executeQuery() {
        return this.runQuery();
    },

    renderResultsTable(result) {
        const thead = document.getElementById('sqlTableHead');
        const tbody = document.getElementById('sqlTableBody');
        if (!thead || !tbody) return;

        if (!result.columns || result.columns.length === 0) {
            thead.innerHTML = '';
            tbody.innerHTML = '<tr><td style="text-align:center; color:var(--text-muted); padding:24px;">No columns returned.</td></tr>';
            return;
        }

        thead.innerHTML = `<tr>${result.columns.map(c => `<th>${c} <span class="badge badge-type" style="font-size:10px; opacity:0.8;">${(result.column_types && result.column_types[c]) || 'text'}</span></th>`).join('')}</tr>`;

        if (!result.data || result.data.length === 0) {
            tbody.innerHTML = `<tr><td colspan="${result.columns.length}" style="text-align:center; color:var(--text-muted); padding:24px;">No rows returned.</td></tr>`;
            return;
        }

        tbody.innerHTML = result.data.slice(0, 100).map(row => {
            return `<tr>${result.columns.map(c => `<td>${row[c] !== null && row[c] !== undefined ? row[c] : '<em style="color:var(--text-dim);">null</em>'}</td>`).join('')}</tr>`;
        }).join('');
    },

    setVisualView(viewType) {
        const tableContainer = document.getElementById('sqlTableViewContainer');
        const chartContainer = document.getElementById('sqlChartViewContainer');

        if (viewType === 'table') {
            if (tableContainer) tableContainer.style.display = 'block';
            if (chartContainer) chartContainer.style.display = 'none';
        } else {
            if (tableContainer) tableContainer.style.display = 'none';
            if (chartContainer) {
                chartContainer.style.display = 'block';
                if (this.currentResult && typeof ChartManager !== 'undefined' && ChartManager.renderSQLChart) {
                    ChartManager.renderSQLChart('sqlResultChartCanvas', this.currentResult, viewType);
                }
            }
        }
    },

    setQuery(queryText) {
        const input = document.getElementById('sqlQueryInput');
        if (input) {
            input.value = queryText;
            this.runQuery();
        }
    },

    exportResultsCSV() {
        if (!this.currentResult || !this.currentResult.data || this.currentResult.data.length === 0) {
            App.showToast('No query results to export.', 'warning');
            return;
        }

        const cols = this.currentResult.columns;
        const rows = this.currentResult.data;

        let csvContent = "data:text/csv;charset=utf-8," + cols.join(",") + "\n";
        rows.forEach(r => {
            const line = cols.map(c => {
                let val = r[c] === null || r[c] === undefined ? "" : String(r[c]);
                if (val.includes(",") || val.includes("\"") || val.includes("\n")) {
                    val = `"${val.replace(/"/g, '""')}"`;
                }
                return val;
            }).join(",");
            csvContent += line + "\n";
        });

        const encodedUri = encodeURI(csvContent);
        const link = document.createElement("a");
        link.setAttribute("href", encodedUri);
        link.setAttribute("download", `sql_export_${Date.now()}.csv`);
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    }
};

document.addEventListener('DOMContentLoaded', () => {
    const input = document.getElementById('sqlQueryInput');
    if (input) {
        input.addEventListener('keydown', (e) => {
            if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
                e.preventDefault();
                SQLEditor.runQuery();
            }
        });
    }
});
