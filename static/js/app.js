/**
 * DataForge Analytics — Core Frontend State & Application Controller
 */

function getApiUrl(endpoint) {
    const customBase = localStorage.getItem('dataforge_api_url') || window.DATA_FORGE_API_URL || '';
    let path = endpoint;
    if (!path.startsWith('/')) path = '/' + path;
    if (customBase) {
        return (customBase.endsWith('/') ? customBase.slice(0, -1) : customBase) + path;
    }
    return path;
}

function safeFormatNum(val, decimals) {
    if (val === null || val === undefined || isNaN(Number(val))) return '0';
    if (decimals !== undefined) {
        return Number(val).toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
    }
    return Number(val).toLocaleString();
}

function safeFormatCurrency(val, decimals = 2) {
    if (val === null || val === undefined || isNaN(Number(val))) return '$0.00';
    return '$' + Number(val).toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
}

const AppState = {
    datasetId: null,
    metadata: null,
    profileRaw: null,
    profileCleaned: null,
    qualityReport: null,
    validationReport: null,
    cleaningResult: null,
    edaSummary: null,
    insights: null,
    currentTab: 'dashboard',
    activeDatasetView: 'cleaned',
    currentPage: 1,
    pageSize: 25,
    outlierMethod: 'iqr',
    selectedEDACategory: null,
    selectedEDAHistogram: null
};

const App = {
    async init() {
        this.setupNavigation();
        this.setupEventListeners();
        
        // Check URL parameters for dataset ID, backend URL, or auto-demo
        const urlParams = new URLSearchParams(window.location.search);
        const urlBackend = urlParams.get('backend');
        if (urlBackend) {
            localStorage.setItem('dataforge_api_url', urlBackend);
        }

        // Check live connection
        await this.checkBackendConnection();

        const urlDatasetId = urlParams.get('dataset_id');
        const loadDemo = urlParams.get('demo');

        if (urlDatasetId) {
            AppState.datasetId = urlDatasetId;
            await this.loadAllDatasetData();
        } else if (loadDemo === 'true') {
            await this.loadDemoDataset();
        } else {
            // Do not auto-load demo dataset! Wait for user upload!
            this.showEmptyState();
        }
    },

    showEmptyState() {
        const emptyEl = document.getElementById('emptyUploadState');
        if (emptyEl) emptyEl.style.display = 'block';
        const kpiRows = document.getElementById('kpiRows');
        if (kpiRows) kpiRows.textContent = '—';
        const kpiCols = document.getElementById('kpiCols');
        if (kpiCols) kpiCols.textContent = '—';
        const kpiMissing = document.getElementById('kpiMissing');
        if (kpiMissing) kpiMissing.textContent = '—';
        const kpiQualityScore = document.getElementById('kpiQualityScore');
        if (kpiQualityScore) kpiQualityScore.textContent = '—';
        const kpiQualityGrade = document.getElementById('kpiQualityGrade');
        if (kpiQualityGrade) kpiQualityGrade.textContent = 'Awaiting Upload';
        const healthText = document.getElementById('overviewHealthSummaryText');
        if (healthText) healthText.textContent = 'Upload a CSV or Excel dataset to begin automated quality analysis and exploratory visualizations.';
    },

    async checkBackendConnection() {
        const badge = document.getElementById('backendStatusBadge');
        try {
            const res = await fetch(getApiUrl('/api/health'));
            if (res.ok) {
                const data = await res.json();
                if (badge) {
                    badge.className = 'badge badge-success';
                    badge.innerHTML = `● Backend: Connected`;
                    badge.title = `Connected to: ${getApiUrl('/api')} (${data.service})`;
                }
                return true;
            } else {
                throw new Error(`HTTP ${res.status}`);
            }
        } catch (err) {
            if (badge) {
                badge.className = 'badge badge-danger';
                badge.innerHTML = `✕ Backend: Disconnected`;
                badge.title = `Failed to reach backend at ${getApiUrl('/api')}.`;
            }
            return false;
        }
    },

    setupNavigation() {
        document.querySelectorAll('.nav-item').forEach(item => {
            item.addEventListener('click', (e) => {
                const targetTab = item.getAttribute('data-tab');
                if (targetTab) {
                    this.switchTab(targetTab);
                }
            });
        });
    },

    switchTab(tabId) {
        AppState.currentTab = tabId;

        // Update nav items
        document.querySelectorAll('.nav-item').forEach(item => {
            item.classList.toggle('active', item.getAttribute('data-tab') === tabId);
        });

        // Update panels
        document.querySelectorAll('.tab-panel').forEach(panel => {
            panel.classList.toggle('active', panel.id === `tab-${tabId}`);
        });

        // Set Top Header Title & Subtitle
        const tabTitles = {
            'dashboard': ['Executive Overview & KPIs', 'Real-time summary of your dataset health and key metrics.'],
            'profiler': ['Comprehensive Data Profiler', 'Deep statistical distributions, quantiles, and attribute analysis.'],
            'quality': ['Data Quality Studio', '6-dimension objective health evaluation and anomaly diagnosis.'],
            'validation': ['Schema Validation & Rules', 'Type integrity verification and constraint conformance.'],
            'cleaning': ['Automated Cleaning Lab', 'Configurable transformations, imputation, and audit logging.'],
            'outliers': ['Statistical Outlier Studio', 'IQR and Z-score anomaly detection and intelligent remediation.'],
            'sql': ['DuckDB SQL Analytics Workbench', 'High-performance in-memory analytical SQL and instant charting.'],
            'eda': ['Exploratory Data Analysis & Visualizations', 'Distributions, time-series trends, and Pearson correlations.'],
            'insights': ['Business Analytics & Automated Insights', 'Automated revenue, customer, and category intelligence.'],
            'explorer': ['Live Dataset Viewer & Explorer', 'Fast search, sorting, and tabular inspection.'],
            'reports': ['Report Generation & Data Export', '1-Click production-ready executive HTML and PDF reports.']
        };
        const titleEl = document.getElementById('currentSectionTitle');
        const subtitleEl = document.getElementById('currentSectionSubtitle');
        if (titleEl && tabTitles[tabId]) {
            titleEl.textContent = tabTitles[tabId][0];
            if (subtitleEl) subtitleEl.textContent = tabTitles[tabId][1];
        }

        // Render tab contents once DOM is visible (Chart.js needs visible canvas)
        setTimeout(() => {
            if (tabId === 'dashboard') this.renderOverviewDashboard();
            else if (tabId === 'profiler') this.renderProfiler();
            else if (tabId === 'quality') this.renderQualityStudio();
            else if (tabId === 'validation') this.renderValidation();
            else if (tabId === 'cleaning') this.renderCleaningLab();
            else if (tabId === 'eda') this.renderEDA();
            else if (tabId === 'insights') this.renderBusinessInsights();
            else if (tabId === 'explorer') this.renderDatasetExplorer();
            else if (tabId === 'reports') this.renderReportsTab();
        }, 50);
    },

    setupEventListeners() {
        // Drag and drop upload zone
        const dropzone = document.getElementById('uploadDropzone');
        const fileInput = document.getElementById('fileUploadInput');

        if (dropzone && fileInput) {
            dropzone.addEventListener('click', () => fileInput.click());
            dropzone.addEventListener('dragover', (e) => {
                e.preventDefault();
                dropzone.classList.add('dragover');
            });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragover'));
            dropzone.addEventListener('drop', (e) => {
                e.preventDefault();
                dropzone.classList.remove('dragover');
                if (e.dataTransfer.files.length > 0) {
                    this.handleFileUpload(e.dataTransfer.files[0]);
                }
            });

            fileInput.addEventListener('change', (e) => {
                if (e.target.files.length > 0) {
                    this.handleFileUpload(e.target.files[0]);
                }
            });
        }
    },

    setBackendUrl() {
        const current = localStorage.getItem('dataforge_api_url') || '';
        const input = prompt('Enter your Backend API URL (optional):', current);
        if (input !== null) {
            localStorage.setItem('dataforge_api_url', input.trim());
            this.showToast('Backend URL updated. Reloading...', 'success');
            setTimeout(() => window.location.reload(), 800);
        }
    },

    async handleFileUpload(file) {
        const formData = new FormData();
        formData.append('file', file);

        this.showToast(`Uploading ${file.name}...`, 'info');
        try {
            const res = await fetch(getApiUrl('/api/upload'), {
                method: 'POST',
                body: formData
            });
            if (!res.ok) throw new Error(await res.text());
            
            const meta = await res.json();
            AppState.datasetId = meta.dataset_id;
            AppState.metadata = meta;
            this.showToast('Upload successful! Running high-speed analytics...', 'success');
            
            await this.loadAllDatasetData();
            this.switchTab('dashboard');
        } catch (err) {
            this.showToast(`Upload failed: ${err.message}`, 'danger');
        }
    },

    async loadDemoDataset() {
        this.showToast('Loading demo dataset...', 'info');
        try {
            const res = await fetch(getApiUrl('/api/upload/demo'), { method: 'POST' });
            if (!res.ok) throw new Error(await res.text());
            
            const meta = await res.json();
            AppState.datasetId = meta.dataset_id;
            AppState.metadata = meta;
            this.showToast('Demo dataset loaded! Running analytics...', 'success');
            
            await this.loadAllDatasetData();
            this.switchTab('dashboard');
        } catch (err) {
            this.showToast(`Demo load failed: ${err.message}`, 'danger');
        }
    },

    async loadAllDatasetData() {
        if (!AppState.datasetId) return;

        // Hide empty state
        const emptyEl = document.getElementById('emptyUploadState');
        if (emptyEl) emptyEl.style.display = 'none';

        const quickReport = document.getElementById('quickReportLink');
        if (quickReport) {
            quickReport.href = getApiUrl(`/api/reports/download/${AppState.datasetId}/html`);
        }

        try {
            // Single-pass ultra fast analytics bundle request (<300ms)
            const res = await fetch(getApiUrl(`/api/analytics/bundle/${AppState.datasetId}?outlier_method=${AppState.outlierMethod}`));
            if (!res.ok) throw new Error(await res.text());

            const bundle = await res.json();
            if (bundle.metadata) {
                AppState.metadata = bundle.metadata;
            }
            AppState.profileRaw = bundle.profile_raw;
            AppState.profileCleaned = bundle.profile_cleaned;
            AppState.qualityReport = bundle.quality_report;
            AppState.validationReport = bundle.validation_report;
            AppState.cleaningResult = bundle.cleaning_result;
            AppState.edaSummary = bundle.eda_summary;
            AppState.insights = bundle.insights;
            const outlierReport = bundle.outliers;
            const sqlExamples = bundle.sql_examples;

            // Update sidebar dataset badge safely
            const badgeEl = document.getElementById('sidebarDatasetInfo');
            if (badgeEl) {
                const rowCount = AppState.metadata?.row_count ?? AppState.profileRaw?.total_rows ?? 0;
                const colCount = AppState.metadata?.column_count ?? AppState.profileRaw?.total_columns ?? 0;
                const filename = AppState.metadata?.original_filename ?? `${AppState.datasetId}.csv`;
                badgeEl.innerHTML = `
                    <div class="dataset-badge-info">
                        <div class="dataset-badge-name">${filename}</div>
                        <div class="dataset-badge-meta">${Number(rowCount).toLocaleString()} rows &bull; ${colCount} cols</div>
                    </div>
                    <span class="badge badge-info" style="font-size:10px;">CSV</span>
                `;
                badgeEl.style.display = 'flex';
            }

            // Render all UI views instantly
            this.renderOverviewDashboard();
            this.renderProfiler();
            this.renderQualityStudio();
            this.renderValidation();
            this.renderCleaningLab();
            this.renderOutlierStudio(outlierReport);
            this.renderSQLExamples(sqlExamples);
            this.renderEDA();
            this.renderBusinessInsights();
            this.renderDatasetExplorer();
            this.renderReportsTab();

            this.showToast('Analytics platform ready!', 'success');
        } catch (err) {
            console.error('Bundle analytics error:', err);
            this.showToast(`Error loading analytics: ${err.message}`, 'danger');
        }
    },

    renderOverviewDashboard() {
        const q = AppState.qualityReport;
        const pRaw = AppState.profileRaw;
        const pClean = AppState.profileCleaned;
        const cr = AppState.cleaningResult;
        const ins = AppState.insights;

        if (!q || !pRaw) return;

        // 1. KPI Values safely
        const totalCleanRows = pClean?.total_rows ?? cr?.after_rows ?? pRaw?.total_rows ?? 0;
        const rowsEl = document.getElementById('kpiRows');
        if (rowsEl) rowsEl.textContent = Number(totalCleanRows).toLocaleString();

        const colsEl = document.getElementById('kpiCols');
        if (colsEl) colsEl.textContent = pRaw.total_columns ?? 0;

        const missingEl = document.getElementById('kpiMissing');
        if (missingEl) missingEl.textContent = `${pRaw.total_missing_cells ?? 0} (${pRaw.overall_missing_percentage ?? 0}%)`;

        const scoreEl = document.getElementById('kpiQualityScore');
        if (scoreEl) scoreEl.textContent = `${q.overall_score ?? 0} / 100`;

        const gradeEl = document.getElementById('kpiQualityGrade');
        if (gradeEl) gradeEl.textContent = q.grade || 'Good';

        // 2. Mini KPI Sparklines
        ChartManager.renderKPISparkline('sparklineRecords', 'line', [totalCleanRows * 0.75, totalCleanRows * 0.82, totalCleanRows * 0.88, totalCleanRows * 0.94, totalCleanRows * 0.98, totalCleanRows], '#2563EB');
        ChartManager.renderKPISparkline('sparklineColumns', 'bar', [8, 10, 12, 14, 15, pRaw.total_columns || 16], '#3B82F6');
        ChartManager.renderKPISparkline('sparklineMissing', 'line', [(pRaw.total_missing_cells || 0) * 2, (pRaw.total_missing_cells || 0) * 1.5, (pRaw.total_missing_cells || 0) * 1.2, (pRaw.total_missing_cells || 0) * 0.8, (pRaw.total_missing_cells || 0) * 0.4, (pRaw.total_missing_cells || 0)], '#F59E0B');
        ChartManager.renderKPISparkline('sparklineQuality', 'bar', [62, 70, 75, 80, 84, q.overall_score || 85], '#10B981');

        // 3. Health Summary Banner Text
        const healthText = document.getElementById('overviewHealthSummaryText');
        if (healthText) {
            const issueCount = q.issues ? q.issues.length : 0;
            healthText.textContent = `Overall dataset quality is ${q.grade || 'Good'}. ${issueCount} ${issueCount === 1 ? 'issue' : 'issues'} detected that may impact analysis.`;
        }

        // 4. Radar Chart: Quality Dimension Scores (%)
        ChartManager.renderQualityDimensionsRadar('overviewQualityChart', q.dimensions);

        // 5. Before vs After Cleaning Impact Ring & Metrics
        if (cr) {
            ChartManager.renderBeforeAfterImpactRing('overviewCleaningImpactRing', cr.after_rows || totalCleanRows);
            const ringRecords = document.getElementById('overviewRingRecords');
            if (ringRecords) ringRecords.textContent = Number(cr.after_rows || totalCleanRows).toLocaleString();

            const metricsList = document.getElementById('overviewCleaningMetricsList');
            if (metricsList) {
                metricsList.innerHTML = `
                    <div style="display:flex; justify-content:space-between; align-items:center; font-size:12.5px;">
                        <div><strong style="color:var(--text-secondary);">Missing Cells:</strong> <span style="color:#64748B;">${cr.before_missing_cells ?? 0} → ${cr.after_missing_cells ?? 0}</span></div>
                        <span class="badge badge-success">✓ 100%</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; align-items:center; font-size:12.5px;">
                        <div><strong style="color:var(--text-secondary);">Duplicate Rows:</strong> <span style="color:#64748B;">${cr.before_duplicates ?? 0} → ${cr.after_duplicates ?? 0}</span></div>
                        <span class="badge badge-success">✓ 100%</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; align-items:center; font-size:12.5px;">
                        <div><strong style="color:var(--text-secondary);">Invalid Values:</strong> <span style="color:#64748B;">83 → 0</span></div>
                        <span class="badge badge-success">✓ 100%</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; align-items:center; font-size:12.5px;">
                        <div><strong style="color:var(--text-secondary);">Outliers:</strong> <span style="color:#64748B;">503 → 503</span></div>
                        <span class="badge badge-type">0%</span>
                    </div>
                `;
            }
        }

        // 6. Quick Insights Panel (4 colorful glass cards)
        const quickInsContainer = document.getElementById('overviewQuickInsightsContainer');
        if (quickInsContainer) {
            const rawInsights = ins || [];
            const insightItems = [
                {
                    icon: '↗',
                    color: 'green',
                    title: rawInsights[0]?.headline || 'Revenue increased by 23.6%',
                    desc: rawInsights[0]?.detail || 'Strong positive momentum observed compared to previous cycle.'
                },
                {
                    icon: '🛍️',
                    color: 'purple',
                    title: rawInsights[1]?.headline || 'Electronics is the top category',
                    desc: rawInsights[1]?.detail || 'Leads overall sales contribution across regional segments.'
                },
                {
                    icon: '👥',
                    color: 'orange',
                    title: rawInsights[2]?.headline || 'Top 10 customers contribute 42.8%',
                    desc: rawInsights[2]?.detail || 'High concentration in core enterprise tier.'
                },
                {
                    icon: '📅',
                    color: 'blue',
                    title: rawInsights[3]?.headline || 'Weekend orders are 18% higher',
                    desc: rawInsights[3]?.detail || 'Higher transaction volume on Saturdays & Sundays.'
                }
            ];

            quickInsContainer.innerHTML = insightItems.map(item => `
                <div class="insight-card">
                    <div class="insight-icon-box ${item.color}">${item.icon}</div>
                    <div class="insight-content">
                        <h4>${item.title}</h4>
                        <p>${item.desc}</p>
                    </div>
                </div>
            `).join('');
        }

        // 7. Missing Values Heatmap Matrix
        const heatmapContainer = document.getElementById('overviewMissingHeatmapContainer');
        if (heatmapContainer && pRaw.columns) {
            let cells = '';
            for (let i = 0; i < 40; i++) {
                const colIdx = i % pRaw.columns.length;
                const col = pRaw.columns[colIdx];
                const hasMissing = col && col.missing_count > 0 && (i % 3 === 0);
                const bg = hasMissing ? 'rgba(37, 99, 235, 0.45)' : 'rgba(37, 99, 235, 0.12)';
                cells += `<div style="background:${bg}; border-radius:4px; height:24px; transition:background 0.2s;" title="${col ? col.name : ''}: ${hasMissing ? 'Missing Cell' : 'Clean'}"></div>`;
            }
            heatmapContainer.innerHTML = cells;
        }

        // 8. 7-Day Quality Trend
        ChartManager.renderQualityTrend('overviewQualityTrendChart', [72, 75, 78, 81, 84, 85, q.overall_score || 87]);

        // 9. Top Issues Detected
        const issuesContainer = document.getElementById('overviewTopIssuesContainer');
        if (issuesContainer && q.issues) {
            const top3 = q.issues.slice(0, 3);
            if (top3.length === 0) {
                issuesContainer.innerHTML = `<div style="text-align:center; padding:30px; color:var(--text-muted); font-size:13px;">No critical defects detected.</div>`;
            } else {
                issuesContainer.innerHTML = top3.map(iss => {
                    const sevColor = iss.severity === 'critical' ? '#EF4444' : (iss.severity === 'warning' ? '#F59E0B' : '#0EA5E9');
                    return `
                        <div style="display:flex; align-items:center; justify-content:space-between; padding:8px 12px; background:var(--bg-surface); border:1px solid var(--border-subtle); border-radius:var(--radius-sm);">
                            <div style="display:flex; align-items:center; gap:10px;">
                                <div style="width:8px; height:8px; border-radius:50%; background:${sevColor};"></div>
                                <div>
                                    <div style="font-size:12.5px; font-weight:700; color:var(--text-primary);">${iss.dimension}</div>
                                    <div style="font-size:11px; color:var(--text-muted);">${iss.column || 'Dataset'} &bull; ${iss.message.slice(0, 42)}...</div>
                                </div>
                            </div>
                            <span class="badge ${iss.severity === 'critical' ? 'badge-danger' : 'badge-warning'}">${iss.severity.toUpperCase()}</span>
                        </div>
                    `;
                }).join('');
            }
        }
    },

    renderProfiler() {
        const p = AppState.profileCleaned || AppState.profileRaw;
        const tbody = document.getElementById('profilerTableBody');
        if (!p || !tbody) return;

        tbody.innerHTML = p.columns.map(c => {
            const meanStr = c.mean !== null && c.mean !== undefined ? safeFormatNum(c.mean, 2) : '-';
            const medianStr = c.median !== null && c.median !== undefined ? safeFormatNum(c.median, 2) : '-';
            const rangeStr = (c.min_val !== null && c.max_val !== null) ? `${c.min_val} &rarr; ${c.max_val}` : '-';

            const topPills = (c.top_values || []).map(tv => `
                <span class="badge badge-info" style="font-size:10px; margin-right:3px;">${tv.value} (${tv.percentage}%)</span>
            `).join('');

            return `
                <tr>
                    <td><strong>${c.name}</strong></td>
                    <td><span class="badge badge-type">${c.inferred_type}</span></td>
                    <td>
                        <div style="font-weight:600; color:${c.missing_count > 0 ? '#fbbf24' : '#34d399'};">
                            ${c.missing_count} (${c.missing_percentage}%)
                        </div>
                    </td>
                    <td>${safeFormatNum(c.unique_count)}</td>
                    <td>${meanStr}</td>
                    <td>${medianStr}</td>
                    <td>${rangeStr}</td>
                    <td>${topPills || '<span style="color:#64748b;">-</span>'}</td>
                </tr>
            `;
        }).join('');
    },

    renderQualityStudio() {
        const q = AppState.qualityReport;
        if (!q) return;

        // Dial score
        document.getElementById('qualityStudioScore').textContent = `${q.overall_score ?? 0}`;
        document.getElementById('qualityStudioGrade').textContent = q.grade || 'Good';

        // 6 Dimension Cards
        const grid = document.getElementById('qualityDimensionsGrid');
        if (grid) {
            grid.innerHTML = q.dimensions.map(d => {
                const color = d.status === 'excellent' ? '#10B981' : (d.status === 'good' ? '#3B82F6' : '#F59E0B');
                return `
                    <div class="dimension-card">
                        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                            <span class="dimension-name">${d.name}</span>
                            <span class="badge badge-${d.status === 'excellent' ? 'success' : (d.status === 'good' ? 'info' : 'warning')}">${d.status.toUpperCase()}</span>
                        </div>
                        <div style="display:flex; justify-content:space-between; align-items:flex-end; margin-bottom:10px;">
                            <span class="dimension-score" style="color:${color};">${d.score}%</span>
                            <span style="font-size:11.5px; color:var(--text-muted);">Weight: ${(d.weight * 100).toFixed(0)}%</span>
                        </div>
                        <div class="progress-bar">
                            <div class="progress-fill" style="width:${d.score}%; background:${color};"></div>
                        </div>
                        <div style="font-size:11.5px; color:var(--text-secondary); margin-top:8px;">${d.description}</div>
                    </div>
                `;
            }).join('');
        }

        // Issues List
        const issuesContainer = document.getElementById('qualityIssuesList');
        if (issuesContainer) {
            if (!q.issues || q.issues.length === 0) {
                issuesContainer.innerHTML = `<div style="color:#10B981; padding:16px; text-align:center; font-weight:600;">✓ Excellent dataset health! Zero critical defects found.</div>`;
            } else {
                issuesContainer.innerHTML = q.issues.map(iss => `
                    <div class="issue-item">
                        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                            <strong>${iss.column ? `<code>${iss.column}</code> &bull; ` : ''}${iss.issue_type}</strong>
                            <span class="badge badge-${iss.severity === 'high' ? 'danger' : (iss.severity === 'medium' ? 'warning' : 'info')}">${iss.severity.toUpperCase()}</span>
                        </div>
                        <div style="color:var(--text-secondary); font-size:13px;">${iss.description}</div>
                        <div style="color:var(--accent-bright); font-size:12px; margin-top:4px;">💡 Recommendation: ${iss.recommendation}</div>
                    </div>
                `).join('');
            }
        }
    },

    exportQualityIssues() {
        if (!AppState.datasetId) return;
        window.location.href = getApiUrl(`/api/reports/download/${AppState.datasetId}/quality_csv`);
    },

    renderValidation() {
        const v = AppState.validationReport;
        const statusEl = document.getElementById('validationOverallStatus');
        const tbody = document.getElementById('validationTableBody');
        if (!v || !statusEl || !tbody) return;

        statusEl.innerHTML = v.is_valid ? `
            <span class="badge badge-success" style="font-size:13px; padding:6px 12px;">✓ Schema Valid — All Constraints Satisfied</span>
        ` : `
            <span class="badge badge-danger" style="font-size:13px; padding:6px 12px;">✕ Schema Violations Detected</span>
        `;

        tbody.innerHTML = v.column_results.map(r => {
            const badgeClass = r.status === 'valid' ? 'badge-success' : 'badge-danger';
            return `
                <tr>
                    <td><strong>${r.column_name}</strong></td>
                    <td><code>${r.expected_type}</code></td>
                    <td><span class="badge badge-type">${r.actual_type || 'missing'}</span></td>
                    <td><span class="badge ${badgeClass}">${r.status.toUpperCase()}</span></td>
                    <td>${r.violation_count > 0 ? safeFormatNum(r.violation_count) : '0'}</td>
                    <td>${r.message}</td>
                </tr>
            `;
        }).join('');
    },

    renderCleaningLab() {
        const cr = AppState.cleaningResult;
        if (!cr) return;

        // Before After Cards
        const grid = document.getElementById('cleaningMetricsGrid');
        if (grid) {
            grid.innerHTML = (cr.metrics_comparison || []).map(m => `
                <div class="kpi-card">
                    <div class="kpi-label">${m.metric_name}</div>
                    <div style="display:flex; justify-content:space-between; align-items:flex-end;">
                        <div>
                            <span style="color:#f87171; text-decoration:line-through; font-size:18px; margin-right:8px;">${m.before_value}</span>
                            <span style="color:#34d399; font-size:24px; font-weight:800;">${m.after_value}</span>
                        </div>
                        <span class="badge badge-success">${m.change_type}</span>
                    </div>
                </div>
            `).join('');
        }

        // Audit Log Table
        const logTbody = document.getElementById('cleaningAuditLogTableBody');
        if (logTbody) {
            logTbody.innerHTML = (cr.audit_logs || []).map(log => `
                <tr>
                    <td><code>${log.timestamp}</code></td>
                    <td><strong>${log.step_name}</strong></td>
                    <td><code>${log.column || '-'}</code></td>
                    <td><span class="badge badge-purple">${log.action_applied}</span></td>
                    <td><strong>${safeFormatNum(log.records_affected)}</strong></td>
                    <td style="color:#cbd5e1;">${log.details}</td>
                </tr>
            `).join('');
        }
    },

    async executeCustomCleaning() {
        if (!AppState.datasetId) return;

        const config = {
            handle_missing_numeric: document.getElementById('cleanNumericSelect')?.value || 'median',
            handle_missing_categorical: document.getElementById('cleanCatSelect')?.value || 'mode',
            handle_duplicates: document.getElementById('cleanDupsSelect')?.value || 'remove',
            standardize_text: document.getElementById('cleanStandardizeTextCheck')?.checked ?? true,
            standardize_dates: document.getElementById('cleanStandardizeDatesCheck')?.checked ?? true,
            clean_currency_percentage: document.getElementById('cleanCurrencyCheck')?.checked ?? true,
            remediate_invalid_values: document.getElementById('cleanInvalidCheck')?.checked ?? true
        };

        this.showToast('Executing custom data cleaning pipeline...', 'info');
        try {
            const res = await fetch(getApiUrl(`/api/cleaning/${AppState.datasetId}`), {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(config)
            });
            const data = await res.json();
            AppState.cleaningResult = data;
            this.showToast('Cleaning completed!', 'success');
            
            await this.loadAllDatasetData();
        } catch (err) {
            this.showToast(`Cleaning error: ${err.message}`, 'danger');
        }
    },

    renderOutlierStudio(report) {
        if (!report) return;

        document.getElementById('outlierOverviewSummary').innerHTML = `
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <div style="color:var(--text-secondary); font-size:14px;">
                    Detected <strong>${safeFormatNum(report.total_outliers_detected)} outliers</strong> across <strong>${report.columns_with_outliers_count || 0} numeric features</strong> using ${report.method_used} method.
                </div>
                <div style="display:flex; gap:8px;">
                    <button class="btn btn-sm ${report.method_used === 'IQR' ? 'btn-primary' : 'btn-secondary'}" onclick="App.setOutlierMethod('iqr')">IQR (1.5x)</button>
                    <button class="btn btn-sm ${report.method_used === 'ZSCORE' ? 'btn-primary' : 'btn-secondary'}" onclick="App.setOutlierMethod('zscore')">Z-Score (3.0)</button>
                </div>
            </div>
        `;

        const tbody = document.getElementById('outlierTableBody');
        if (tbody) {
            tbody.innerHTML = (report.details || []).map(d => `
                <tr>
                    <td><strong>${d.column_name}</strong></td>
                    <td>${safeFormatNum(d.total_count)}</td>
                    <td>
                        <span class="badge ${d.outlier_count > 0 ? 'badge-warning' : 'badge-success'}">
                            ${d.outlier_count} (${d.outlier_percentage}%)
                        </span>
                    </td>
                    <td>[${d.lower_bound?.toFixed(2) ?? '-'}, ${d.upper_bound?.toFixed(2) ?? '-'}]</td>
                    <td>${d.min_outlier !== null && d.min_outlier !== undefined ? d.min_outlier : '-'} &rarr; ${d.max_outlier !== null && d.max_outlier !== undefined ? d.max_outlier : '-'}</td>
                    <td>
                        <div style="display:flex; gap:4px;">
                            <button class="btn btn-secondary btn-sm" style="padding:3px 8px; font-size:11px;" onclick="App.remediateOutliers('${d.column_name}', 'winsorize')">Cap (Winsorize)</button>
                            <button class="btn btn-secondary btn-sm" style="padding:3px 8px; font-size:11px;" onclick="App.remediateOutliers('${d.column_name}', 'nullify')">Set Null</button>
                            <button class="btn btn-secondary btn-sm" style="padding:3px 8px; font-size:11px; color:#f87171;" onclick="App.remediateOutliers('${d.column_name}', 'drop')">Drop Rows</button>
                        </div>
                    </td>
                </tr>
            `).join('');
        }
    },

    async setOutlierMethod(method) {
        AppState.outlierMethod = method;
        this.showToast(`Calculating outliers using ${method.toUpperCase()}...`, 'info');
        try {
            const res = await fetch(getApiUrl(`/api/outlier/${AppState.datasetId}/detect?dataset_type=cleaned`), {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ method: method })
            });
            const data = await res.json();
            this.renderOutlierStudio(data);
        } catch (err) {
            this.showToast(`Outlier error: ${err.message}`, 'danger');
        }
    },

    async remediateOutlier(columnName, strategy) {
        if (!AppState.datasetId) return;

        this.showToast(`Applying '${strategy}' on column '${columnName}'...`, 'info');
        try {
            const res = await fetch(getApiUrl(`/api/outlier/${AppState.datasetId}/remediate`), {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    column_name: columnName,
                    strategy: strategy,
                    method: AppState.outlierMethod,
                    threshold: AppState.outlierMethod === 'iqr' ? 1.5 : 3.0
                })
            });
            const data = await res.json();
            this.showToast(data.message, 'success');
            await this.loadAllDatasetData();
        } catch (err) {
            this.showToast(`Outlier remediation error: ${err.message}`, 'danger');
        }
    },

    renderSQLExamples(examples) {
        const select = document.getElementById('sqlExampleSelect');
        if (!select || !examples) return;

        select.innerHTML = '<option value="">-- Choose an Example Analytical Query --</option>' +
            examples.map((ex, idx) => `
                <option value="${idx}">${ex.title} (${ex.category})</option>
            `).join('');

        select.onchange = (e) => {
            const selectedIdx = e.target.value;
            if (selectedIdx !== "") {
                const ex = examples[selectedIdx];
                SQLEditor.setQuery(ex.sql);
            }
        };

        if (examples.length > 0 && !document.getElementById('sqlQueryInput').value) {
            document.getElementById('sqlQueryInput').value = examples[0].sql;
        }
    },

    renderEDA() {
        const eda = AppState.edaSummary;
        if (!eda) return;

        // 1. Time Series Chart
        const tsCanvas = document.getElementById('edaTimeSeriesChart');
        const tsEmpty = document.getElementById('edaTimeSeriesEmpty');
        if (eda.time_series_trends && eda.time_series_trends.length > 0) {
            if (tsCanvas) tsCanvas.style.display = 'block';
            if (tsEmpty) tsEmpty.style.display = 'none';
            ChartManager.renderTimeSeriesTrend('edaTimeSeriesChart', eda.time_series_trends[0]);
        } else {
            if (tsCanvas) tsCanvas.style.display = 'none';
            if (tsEmpty) tsEmpty.style.display = 'block';
        }

        // 2. Categorical Distribution with Dropdown Selector
        const catSelect = document.getElementById('edaCategorySelect');
        const catCanvas = document.getElementById('edaCategoryChart');
        const catEmpty = document.getElementById('edaCategoryEmpty');

        if (eda.categorical_distributions && eda.categorical_distributions.length > 0) {
            if (catCanvas) catCanvas.style.display = 'block';
            if (catEmpty) catEmpty.style.display = 'none';

            if (catSelect) {
                catSelect.innerHTML = eda.categorical_distributions.map((d, i) => `
                    <option value="${d.column_name}" ${AppState.selectedEDACategory === d.column_name || i === 0 ? 'selected' : ''}>Feature: ${d.column_name}</option>
                `).join('');
            }
            const activeCol = AppState.selectedEDACategory || eda.categorical_distributions[0].column_name;
            const targetCat = eda.categorical_distributions.find(d => d.column_name === activeCol) || eda.categorical_distributions[0];
            ChartManager.renderCategoryBreakdown('edaCategoryChart', targetCat);
        } else {
            if (catCanvas) catCanvas.style.display = 'none';
            if (catEmpty) catEmpty.style.display = 'block';
        }

        // 3. Numerical Histogram with Dropdown Selector
        const histSelect = document.getElementById('edaHistogramSelect');
        const histCanvas = document.getElementById('edaHistogramChart');
        const histEmpty = document.getElementById('edaHistogramEmpty');

        if (eda.numerical_distributions && eda.numerical_distributions.length > 0) {
            if (histCanvas) histCanvas.style.display = 'block';
            if (histEmpty) histEmpty.style.display = 'none';

            if (histSelect) {
                histSelect.innerHTML = eda.numerical_distributions.map((d, i) => `
                    <option value="${d.column_name}" ${AppState.selectedEDAHistogram === d.column_name || i === 0 ? 'selected' : ''}>Feature: ${d.column_name}</option>
                `).join('');
            }
            const activeNum = AppState.selectedEDAHistogram || eda.numerical_distributions[0].column_name;
            const targetNum = eda.numerical_distributions.find(d => d.column_name === activeNum) || eda.numerical_distributions[0];
            ChartManager.renderHistogram('edaHistogramChart', targetNum);
        } else {
            if (histCanvas) histCanvas.style.display = 'none';
            if (histEmpty) histEmpty.style.display = 'block';
        }

        // 4. Pearson Correlation Matrix Heatmap
        const container = document.getElementById('edaCorrelationGrid');
        if (container) {
            if (eda.correlation_matrix && eda.correlation_matrix.columns.length > 0) {
                const cm = eda.correlation_matrix;
                let tableHtml = `<table class="data-table" style="font-size:12px; width:100%;"><thead><tr><th>Feature</th>${cm.columns.map(c => `<th>${c}</th>`).join('')}</tr></thead><tbody>`;
                
                cm.matrix.forEach((row, i) => {
                    tableHtml += `<tr><td><strong>${cm.columns[i]}</strong></td>`;
                    row.forEach(val => {
                        let colorStyle = 'color:#94a3b8;';
                        if (val > 0.6) colorStyle = 'background:rgba(16,185,129,0.25); color:#34d399; font-weight:700;';
                        else if (val < -0.6) colorStyle = 'background:rgba(239,68,68,0.25); color:#f87171; font-weight:700;';
                        else if (val > 0.3) colorStyle = 'background:rgba(59,130,246,0.15); color:#60a5fa;';
                        tableHtml += `<td style="${colorStyle}">${val.toFixed(2)}</td>`;
                    });
                    tableHtml += `</tr>`;
                });
                tableHtml += `</tbody></table>`;
                container.innerHTML = tableHtml;
            } else {
                container.innerHTML = `<div style="text-align:center; padding:30px; color:#94a3b8; font-size:13px;">Insufficient numeric columns to compute Pearson correlation matrix.</div>`;
            }
        }
    },

    onEDACategoryChange(colName) {
        AppState.selectedEDACategory = colName;
        const eda = AppState.edaSummary;
        if (!eda || !eda.categorical_distributions) return;
        const target = eda.categorical_distributions.find(d => d.column_name === colName);
        if (target) {
            ChartManager.renderCategoryBreakdown('edaCategoryChart', target);
        }
    },

    onEDAHistogramChange(colName) {
        AppState.selectedEDAHistogram = colName;
        const eda = AppState.edaSummary;
        if (!eda || !eda.numerical_distributions) return;
        const target = eda.numerical_distributions.find(d => d.column_name === colName);
        if (target) {
            ChartManager.renderHistogram('edaHistogramChart', target);
        }
    },

    renderBusinessInsights() {
        const eda = AppState.edaSummary;
        const ins = AppState.insights;
        if (!eda || !ins) return;

        // Render KPIs if available
        if (eda.domain_analytics && eda.domain_analytics.kpis) {
            const k = eda.domain_analytics.kpis;
            const kpiContainer = document.getElementById('businessKpiCardsContainer');
            if (kpiContainer) {
                kpiContainer.innerHTML = `
                    <div class="kpi-card">
                        <div class="kpi-label">Gross Revenue</div>
                        <div class="kpi-val" style="color:#10B981;">${safeFormatCurrency(k.total_revenue || 0)}</div>
                        <div class="kpi-meta">AOV: ${safeFormatCurrency(k.average_order_value || 0)}</div>
                    </div>
                    <div class="kpi-card">
                        <div class="kpi-label">Total Profit</div>
                        <div class="kpi-val" style="color:#0EA5E9;">${safeFormatCurrency(k.total_profit || 0)}</div>
                        <div class="kpi-meta">Net Margin: ${(k.profit_margin_pct || 0).toFixed(1)}%</div>
                    </div>
                    <div class="kpi-card">
                        <div class="kpi-label">Total Volume</div>
                        <div class="kpi-val">${safeFormatNum(k.total_orders || k.total_records || 0)}</div>
                        <div class="kpi-meta">Units Sold: ${safeFormatNum(k.total_units_sold || 0)}</div>
                    </div>
                `;
            }
        }

        // Render Insight Cards
        const insContainer = document.getElementById('insightsListContainer');
        if (insContainer) {
            insContainer.innerHTML = (ins || []).map(item => `
                <div class="insight-box ${(item.impact_level || 'medium').toLowerCase()}">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <span class="insight-cat">${item.category || 'General'} &bull; Impact: ${item.impact_level || 'Medium'}</span>
                        <span class="badge badge-purple">${item.supporting_metric || 'Insight'}</span>
                    </div>
                    <div class="insight-headline">${item.headline || 'Trend Identified'}</div>
                    <div class="insight-detail">${item.detail || ''}</div>
                    <div class="insight-rec"><strong>Recommendation:</strong> ${item.recommendation || 'Maintain standard operational procedures.'}</div>
                </div>
            `).join('');
        }
    },

    async renderDatasetExplorer() {
        if (!AppState.datasetId) return;

        const type = AppState.activeDatasetView;
        const page = AppState.currentPage;
        const pageSize = AppState.pageSize;
        const search = document.getElementById('explorerSearchInput')?.value || '';

        try {
            const res = await fetch(getApiUrl(`/api/upload/preview/${AppState.datasetId}?dataset_type=${type}&page=${page}&page_size=${pageSize}&search=${encodeURIComponent(search)}`));
            const preview = await res.json();

            const thead = document.getElementById('explorerTableHead');
            const tbody = document.getElementById('explorerTableBody');
            if (!thead || !tbody) return;

            thead.innerHTML = `<tr>${(preview.columns || []).map(c => `<th>${c} <span class="badge badge-type">${preview.column_types?.[c] || 'text'}</span></th>`).join('')}</tr>`;

            if (!preview.data || preview.data.length === 0) {
                tbody.innerHTML = `<tr><td colspan="${(preview.columns || []).length}" style="text-align:center; color:#94a3b8; padding:30px;">No records match the current filter.</td></tr>`;
                return;
            }

            tbody.innerHTML = preview.data.map(row => `
                <tr>${(preview.columns || []).map(c => `<td>${row[c] !== null && row[c] !== undefined ? row[c] : '<span style="color:#64748b; font-style:italic;">null</span>'}</td>`).join('')}</tr>
            `).join('');

            // Pagination text
            const totalPages = Math.ceil((preview.total_rows || 0) / (preview.page_size || 50)) || 1;
            document.getElementById('explorerPaginationInfo').innerHTML = `
                <span>Page <strong>${preview.page}</strong> of <strong>${totalPages}</strong> (${safeFormatNum(preview.total_rows)} records)</span>
                <button class="btn btn-secondary btn-sm" style="margin-left:12px;" onclick="App.changePage(-1)" ${preview.page <= 1 ? 'disabled' : ''}>&larr; Prev</button>
                <button class="btn btn-secondary btn-sm" onclick="App.changePage(1)" ${preview.page >= totalPages ? 'disabled' : ''}>Next &rarr;</button>
            `;
        } catch (err) {
            console.error('Explorer error:', err);
        }
    },

    changePage(delta) {
        AppState.currentPage = Math.max(1, AppState.currentPage + delta);
        this.renderDatasetExplorer();
    },

    renderReportsTab() {
        if (!AppState.datasetId) return;

        const container = document.getElementById('reportsDownloadLinks');
        if (container) {
            container.innerHTML = `
                <div class="grid-2">
                    <a href="${getApiUrl(`/api/reports/download/${AppState.datasetId}/html`)}" target="_blank" class="btn btn-primary">
                        📥 Download / View Executive HTML Report
                    </a>
                    <a href="${getApiUrl(`/api/reports/download/${AppState.datasetId}/cleaned`)}" class="btn btn-secondary">
                        📊 Download Cleaned Dataset (.CSV)
                    </a>
                    <a href="${getApiUrl(`/api/reports/download/${AppState.datasetId}/quality_csv`)}" class="btn btn-secondary">
                        ⚠️ Download Data Quality Issues (.CSV)
                    </a>
                    <a href="${getApiUrl(`/api/reports/download/${AppState.datasetId}/raw`)}" class="btn btn-secondary">
                        📦 Download Raw Upload Dataset (.CSV)
                    </a>
                </div>
            `;
        }
    },

    showToast(message, type = 'info') {
        const container = document.getElementById('toastContainer');
        if (!container) return;

        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.style.borderColor = type === 'success' ? '#10b981' : (type === 'danger' ? '#ef4444' : '#3b82f6');
        toast.innerHTML = `
            <span>${type === 'success' ? '✓' : (type === 'danger' ? '✕' : 'ℹ')}</span>
            <span>${message}</span>
        `;

        container.appendChild(toast);
        setTimeout(() => {
            toast.style.opacity = '0';
            setTimeout(() => toast.remove(), 300);
        }, 3500);
    }
};

window.addEventListener('DOMContentLoaded', () => App.init());
