# SmartStore AI — RET-01: Smart Store Incident Manager

Enterprise-grade AI-powered retail incident management, automated service authority dispatch, SLA escalation, predictive maintenance, and Management AI Copilot platform.

## Quick Start (Local Development)

### 1. Backend (FastAPI + SQLAlchemy + Alembic)
```powershell
cd Backend
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe -m app.scripts.seed_data
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

### 2. Frontend (React + TypeScript + Vite + Tailwind CSS)
```powershell
cd Frontend
npm install
npm run dev
```

Open `http://localhost:5173` and use the Demo Role Quick-Sign-In buttons on `/login` (password for all demo users: `SmartStore@2026`).

## Running Tests
```powershell
cd Backend
.\.venv\Scripts\pytest.exe -v
```
