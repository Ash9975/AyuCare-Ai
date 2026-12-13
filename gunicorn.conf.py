"""Gunicorn settings for production.

The Procfile stays exactly ``web: gunicorn backend.main:app``; gunicorn picks
this file up automatically from the working directory, so the tunables live
here instead of being spelled out on the command line.

Why these values:

``timeout = 120``
    The chat/extraction routes block a worker for up to ``LLM_TIMEOUT``
    (60s by default) plus 30s of slack while the async client runs on the
    background event loop. Gunicorn's 30s default would kill the worker
    mid-request and the browser would see a 502.

``workers = 1``, ``threads = 8``
    ``backend.services.auth_service`` falls back to a per-process random
    ``JWT_SECRET_KEY`` when the variable is unset; more than one worker would
    then mint different secrets and reject each other's tokens. One process
    also keeps the RSS inside Render's 512MB free-tier limit (the numpy /
    pandas / scikit-learn import alone is ~150MB). Threads -- which switch
    gunicorn to the ``gthread`` worker -- provide the concurrency, and every
    Flask route here is synchronous and thread-safe.

``bind = 0.0.0.0:$PORT``
    Render routes traffic to the ``PORT`` environment variable.
"""
import os

bind = "0.0.0.0:%s" % os.getenv("PORT", "8000")
workers = int(os.getenv("WEB_CONCURRENCY", "1"))
threads = int(os.getenv("GUNICORN_THREADS", "8"))
timeout = int(os.getenv("GUNICORN_TIMEOUT", "120"))
graceful_timeout = 30
keepalive = 5

accesslog = "-"
errorlog = "-"
