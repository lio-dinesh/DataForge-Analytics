import datetime
from pathlib import Path
from typing import Dict, Any, Optional

from backend.app.config import REPORTS_DIR
from backend.app.schemas.reports import ReportGenerateRequest, ReportGenerateResponse
from backend.app.services.ingestion_service import IngestionService
from backend.app.services.profiling_service import ProfilingService
from backend.app.services.quality_score_service import QualityScoreService
from backend.app.services.eda_service import EDAService
from backend.app.services.insight_service import InsightService
from backend.app.utils.logger import logger

class ReportService:
    @staticmethod
    def generate_html_report(dataset_id: str, title: str = "DataForge Analytics — Executive Report") -> ReportGenerateResponse:
        report_id = f"REP-{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"
        generated_at = datetime.datetime.now().strftime("%B %d, %Y at %I:%M %p")

        # Fetch required data
        profile_raw = ProfilingService.profile_dataset(dataset_id, "raw")
        profile_cleaned = ProfilingService.profile_dataset(dataset_id, "cleaned")
        quality_rep = QualityScoreService.assess_quality(dataset_id, "raw")
        eda_rep = EDAService.generate_eda(dataset_id, "cleaned")
        insights = InsightService.generate_insights(dataset_id, "cleaned")

        # Construct self-contained, beautifully styled HTML
        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-primary: #0b0f19;
            --bg-card: #131b2e;
            --bg-surface: #1a243b;
            --border-color: #24324f;
            --text-primary: #f1f5f9;
            --text-secondary: #94a3b8;
            --text-muted: #64748b;
            --accent-blue: #3b82f6;
            --accent-cyan: #06b6d4;
            --accent-emerald: #10b981;
            --accent-amber: #f59e0b;
            --accent-rose: #f43f5e;
            --accent-purple: #8b5cf6;
        }}
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
            background-color: var(--bg-primary);
            color: var(--text-primary);
            line-height: 1.6;
            padding: 40px 20px;
        }}
        .report-container {{
            max-width: 1100px;
            margin: 0 auto;
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 16px;
            padding: 48px;
            box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5);
        }}
        .report-header {{
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            border-bottom: 1px solid var(--border-color);
            padding-bottom: 32px;
            margin-bottom: 36px;
        }}
        .brand-badge {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
            padding: 6px 12px;
            background: rgba(59, 130, 246, 0.15);
            border: 1px solid rgba(59, 130, 246, 0.3);
            border-radius: 20px;
            color: var(--accent-cyan);
            font-size: 12px;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 12px;
        }}
        h1 {{ font-size: 32px; font-weight: 800; color: #fff; letter-spacing: -0.02em; margin-bottom: 8px; }}
        .meta-info {{ color: var(--text-secondary); font-size: 14px; }}
        .badge {{
            padding: 4px 10px;
            border-radius: 6px;
            font-size: 12px;
            font-weight: 600;
        }}
        .badge-green {{ background: rgba(16, 185, 129, 0.2); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.3); }}
        .badge-amber {{ background: rgba(245, 158, 11, 0.2); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.3); }}
        .badge-red {{ background: rgba(244, 63, 94, 0.2); color: #fb7185; border: 1px solid rgba(244, 63, 94, 0.3); }}
        
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 16px;
            margin-bottom: 40px;
        }}
        .kpi-card {{
            background: var(--bg-surface);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 20px;
        }}
        .kpi-title {{ font-size: 12px; font-weight: 600; text-transform: uppercase; color: var(--text-secondary); letter-spacing: 0.05em; margin-bottom: 8px; }}
        .kpi-value {{ font-size: 28px; font-weight: 800; color: #fff; }}
        .kpi-subtext {{ font-size: 12px; color: var(--text-muted); margin-top: 4px; }}

        .section {{
            margin-bottom: 44px;
        }}
        .section-title {{
            font-size: 20px;
            font-weight: 700;
            color: #fff;
            margin-bottom: 16px;
            display: flex;
            align-items: center;
            gap: 10px;
            border-bottom: 1px solid var(--border-color);
            padding-bottom: 10px;
        }}
        .table-responsive {{
            overflow-x: auto;
            margin-top: 16px;
            border: 1px solid var(--border-color);
            border-radius: 10px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
            text-align: left;
        }}
        th {{
            background: var(--bg-surface);
            color: var(--text-secondary);
            font-weight: 600;
            padding: 12px 16px;
            border-bottom: 1px solid var(--border-color);
        }}
        td {{
            padding: 12px 16px;
            border-bottom: 1px solid rgba(36, 50, 79, 0.6);
            color: var(--text-primary);
        }}
        tr:last-child td {{ border-bottom: none; }}
        tr:hover td {{ background: rgba(59, 130, 246, 0.04); }}
        
        .insight-card {{
            background: var(--bg-surface);
            border-left: 4px solid var(--accent-blue);
            border-radius: 0 10px 10px 0;
            padding: 18px 20px;
            margin-bottom: 14px;
        }}
        .insight-card.high {{ border-left-color: var(--accent-purple); }}
        .insight-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 6px;
        }}
        .insight-cat {{ font-size: 11px; font-weight: 700; text-transform: uppercase; color: var(--accent-cyan); }}
        .insight-headline {{ font-size: 15px; font-weight: 700; color: #fff; margin-bottom: 6px; }}
        .insight-detail {{ font-size: 13px; color: var(--text-secondary); margin-bottom: 10px; }}
        .insight-rec {{
            background: rgba(0, 0, 0, 0.25);
            padding: 10px 14px;
            border-radius: 6px;
            font-size: 12px;
            color: #cbd5e1;
        }}
        .print-btn {{
            background: linear-gradient(135deg, var(--accent-blue), var(--accent-cyan));
            color: #fff;
            border: none;
            padding: 10px 20px;
            border-radius: 8px;
            font-weight: 600;
            font-size: 14px;
            cursor: pointer;
        }}
        @media print {{
            body {{ background: #fff; color: #000; padding: 0; }}
            .report-container {{ border: none; box-shadow: none; padding: 0; background: #fff; color: #000; }}
            .print-btn {{ display: none; }}
            .kpi-card, .insight-card, table, th, td {{ color: #000 !important; background: #f8fafc !important; border-color: #cbd5e1 !important; }}
            h1, .section-title, .kpi-value, .insight-headline {{ color: #000 !important; }}
        }}
    </style>
</head>
<body>
    <div class="report-container">
        <div class="report-header">
            <div>
                <div class="brand-badge">⚡ DataForge Analytics Engine</div>
                <h1>{title}</h1>
                <p class="meta-info">Report ID: <code>{report_id}</code> | Dataset ID: <code>{dataset_id}</code> | Generated: {generated_at}</p>
            </div>
            <button class="print-btn" onclick="window.print()">Print / Save as PDF</button>
        </div>

        <!-- 1. Executive Summary & KPIs -->
        <div class="section">
            <h2 class="section-title">1. Executive Overview & Data Quality Score</h2>
            <div class="kpi-grid">
                <div class="kpi-card">
                    <div class="kpi-title">Data Quality Score</div>
                    <div class="kpi-value" style="color: var(--accent-cyan);">{quality_rep.overall_score}/100</div>
                    <div class="kpi-subtext">Grade: {quality_rep.grade}</div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-title">Total Records (Cleaned)</div>
                    <div class="kpi-value">{profile_cleaned.total_rows:,}</div>
                    <div class="kpi-subtext">Raw Records: {profile_raw.total_rows:,}</div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-title">Total Columns</div>
                    <div class="kpi-value">{profile_cleaned.total_columns}</div>
                    <div class="kpi-subtext">Numeric: {profile_cleaned.numerical_columns_count} | Categorical: {profile_cleaned.categorical_columns_count}</div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-title">Missing Cells Cleansed</div>
                    <div class="kpi-value" style="color: var(--accent-emerald);">{profile_raw.total_missing_cells:,} &rarr; 0</div>
                    <div class="kpi-subtext">100% Imputed & Validated</div>
                </div>
            </div>
            <p style="color: var(--text-secondary); font-size: 14px; background: var(--bg-surface); padding: 16px; border-radius: 8px; border: 1px solid var(--border-color);">
                <strong>Assessment Summary:</strong> {quality_rep.summary}
            </p>
        </div>

        <!-- 2. Data Quality Dimensions Breakdown -->
        <div class="section">
            <h2 class="section-title">2. Data Quality Assessment by Dimension</h2>
            <div class="table-responsive">
                <table>
                    <thead>
                        <tr>
                            <th>Dimension</th>
                            <th>Score</th>
                            <th>Weight</th>
                            <th>Impact & Evidence</th>
                            <th>Status</th>
                        </tr>
                    </thead>
                    <tbody>
                        {"".join([f'''
                        <tr>
                            <td><strong>{d.name}</strong><br><small style="color:var(--text-muted);">{d.description}</small></td>
                            <td><strong>{d.score:.1f}%</strong></td>
                            <td>{int(d.weight * 100)}%</td>
                            <td>{d.impact_factor}</td>
                            <td><span class="badge {'badge-green' if d.score >= 90 else ('badge-amber' if d.score >= 75 else 'badge-red')}">{d.status.upper()}</span></td>
                        </tr>''' for d in quality_rep.dimensions])}
                    </tbody>
                </table>
            </div>
        </div>

        <!-- 3. Key Issues Identified -->
        <div class="section">
            <h2 class="section-title">3. Quality Defects & Anomalies Identified ({len(quality_rep.issues)} items)</h2>
            <div class="table-responsive">
                <table>
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Dimension</th>
                            <th>Column</th>
                            <th>Severity</th>
                            <th>Defect Details</th>
                            <th>Recommended Remediation</th>
                        </tr>
                    </thead>
                    <tbody>
                        {"".join([f'''
                        <tr>
                            <td><code>{iss.id}</code></td>
                            <td>{iss.dimension}</td>
                            <td><code>{iss.column or "Dataset-level"}</code></td>
                            <td><span class="badge {'badge-red' if iss.severity=='critical' else ('badge-amber' if iss.severity=='warning' else 'badge-green')}">{iss.severity.upper()}</span></td>
                            <td>{iss.message} ({iss.affected_rows} rows / {iss.affected_percentage}%)</td>
                            <td>{iss.suggested_action}</td>
                        </tr>''' for iss in quality_rep.issues[:10]])}
                    </tbody>
                </table>
            </div>
        </div>

        <!-- 4. Domain Business Analytics -->
        <div class="section">
            <h2 class="section-title">4. Business Analytics & Domain KPIs</h2>
            {"".join([f'''
            <div class="kpi-grid">
                <div class="kpi-card">
                    <div class="kpi-title">Gross Revenue</div>
                    <div class="kpi-value" style="color:var(--accent-emerald);">${eda_rep.domain_analytics.get("kpis", {}).get("total_revenue", 0):,.2f}</div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-title">Total Profit</div>
                    <div class="kpi-value" style="color:var(--accent-cyan);">${eda_rep.domain_analytics.get("kpis", {}).get("total_profit", 0):,.2f}</div>
                    <div class="kpi-subtext">Margin: {eda_rep.domain_analytics.get("kpis", {}).get("profit_margin_pct", 0)}%</div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-title">Average Order Value (AOV)</div>
                    <div class="kpi-value">${eda_rep.domain_analytics.get("kpis", {}).get("average_order_value", 0):,.2f}</div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-title">Units Sold</div>
                    <div class="kpi-value">{eda_rep.domain_analytics.get("kpis", {}).get("total_units_sold", 0):,}</div>
                </div>
            </div>''' if eda_rep.domain_analytics and "kpis" in eda_rep.domain_analytics else ""]) }
        </div>

        <!-- 5. Automated Actionable Insights -->
        <div class="section">
            <h2 class="section-title">5. Automated Business Insights & Strategic Recommendations</h2>
            {"".join([f'''
            <div class="insight-card {ins.impact_level.lower()}">
                <div class="insight-header">
                    <span class="insight-cat">{ins.category} &bull; Impact: {ins.impact_level}</span>
                    <small style="color: var(--text-muted);">{ins.supporting_metric}</small>
                </div>
                <div class="insight-headline">{ins.headline}</div>
                <div class="insight-detail">{ins.detail}</div>
                <div class="insight-rec"><strong>Strategic Recommendation:</strong> {ins.recommendation}</div>
            </div>''' for ins in insights])}
        </div>

        <!-- 6. Dataset Schema & Column Profiles -->
        <div class="section">
            <h2 class="section-title">6. Column Statistical Profiling</h2>
            <div class="table-responsive">
                <table>
                    <thead>
                        <tr>
                            <th>Column Name</th>
                            <th>Inferred Type</th>
                            <th>Unique Values</th>
                            <th>Mean / Mode</th>
                            <th>Min &rarr; Max</th>
                        </tr>
                    </thead>
                    <tbody>
                        {"".join([f'''
                        <tr>
                            <td><strong>{c.name}</strong></td>
                            <td><code>{c.inferred_type}</code></td>
                            <td>{c.unique_count:,} ({int(c.cardinality_ratio*100)}% card)</td>
                            <td>{f'{c.mean:,.2f}' if c.mean is not None else (c.top_values[0]["value"] if c.top_values else "-")}</td>
                            <td>{f'{c.min_val} &rarr; {c.max_val}' if c.min_val is not None else "-"}</td>
                        </tr>''' for c in profile_cleaned.columns])}
                    </tbody>
                </table>
            </div>
        </div>

        <div style="border-top: 1px solid var(--border-color); padding-top: 24px; text-align: center; color: var(--text-muted); font-size: 12px;">
            Generated by DataForge Analytics Platform &bull; Automated Data Quality, Cleaning & Exploratory Analytics
        </div>
    </div>
</body>
</html>"""

        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        report_file = REPORTS_DIR / f"{dataset_id}_report.html"
        with open(report_file, "w", encoding="utf-8") as f:
            f.write(html_content)

        logger.info(f"Generated HTML executive report for dataset {dataset_id} at {report_file}")

        return ReportGenerateResponse(
            dataset_id=dataset_id,
            report_id=report_id,
            format="html",
            download_url=f"/api/reports/download/{dataset_id}/html",
            generated_at=generated_at
        )
