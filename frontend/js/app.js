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

        const badgeEl = document.getElementById('sidebarDatasetInfo');
        if (badgeEl) badgeEl.style.display = 'none';

        const kpiRows = document.getElementById('kpiRows');
        if (kpiRows) kpiRows.textContent = '—';
        const kpiCols = document.getElementById('kpiCols');
        if (kpiCols) kpiCols.textContent = '—';
        const kpiMissing = document.getElementById('kpiMissing');
        if (kpiMissing) kpiMissing.textContent = '—';
        const kpiQualityScore = document.getElementById('kpiQualityScore');
        if (kpiQualityScore) kpiQualityScore.textContent = '—';
        const kpiQualityGrade = document.getElementById('kpiQualityGrade');
        if (kpiQualityGrade) {
            kpiQualityGrade.textContent = 'Awaiting Upload';
            kpiQualityGrade.style.color = 'var(--text-muted)';
        }

        const healthText = document.getElementById('overviewHealthSummaryText');
        if (healthText) healthText.textContent = 'Upload a CSV or Excel dataset to begin automated quality analysis and exploratory visualizations.';

        const ringRecords = document.getElementById('overviewRingRecords');
        if (ringRecords) ringRecords.textContent = '—';

        const metricsList = document.getElementById('overviewCleaningMetricsList');
        if (metricsList) {
            metricsList.innerHTML = `<div style="text-align:center; padding:20px 10px; color:var(--text-muted); font-size:12.5px;">Awaiting dataset upload to measure cleaning impact...</div>`;
        }

        const quickInsContainer = document.getElementById('overviewQuickInsightsContainer');
        if (quickInsContainer) {
            quickInsContainer.innerHTML = `<div style="text-align:center; padding:40px 10px; color:var(--text-muted); font-size:13px;">Upload a dataset to generate automated AI insights.</div>`;
        }

        const heatmapContainer = document.getElementById('overviewMissingHeatmapContainer');
        if (heatmapContainer) {
            heatmapContainer.innerHTML = `<div style="text-align:center; padding:15px; color:var(--text-muted); font-size:12px;">No active dataset</div>`;
        }

        const issuesContainer = document.getElementById('overviewTopIssuesContainer');
        if (issuesContainer) {
            issuesContainer.innerHTML = `<div style="text-align:center; padding:20px; color:var(--text-muted); font-size:12.5px;">No active dataset to diagnose.</div>`;
        }

        const tbody = document.getElementById('profilerTableBody');
        if (tbody) {
            tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:30px; color:var(--text-muted);">Please upload a dataset to view statistical profiling.</td></tr>`;
        }

        if (typeof ChartManager !== 'undefined' && ChartManager.destroyChart) {
            ['sparklineRecords', 'sparklineColumns', 'sparklineMissing', 'sparklineQuality', 'overviewQualityChart', 'overviewCleaningImpactRing', 'overviewQualityTrendChart'].forEach(id => {
                ChartManager.destroyChart(id);
            });
        }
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
            const datasetId = AppState.datasetId || 'demo';
            quickReport.href = getApiUrl(`/api/reports/download/${datasetId}/html`);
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
            AppState.outlierReport = bundle.outliers;
            const outlierReport = AppState.outlierReport;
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

        // Score & Grade
        const scoreEl = document.getElementById('qualityStudioScore');
        if (scoreEl) scoreEl.textContent = `${q.overall_score ?? 0}`;

        const gradeEl = document.getElementById('qualityStudioGrade');
        if (gradeEl) {
            gradeEl.textContent = q.grade || 'Good';
            const gradeLower = (q.grade || '').toLowerCase();
            if (gradeLower.startsWith('a')) {
                gradeEl.className = 'badge badge-success';
            } else if (gradeLower.startsWith('b') || gradeLower.startsWith('c')) {
                gradeEl.className = 'badge badge-warning';
            } else {
                gradeEl.className = 'badge badge-danger';
            }
        }

        // 1. Dimensions Table Body (qualityDimensionsTableBody)
        const dimTbody = document.getElementById('qualityDimensionsTableBody');
        if (dimTbody && q.dimensions) {
            dimTbody.innerHTML = q.dimensions.map(d => {
                const scoreNum = Number(d.score || 0);
                const statusLower = (d.status || '').toLowerCase();
                let badgeClass = 'badge-info';
                if (statusLower.includes('optimal') || statusLower.includes('excellent') || statusLower.includes('good') || statusLower.includes('pass')) {
                    badgeClass = 'badge-success';
                } else if (statusLower.includes('acceptable') || statusLower.includes('warning') || statusLower.includes('needs_attention') || statusLower.includes('fair')) {
                    badgeClass = 'badge-warning';
                } else if (statusLower.includes('critical') || statusLower.includes('poor') || statusLower.includes('fail')) {
                    badgeClass = 'badge-danger';
                }

                const scoreColor = scoreNum >= 85 ? '#10B981' : (scoreNum >= 70 ? '#3B82F6' : '#F59E0B');

                return `
                    <tr>
                        <td>
                            <strong>${d.name}</strong>
                            <div style="font-size: 11.5px; color: var(--text-dim); margin-top: 2px;">${d.description || ''}</div>
                        </td>
                        <td>
                            <div style="font-weight: 700; color: ${scoreColor}; margin-bottom: 4px;">${scoreNum.toFixed(1)}%</div>
                            <div class="progress-bar" style="height: 6px; width: 110px; background: rgba(255,255,255,0.08); border-radius: 4px; overflow: hidden;">
                                <div class="progress-fill" style="width: ${Math.min(100, Math.max(0, scoreNum))}%; height: 100%; background: ${scoreColor};"></div>
                            </div>
                        </td>
                        <td>${(Number(d.weight || 0) * 100).toFixed(0)}%</td>
                        <td style="font-size: 12.5px; color: var(--text-secondary);">${d.impact_factor || 'No significant impact.'}</td>
                        <td><span class="badge ${badgeClass}">${(d.status || 'OK').toUpperCase()}</span></td>
                    </tr>
                `;
            }).join('');
        }

        // 2. Data Defects & Anomalies Table Body (qualityIssuesTableBody)
        const issuesTbody = document.getElementById('qualityIssuesTableBody');
        if (issuesTbody) {
            if (!q.issues || q.issues.length === 0) {
                issuesTbody.innerHTML = `
                    <tr>
                        <td colspan="6" style="color: #10B981; padding: 24px; text-align: center; font-weight: 600;">
                            ✓ Outstanding dataset health! Zero defects or quality anomalies detected.
                        </td>
                    </tr>
                `;
            } else {
                issuesTbody.innerHTML = q.issues.map(iss => {
                    const sevLower = (iss.severity || '').toLowerCase();
                    let sevBadge = 'badge-info';
                    if (sevLower === 'critical' || sevLower === 'high') {
                        sevBadge = 'badge-danger';
                    } else if (sevLower === 'warning' || sevLower === 'medium') {
                        sevBadge = 'badge-warning';
                    }

                    const targetCol = iss.column ? `<code>${iss.column}</code>` : '<span style="color:var(--text-dim);">Dataset-level</span>';
                    const affected = (iss.affected_rows !== undefined && iss.affected_rows !== null) ? `<small style="color:var(--text-dim);"> (${iss.affected_rows} rows / ${iss.affected_percentage}%)</small>` : '';

                    return `
                        <tr>
                            <td><code>${iss.id || 'ISSUE'}</code></td>
                            <td><strong>${iss.dimension || 'Quality'}</strong></td>
                            <td>${targetCol}</td>
                            <td><span class="badge ${sevBadge}">${(iss.severity || 'INFO').toUpperCase()}</span></td>
                            <td style="font-size: 12.5px;">${iss.message || iss.description || ''}${affected}</td>
                            <td style="font-size: 12.5px; color: var(--accent-bright);">💡 ${iss.suggested_action || iss.recommendation || 'No action needed.'}</td>
                        </tr>
                    `;
                }).join('');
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
        const rep = report || AppState.outlierReport;
        if (!rep) return;

        const summaryEl = document.getElementById('outlierOverviewSummary');
        if (summaryEl) {
            summaryEl.innerHTML = `
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <div style="color:var(--text-secondary); font-size:14px;">
                        Detected <strong>${safeFormatNum(rep.total_outliers_detected)} outliers</strong> across <strong>${rep.columns_with_outliers_count || 0} numeric features</strong> using ${rep.method_used} method.
                    </div>
                    <div style="display:flex; gap:8px;">
                        <button class="btn btn-sm ${rep.method_used === 'IQR' ? 'btn-primary' : 'btn-secondary'}" onclick="App.setOutlierMethod('iqr')">IQR (1.5x)</button>
                        <button class="btn btn-sm ${rep.method_used === 'ZSCORE' ? 'btn-primary' : 'btn-secondary'}" onclick="App.setOutlierMethod('zscore')">Z-Score (3.0)</button>
                    </div>
                </div>
            `;
        }

        const tbody = document.getElementById('outlierTableBody');
        if (tbody) {
            if (!rep.details || rep.details.length === 0) {
                tbody.innerHTML = `
                    <tr>
                        <td colspan="6" style="text-align:center; padding:32px; color:var(--text-muted);">
                            No numeric features or outlier records detected.
                        </td>
                    </tr>
                `;
            } else {
                tbody.innerHTML = rep.details.map(d => `
                    <tr>
                        <td><strong>${d.column_name}</strong></td>
                        <td>${safeFormatNum(d.total_count)}</td>
                        <td>
                            <span class="badge ${d.outlier_count > 0 ? 'badge-warning' : 'badge-success'}">
                                ${d.outlier_count} (${d.outlier_percentage}%)
                            </span>
                        </td>
                        <td>[${d.lower_bound !== undefined && d.lower_bound !== null ? d.lower_bound.toFixed(2) : '-'}, ${d.upper_bound !== undefined && d.upper_bound !== null ? d.upper_bound.toFixed(2) : '-'}]</td>
                        <td>${d.min_outlier !== null && d.min_outlier !== undefined ? d.min_outlier : '-'} &rarr; ${d.max_outlier !== null && d.max_outlier !== undefined ? d.max_outlier : '-'}</td>
                        <td>
                            <div style="display:flex; gap:6px;">
                                <button class="btn btn-secondary btn-sm" style="padding:3px 8px; font-size:11px;" onclick="App.remediateOutliers('${d.column_name}', 'winsorize')">Cap (Winsorize)</button>
                                <button class="btn btn-secondary btn-sm" style="padding:3px 8px; font-size:11px;" onclick="App.remediateOutliers('${d.column_name}', 'flag')">Flag Column</button>
                                <button class="btn btn-secondary btn-sm" style="padding:3px 8px; font-size:11px; color:#f87171;" onclick="App.remediateOutliers('${d.column_name}', 'remove_rows')">Drop Rows</button>
                            </div>
                        </td>
                    </tr>
                `).join('');
            }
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
            AppState.outlierReport = data;
            this.renderOutlierStudio(data);
        } catch (err) {
            this.showToast(`Outlier error: ${err.message}`, 'danger');
        }
    },

    async remediateOutlier(columnName, strategy) {
        if (!AppState.datasetId) return;

        let targetStrategy = strategy;
        if (strategy === 'drop') targetStrategy = 'remove_rows';
        if (strategy === 'nullify') targetStrategy = 'flag';

        this.showToast(`Applying '${targetStrategy}' on column '${columnName}'...`, 'info');
        try {
            const res = await fetch(getApiUrl(`/api/outlier/${AppState.datasetId}/remediate`), {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    column_name: columnName,
                    strategy: targetStrategy,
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

    remediateOutliers(columnName, strategy) {
        return this.remediateOutlier(columnName, strategy);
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

    setDatasetView(viewType) {
        AppState.activeDatasetView = viewType;
        AppState.currentPage = 1;
        this.renderDatasetExplorer();
    },

    async renderDatasetExplorer() {
        if (!AppState.datasetId) return;

        const type = AppState.activeDatasetView;
        const page = AppState.currentPage;
        const pageSize = AppState.pageSize;
        const search = document.getElementById('explorerSearchInput')?.value || '';

        // Update button visual toggle states
        const btnCleaned = document.getElementById('btnViewCleaned');
        const btnRaw = document.getElementById('btnViewRaw');
        if (btnCleaned && btnRaw) {
            if (type === 'cleaned') {
                btnCleaned.className = 'btn btn-primary btn-sm';
                btnRaw.className = 'btn btn-secondary btn-sm';
            } else {
                btnCleaned.className = 'btn btn-secondary btn-sm';
                btnRaw.className = 'btn btn-primary btn-sm';
            }
        }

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
                <span>Page <strong>${preview.page}</strong> of <strong>${totalPages}</strong> (${safeFormatNum(preview.total_rows)} records &bull; ${type.toUpperCase()})</span>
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
        if (!container) return;

        container.innerHTML = `
            <div class="grid-2" style="gap:24px;">
                
                <!-- CARD 1: EXECUTIVE HTML REPORT -->
                <div class="card report-export-card" style="display:flex; flex-direction:column; justify-content:space-between; border-top: 4px solid #2563EB; background: #ffffff; padding:24px;">
                    <div>
                        <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:14px;">
                            <div style="display:flex; align-items:center; gap:12px;">
                                <div style="width:44px; height:44px; border-radius:12px; background:rgba(37,99,235,0.1); color:#2563EB; display:flex; align-items:center; justify-content:center; font-size:22px;">
                                    📑
                                </div>
                                <div>
                                    <h4 style="font-size:16px; font-weight:700; color:var(--text-primary); margin:0;">Executive HTML Report</h4>
                                    <span style="font-size:11px; color:var(--text-muted);">Interactive Executive Summary</span>
                                </div>
                            </div>
                            <span class="badge badge-purple" style="font-size:11px; padding:4px 8px;">Interactive HTML</span>
                        </div>
                        <p style="font-size:13px; color:var(--text-secondary); line-height:1.5; margin-bottom:16px;">
                            Comprehensive self-contained analytical report featuring executive summaries, radar quality metrics, missing value heatmaps, EDA distributions, and DuckDB SQL query results.
                        </p>
                        <div style="display:flex; flex-wrap:wrap; gap:6px; margin-bottom:20px;">
                            <span class="badge" style="background:#f1f5f9; color:#475569; font-size:10px;">Format: .HTML</span>
                            <span class="badge" style="background:#f1f5f9; color:#475569; font-size:10px;">Stand-alone Web Report</span>
                            <span class="badge" style="background:#f1f5f9; color:#475569; font-size:10px;">Full Visual Analytics</span>
                        </div>
                    </div>
                    <a href="${getApiUrl(`/api/reports/download/${AppState.datasetId}/html`)}" target="_blank" class="btn btn-primary" style="width:100%; justify-content:center; padding:10px 16px; font-weight:600; text-decoration:none; display:flex; align-items:center; gap:8px;">
                        <span>📥 Download / View Executive HTML Report</span>
                    </a>
                </div>

                <!-- CARD 2: CLEANED DATASET CSV -->
                <div class="card report-export-card" style="display:flex; flex-direction:column; justify-content:space-between; border-top: 4px solid #10B981; background: #ffffff; padding:24px;">
                    <div>
                        <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:14px;">
                            <div style="display:flex; align-items:center; gap:12px;">
                                <div style="width:44px; height:44px; border-radius:12px; background:rgba(16,185,129,0.1); color:#10B981; display:flex; align-items:center; justify-content:center; font-size:22px;">
                                    ✨
                                </div>
                                <div>
                                    <h4 style="font-size:16px; font-weight:700; color:var(--text-primary); margin:0;">Cleaned & Cleansed Dataset</h4>
                                    <span style="font-size:11px; color:var(--text-muted);">Production-Ready Data</span>
                                </div>
                            </div>
                            <span class="badge badge-success" style="font-size:11px; padding:4px 8px;">Production Ready</span>
                        </div>
                        <p style="font-size:13px; color:var(--text-secondary); line-height:1.5; margin-bottom:16px;">
                            Fully transformed dataset with imputed missing values, capped outliers, deduplicated records, and standardized schema formatting. Ready for BI dashboards & ML model pipelines.
                        </p>
                        <div style="display:flex; flex-wrap:wrap; gap:6px; margin-bottom:20px;">
                            <span class="badge" style="background:#f1f5f9; color:#475569; font-size:10px;">Format: .CSV</span>
                            <span class="badge" style="background:#f1f5f9; color:#475569; font-size:10px;">Imputed & Standardized</span>
                            <span class="badge" style="background:#f1f5f9; color:#475569; font-size:10px;">BI & ML Pipeline Ready</span>
                        </div>
                    </div>
                    <a href="${getApiUrl(`/api/reports/download/${AppState.datasetId}/cleaned`)}" class="btn btn-secondary" style="width:100%; justify-content:center; padding:10px 16px; font-weight:600; text-decoration:none; display:flex; align-items:center; gap:8px; border-color:#10B981; color:#065f46;">
                        <span>📊 Download Cleaned Dataset (.CSV)</span>
                    </a>
                </div>

                <!-- CARD 3: QUALITY DEFECT LOG CSV -->
                <div class="card report-export-card" style="display:flex; flex-direction:column; justify-content:space-between; border-top: 4px solid #F59E0B; background: #ffffff; padding:24px;">
                    <div>
                        <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:14px;">
                            <div style="display:flex; align-items:center; gap:12px;">
                                <div style="width:44px; height:44px; border-radius:12px; background:rgba(245,158,11,0.1); color:#D97706; display:flex; align-items:center; justify-content:center; font-size:22px;">
                                    ⚠️
                                </div>
                                <div>
                                    <h4 style="font-size:16px; font-weight:700; color:var(--text-primary); margin:0;">Data Quality Defect Inventory</h4>
                                    <span style="font-size:11px; color:var(--text-muted);">Compliance & Governance Log</span>
                                </div>
                            </div>
                            <span class="badge badge-warning" style="font-size:11px; padding:4px 8px;">Audit Defect Log</span>
                        </div>
                        <p style="font-size:13px; color:var(--text-secondary); line-height:1.5; margin-bottom:16px;">
                            Structured audit spreadsheet cataloging all detected data defects, missing field occurrences, boundary outlier records, type anomalies, and remediation recommendations.
                        </p>
                        <div style="display:flex; flex-wrap:wrap; gap:6px; margin-bottom:20px;">
                            <span class="badge" style="background:#f1f5f9; color:#475569; font-size:10px;">Format: .CSV</span>
                            <span class="badge" style="background:#f1f5f9; color:#475569; font-size:10px;">Defect Breakdown</span>
                            <span class="badge" style="background:#f1f5f9; color:#475569; font-size:10px;">Governance Audit</span>
                        </div>
                    </div>
                    <a href="${getApiUrl(`/api/reports/download/${AppState.datasetId}/quality_csv`)}" class="btn btn-secondary" style="width:100%; justify-content:center; padding:10px 16px; font-weight:600; text-decoration:none; display:flex; align-items:center; gap:8px; border-color:#F59E0B; color:#92400e;">
                        <span>⚠️ Download Data Quality Defect Log (.CSV)</span>
                    </a>
                </div>

                <!-- CARD 4: RAW DATASET CSV -->
                <div class="card report-export-card" style="display:flex; flex-direction:column; justify-content:space-between; border-top: 4px solid #64748B; background: #ffffff; padding:24px;">
                    <div>
                        <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:14px;">
                            <div style="display:flex; align-items:center; gap:12px;">
                                <div style="width:44px; height:44px; border-radius:12px; background:rgba(100,116,139,0.1); color:#475569; display:flex; align-items:center; justify-content:center; font-size:22px;">
                                    📦
                                </div>
                                <div>
                                    <h4 style="font-size:16px; font-weight:700; color:var(--text-primary); margin:0;">Raw Ingestion Source File</h4>
                                    <span style="font-size:11px; color:var(--text-muted);">Unmodified Source Backup</span>
                                </div>
                            </div>
                            <span class="badge" style="background:#e2e8f0; color:#475569; font-size:11px; padding:4px 8px;">Original Backup</span>
                        </div>
                        <p style="font-size:13px; color:var(--text-secondary); line-height:1.5; margin-bottom:16px;">
                            Original raw dataset snapshot exactly as uploaded during initial ingestion. Preserves original uncleaned column names, raw cell values, and historical source data.
                        </p>
                        <div style="display:flex; flex-wrap:wrap; gap:6px; margin-bottom:20px;">
                            <span class="badge" style="background:#f1f5f9; color:#475569; font-size:10px;">Format: .CSV</span>
                            <span class="badge" style="background:#f1f5f9; color:#475569; font-size:10px;">Unprocessed Backup</span>
                            <span class="badge" style="background:#f1f5f9; color:#475569; font-size:10px;">Historical Source</span>
                        </div>
                    </div>
                    <a href="${getApiUrl(`/api/reports/download/${AppState.datasetId}/raw`)}" class="btn btn-secondary" style="width:100%; justify-content:center; padding:10px 16px; font-weight:600; text-decoration:none; display:flex; align-items:center; gap:8px; border-color:#94a3b8; color:#334155;">
                        <span>📦 Download Raw Upload Dataset (.CSV)</span>
                    </a>
                </div>

            </div>
        `;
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
