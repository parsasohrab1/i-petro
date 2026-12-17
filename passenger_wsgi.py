"""Passenger WSGI entry point for i-Petro on cPanel.

Configure Setup Python App:
  startup file: passenger_wsgi.py
  entry point: application

Passenger speaks WSGI. a2wsgi adapts the FastAPI ASGI app at this boundary.
The FastAPI lifespan hook is not emitted by WSGI servers, so initialize the
PostgreSQL schema explicitly here.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from server import db
from server.app import app
from a2wsgi import ASGIMiddleware

db.init_schema()
application = ASGIMiddleware(app, wait_time=30.0)
