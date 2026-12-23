# DevFuel

DevFuel is a local, single-user app that logs coffee and gym sessions, syncs
GitHub commits, and shows whether coffee and gym habits correlate with commit
frequency.

## Prerequisites

- Python 3.11+
- A GitHub account (for commit syncing)

## Setup

### 1. Create a GitHub Personal Access Token

1. Go to **Settings > Developer settings > Personal access tokens > Tokens (classic)** on GitHub.
2. Click **Generate new token (classic)**.
3. Give it a descriptive name (e.g. "DevFuel").
4. **Do not select any scopes.** A classic token with no scopes is sufficient because DevFuel only reads public repository data.
5. Click **Generate token** and copy the value.

### 2. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Copy the example environment file and fill in your values:

```bash
cp .env.example .env
```

Edit `.env`:

```
GITHUB_TOKEN=ghp_your_token_here
GITHUB_USERNAME=your_github_username
DATABASE_URL=sqlite:///devfuel.db
```

### 3. Frontend

```bash
cd frontend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

## Running

### Backend (port 8000)

```bash
cd backend
.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

### Frontend (port 8501)

```bash
cd frontend
.venv\Scripts\python -m streamlit run app.py --server.port 8501 --server.address 127.0.0.1
```

The app has no login and must not be open to the network.

## Testing

```bash
cd backend
.venv\Scripts\python -m pytest tests/ -v
```

```bash
cd frontend
.venv\Scripts\python -m pytest tests/ -v
```

## Linting

```bash
cd backend
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
```
