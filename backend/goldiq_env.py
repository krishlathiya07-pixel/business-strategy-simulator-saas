"""
GoldiQ Mode Simulation Environment — Planning simulator (sample data only).
Models an India-based made-to-order lab-grown diamond ring Etsy shop (LR-0051).
"""

import random
from typing import Any, Dict, List, Optional


GOLDIQ_EVENTS = [
    {
        "name": "Gold Rate Surge (+5%)",
        "emoji": "🪙",
        "description": "Global gold rate jumped +5%, increasing LR-0051 manufacturing cost.",
        "gold_mult": 1.05,
        "orders_delta": 0,
        "conv_delta": 0.0,
        "rating_delta": 0.0,
        "return_delta": 0.0,
        "fee_delta": 0.0,
        "prob": 0.14,
    },
    {
        "name": "Gold Rate Dip (-3%)",
        "emoji": "📉",
        "description": "Gold rate eased -3%, improving unit ring economics.",
        "gold_mult": 0.97,
        "orders_delta": 0,
        "conv_delta": 0.0,
        "rating_delta": 0.0,
        "return_delta": 0.0,
        "fee_delta": 0.0,
        "prob": 0.12,
    },
    {
        "name": "Wedding Season Demand",
        "emoji": "💍",
        "description": "Bridal season lifts lab-grown engagement ring inquiries.",
        "gold_mult": 1.0,
        "orders_delta": 4,
        "conv_delta": 0.25,
        "rating_delta": 0.0,
        "return_delta": 0.0,
        "fee_delta": 0.0,
        "prob": 0.15,
    },
    {
        "name": "Competitor Discounting",
        "emoji": "⚔️",
        "description": "Rival Etsy shops launch 15% promo discounts on hidden halos.",
        "gold_mult": 1.0,
        "orders_delta": -2,
        "conv_delta": -0.22,
        "rating_delta": 0.0,
        "return_delta": 0.0,
        "fee_delta": 0.0,
        "prob": 0.13,
    },
    {
        "name": "Bad Review (Finish / Sizing)",
        "emoji": "⭐",
        "description": "A 1-star review mentions prong finish and ring sizing delay.",
        "gold_mult": 1.0,
        "orders_delta": -1,
        "conv_delta": -0.18,
        "rating_delta": -0.22,
        "return_delta": 0.4,
        "fee_delta": 0.0,
        "prob": 0.12,
    },
    {
        "name": "Ring Return / Resize",
        "emoji": "📦",
        "description": "Custom resize return adds shipping and rework overhead.",
        "gold_mult": 1.0,
        "orders_delta": 0,
        "conv_delta": 0.0,
        "rating_delta": -0.04,
        "return_delta": 1.1,
        "fee_delta": 0.0,
        "prob": 0.11,
    },
    {
        "name": "Etsy Fee Increase (+1%)",
        "emoji": "🧾",
        "description": "Marketplace regulatory & offsite ad fees rise by +1.0%.",
        "gold_mult": 1.0,
        "orders_delta": 0,
        "conv_delta": 0.0,
        "rating_delta": 0.0,
        "return_delta": 0.0,
        "fee_delta": 1.0,
        "prob": 0.08,
    },
    {
        "name": "Viral Instagram Reel",
        "emoji": "📱",
        "description": "LR-0051 sparkle reel goes viral, lifting organic Etsy traffic.",
        "gold_mult": 1.0,
        "orders_delta": 5,
        "conv_delta": 0.30,
        "rating_delta": 0.02,
        "return_delta": 0.0,
        "fee_delta": 0.0,
        "prob": 0.10,
    },
]

GOLDIQ_COMPETITORS = [
    {
        "name": "LuxeLabStudio",
        "emoji": "💎",
        "strategy": "aggressive",
        "market_share": 0.24,
        "strength": "ads",
        "description": "High-volume Etsy lab-diamond shop running heavy promos.",
    },
    {
        "name": "JaipurGemsCo",
        "emoji": "🪷",
        "strategy": "defensive",
        "market_share": 0.36,
        "strength": "craft",
        "description": "Established India-based made-to-order 14K/18K ring seller.",
    },
]


class GoldiQEnv:
    """Planning simulator (sample data) for GoldiQ Etsy Fine Jewellery."""

    ACTIONS = [
        "raise_price",
        "cut_price_discount",
        "etsy_ads",
        "instagram_content",
        "new_design_launch",
        "improve_photos_video",
        "push_14k",
        "quality_fix",
        "hold",
    ]

    def __init__(self, task: str = "goldiq_ceo", seed: int = 42, difficulty: str = "medium"):
        self.task = "goldiq_ceo"
        self.seed = seed
        self.difficulty = difficulty
        self.rng = random.Random(seed)
        self.state_data: Dict[str, Any] = {}
        self.current_quarter = 0
        self.max_quarters = 8
        self.done = False
        self.history: List[Dict[str, Any]] = []
        self.reset()

    def _compute_margin_pct(self, selling_price: float, ring_cost: float, etsy_fees_pct: float) -> float:
        if selling_price <= 0:
            return 0.0
        net_after_fees = selling_price * (1.0 - etsy_fees_pct / 100.0)
        return round(((net_after_fees - ring_cost) / selling_price) * 100.0, 2)

    def _sync_financials(self, g: Dict[str, Any], state: Dict[str, Any]) -> None:
        g["margin_pct"] = self._compute_margin_pct(
            g["selling_price"], g["ring_cost"], g["etsy_fees_pct"]
        )
        gross_rev = g["orders_per_month"] * 3.0 * g["selling_price"] * (1.0 - g["return_pct"] / 100.0)
        etsy_fee_cost = gross_rev * (g["etsy_fees_pct"] / 100.0)
        cogs = g["orders_per_month"] * 3.0 * g["ring_cost"]
        overhead = 1200.0
        total_costs = cogs + etsy_fee_cost + g["ad_spend"] + g.get("action_spend", 0.0) + overhead
        profit = gross_rev - total_costs
        g["cash"] = round(g["cash"] + profit, 2) if self.current_quarter > 0 else g["cash"]

        state["revenue"] = round(gross_rev, 2)
        state["costs"] = round(total_costs, 2)
        state["profit"] = round(profit, 2)
        state["market_share"] = round(min(max(g["conversion_pct"] / 10.0, 0.05), 0.65), 4)
        state["customer_satisfaction"] = round(min(max(g["reviews_rating"] / 5.0, 0.1), 1.0), 4)
        state["product_quality"] = round(min(max((g["reviews_rating"] - 1.0) / 4.0, 0.2), 1.0), 4)
        state["goldiq_metrics"] = g

    def reset(self) -> Dict[str, Any]:
        self.rng = random.Random(self.seed)
        self.current_quarter = 0
        self.done = False
        self.history = []

        g = {
            "label": "Planning simulator - sample data",
            "product_sku": "LR-0051 Hidden Halo Ring",
            "karat_focus": "14K",
            "karat_options": ["10K", "14K", "18K"],
            "origin": "Made to order in India",
            "gold_rate_per_g": 72.0,
            "last_approved_gold_rate": 72.0,
            "ring_cost": 410.0,
            "selling_price": 820.0,
            "margin_pct": 0.0,
            "etsy_fees_pct": 9.5,
            "orders_per_month": 12,
            "conversion_pct": 1.8,
            "reviews_rating": 4.75,
            "return_pct": 3.2,
            "ad_spend": 600.0,
            "action_spend": 0.0,
            "cash": 15000.0,
        }

        competitors = [
            {**c, "history": []} for c in GOLDIQ_COMPETITORS
        ]

        self.state_data = {
            "revenue": 0.0,
            "costs": 0.0,
            "profit": 0.0,
            "market_share": 0.18,
            "employees": 4,
            "customer_satisfaction": 0.95,
            "product_quality": 0.94,
            "quarter": 0,
            "max_quarters": self.max_quarters,
            "task": "goldiq_ceo",
            "industry": "fine_jewellery_etsy",
            "difficulty": self.difficulty,
            "done": False,
            "competitors": competitors,
            "market_rank": 3,
            "message": "GoldiQ Planning Simulator (sample data) ready for LR-0051.",
            "news": "LR-0051 Hidden Halo Ring live on Etsy (10K / 14K / 18K made to order in India).",
        }
        self._sync_financials(g, self.state_data)
        return self.state_data.copy()

    def load_state(self, state: Dict[str, Any]) -> None:
        self.state_data = state.copy()
        self.current_quarter = int(state.get("quarter", 0))
        self.difficulty = state.get("difficulty", "medium")
        self.done = bool(state.get("done", False))
        self.rng = random.Random(self.seed + self.current_quarter)

    def _apply_action(self, action: str, amount: float) -> None:
        g = self.state_data["goldiq_metrics"]
        g["action_spend"] = 0.0

        if action == "raise_price":
            g["selling_price"] = round(g["selling_price"] * 1.06, 2)
            g["conversion_pct"] = round(max(g["conversion_pct"] - 0.10, 0.5), 2)
            g["last_approved_gold_rate"] = g["gold_rate_per_g"]
        elif action == "cut_price_discount":
            g["selling_price"] = round(max(g["selling_price"] * 0.93, g["ring_cost"] * 1.05), 2)
            g["conversion_pct"] = round(g["conversion_pct"] + 0.25, 2)
            g["orders_per_month"] += 3
        elif action == "etsy_ads":
            spend = max(amount, 300.0) if amount else 500.0
            g["ad_spend"] = round(g["ad_spend"] + spend, 2)
            g["orders_per_month"] += max(1, int(spend / 200))
            g["conversion_pct"] = round(g["conversion_pct"] + 0.08, 2)
        elif action == "instagram_content":
            g["action_spend"] = 250.0
            g["conversion_pct"] = round(g["conversion_pct"] + 0.22, 2)
            g["orders_per_month"] += 2
            g["reviews_rating"] = round(min(g["reviews_rating"] + 0.02, 5.0), 2)
        elif action == "new_design_launch":
            g["action_spend"] = 900.0
            g["orders_per_month"] += 4
            g["conversion_pct"] = round(g["conversion_pct"] + 0.15, 2)
            g["reviews_rating"] = round(min(g["reviews_rating"] + 0.03, 5.0), 2)
        elif action == "improve_photos_video":
            g["action_spend"] = 350.0
            g["conversion_pct"] = round(g["conversion_pct"] + 0.35, 2)
            g["return_pct"] = round(max(g["return_pct"] - 0.3, 1.0), 2)
            g["reviews_rating"] = round(min(g["reviews_rating"] + 0.03, 5.0), 2)
        elif action == "push_14k":
            g["karat_focus"] = "14K"
            g["orders_per_month"] += 2
            g["ring_cost"] = round(max(g["ring_cost"] * 0.98, 250.0), 2)
        elif action == "quality_fix":
            g["action_spend"] = 300.0
            g["reviews_rating"] = round(min(g["reviews_rating"] + 0.18, 5.0), 2)
            g["return_pct"] = round(max(g["return_pct"] - 0.8, 1.0), 2)
        elif action == "hold":
            g["last_approved_gold_rate"] = g["gold_rate_per_g"]

        g["orders_per_month"] = max(2, int(g["orders_per_month"]))
        g["conversion_pct"] = round(min(max(g["conversion_pct"], 0.4), 6.0), 2)

    def _roll_event(self) -> Optional[Dict[str, Any]]:
        prob_mult = {"easy": 0.6, "medium": 1.0, "hard": 1.3}.get(self.difficulty, 1.0)
        roll = self.rng.random()
        cum = 0.0
        for ev in GOLDIQ_EVENTS:
            cum += ev["prob"] * prob_mult
            if roll < cum:
                return ev
        return None

    def _apply_event(self, ev: Dict[str, Any]) -> None:
        g = self.state_data["goldiq_metrics"]
        if ev["gold_mult"] != 1.0:
            old_gold = g["gold_rate_per_g"]
            g["gold_rate_per_g"] = round(old_gold * ev["gold_mult"], 2)
            # Gold accounts for ~45% of ring_cost in 14K lab-grown diamond rings
            g["ring_cost"] = round(g["ring_cost"] * (1.0 + (ev["gold_mult"] - 1.0) * 0.45), 2)
        g["orders_per_month"] = max(2, int(g["orders_per_month"] + ev["orders_delta"]))
        g["conversion_pct"] = round(min(max(g["conversion_pct"] + ev["conv_delta"], 0.4), 6.0), 2)
        g["reviews_rating"] = round(min(max(g["reviews_rating"] + ev["rating_delta"], 3.0), 5.0), 2)
        g["return_pct"] = round(min(max(g["return_pct"] + ev["return_delta"], 1.0), 15.0), 2)
        g["etsy_fees_pct"] = round(min(max(g["etsy_fees_pct"] + ev["fee_delta"], 6.5), 18.0), 2)

    def compute_reward_breakdown(self) -> Dict[str, float]:
        g = self.state_data["goldiq_metrics"]
        profit_points = round(float(self.state_data["profit"]) / 5000.0, 3)
        orders_points = round(float(g["orders_per_month"]) / 10.0, 3)
        rating_points = round(float(g["reviews_rating"]) / 2.5, 3)
        total = round(max(profit_points + orders_points + rating_points, 0.0), 3)
        return {
            "profit_points": profit_points,
            "orders_points": orders_points,
            "rating_points": rating_points,
            "total": total,
        }

    def step(self, action: str, amount: float = 0.0) -> Dict[str, Any]:
        if self.done:
            return self.state_data.copy()

        self._apply_action(action, amount)
        ev = self._roll_event()
        if ev:
            self._apply_event(ev)

        self.current_quarter += 1
        self._sync_financials(self.state_data["goldiq_metrics"], self.state_data)

        # Update sample competitors
        for comp in self.state_data["competitors"]:
            c_act = self.rng.choice(["etsy_ads", "cut_price_discount", "instagram_content", "hold"])
            delta = self.rng.uniform(-0.01, 0.015)
            comp["market_share"] = round(min(max(comp["market_share"] + delta, 0.10), 0.55), 4)
            comp.setdefault("history", []).append({"quarter": self.current_quarter, "action": c_act})

        breakdown = self.compute_reward_breakdown()
        self.state_data["quarter"] = self.current_quarter
        self.state_data["reward"] = breakdown["total"]
        self.state_data["reward_breakdown"] = breakdown
        self.done = self.current_quarter >= self.max_quarters or self.state_data["goldiq_metrics"]["cash"] < -5000
        self.state_data["done"] = self.done
        self.state_data["news"] = (
            f"{ev['emoji']} {ev['name']}: {ev['description']}"
            if ev
            else "Steady Etsy traffic for LR-0051 Hidden Halo Ring."
        )
        shares = [self.state_data["market_share"]] + [c["market_share"] for c in self.state_data["competitors"]]
        self.state_data["market_rank"] = sorted(shares, reverse=True).index(self.state_data["market_share"]) + 1
        self.state_data["message"] = (
            f"Q{self.current_quarter} complete. Profit: ${self.state_data['profit']:,.2f} | "
            f"Margin: {self.state_data['goldiq_metrics']['margin_pct']:.1f}%"
        )

        self.history.append({
            "quarter": self.current_quarter,
            "action": action,
            "amount": amount,
            "profit": self.state_data["profit"],
            "market_share": self.state_data["market_share"],
            "market_rank": self.state_data["market_rank"],
            "event": ev["name"] if ev else None,
            "reward": breakdown["total"],
        })
        return self.state_data.copy()
