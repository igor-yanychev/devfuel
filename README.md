# DevFuel

[![tests](https://github.com/igor-yanychev/devfuel/actions/workflows/tests.yml/badge.svg)](https://github.com/igor-yanychev/devfuel/actions/workflows/tests.yml)
[![kubernetes](https://github.com/igor-yanychev/devfuel/actions/workflows/kubernetes.yml/badge.svg)](https://github.com/igor-yanychev/devfuel/actions/workflows/kubernetes.yml)

Do coffee and gym help me write more code? DevFuel is a small local app that
logs coffee and gym sessions, syncs my GitHub commits, and shows how they
relate.

![Dashboard with sample data](docs/dashboard.png)

*Sample data.*

## Features

- Log coffee and gym sessions, see recent entries and delete them
- Sync commits from your public GitHub repos
- Dashboard for the last 7, 30 or 90 days with totals and a daily chart
- Correlation of coffee and gym time with commits
- REST API with interactive docs at `/docs`
- Runs locally or on Kubernetes

## Tech stack

| Part | Tools |
|------|-------|
| Backend | Python, FastAPI, SQLModel, SQLite, PyGithub |
| Frontend | Streamlit, Plotly |
| Quality | pytest, Ruff, GitHub Actions |
| Deployment | Docker, Kubernetes |

## How it works

```
Streamlit (8501)  ->  FastAPI (8000)  ->  SQLite
                           |
                           +->  GitHub API (commit sync)
```

- Times are stored in UTC and grouped by day in your local timezone.
- The correlation is Pearson's r on daily values. It needs at least 7 days of
  data, and it does not prove that one thing causes the other.
- The sync skips empty repos and commits it already has, and shows a clear
  message for a bad token or a rate limit.

## Setup

You need Python 3.13 and a GitHub account. The commands are for Windows
PowerShell. On macOS and Linux, use `.venv/bin/python` instead of
`.venv\Scripts\python`.

### 1. GitHub token

1. On GitHub, open **Settings > Developer settings > Personal access tokens > Tokens (classic)**.
2. Click **Generate new token (classic)**.
3. **Do not select any scopes.** DevFuel only reads public data.
4. Copy the token.

### 2. Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
cp .env.example .env
```

Put your token and GitHub username in `backend/.env`. Git ignores this file.

```powershell
.venv\Scripts\python -m uvicorn app.main:app --port 8000
```

### 3. Frontend

Open a second terminal. The frontend needs its own virtual environment.

```powershell
cd frontend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app.py --server.port 8501 --server.address 127.0.0.1
```

Open http://127.0.0.1:8501. The app has no login, so keep it on your own
computer.

## Run on Kubernetes

You need Docker, `kubectl` and [kind](https://kind.sigs.k8s.io/), which runs a
small Kubernetes cluster on your computer.

```bash
docker build -t devfuel-backend:local backend
docker build -t devfuel-frontend:local frontend

kind create cluster
kind load docker-image devfuel-backend:local devfuel-frontend:local

kubectl create secret generic devfuel-github --from-env-file=backend/.env
kubectl apply -f k8s/
kubectl port-forward service/frontend 8501:8501
```

Open http://127.0.0.1:8501. Without the secret the app still works, but the
GitHub sync does not.

- The database is on a persistent volume, so data survives a pod restart.
- The backend runs as one pod, because SQLite allows only one writer.
- Both apps have health checks and memory limits, and do not run as root.
- Set your timezone in `k8s/config.yaml`.

On every push, GitHub Actions deploys the app to a new cluster, adds a coffee,
deletes the backend pod and checks that the coffee is still there.

## Tests

Run in `backend` or `frontend`:

```powershell
.venv\Scripts\python -m pytest
```

Lint, in `backend`:

```powershell
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
```
