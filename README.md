---
title: BizSim Pro
emoji: 📊
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---

# BizSim Pro — Business Strategy Simulator SaaS

> **Live Demo:** `[Live Demo URL Placeholder]`  
> **CI Status:** `[CI Badge Placeholder — .github/workflows/ci.yml]`  
> **Play it yourself, or watch the AI agent play.**

A full-stack **Business Strategy Simulation** web application built with **FastAPI**, **React (TypeScript + Vite)**, and **SQLAlchemy/Alembic**. Make CEO-level quarterly decisions against reactive AI competitors (`RivalCorp` and `MegaCo`), or watch the rule-based AI agent step through each quarter with live workflow reasoning.

---

## Screenshots

| Guest Play Dashboard (Desktop) | Watch AI Agent Workflow (Desktop) |
|---|---|
| ![Guest Dashboard](docs/screenshots/guest-desktop.png) | ![Watch AI Agent](docs/screenshots/watch-agent-desktop.png) |

| Guest Play (Mobile) | Watch AI Agent (Mobile) |
|---|---|
| ![Guest Mobile](docs/screenshots/guest-mobile.png) | ![Watch Agent Mobile](docs/screenshots/watch-agent-mobile.png) |

## 3 Modes in One Project

1. **Guest Play (`/`)** — Open the app and start playing immediately without creating an account (or sign in via `/login` to save progress to the database and leaderboard).
2. **Watch AI Agent (`/watch-agent`)** — Watch the rule-based AI strategist live in a 5-node workflow (`Observation -> Agent Decision -> Action -> Environment Reacts -> Reward / Grader`) with Play/Pause/Step/Speed/Reset, reward breakdown, and **Compare vs Random**.
3. **OpenEnv API (`openenv/`)** — Standalone OpenEnv-compliant environment (`server.py`, `baseline.py`, `graders.py`, `inference.py`, `openenv.yaml`). Run it directly from the `openenv/` directory:
   ```powershell
   cd openenv
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe baseline.py
   .\.venv\Scripts\python.exe server.py   # http://localhost:7860/health & /docs
   ```

---

## Architecture & Agent Workflow

```mermaid
flowchart LR
  UI["React + Vite Frontend<br/>Guest Play / Watch Agent / Login"] -->|/api/v1| API["FastAPI Backend"]
  API -->|Guest & Agent-Step| MEM["In-Memory Sessions"]
  API -->|Signed-In Career| DB["SQLite / PostgreSQL<br/>SQLAlchemy + Alembic"]
  MEM --> ENV["BusinessStrategyEnv<br/>backend/environment.py"]
  DB --> ENV
  MEM --> AGENT["Rule-Based Strategist<br/>backend/app/services/agent_service.py"]
```

### How the Watch Agent Workflow Runs (`Observation -> Decision -> Action -> Environment -> Reward`)
1. **Observation:** Captures current quarterly metrics (`revenue`, `costs`, `profit`, `market_share`, `customer_satisfaction`, `product_quality`, `market_rank`).
2. **Agent Decision:** `decide_agent_action(state, task)` evaluates profitability, cost-to-revenue ratio, market share, and satisfaction thresholds to produce a plain-English reason.
3. **Action:** Submits the chosen move (`Increase Marketing`, `Invest in R&D`, `Expand Market`, `Cut Costs`, `Raise Prices`, `Lower Prices`) and budget to `BusinessStrategyEnv.step(...)`.
4. **Environment & Competitors React:** Market events roll and reactive competitors (`RivalCorp`, `MegaCo`) respond to your share and pricing.
5. **Reward / Grader:** Computes the step reward, quarterly profit/share deltas, and episode summary (`Total Reward`, `Best Quarter`, `Final Rank`) when `done` is true.

---

## Rule-Based Agent Benchmark (Seed `42`, `medium` difficulty)

| Task | Before Profit | After Profit | Before Share | After Share | Before Total Reward | After Total Reward |
|---|---:|---:|---:|---:|---:|---:|
| `survive` (4Q) | `$20,869.70` | `$20,869.70` | `21.88%` | `21.88%` | `11.190` | `11.190` |
| `grow_market_share` (8Q) | `-$24,038.90` | `+$31,197.66` | `24.77%` | `19.97%` | `21.417` | `24.226` |
| `scale_profitably` (12Q) | `$3,812.72` | `+$11,153.84` | `22.10%` | `21.25%` | `32.415` | `33.605` |

---

## Tech Stack

- **Backend:** Python 3.12, FastAPI, SQLAlchemy, Alembic, Pydantic v2, JWT (`python-jose` + `passlib`), SlowAPI rate limiting
- **Simulation Engine:** `backend/environment.py` (`BusinessStrategyEnv` with reactive competitors and market events) + `backend/app/services/agent_service.py` (rule-based agent with plain-English reasoning)
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Zustand, React Router, Recharts, Lucide Icons

---

## Local Setup (Verified)

> **Prerequisite:** Python 3.12 (`>=3.10,<3.13`), Node.js LTS, and npm.

### 1. Backend (run from the repo root)
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```
- Local SQLite database (`sql_app.db`) is created automatically by Alembic—no `.env` or PostgreSQL setup is required for local development.
- API docs: `http://localhost:8000/docs`

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```
- App URL: `http://localhost:5173` (Vite proxies `/api` requests to `http://localhost:8000`)

---

## Testing & Build

```powershell
# Install test dependencies (pytest, httpx)
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

# Run backend tests
.\.venv\Scripts\python.exe -m pytest backend/tests -v

# Frontend TypeScript check & production build
cd frontend
npm run build
```

---

## Key API Endpoints (`/api/v1`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/simulation/guest/state` | Public | Get or start a guest simulation session |
| `POST` | `/simulation/guest/step` | Public | Submit a strategic action in guest mode |
| `POST` | `/simulation/guest/reset` | Public | Reset a guest session |
| `POST` | `/simulation/agent-reset` | Public | Initialize a Watch Agent episode |
| `POST` | `/simulation/agent-step` | Public | Step the rule-based agent (`observation`, `action`, `reason`, `reward`, `new_state`, `done`) |
| `POST` | `/auth/register` | Public | Register a new user |
| `POST` | `/auth/login/access-token` | Public | Obtain a JWT bearer token |
| `GET` | `/simulation/state` | Bearer | Get active saved simulation state |
| `POST` | `/simulation/step` | Bearer | Advance saved simulation by one quarter |
| `GET` | `/simulation/leaderboard` | Public | Top rewards across saved sessions |

---

## Project Structure

```text
.
├── alembic/                 # Database migrations
├── backend/
│   ├── app/
│   │   ├── api/v1/          # Auth, users, simulation, guest, and agent-step endpoints
│   │   ├── core/            # Settings, JWT security, SlowAPI limiter
│   │   ├── db/              # SQLAlchemy engine & base
│   │   ├── models/          # User, GameSession, GameHistory
│   │   ├── schemas/         # Pydantic request/response schemas
│   │   ├── services/        # SimulationService & rule-based agent_service
│   │   └── main.py          # FastAPI entry point
│   ├── tests/               # Pytest suite (auth, simulation, guest, agent-step, compare)
│   └── environment.py       # BusinessStrategyEnv simulation engine
├── openenv/                 # Standalone OpenEnv environment (server.py, baseline.py, graders.py, openenv.yaml)
├── frontend/
│   └── src/
│       ├── pages/           # WatchAgentPage.tsx
│       ├── services/        # Axios API clients (authApi, simulationApi, guestApi, agentApi)
│       ├── store/           # Zustand auth store
│       └── App.tsx          # Guest & authenticated dashboard + routing
├── requirements.txt         # Runtime Python dependencies
├── requirements-dev.txt     # Test dependencies (pytest, httpx)
├── Procfile                 # Production process command
└── start.sh                 # Production startup script
```
