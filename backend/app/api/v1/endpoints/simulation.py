from fastapi import APIRouter, Depends, HTTPException, Query, Request
from typing import Any, List, Optional
from sqlalchemy.orm import Session
from backend.app.api import deps
from backend.app.core.limiter import limiter
from backend.app.db.session import get_db
from backend.app.models.simulation import User
from backend.app.services.simulation_service import simulation_service
from backend.app.schemas.simulation import (
    SimulationStep,
    SimulationState,
    SimulationReset,
    GuestSimulationReset,
    GuestSimulationStep,
    GuestSimulationState,
    AgentResetRequest,
    AgentStepRequest,
    AgentStepResponse,
    AgentCompareRequest,
    AgentCompareResponse,
    TaskType,
    DifficultyType,
)

router = APIRouter()

@router.get("/state", response_model=SimulationState)
def get_state(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Get the current simulation state for the logged-in user.
    """
    return simulation_service.get_state(db, current_user.id)

@router.post("/step", response_model=SimulationState)
def take_step(
    step: SimulationStep,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Take a simulation step.
    """
    return simulation_service.step(db, current_user.id, step.action, step.amount)

@router.post("/reset", response_model=SimulationState)
def reset_simulation(
    reset: SimulationReset,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Reset the simulation.
    """
    return simulation_service.reset(db, current_user.id, reset.task, reset.seed, reset.difficulty)

@router.get("/history")
def get_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Get the simulation history for the current session.
    """
    return {"history": simulation_service.get_history(db, current_user.id)}

@router.get("/leaderboard")
def get_leaderboard(
    db: Session = Depends(get_db)
) -> Any:
    """
    Get the global leaderboard based on rewards.
    """
    # Simple leaderboard implementation: Top 10 history records by reward
    from backend.app.models.simulation import GameHistory, User, GameSession
    results = db.query(GameHistory, User.full_name).join(GameSession, GameHistory.session_id == GameSession.id).join(User, GameSession.user_id == User.id).order_by(GameHistory.reward.desc()).limit(10).all()
    
    leaderboard = []
    for h, name in results:
        leaderboard.append({
            "name": name,
            "reward": h.reward,
            "quarter": h.quarter,
            "profit": h.profit
        })
    return {"leaderboard": leaderboard}


# ─── Public Guest Demo Endpoints (No Login Required) ─────────────────────────

@router.get("/guest/state", response_model=GuestSimulationState)
@limiter.limit("60/minute")
def get_guest_state(
    request: Request,
    guest_id: Optional[str] = Query(default=None, max_length=64),
    task: TaskType = Query(default="grow_market_share"),
    difficulty: DifficultyType = Query(default="medium"),
) -> Any:
    """Get or initialize a guest simulation session without authentication."""
    return simulation_service.guest_get_state(guest_id=guest_id, task=task, difficulty=difficulty)


@router.post("/guest/step", response_model=GuestSimulationState)
@limiter.limit("60/minute")
def take_guest_step(request: Request, step: GuestSimulationStep) -> Any:
    """Take a simulation step in guest mode."""
    return simulation_service.guest_step(step.guest_id, step.action, step.amount)


@router.post("/guest/reset", response_model=GuestSimulationState)
@limiter.limit("30/minute")
def reset_guest_simulation(request: Request, reset: GuestSimulationReset) -> Any:
    """Reset a guest simulation session."""
    return simulation_service.guest_reset(
        guest_id=reset.guest_id,
        task=reset.task,
        seed=reset.seed,
        difficulty=reset.difficulty,
    )


@router.get("/guest/history")
@limiter.limit("60/minute")
def get_guest_history(
    request: Request,
    guest_id: Optional[str] = Query(default=None, max_length=64),
) -> Any:
    """Get simulation history for a guest session."""
    return {"history": simulation_service.guest_get_history(guest_id)}


# ─── Public Watch Agent Endpoints (Rule-Based, No API Key Required) ──────────

@router.post("/agent-reset")
@limiter.limit("30/minute")
def reset_agent_simulation(request: Request, req: AgentResetRequest) -> Any:
    """Reset and return an initial observation for the Watch Agent workflow."""
    return simulation_service.agent_reset(
        task=req.task,
        seed=req.seed,
        difficulty=req.difficulty,
    )


@router.post("/agent-step", response_model=AgentStepResponse)
@limiter.limit("120/minute")
def step_agent_simulation(request: Request, req: AgentStepRequest) -> Any:
    """Advance the rule-based AI agent by one quarter and return full step trace."""
    return simulation_service.agent_step(
        session_id=req.session_id,
        task=req.task,
        seed=req.seed,
        difficulty=req.difficulty,
    )


@router.post("/agent-compare", response_model=AgentCompareResponse)
@limiter.limit("20/minute")
def compare_agents(request: Request, req: AgentCompareRequest) -> Any:
    """Compare Rule-Based Agent vs Random Agent on the exact same seed and task."""
    return simulation_service.agent_compare(
        task=req.task,
        seed=req.seed,
        difficulty=req.difficulty,
    )
