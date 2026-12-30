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
