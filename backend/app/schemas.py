from datetime import date
from typing import List, Optional
from pydantic import BaseModel, Field

class FilterCriteria(BaseModel):
    market_cap_min: Optional[float] = Field(0, ge=0)
    market_cap_max: Optional[float] = Field(None, ge=0)
    roce_min: Optional[float] = Field(0, ge=0)
    pat_positive: Optional[bool] = True

class RankingRule(BaseModel):
    metric: str
    ascending: bool = False

class BacktestRequest(BaseModel):
    start_date: date
    end_date: date
    rebalance_frequency: str = "monthly"
    portfolio_size: int = Field(20, ge=1)
    position_sizing: str = "equal"
    filters: FilterCriteria = FilterCriteria()
    ranking: List[RankingRule] = [RankingRule(metric="roce", ascending=False)]
    initial_capital: float = Field(1000000.0, gt=0)

class PortfolioPosition(BaseModel):
    ticker: str
    name: str
    weight: float
    entry_price: float
    shares: float
    metric_values: dict

class BacktestLogItem(BaseModel):
    date: date
    portfolio: List[PortfolioPosition]
    portfolio_value: float
    period_return: float
    cumulative_return: float

class PerformanceSummary(BaseModel):
    start_date: date
    end_date: date
    initial_capital: float
    final_value: float
    total_return_pct: float
    cagr_pct: float
    annual_volatility_pct: float
    sharpe_ratio: float
    max_drawdown_pct: float

class BacktestResult(BaseModel):
    summary: PerformanceSummary
    equity_curve: List[dict]
    drawdown_curve: List[dict]
    top_winners: List[dict]
    top_losers: List[dict]
    portfolio_logs: List[BacktestLogItem]
