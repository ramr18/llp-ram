from datetime import datetime, timedelta
import numpy as np
import pandas as pd

FREQUENCY_MAP = {
    "monthly": "MS",
    "quarterly": "QS",
    "yearly": "AS",
}

def normalize_frequency(freq: str) -> str:
    return FREQUENCY_MAP.get(freq.lower(), "MS")

def to_datetime(date_like):
    if isinstance(date_like, str):
        return datetime.fromisoformat(date_like)
    if isinstance(date_like, datetime):
        return date_like
    return datetime(date_like.year, date_like.month, date_like.day)

def compute_drawdown(series: pd.Series) -> pd.Series:
    peak = series.cummax()
    drawdown = (series - peak) / peak
    return drawdown

def annualized_volatility(returns: pd.Series, periods_per_year: int = 252) -> float:
    return float(np.sqrt(periods_per_year) * returns.std())

def annualized_return(start_value: float, end_value: float, years: float) -> float:
    if start_value <= 0 or years <= 0:
        return 0.0
    return (end_value / start_value) ** (1.0 / years) - 1.0

def sharpe_ratio(returns: pd.Series, periods_per_year: int = 252, risk_free_rate: float = 0.0) -> float:
    ann_vol = annualized_volatility(returns, periods_per_year)
    ann_return = returns.mean() * periods_per_year
    if ann_vol == 0:
        return 0.0
    return float((ann_return - risk_free_rate) / ann_vol)
