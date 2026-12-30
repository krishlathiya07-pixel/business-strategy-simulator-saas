from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

TaskType = Literal["survive", "grow_market_share", "scale_profitably", "goldiq_ceo"]
DifficultyType = Literal["easy", "medium", "hard"]
ActionType = Literal[
    "increase_marketing",
    "decrease_marketing",
    "hire_employees",
    "layoff_employees",
    "cut_costs",
    "invest_in_rd",
    "launch_product",
    "expand_market",
    "raise_prices",
    "lower_prices",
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


class Competitor(BaseModel):
    name: str
    emoji: str
    strategy: str
    market_share: float
    description: str


class SimulationState(BaseModel):
    revenue: float
    costs: float
    profit: float
    market_share: float
    employees: int
    customer_satisfaction: float
    product_quality: float
    quarter: int
    max_quarters: int
    task: str
    industry: str
    difficulty: str = "medium"
    done: bool
    market_rank: int
    message: str
    competitors: List[Competitor]
    news: Optional[str] = None
    reward: Optional[float] = None
    chart_revenue: Optional[List[float]] = []
    chart_profit: Optional[List[float]] = []
    chart_share: Optional[List[float]] = []
    news_feed: Optional[List[dict]] = []
    goldiq_metrics: Optional[Dict[str, Any]] = None


class SimulationStep(BaseModel):
    action: ActionType
    amount: float = Field(default=5000.0, ge=0.0, le=100000.0)


class SimulationReset(BaseModel):
    task: TaskType = "grow_market_share"
    seed: Optional[int] = Field(default=42, ge=0, le=1000000)
    difficulty: DifficultyType = "medium"


class GuestSimulationReset(BaseModel):
    guest_id: Optional[str] = Field(default=None, max_length=64)
    task: TaskType = "grow_market_share"
    seed: Optional[int] = Field(default=42, ge=0, le=1000000)
    difficulty: DifficultyType = "medium"


class GuestSimulationStep(BaseModel):
    guest_id: str = Field(..., min_length=1, max_length=64)
    action: ActionType
    amount: float = Field(default=5000.0, ge=0.0, le=100000.0)


class GuestSimulationState(SimulationState):
    guest_id: str


class AgentResetRequest(BaseModel):
    task: TaskType = "grow_market_share"
    seed: Optional[int] = Field(default=42, ge=0, le=1000000)
    difficulty: DifficultyType = "medium"


class AgentStepRequest(BaseModel):
    session_id: Optional[str] = Field(default=None, max_length=64)
    task: TaskType = "grow_market_share"
    seed: Optional[int] = Field(default=42, ge=0, le=1000000)
    difficulty: DifficultyType = "medium"


class AgentActionOut(BaseModel):
    action: str
    amount: float


class RewardBreakdown(BaseModel):
    profit_points: float
    share_points: Optional[float] = None
    csat_points: Optional[float] = None
    orders_points: Optional[float] = None
    rating_points: Optional[float] = None
    total: float


class AgentStepResponse(BaseModel):
    session_id: str
    observation: dict
    action: AgentActionOut
    reason: str
    reward: float
    reward_breakdown: RewardBreakdown
    new_state: dict
    done: bool


class AgentCompareRequest(BaseModel):
    task: TaskType = "grow_market_share"
    seed: Optional[int] = Field(default=42, ge=0, le=1000000)
    difficulty: DifficultyType = "medium"


class AgentCompareMetrics(BaseModel):
    final_profit: float
    final_share: float
    final_rank: int
    quarters: int
    total_reward: float


class AgentCompareResponse(BaseModel):
    task: str
    seed: int
    difficulty: str
    rule_agent: AgentCompareMetrics
    random_agent: AgentCompareMetrics
    winner: Literal["rule_agent", "random_agent", "tie"]
