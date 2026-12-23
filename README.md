# DevFuel

DevFuel is a developer productivity dashboard that tracks your GitHub activity and provides statistics about your contributions across public repositories.

## Prerequisites

- Python 3.11+
- A GitHub account

## Setup

### 1. Create a GitHub Personal Access Token

1. Go to **Settings > Developer settings > Personal access tokens > Tokens (classic)** on GitHub.
2. Click **Generate new token (classic)**.
3. Give it a descriptive name (e.g. "DevFuel").
4. **Do not select any scopes.** A classic token with no scopes is sufficient because DevFuel only reads public repository data.
5. Click **Generate token** and copy the value.

### 2. Configure the Backend

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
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

### 3. Configure the Frontend

```bash
cd frontend
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

## Running

### Backend (port 8000)

```bash
cd backend
.venv/Scripts/activate   # or source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

### Frontend (port 8501)

```bash
cd frontend
.venv/Scripts/activate   # or source .venv/bin/activate
streamlit run app.py --server.port 8501
```

## Testing

```bash
cd backend
.venv/Scripts/activate
pytest
```

```bash
cd frontend
.venv/Scripts/activate
pytest
```

## Linting

```bash
cd backend
.venv/Scripts/activate
ruff check .
ruff format --check .
```
