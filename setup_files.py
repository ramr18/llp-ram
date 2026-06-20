#!/usr/bin/env python3
"""Project initialization script for equity backtesting platform"""
import os
import json
from pathlib import Path

project_root = Path(__file__).parent

# Backend structure
backend_files = {
    "backend/requirements.txt": """fastapi>=0.106.0
uvicorn[standard]>=0.23.0
sqlalchemy>=2.0.20
psycopg2-binary>=2.9.10
pandas>=2.1.0
numpy>=1.26.0
python-dotenv>=1.0.0
yfinance>=0.2.45
requests>=2.31.0
beautifulsoup4>=4.12.2
pydantic>=2.6.0
python-multipart>=0.0.6
""",
    "backend/Dockerfile": """FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir -r requirements.txt
COPY app ./app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
""",
    "backend/.env.example": "DATABASE_URL=postgresql+psycopg2://backtest_user:backtest_pass@localhost:5432/backtestdb\n",
    "backend/app/__init__.py": "# Backend app\n",
    "backend/app/config.py": """import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///" + str(BASE_DIR / "backtest.db"))
BACKTEST_START_BUFFER_DAYS = int(os.environ.get("BACKTEST_START_BUFFER_DAYS", "30"))
""",
    "backend/app/database.py": """from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from .config import DATABASE_URL

engine = create_engine(DATABASE_URL, echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
""",
    "backend/app/models.py": """from sqlalchemy import Column, Integer, String, Date, Float, ForeignKey, Index
from sqlalchemy.orm import relationship
from .database import Base

class Company(Base):
    __tablename__ = "companies"
    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String(32), unique=True, nullable=False, index=True)
    name = Column(String(256), nullable=False)
    sector = Column(String(128), nullable=True)
    market_cap = Column(Float, nullable=True)
    prices = relationship("Price", back_populates="company", cascade="all, delete-orphan")
    fundamentals = relationship("Fundamental", back_populates="company", cascade="all, delete-orphan")

class Price(Base):
    __tablename__ = "prices"
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    open = Column(Float, nullable=False)
    high = Column(Float, nullable=False)
    low = Column(Float, nullable=False)
    close = Column(Float, nullable=False)
    adj_close = Column(Float, nullable=False)
    volume = Column(Float, nullable=False)
    company = relationship("Company", back_populates="prices")
    __table_args__ = (
        Index("ix_prices_company_date", "company_id", "date"),
    )

class Fundamental(Base):
    __tablename__ = "fundamentals"
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)
    period_end = Column(Date, nullable=False, index=True)
    roe = Column(Float, nullable=True)
    roce = Column(Float, nullable=True)
    pe = Column(Float, nullable=True)
    eps = Column(Float, nullable=True)
    pat = Column(Float, nullable=True)
    debt_to_equity = Column(Float, nullable=True)
    current_ratio = Column(Float, nullable=True)
    price_to_book = Column(Float, nullable=True)
    market_cap = Column(Float, nullable=True)
    company = relationship("Company", back_populates="fundamentals")
    __table_args__ = (
        Index("ix_fundamentals_company_period", "company_id", "period_end"),
    )
""",
    "backend/app/schemas.py": """from datetime import date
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
""",
    "backend/app/utils.py": """from datetime import datetime, timedelta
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
""",
}

def create_files(base_path, files_dict):
    for file_path, content in files_dict.items():
        full_path = base_path / file_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content, encoding='utf-8')
        print(f"Created: {full_path}")

if __name__ == "__main__":
    create_files(project_root, backend_files)
    print("✓ Setup complete")
