from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np
from scipy import stats

from backend.app.schemas.eda import (
    EDASummary, NumericalDistribution, CategoricalDistribution, TimeSeriesTrend, CorrelationMatrix
)
from backend.app.services.ingestion_service import IngestionService
from backend.app.utils.type_inference import infer_column_type, clean_convertible_string_to_numeric
from backend.app.utils.logger import logger

class EDAService:
    @staticmethod
    def generate_eda(dataset_id: str, dataset_type: str = "cleaned") -> EDASummary:
        df = IngestionService.get_dataset_df(dataset_id, dataset_type)
        
        num_dists: List[NumericalDistribution] = []
        cat_dists: List[CategoricalDistribution] = []
        ts_trends: List[TimeSeriesTrend] = []
        
        numeric_cols = []
        cat_cols = []
        date_cols = []

        # Classify columns
        for col in df.columns:
            inferred = infer_column_type(df[col])
            if inferred in ["numeric_integer", "numeric_float"] or pd.api.types.is_numeric_dtype(df[col]):
                numeric_cols.append(col)
            elif inferred == "datetime" or any(k in col.lower() for k in ["date", "time", "timestamp"]):
                date_cols.append(col)
            elif inferred in ["category", "text", "boolean"]:
                cat_cols.append(col)

        # ----------------------------------------------------
        # 1. NUMERICAL DISTRIBUTIONS & HISTOGRAMS
        # ----------------------------------------------------
        for col in numeric_cols[:8]: # top 8 numeric cols
            s = clean_convertible_string_to_numeric(df[col].dropna())
            if len(s) < 5:
                continue

            # Histogram bins
            counts, bin_edges = np.histogram(s, bins=min(20, max(5, int(np.sqrt(len(s))))))
            
            # Summary statistics
            mean_val = float(s.mean())
            median_val = float(s.median())
            std_val = float(s.std()) if len(s) > 1 else 0.0
            skew_val = float(stats.skew(s)) if len(s) > 2 else 0.0
            kurt_val = float(stats.kurtosis(s)) if len(s) > 3 else 0.0

            # Estimate KDE points
            kde_x, kde_y = None, None
            try:
                if len(s) > 10 and std_val > 1e-5:
                    kde = stats.gaussian_kde(s)
                    x_grid = np.linspace(float(s.min()), float(s.max()), 50)
                    y_grid = kde(x_grid)
                    kde_x = [round(float(x), 2) for x in x_grid]
                    kde_y = [round(float(y), 5) for y in y_grid]
            except Exception:
                pass

            num_dists.append(NumericalDistribution(
                column_name=str(col),
                bin_edges=[round(float(b), 2) for b in bin_edges],
                counts=[int(c) for c in counts],
                stats={
                    "mean": round(mean_val, 2),
                    "median": round(median_val, 2),
                    "std": round(std_val, 2),
                    "min": round(float(s.min()), 2),
                    "max": round(float(s.max()), 2),
                    "skewness": round(skew_val, 3),
                    "kurtosis": round(kurt_val, 3)
                },
                kde_x=kde_x,
                kde_y=kde_y
            ))

        # ----------------------------------------------------
        # 2. CATEGORICAL FREQUENCY DISTRIBUTIONS
        # ----------------------------------------------------
        for col in cat_cols[:8]:
            s = df[col].dropna().astype(str)
            if len(s) == 0:
                continue

            vc = s.value_counts().head(10)
            total_cat = len(s)
            categories = [str(k) for k in vc.index]
            counts = [int(v) for v in vc.values]
            percentages = [round(v / total_cat * 100, 2) for v in counts]

            cat_dists.append(CategoricalDistribution(
                column_name=str(col),
                categories=categories,
                counts=counts,
                percentages=percentages
            ))

        # ----------------------------------------------------
        # 3. TIME SERIES TRENDS
        # ----------------------------------------------------
        if date_cols and numeric_cols:
            date_col = date_cols[0]
            # Pick best metric col: revenue, sales, quantity, or first numeric
            metric_col = next((c for c in numeric_cols if any(k in c.lower() for k in ["revenue", "sales", "amount", "profit", "qty", "quantity"])), numeric_cols[0])
            
            try:
                temp_df = pd.DataFrame({
                    "date": pd.to_datetime(df[date_col], errors='coerce'),
                    "val": clean_convertible_string_to_numeric(df[metric_col])
                }).dropna().sort_values("date")

                if len(temp_df) > 5:
                    # Daily or Monthly aggregation
                    temp_df["period"] = temp_df["date"].dt.strftime("%Y-%m")
                    grouped = temp_df.groupby("period")["val"].sum()
                    
                    timestamps = list(grouped.index)
                    values = [round(float(v), 2) for v in grouped.values]
                    
                    # 3-period moving average
                    ma = pd.Series(values).rolling(window=3, min_periods=1).mean().tolist()
                    ma_values = [round(float(v), 2) for v in ma]

                    ts_trends.append(TimeSeriesTrend(
                        date_column=str(date_col),
                        metric_column=str(metric_col),
                        time_grain="monthly",
                        timestamps=timestamps,
                        values=values,
                        moving_average_7d=ma_values
                    ))
            except Exception as e:
                logger.warning(f"Error computing time series trend: {e}")

        # ----------------------------------------------------
        # 4. CORRELATION MATRIX
        # ----------------------------------------------------
        corr_matrix_obj = None
        if len(numeric_cols) >= 2:
            num_df = pd.DataFrame()
            for col in numeric_cols[:10]:
                s = clean_convertible_string_to_numeric(df[col])
                if s.notna().sum() > 5 and s.std() > 0:
                    num_df[col] = s

            if len(num_df.columns) >= 2:
                corr_df = num_df.corr(method="pearson").fillna(0.0)
                matrix_cols = list(corr_df.columns)
                matrix_values = [[round(float(cell), 3) for cell in row] for row in corr_df.values]

                strong_corrs = []
                for i in range(len(matrix_cols)):
                    for j in range(i + 1, len(matrix_cols)):
                        val = matrix_values[i][j]
                        if abs(val) >= 0.35:
                            rel_type = "Strong Positive" if val >= 0.7 else ("Moderate Positive" if val >= 0.35 else ("Strong Negative" if val <= -0.7 else "Moderate Negative"))
                            strong_corrs.append({
                                "feature_1": matrix_cols[i],
                                "feature_2": matrix_cols[j],
                                "coefficient": val,
                                "relationship": rel_type,
                                "interpretation": f"A variation in {matrix_cols[i]} is associated with a proportional {'increase' if val > 0 else 'decrease'} in {matrix_cols[j]}."
                            })

                corr_matrix_obj = CorrelationMatrix(
                    columns=matrix_cols,
                    matrix=matrix_values,
                    strong_correlations=strong_corrs
                )

        # ----------------------------------------------------
        # 5. DOMAIN DETECTION & BUSINESS ANALYTICS
        # ----------------------------------------------------
        from backend.app.services.business_analytics_service import BusinessAnalyticsService
        domain_type, domain_analytics = BusinessAnalyticsService.compute_domain_analytics(df)

        return EDASummary(
            dataset_id=dataset_id,
            dataset_type=dataset_type,
            numerical_distributions=num_dists,
            categorical_distributions=cat_dists,
            time_series_trends=ts_trends,
            correlation_matrix=corr_matrix_obj,
            domain_type=domain_type,
            domain_analytics=domain_analytics
        )
