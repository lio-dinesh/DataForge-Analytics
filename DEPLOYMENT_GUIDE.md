# DataForge Analytics — Cloud Deployment & Production Guide 🚀

This guide explains how to deploy **DataForge Analytics** with the **Backend on Render** and the **Frontend on Vercel**.

---

## 🏗️ Architecture Overview

```text
┌──────────────────────────────────────┐       API Requests       ┌──────────────────────────────────────┐
│       Frontend (Hosted on Vercel)    │ ───────────────────────> │      Backend (Hosted on Render)      │
│   • HTML5 / CSS3 / Vanilla JS        │                          │   • Python 3.12+ / FastAPI           │
│   • Chart.js Visualizations          │                          │   • DuckDB Analytical SQL            │
│   • URL: your-app.vercel.app         │                          │   • URL: your-api.onrender.com       │
└──────────────────────────────────────┘                          └──────────────────────────────────────┘
```

---

## Part 1: Deploy Backend on Render

1. **Sign in to Render**: Go to [render.com](https://render.com/) and log in with your GitHub account.
2. Click **"New +"** $\to$ **"Web Service"**.
3. Select your repository: **`https://github.com/lio-dinesh/DataForge-Analytics.git`**.
4. Configure the Web Service settings:
   - **Name**: `dataforge-analytics-api` (or any custom name)
   - **Region**: Oregon (US West) or nearest to you
   - **Branch**: `main`
   - **Runtime**: `Python 3`
   - **Build Command**:
     ```bash
     pip install -r requirements.txt
     ```
   - **Start Command**:
     ```bash
     uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT
     ```
   - **Instance Type**: `Free`
5. Click **"Create Web Service"**.
6. Once deployed, Render will provide your public backend URL, for example:  
   `https://dataforge-analytics-api.onrender.com`
7. Verify by visiting `https://dataforge-analytics-api.onrender.com/api/health` in your browser. You should receive:
   ```json
   {"status":"healthy","service":"DataForge Analytics","version":"1.0.0"}
   ```

---

## Part 2: Deploy Frontend on Vercel

1. **Sign in to Vercel**: Go to [vercel.com](https://vercel.com/) and log in with your GitHub account.
2. Click **"Add New..."** $\to$ **"Project"**.
3. Import your repository: **`lio-dinesh/DataForge-Analytics`**.
4. In the Project Configuration:
   - **Framework Preset**: `Other`
   - **Root Directory**: `./` (leave default)
   - **Build & Development Settings**: Defaults (`vercel.json` will automatically configure routing)
5. Click **"Deploy"**.
6. Vercel will build and assign your domain, e.g.:  
   `https://dataforge-analytics.vercel.app`

---

## Part 3: Connecting Frontend to Backend

You have two simple options to link your Vercel frontend with your Render backend:

### Option A: Direct URL Parameter / Setting (Instant)
Open your Vercel workspace with the `backend` parameter:
```text
https://your-vercel-app.vercel.app/app?backend=https://your-render-api.onrender.com
```
*The URL is automatically saved to browser storage, so all subsequent visits connect directly to your live Render backend!*

### Option B: Vercel Proxy Rewrite
In `vercel.json`, uncomment the rewrite rule to automatically proxy `/api/:path*` to your Render URL:
```json
{
  "rewrites": [
    {
      "source": "/api/:path*",
      "destination": "https://dataforge-analytics-api.onrender.com/api/:path*"
    }
  ]
}
```

---

## 🧪 Validating Raw Data Ingestion & Automated Cleaning

Once deployed, you can verify your data processing workflows:

1. **Upload / Load Dataset**:
   - Open your Vercel frontend app.
   - Upload any raw CSV/Excel file or click **"⚡ Reload Demo Data"**.
2. **Quality Assessment**:
   - Inspect the **Data Quality Score (0–100)** calculated across Completeness, Uniqueness, Validity, Consistency, Schema, and Outlier health.
3. **Automated Cleaning Pipeline**:
   - Go to **"Cleaning Lab"** and click **"Apply Cleaning Rules"**.
   - Notice missing values imputed, duplicate rows eliminated, string currency/percentages parsed, and date formats normalized with **100% traceable audit logs**.
4. **DuckDB SQL & Business EDA**:
   - Execute CTEs and analytical queries in the **SQL Workbench** with instant charts.
   - Review automatically generated business insights and download executive reports.

---

## ✅ Ready for Production & Portfolio Demonstrations
Both frontend and backend are decoupled, stateless, and cloud-ready for high-speed performance and live demonstrations.
