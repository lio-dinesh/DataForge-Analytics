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

        const queryText = document.getElementById('sqlQueryInput')?.value;
        if (!queryText || !queryText.trim()) {
            App.showToast('Please enter an SQL query.', 'warning');
            return;
        }

        const datasetType = document.getElementById('sqlDatasetTypeSelect')?.value || 'cleaned';
        const runBtn = document.getElementById('runSqlBtn');
        if (runBtn) {
            runBtn.disabled = true;
            runBtn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Running...';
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

            if (data.success) {
                document.getElementById('sqlStatusBanner').innerHTML = `
                    <div style="display:flex; justify-content:space-between; align-items:center; color:#34d399; font-size:12px; font-weight:600;">
                        <span>✓ Query executed in <strong>${data.execution_time_ms} ms</strong> &bull; ${data.row_count} rows returned</span>
                        <span>Table: <code>dataset_${datasetType}</code></span>
                    </div>
                `;
                this.renderResultsTable(data);
                if (data.suggested_chart_type && data.suggested_chart_type !== 'table') {
                    document.getElementById('sqlChartSection').style.display = 'block';
                    ChartManager.renderSQLChart('sqlResultChart', data, data.suggested_chart_type);
                } else {
                    document.getElementById('sqlChartSection').style.display = 'none';
                }
            } else {
                document.getElementById('sqlStatusBanner').innerHTML = `
                    <div style="color:#f87171; font-size:12px; font-weight:600; padding:8px 12px; background:rgba(239,68,68,0.1); border-radius:6px; border:1px solid rgba(239,68,68,0.3);">
                        ✕ SQL Error: ${data.error}
                    </div>
                `;
                document.getElementById('sqlResultsTableHead').innerHTML = '';
                document.getElementById('sqlResultsTableBody').innerHTML = '';
                document.getElementById('sqlChartSection').style.display = 'none';
            }
        } catch (err) {
            App.showToast(`Execution failed: ${err.message}`, 'danger');
        } finally {
            if (runBtn) {
                runBtn.disabled = false;
                runBtn.innerHTML = '▶ Run Query';
            }
        }
    },

    renderResultsTable(result) {
        const thead = document.getElementById('sqlResultsTableHead');
        const tbody = document.getElementById('sqlResultsTableBody');
        if (!thead || !tbody) return;

        thead.innerHTML = `<tr>${result.columns.map(c => `<th>${c} <span class="badge badge-type">${result.column_types[c] || 'text'}</span></th>`).join('')}</tr>`;

        if (!result.data || result.data.length === 0) {
            tbody.innerHTML = `<tr><td colspan="${result.columns.length}" style="text-align:center; color:#94a3b8; padding:24px;">No rows returned.</td></tr>`;
            return;
        }

        tbody.innerHTML = result.data.slice(0, 100).map(row => {
            return `<tr>${result.columns.map(c => `<td>${row[c] !== null && row[c] !== undefined ? row[c] : '<em style="color:#64748b;">null</em>'}</td>`).join('')}</tr>`;
        }).join('');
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
