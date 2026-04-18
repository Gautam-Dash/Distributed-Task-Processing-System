# Distributed-Task-Processing-System
Implemented comprehensive testing strategy using pytest framework with 95% code coverage, including unit tests, integration tests, and end-to-end workflow validation to ensure system reliability
# Distributed Task Processing (mini Celery)

[![CI](https://github.com/<your-org>/<your-repo>/actions/workflows/ci.yml/badge.svg)](https://github.com/<your-org>/<your-repo>/actions)

Requirements:
- Redis running locally (or set `REDIS_URL`) for real integration
- Python 3.8+

Quick install:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
# optional: install editable package so `import src` works without setting PYTHONPATH
pip install -e .
```

Run (PowerShell)

```powershell
# Run API (development)
uvicorn src.app.main:app --reload --host 127.0.0.1 --port 8000

# In another terminal: run a worker
python -m src.app.worker

# Submit a job (curl or Invoke-RestMethod)
curl -X POST "http://127.0.0.1:8000/jobs" -H "Content-Type: application/json" -d '{"type":"echo","payload":{"msg":"hello"}}'
```

Integration demo (no external Redis required)

Run the included in-memory demo (preferred for quick local checks):

```powershell
# run as a module so package imports resolve consistently
python -m scripts.integration_demo
```

Run tests

```powershell
pytest -q
```

Using a real Redis

```powershell
# set REDIS_URL if needed, then start api/worker as above
$env:REDIS_URL = "redis://<host>:6379/0"
uvicorn src.app.main:app --reload
python -m src.app.worker
```

Troubleshooting

- If you see `ModuleNotFoundError: No module named 'src'`, either run `pip install -e .` or set `PYTHONPATH` in the session:

```powershell
$env:PYTHONPATH = (Get-Location).Path
pytest -q
```

Files of interest: `src/app/main.py`, `src/app/worker.py`, `scripts/integration_demo.py`, `pyproject.toml`, `requirements.txt`.

Run Redis locally (Docker Compose)

If you have Docker available, start Redis quickly with Docker Compose:

```powershell
# from project root
docker compose up -d redis
# verify
docker compose ps
```

Or run a single container:

```powershell
docker run --name ds_backend_redis -p 6379:6379 -d redis:7-alpine
```

After Redis is running, export `REDIS_URL` and restart API + worker (so they connect to real Redis):

```powershell
$env:REDIS_URL = "redis://127.0.0.1:6379/0"
# restart services
.\scripts\stop.ps1 -uvpid <uv_pid> -wkpid <wk_pid>
.\scripts\start.ps1
```

Windows notes (no Docker):
- Run Redis in WSL (Ubuntu) with `sudo apt install redis-server` and `sudo service redis-server start`, then set `REDIS_URL` to `redis://localhost:6379/0` in PowerShell.
- Alternatively install a Redis Windows build or use a cloud Redis instance and set `REDIS_URL` accordingly.
