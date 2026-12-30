"""
Rule-based AI strategy agent for the public Watch Agent workflow.
Returns deterministic strategic decisions paired with plain-English reasoning.
"""

from typing import Any, Dict, Tuple


def _fmt_usd(amount: float) -> str:
    """Format USD cleanly with minus sign before the dollar sign."""
    if amount < 0:
        return f"-${abs(amount):,.0f}"
    return f"${amount:,.0f}"


def decide_agent_action(state: Dict[str, Any], task: str) -> Tuple[str, float, str]:
    """Choose a strategic action and explain why in plain English."""
    if task == "goldiq_ceo":
        return decide_goldiq_action(state)

    profit = float(state.get("profit", 0.0))
    revenue = max(float(state.get("revenue", 1.0)), 1.0)
    costs = float(state.get("costs", 0.0))
    market_share = float(state.get("market_share", 0.0))
    satisfaction = float(state.get("customer_satisfaction", 0.0))
    quality = float(state.get("product_quality", 0.0))
    quarter = int(state.get("quarter", 0))
    rank = int(state.get("market_rank", 3))
    cost_ratio = costs / revenue

    if task == "survive":
        if profit < 0:
            return (
                "cut_costs",
                5000.0,
                f"Net profit is negative ({_fmt_usd(profit)}), so cutting $5,000 in costs to stop losses and survive.",
            )
        if cost_ratio > 0.85:
            return (
                "cut_costs",
                3000.0,
                f"Costs are {cost_ratio * 100:.0f}% of revenue (above 85% threshold), so trimming $3,000 to protect margin.",
            )
        if satisfaction < 0.65:
            return (
                "lower_prices",
                0.0,
                f"Customer satisfaction fell to {satisfaction * 100:.0f}%; lowering prices to retain customers.",
            )
        return (
            "increase_marketing",
            3000.0,
            f"Profit is healthy ({_fmt_usd(profit)}) with {cost_ratio * 100:.0f}% cost ratio; investing $3,000 in marketing for steady growth.",
        )

    if task == "grow_market_share":
        if profit < 0:
            return (
                "cut_costs",
                5000.0,
                f"Net profit is negative ({_fmt_usd(profit)}); cutting $5,000 in costs to stabilize cashflow before expanding.",
            )
        if cost_ratio > 0.88:
            if satisfaction >= 0.72:
                return (
                    "raise_prices",
                    0.0,
                    f"Cost ratio is high ({cost_ratio * 100:.0f}%) with {satisfaction * 100:.0f}% satisfaction; raising prices to fund growth.",
                )
            return (
                "cut_costs",
                3000.0,
                f"Cost ratio reached {cost_ratio * 100:.0f}%; trimming $3,000 in overhead to protect profitability.",
            )
        if market_share < 0.22 and profit >= 3000:
            return (
                "expand_market",
                6000.0,
                f"Market share is {market_share * 100:.1f}% (below 22% target, Rank #{rank}); expanding segments with $6,000.",
            )
        if satisfaction < 0.65:
            return (
                "lower_prices",
                0.0,
                f"Customer satisfaction is {satisfaction * 100:.0f}% (below 65%); lowering prices to retain buyers.",
            )
        if quality < 0.70 and profit >= 5000:
            return (
                "invest_in_rd",
                3500.0,
                f"Product quality is {quality * 100:.0f}% with {_fmt_usd(profit)} profit; investing $3,500 in R&D.",
            )
        if satisfaction >= 0.74 and cost_ratio > 0.78:
            return (
                "raise_prices",
                0.0,
                f"Satisfaction is {satisfaction * 100:.0f}% and share is {market_share * 100:.1f}%; raising prices to boost margin.",
            )
        return (
            "expand_market",
            5000.0,
            f"Healthy margin ({_fmt_usd(profit)} profit); investing $5,000 to expand market share from {market_share * 100:.1f}%.",
        )

    # scale_profitably (default)
    if profit < 0:
        return (
            "cut_costs",
            5000.0,
            f"Net profit dipped to {_fmt_usd(profit)}; cutting $5,000 in costs before scaling further.",
        )
    if cost_ratio > 0.86:
        return (
            "cut_costs",
            3000.0,
            f"Cost ratio is {cost_ratio * 100:.0f}% (above 86%); trimming $3,000 to keep scaling profitable.",
        )
    if satisfaction >= 0.74 and profit < 25000:
        return (
            "raise_prices",
            0.0,
            f"Satisfaction is strong ({satisfaction * 100:.0f}%) with {_fmt_usd(profit)} profit; raising prices to expand margins.",
        )
    if satisfaction < 0.72:
        if quarter < 6 and profit >= 5000:
            return (
                "invest_in_rd",
                4000.0,
                f"Q{quarter}: satisfaction is {satisfaction * 100:.0f}% (target 72%+); investing $4,000 in R&D to lift quality.",
            )
        return (
            "lower_prices",
            0.0,
            f"Q{quarter}: satisfaction is {satisfaction * 100:.0f}% (target 72%+); lowering prices to recover customer loyalty.",
        )
    return (
        "expand_market",
        6000.0,
        f"Strong profit ({_fmt_usd(profit)}) and {satisfaction * 100:.0f}% satisfaction; expanding market ($6,000) to scale revenue.",
    )


def decide_goldiq_action(state: Dict[str, Any]) -> Tuple[str, float, str]:
    """Rule-based GoldiQ CEO strategist (sample planning data)."""
    g = state.get("goldiq_metrics") or {}
    margin = float(g.get("margin_pct", 0.0))
    gold_rate = float(g.get("gold_rate_per_g", 72.0))
    last_gold = float(g.get("last_approved_gold_rate", gold_rate))
    gold_move_pct = ((gold_rate - last_gold) / last_gold * 100.0) if last_gold > 0 else 0.0
    conversion = float(g.get("conversion_pct", 1.8))
    rating = float(g.get("reviews_rating", 4.75))
    returns = float(g.get("return_pct", 3.2))
    orders = int(g.get("orders_per_month", 12))

    # 1. Margin floor: 25%
    if margin < 25.0:
        return (
            "raise_price",
            0.0,
            f"Margin fell to {margin:.1f}% (below 25% floor); raising LR-0051 price to protect unit economics.",
        )

    # 2. Gold move > 5% from last approval -> price review decision
    if abs(gold_move_pct) > 5.0:
        if gold_move_pct > 5.0:
            return (
                "raise_price",
                0.0,
                f"Gold moved +{gold_move_pct:.1f}% from last approved ${_fmt_usd(last_gold).lstrip('$')}/g; completing price review and raising LR-0051 price.",
            )
        return (
            "hold",
            0.0,
            f"Gold moved {gold_move_pct:.1f}% from last approved ${_fmt_usd(last_gold).lstrip('$')}/g; completing price review and holding price to capture margin.",
        )

    # 3. Bad reviews / high returns -> quality fix before any discount
    if rating < 4.55 or returns > 5.0:
        return (
            "quality_fix",
            300.0,
            f"Reviews at {rating:.2f}★ with {returns:.1f}% returns; running quality & sizing fix before any discounting.",
        )

    # 4. Low conversion -> photos/content before ads
    if conversion < 1.8:
        return (
            "improve_photos_video",
            350.0,
            f"Conversion is {conversion:.2f}% (below 1.8%); improving LR-0051 photos & video before spending on Etsy Ads.",
        )

    # 5. Growth when fundamentals are healthy
    if orders < 16:
        return (
            "etsy_ads",
            500.0,
            f"Healthy {margin:.1f}% margin and {conversion:.2f}% conversion; scaling Etsy Ads ($500) to lift monthly orders from {orders}.",
        )
    if g.get("karat_focus") != "14K":
        return (
            "push_14k",
            0.0,
            f"Strong {orders} orders/mo; pushing 14K LR-0051 for best cost-to-demand balance.",
        )
    return (
        "instagram_content",
        250.0,
        f"Margin ({margin:.1f}%), rating ({rating:.2f}★), and conversion ({conversion:.2f}%) are strong; posting Instagram Reels ($250).",
    )
