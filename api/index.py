# api/index.py — Vercel Serverless Function Entrypoint for FastAPI
import os
import sys
from pathlib import Path

# Ensure project root is on Python module search path
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# Import the main FastAPI application
from backend.app.main import app

# Export for Vercel WSGI / ASGI handler
app = app
