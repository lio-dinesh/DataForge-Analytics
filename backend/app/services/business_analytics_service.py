from typing import Dict, Any, Tuple
import pandas as pd
import numpy as np

from backend.app.utils.type_inference import clean_convertible_string_to_numeric

class BusinessAnalyticsService:
    @staticmethod
    def compute_domain_analytics(df: pd.DataFrame) -> Tuple[str, Dict[str, Any]]:
        cols_lower = [str(c).lower() for c in df.columns]
        
        # 1. E-Commerce / Retail check
        is_ecommerce = any(c in cols_lower for c in ["revenue", "sales", "price", "order_id", "quantity", "profit"])
        # 2. Workforce check
        is_workforce = any(c in cols_lower for c in ["salary", "employee_id", "department", "tenure", "wage"])
        # 3. Product check
        is_product = any(c in cols_lower for c in ["product_name", "rating", "brand", "inventory", "stock"])

        if is_ecommerce:
            return "ecommerce", BusinessAnalyticsService._compute_ecommerce_analytics(df)
        elif is_workforce:
            return "workforce", BusinessAnalyticsService._compute_workforce_analytics(df)
        elif is_product:
            return "product", BusinessAnalyticsService._compute_product_analytics(df)
        else:
            return "generic", BusinessAnalyticsService._compute_generic_analytics(df)

    @staticmethod
    def _compute_ecommerce_analytics(df: pd.DataFrame) -> Dict[str, Any]:
        analytics = {}
        
        # Find relevant column names
        rev_col = next((c for c in df.columns if str(c).lower() in ["revenue", "sales", "total_amount", "amount", "total_price"]), None)
        prof_col = next((c for c in df.columns if str(c).lower() in ["profit", "margin", "net_profit"]), None)
        qty_col = next((c for c in df.columns if str(c).lower() in ["quantity", "qty", "units"]), None)
        cat_col = next((c for c in df.columns if str(c).lower() in ["category", "product_category", "department"]), None)
        reg_col = next((c for c in df.columns if str(c).lower() in ["region", "country", "state", "location"]), None)
        prod_col = next((c for c in df.columns if str(c).lower() in ["product_name", "product", "item_name", "title"]), None)
        cust_col = next((c for c in df.columns if str(c).lower() in ["customer_id", "customer_name", "user_id"]), None)
        chan_col = next((c for c in df.columns if str(c).lower() in ["acquisition_channel", "channel", "source"]), None)

        total_orders = len(df)
        
        # Revenue metrics
        total_revenue = 0.0
        aov = 0.0
        if rev_col:
            rev_s = clean_convertible_string_to_numeric(df[rev_col])
            total_revenue = float(rev_s.sum())
            aov = float(rev_s.mean()) if len(rev_s) > 0 else 0.0

        # Profit metrics
        total_profit = 0.0
        profit_margin_pct = 0.0
        if prof_col:
            prof_s = clean_convertible_string_to_numeric(df[prof_col])
            total_profit = float(prof_s.sum())
            if total_revenue > 0:
                profit_margin_pct = round((total_profit / total_revenue) * 100, 2)

        # Quantity
        total_units = 0
        if qty_col:
            qty_s = clean_convertible_string_to_numeric(df[qty_col])
            total_units = int(qty_s.sum())

        analytics["kpis"] = {
            "total_revenue": round(total_revenue, 2),
            "average_order_value": round(aov, 2),
            "total_orders": total_orders,
            "total_units_sold": total_units,
            "total_profit": round(total_profit, 2),
            "profit_margin_pct": profit_margin_pct
        }

        # Revenue by Category
        if cat_col and rev_col:
            cat_df = pd.DataFrame({
                "category": df[cat_col].astype(str),
                "revenue": clean_convertible_string_to_numeric(df[rev_col]),
                "profit": clean_convertible_string_to_numeric(df[prof_col]) if prof_col else 0.0
            }).groupby("category").agg({"revenue": "sum", "profit": "sum"}).reset_index()
            
            cat_df = cat_df.sort_values(by="revenue", ascending=False)
            analytics["revenue_by_category"] = [
                {
                    "category": str(r["category"]),
                    "revenue": round(float(r["revenue"]), 2),
                    "profit": round(float(r["profit"]), 2),
                    "margin_pct": round((float(r["profit"]) / float(r["revenue"]) * 100), 1) if float(r["revenue"]) > 0 else 0.0,
                    "share_pct": round((float(r["revenue"]) / total_revenue * 100), 1) if total_revenue > 0 else 0.0
                }
                for _, r in cat_df.iterrows()
            ]

        # Revenue by Region
        if reg_col and rev_col:
            reg_df = pd.DataFrame({
                "region": df[reg_col].astype(str),
                "revenue": clean_convertible_string_to_numeric(df[rev_col])
            }).groupby("region")["revenue"].sum().reset_index().sort_values(by="revenue", ascending=False)
            
            analytics["revenue_by_region"] = [
                {
                    "region": str(r["region"]),
                    "revenue": round(float(r["revenue"]), 2),
                    "share_pct": round((float(r["revenue"]) / total_revenue * 100), 1) if total_revenue > 0 else 0.0
                }
                for _, r in reg_df.iterrows()
            ]

        # Top Products
        if prod_col and rev_col:
            prod_df = pd.DataFrame({
                "product": df[prod_col].astype(str),
                "revenue": clean_convertible_string_to_numeric(df[rev_col]),
                "profit": clean_convertible_string_to_numeric(df[prof_col]) if prof_col else 0.0
            }).groupby("product").agg({"revenue": "sum", "profit": "sum", "product": "count"}).rename(columns={"product": "orders"}).reset_index()
            
            prod_df = prod_df.sort_values(by="revenue", ascending=False).head(5)
            analytics["top_products"] = [
                {
                    "product": str(r["product"]),
                    "orders": int(r["orders"]),
                    "revenue": round(float(r["revenue"]), 2),
                    "profit": round(float(r["profit"]), 2)
                }
                for _, r in prod_df.iterrows()
            ]

        # Customer Analytics
        if cust_col and rev_col:
            cust_df = pd.DataFrame({
                "customer": df[cust_col].astype(str),
                "revenue": clean_convertible_string_to_numeric(df[rev_col])
            }).groupby("customer").agg({"revenue": ["sum", "count"]}).reset_index()
            cust_df.columns = ["customer", "total_spent", "order_count"]
            
            unique_customers = len(cust_df)
            repeat_customers = int((cust_df["order_count"] > 1).sum())
            repeat_rate = round((repeat_customers / unique_customers * 100), 1) if unique_customers > 0 else 0.0

            top_cust = cust_df.sort_values(by="total_spent", ascending=False).head(5)
            analytics["customer_metrics"] = {
                "unique_customers": unique_customers,
                "repeat_customers": repeat_customers,
                "repeat_rate_pct": repeat_rate,
                "avg_clv": round(total_revenue / unique_customers, 2) if unique_customers > 0 else 0.0,
                "top_customers": [
                    {
                        "customer_id": str(r["customer"]),
                        "total_spent": round(float(r["total_spent"]), 2),
                        "order_count": int(r["order_count"])
                    }
                    for _, r in top_cust.iterrows()
                ]
            }

        # Acquisition Channel
        if chan_col and rev_col:
            chan_df = pd.DataFrame({
                "channel": df[chan_col].astype(str),
                "revenue": clean_convertible_string_to_numeric(df[rev_col])
            }).groupby("channel")["revenue"].agg(["sum", "count"]).reset_index().rename(columns={"sum": "revenue", "count": "orders"})
            chan_df = chan_df.sort_values(by="revenue", ascending=False)
            
            analytics["acquisition_channels"] = [
                {
                    "channel": str(r["channel"]),
                    "orders": int(r["orders"]),
                    "revenue": round(float(r["revenue"]), 2),
                    "share_pct": round((float(r["revenue"]) / total_revenue * 100), 1) if total_revenue > 0 else 0.0
                }
                for _, r in chan_df.iterrows()
            ]

        return analytics

    @staticmethod
    def _compute_workforce_analytics(df: pd.DataFrame) -> Dict[str, Any]:
        sal_col = next((c for c in df.columns if "salary" in str(c).lower() or "wage" in str(c).lower()), None)
        dept_col = next((c for c in df.columns if "dept" in str(c).lower() or "department" in str(c).lower()), None)
        
        sal_s = clean_convertible_string_to_numeric(df[sal_col]) if sal_col else pd.Series([0])
        return {
            "kpis": {
                "headcount": len(df),
                "avg_salary": round(float(sal_s.mean()), 2),
                "total_payroll": round(float(sal_s.sum()), 2)
            }
        }

    @staticmethod
    def _compute_product_analytics(df: pd.DataFrame) -> Dict[str, Any]:
        return {
            "kpis": {
                "total_products": len(df),
                "unique_skus": int(df.iloc[:, 0].nunique())
            }
        }

    @staticmethod
    def _compute_generic_analytics(df: pd.DataFrame) -> Dict[str, Any]:
        return {
            "kpis": {
                "total_records": len(df),
                "total_features": len(df.columns)
            }
        }
