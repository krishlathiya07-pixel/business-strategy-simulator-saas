from typing import List, Dict, Any, Optional
import random
import uuid
from collections import OrderedDict
from sqlalchemy.orm import Session
from backend.app.models.simulation import GameSession, GameHistory, User
from backend.app.services.agent_service import decide_agent_action
from backend.environment import BusinessStrategyEnv
from backend.goldiq_env import GoldiQEnv

class SimulationService:
    def _create_env(self, task: str, seed: int = 42, difficulty: str = "medium"):
        if task == "goldiq_ceo":
            return GoldiQEnv(task=task, seed=seed, difficulty=difficulty)
        return BusinessStrategyEnv(task=task, seed=seed, difficulty=difficulty)

    def _get_env_for_session(self, session: GameSession):
        env = self._create_env(
            task=session.task,
            seed=42,
            difficulty=session.state_data.get("difficulty", "medium")
        )
        env.load_state(session.state_data)
        # Load history into env
        env.history = [
            {
                "quarter": h.quarter,
                "action": h.action,
                "amount": h.amount,
                "profit": h.profit,
                "market_share": h.market_share,
                "market_rank": h.market_rank,
                "reward": h.reward,
                "event": h.event_name
            } for h in session.history
        ]
        return env

    def get_state(self, db: Session, user_id: int) -> Dict[str, Any]:
        session = db.query(GameSession).filter(
            GameSession.user_id == user_id,
            GameSession.is_done == False
        ).order_by(GameSession.updated_at.desc()).first()
        
        if not session:
            # Auto-reset if no active session
            return self.reset(db, user_id, "grow_market_share", 42, "medium")
        
        return self._with_charts(session)

    def step(self, db: Session, user_id: int, action: str, amount: float) -> Dict[str, Any]:
        session = db.query(GameSession).filter(
            GameSession.user_id == user_id,
            GameSession.is_done == False
        ).order_by(GameSession.updated_at.desc()).first()
        
        if not session:
            raise Exception("No active simulation session found")
            
        env = self._get_env_for_session(session)
        state = env.step(action, amount)
        
        # Save history
        history_entry = GameHistory(
            session_id=session.id,
            quarter=state["quarter"],
            action=action,
            amount=amount,
            profit=state["profit"],
            market_share=state["market_share"],
            market_rank=state["market_rank"],
            reward=state.get("reward", 0),
            event_name=state.get("current_event", {}).get("name") if state.get("current_event") else None
        )
        db.add(history_entry)
        
        # Update session
        session.current_quarter = state["quarter"]
        session.is_done = state["done"]
        session.state_data = state
        db.commit()
        db.refresh(session)
        
        return self._with_charts(session)

    def reset(self, db: Session, user_id: int, task: str, seed: Optional[int], difficulty: str = "medium") -> Dict[str, Any]:
        # Mark old sessions as done
        db.query(GameSession).filter(
            GameSession.user_id == user_id,
            GameSession.is_done == False
        ).update({"is_done": True})
        
        env = self._create_env(task=task, seed=seed or 42, difficulty=difficulty)
        state = env.reset()
        
        session = GameSession(
            session_id=str(uuid.uuid4()),
            user_id=user_id,
            task=task,
            industry=state["industry"],
            current_quarter=0,
            max_quarters=state["max_quarters"],
            state_data=state
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        
        return self._with_charts(session)

    def get_history(self, db: Session, user_id: int) -> List[Dict[str, Any]]:
        session = db.query(GameSession).filter(
            GameSession.user_id == user_id
        ).order_by(GameSession.updated_at.desc()).first()
        
        if not session:
            return []
            
        return [
            {
                "quarter": h.quarter,
                "action": h.action,
                "amount": h.amount,
                "profit": h.profit,
                "market_share": h.market_share,
                "market_rank": h.market_rank,
                "event": h.event_name
            } for h in session.history
        ]

    def _with_charts(self, session: GameSession) -> Dict[str, Any]:
        history = sorted(session.history, key=lambda x: x.quarter)
        
        # Initial point
        rev_hist = [session.state_data.get("revenue", 0)] if not history else []
        prof_hist = [session.state_data.get("profit", 0)] if not history else []
        share_hist = [session.state_data.get("market_share", 0) * 100] if not history else []
        
        for h in history:
            rev_hist.append(h.profit + (session.state_data.get("costs", 0))) # Simplified for chart
            prof_hist.append(h.profit)
            share_hist.append(h.market_share * 100)
            
        # Reconstruct news feed from history
        news_feed = []
        for h in reversed(history):
            if h.event_name:
                news_feed.append({"q": h.quarter, "text": f"Event: {h.event_name}"})
        
        return {
            **session.state_data,
            "chart_revenue": rev_hist,
            "chart_profit": prof_hist,
            "chart_share": share_hist,
            "news_feed": news_feed[:20]
        }

    # ─── Guest Demo Mode (in-memory, no signup required) ─────────────────────
    _guest_sessions: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
    _agent_sessions: "OrderedDict[str, BusinessStrategyEnv]" = OrderedDict()
    _MAX_MEMORY_SESSIONS = 500

    def _evict_if_needed(self, store: OrderedDict):
        while len(store) >= self._MAX_MEMORY_SESSIONS:
            store.popitem(last=False)

    def _build_guest_response(self, guest_id: str, session_obj: Dict[str, Any]) -> Dict[str, Any]:
        env: BusinessStrategyEnv = session_obj["env"]
        history: List[Dict[str, Any]] = session_obj["history"]
        state = env.state_data
        return {
            **state,
            "guest_id": guest_id,
            "chart_revenue": [h["revenue"] for h in history] if history else [state.get("revenue", 0)],
            "chart_profit": [h["profit"] for h in history] if history else [state.get("profit", 0)],
            "chart_share": [h["market_share"] * 100 for h in history] if history else [state.get("market_share", 0) * 100],
            "news_feed": [
                {"q": h["quarter"], "text": f"Event: {h['event']}"}
                for h in reversed(history)
                if h.get("event")
            ][:20],
        }

    def guest_reset(
        self,
        guest_id: Optional[str] = None,
        task: str = "grow_market_share",
        seed: Optional[int] = 42,
        difficulty: str = "medium",
    ) -> Dict[str, Any]:
        gid = guest_id or str(uuid.uuid4())
        if gid not in self._guest_sessions:
            self._evict_if_needed(self._guest_sessions)
        env = self._create_env(task=task, seed=seed or 42, difficulty=difficulty)
        state = env.reset()
        self._guest_sessions[gid] = {
            "env": env,
            "history": [{
                "quarter": 0,
                "action": "init",
                "amount": 0,
                "revenue": state["revenue"],
                "profit": state["profit"],
                "market_share": state["market_share"],
                "market_rank": state["market_rank"],
                "event": None,
            }],
        }
        self._guest_sessions.move_to_end(gid)
        return self._build_guest_response(gid, self._guest_sessions[gid])

    def guest_get_state(
        self,
        guest_id: Optional[str] = None,
        task: str = "grow_market_share",
        difficulty: str = "medium",
    ) -> Dict[str, Any]:
        if guest_id and guest_id in self._guest_sessions:
            self._guest_sessions.move_to_end(guest_id)
            return self._build_guest_response(guest_id, self._guest_sessions[guest_id])
        return self.guest_reset(guest_id=guest_id, task=task, difficulty=difficulty)

    def guest_step(self, guest_id: str, action: str, amount: float) -> Dict[str, Any]:
        if guest_id not in self._guest_sessions:
            self.guest_reset(guest_id=guest_id)
        session_obj = self._guest_sessions[guest_id]
        env: BusinessStrategyEnv = session_obj["env"]
        state = env.step(action, amount)
        session_obj["history"].append({
            "quarter": state["quarter"],
            "action": action,
            "amount": amount,
            "revenue": state["revenue"],
            "profit": state["profit"],
            "market_share": state["market_share"],
            "market_rank": state["market_rank"],
            "event": state.get("news") if state.get("news") and ":" in state.get("news", "") else None,
        })
        self._guest_sessions.move_to_end(guest_id)
        return self._build_guest_response(guest_id, session_obj)

    def guest_get_history(self, guest_id: Optional[str]) -> List[Dict[str, Any]]:
        if not guest_id or guest_id not in self._guest_sessions:
            return []
        return [h for h in self._guest_sessions[guest_id]["history"] if h["quarter"] > 0]

    # ─── Watch Agent Mode (public rule-based step-by-step) ───────────────────
    def agent_reset(
        self,
        task: str = "grow_market_share",
        seed: Optional[int] = 42,
        difficulty: str = "medium",
    ) -> Dict[str, Any]:
        sid = str(uuid.uuid4())
        self._evict_if_needed(self._agent_sessions)
        env = self._create_env(task=task, seed=seed or 42, difficulty=difficulty)
        state = env.reset()
        self._agent_sessions[sid] = env
        return {"session_id": sid, "state": state}

    def agent_step(
        self,
        session_id: Optional[str] = None,
        task: str = "grow_market_share",
        seed: Optional[int] = 42,
        difficulty: str = "medium",
    ) -> Dict[str, Any]:
        sid = session_id
        if not sid or sid not in self._agent_sessions:
            sid = str(uuid.uuid4())
            self._evict_if_needed(self._agent_sessions)
            self._agent_sessions[sid] = self._create_env(
                task=task, seed=seed or 42, difficulty=difficulty
            )
        env = self._agent_sessions[sid]
        self._agent_sessions.move_to_end(sid)

        observation = env.state_data.copy()
        if env.done:
            breakdown = self._compute_reward_breakdown(observation)
            return {
                "session_id": sid,
                "observation": observation,
                "action": {"action": "none", "amount": 0.0},
                "reason": "Episode already finished; reset to run again.",
                "reward": float(observation.get("reward", 0.0)),
                "reward_breakdown": breakdown,
                "new_state": observation,
                "done": True,
            }

        action, amount, reason = decide_agent_action(observation, env.task)
        new_state = env.step(action, amount)
        breakdown = self._compute_reward_breakdown(new_state)
        return {
            "session_id": sid,
            "observation": observation,
            "action": {"action": action, "amount": amount},
            "reason": reason,
            "reward": float(new_state.get("reward", 0.0)),
            "reward_breakdown": breakdown,
            "new_state": new_state,
            "done": bool(new_state.get("done", False)),
        }

    def _compute_reward_breakdown(self, state: Dict[str, Any]) -> Dict[str, float]:
        if state.get("task") == "goldiq_ceo":
            g = state.get("goldiq_metrics") or {}
            profit_points = round(float(state.get("profit", 0.0)) / 5000.0, 3)
            orders_points = round(float(g.get("orders_per_month", 12)) / 10.0, 3)
            rating_points = round(float(g.get("reviews_rating", 4.75)) / 2.5, 3)
            total = round(max(profit_points + orders_points + rating_points, 0.0), 3)
            return {
                "profit_points": profit_points,
                "orders_points": orders_points,
                "rating_points": rating_points,
                "total": total,
            }
        profit_points = round(float(state.get("profit", 0.0)) / 50000.0, 3)
        share_points = round(float(state.get("market_share", 0.0)) * 5.0, 3)
        csat_points = round(float(state.get("customer_satisfaction", 0.0)) * 2.0, 3)
        total = round(max(profit_points + share_points + csat_points, 0.0), 3)
        return {
            "profit_points": profit_points,
            "share_points": share_points,
            "csat_points": csat_points,
            "total": total,
        }

    def agent_compare(
        self,
        task: str = "grow_market_share",
        seed: Optional[int] = 42,
        difficulty: str = "medium",
    ) -> Dict[str, Any]:
        used_seed = seed if seed is not None else 42

        # Run Rule-Based Agent
        rule_env = self._create_env(task=task, seed=used_seed, difficulty=difficulty)
        rule_state = rule_env.reset()
        rule_total = 0.0
        while not rule_state.get("done", False):
            action, amount, _ = decide_agent_action(rule_state, task)
            rule_state = rule_env.step(action, amount)
            rule_total += float(rule_state.get("reward", 0.0))

        # Run Random Agent on identical seed and task
        rng = random.Random(used_seed)
        rand_env = self._create_env(task=task, seed=used_seed, difficulty=difficulty)
        rand_state = rand_env.reset()
        rand_total = 0.0
        actions_pool = GoldiQEnv.ACTIONS if task == "goldiq_ceo" else BusinessStrategyEnv.ACTIONS
        amounts_pool = [0, 250, 350, 500] if task == "goldiq_ceo" else [0, 3000, 5000, 8000]
        while not rand_state.get("done", False):
            action = rng.choice(actions_pool)
            amount = float(rng.choice(amounts_pool))
            rand_state = rand_env.step(action, amount)
            rand_total += float(rand_state.get("reward", 0.0))

        rule_total = round(rule_total, 3)
        rand_total = round(rand_total, 3)
        if rule_total > rand_total:
            winner = "rule_agent"
        elif rand_total > rule_total:
            winner = "random_agent"
        else:
            winner = "tie"

        return {
            "task": task,
            "seed": used_seed,
            "difficulty": difficulty,
            "rule_agent": {
                "final_profit": round(float(rule_state["profit"]), 2),
                "final_share": float(rule_state["market_share"]),
                "final_rank": int(rule_state["market_rank"]),
                "quarters": int(rule_state["quarter"]),
                "total_reward": rule_total,
            },
            "random_agent": {
                "final_profit": round(float(rand_state["profit"]), 2),
                "final_share": float(rand_state["market_share"]),
                "final_rank": int(rand_state["market_rank"]),
                "quarters": int(rand_state["quarter"]),
                "total_reward": rand_total,
            },
            "winner": winner,
        }

simulation_service = SimulationService()
