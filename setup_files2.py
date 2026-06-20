#!/usr/bin/env python3
"""Generate remaining backend and frontend files"""
from pathlib import Path

project_root = Path(__file__).parent

# Remaining backend files
backend_files = {
    "backend/app/backtest.py": """from datetime import datetime
from typing import List, Dict
import pandas as pd
from sqlalchemy import select
from .database import engine
from .models import Company, Price, Fundamental
from .schemas import BacktestRequest, BacktestResult, BacktestLogItem, PortfolioPosition, PerformanceSummary
from .utils import normalize_frequency, compute_drawdown, annualized_return, annualized_volatility, sharpe_ratio

def get_rebalance_dates(start_date, end_date, frequency: str) -> List[pd.Timestamp]:
    freq = normalize_frequency(frequency)
    dates = pd.date_range(start=start_date, end=end_date, freq=freq)
    if dates.empty or dates[0] != pd.Timestamp(start_date):
        dates = dates.insert(0, pd.Timestamp(start_date))
    return [pd.Timestamp(d).normalize() for d in sorted(set(dates))]

def load_price_panel(tickers: List[str], start_date, end_date) -> pd.DataFrame:
    query = select(Price.date, Company.ticker, Price.adj_close).join(Company).where(
        Company.ticker.in_(tickers), Price.date >= start_date, Price.date <= end_date,
    )
    prices = pd.read_sql(query, engine)
    prices["date"] = pd.to_datetime(prices["date"])
    panel = prices.pivot(index="date", columns="ticker", values="adj_close").sort_index()
    return panel

def load_latest_fundamentals(as_of_date) -> pd.DataFrame:
    query = select(
        Fundamental.company_id, Company.ticker, Company.name, Company.sector, Fundamental.period_end,
        Fundamental.roe, Fundamental.roce, Fundamental.pe, Fundamental.eps, Fundamental.pat,
        Fundamental.debt_to_equity, Fundamental.current_ratio, Fundamental.price_to_book, Fundamental.market_cap,
    ).join(Company).where(Fundamental.period_end <= as_of_date)
    fundamentals = pd.read_sql(query, engine)
    if fundamentals.empty:
        return pd.DataFrame()
    fundamentals["period_end"] = pd.to_datetime(fundamentals["period_end"])
    fundamentals.sort_values(["ticker", "period_end"], inplace=True)
    latest = fundamentals.groupby("ticker").tail(1).reset_index(drop=True)
    return latest

def apply_filters(df: pd.DataFrame, filters: BacktestRequest) -> pd.DataFrame:
    if df.empty:
        return df
    if filters.filters.market_cap_min is not None:
        df = df[df["market_cap"].fillna(0) >= filters.filters.market_cap_min]
    if filters.filters.market_cap_max is not None:
        df = df[df["market_cap"].fillna(0) <= filters.filters.market_cap_max]
    if filters.filters.roce_min is not None:
        df = df[df["roce"].fillna(0) >= filters.filters.roce_min]
    if filters.filters.pat_positive:
        df = df[df["pat"].fillna(0) > 0]
    return df

def rank_universe(df: pd.DataFrame, ranking_rules) -> pd.DataFrame:
    if df.empty:
        return df
    ranked = df.copy()
    ranks = []
    for rule in ranking_rules:
        metric = rule.metric
        if metric not in ranked.columns:
            ranked[metric] = 0
        ascending = rule.ascending
        ranks.append(ranked[metric].rank(method="average", ascending=ascending, na_option="bottom"))
    ranked["composite_rank"] = pd.concat(ranks, axis=1).mean(axis=1)
    ranked.sort_values("composite_rank", inplace=True)
    return ranked

def compute_positions(weights: pd.Series, prices_start: pd.Series, available_capital: float) -> pd.Series:
    share_values = weights * available_capital
    shares = share_values / prices_start.replace({0: pd.NA})
    shares = shares.fillna(0).clip(lower=0)
    return shares

def build_equity_curve(price_panel: pd.DataFrame, positions: Dict[pd.Timestamp, pd.Series], rebalance_dates: List[pd.Timestamp]) -> pd.DataFrame:
    result = []
    sorted_dates = price_panel.index
    current_shares = pd.Series(dtype=float)
    for i, rebalance_date in enumerate(rebalance_dates):
        if rebalance_date not in price_panel.index:
            eligible = sorted_dates[sorted_dates >= rebalance_date]
            if eligible.empty:
                continue
            rebalance_date = eligible[0]
        next_date = rebalance_dates[i + 1] if i + 1 < len(rebalance_dates) else sorted_dates[-1]
        current_shares = positions.get(rebalance_date, current_shares)
        period = sorted_dates[(sorted_dates >= rebalance_date) & (sorted_dates <= next_date)]
        for date in period:
            prices = price_panel.loc[date].fillna(0)
            value = (current_shares.reindex(prices.index).fillna(0) * prices).sum()
            result.append({"date": date, "value": float(value)})
    if not result:
        return pd.DataFrame(columns=["date", "value"]).set_index("date")
    equity = pd.DataFrame(result).drop_duplicates(subset=["date"]).set_index("date").sort_index()
    return equity

def run_backtest(request: BacktestRequest) -> BacktestResult:
    start_date = request.start_date
    end_date = request.end_date
    fundamentals = load_latest_fundamentals(start_date)
    filtered = apply_filters(fundamentals, request)
    ranked = rank_universe(filtered, request.ranking)
    universe = ranked.head(request.portfolio_size)
    if universe.empty:
        raise ValueError("No securities available after filtering.")
    selected_tickers = universe["ticker"].tolist()
    price_panel = load_price_panel(selected_tickers, start_date, end_date)
    if price_panel.empty:
        raise ValueError("Price data not found for selected universe.")
    rebalance_dates = get_rebalance_dates(start_date, end_date, request.rebalance_frequency)
    capital = request.initial_capital
    portfolio_logs: List[BacktestLogItem] = []
    positions_by_date = {}
    for idx, rebalance_date in enumerate(rebalance_dates):
        if rebalance_date not in price_panel.index:
            possible = price_panel.index[price_panel.index >= rebalance_date]
            if possible.empty:
                continue
            rebalance_date = possible[0]
        available_fundamentals = load_latest_fundamentals(rebalance_date)
        available_universe = apply_filters(available_fundamentals, request)
        universe_ranked = rank_universe(available_universe, request.ranking).head(request.portfolio_size)
        weights = pd.Series(dtype=float)
        if not universe_ranked.empty:
            if request.position_sizing == "market_cap":
                weights = universe_ranked["market_cap"].fillna(0)
            elif request.position_sizing == "metric_weight":
                metric = request.ranking[0].metric if request.ranking else "roce"
                weights = universe_ranked[metric].fillna(0).abs()
            else:
                weights = pd.Series(1.0, index=universe_ranked["ticker"])
            weights.index = universe_ranked["ticker"]
            if weights.sum() == 0:
                weights = pd.Series(1.0, index=universe_ranked["ticker"])
            weights = weights / weights.sum()
        price_row = price_panel.loc[rebalance_date]
        prices_at_rebalance = price_row.reindex(weights.index).fillna(method="ffill").fillna(0)
        shares = compute_positions(weights, prices_at_rebalance, capital)
        positions_by_date[rebalance_date] = shares
        next_date = rebalance_dates[idx + 1] if idx + 1 < len(rebalance_dates) else price_panel.index[-1]
        period = price_panel.loc[(price_panel.index >= rebalance_date) & (price_panel.index <= next_date)]
        if not period.empty:
            end_value = (shares.reindex(period.columns).fillna(0) * period.iloc[-1]).sum()
        else:
            end_value = (shares * prices_at_rebalance).sum()
        portfolio_value = (shares * prices_at_rebalance).sum()
        period_return = float((end_value / capital - 1) if capital else 0.0)
        log_positions = []
        for ticker, weight in weights.items():
            log_positions.append(PortfolioPosition(
                ticker=ticker,
                name=universe_ranked.loc[universe_ranked["ticker"] == ticker, "name"].iloc[0],
                weight=float(weight),
                entry_price=float(prices_at_rebalance[ticker]),
                shares=float(shares[ticker]),
                metric_values={
                    "roce": float(universe_ranked.loc[universe_ranked["ticker"] == ticker, "roce"].iloc[0] or 0),
                    "pe": float(universe_ranked.loc[universe_ranked["ticker"] == ticker, "pe"].iloc[0] or 0),
                },
            ))
        portfolio_logs.append(BacktestLogItem(
            date=rebalance_date.date(),
            portfolio=log_positions,
            portfolio_value=float(portfolio_value),
            period_return=period_return,
            cumulative_return=float((end_value / request.initial_capital - 1) if request.initial_capital else 0.0),
        ))
        capital = float(end_value)
    equity_curve = build_equity_curve(price_panel, positions_by_date, rebalance_dates)
    if equity_curve.empty:
        raise ValueError("Unable to build equity curve with available price data.")
    equity_curve = equity_curve.loc[equity_curve.index >= start_date]
    equity_curve["return"] = equity_curve["value"].pct_change().fillna(0)
    equity_curve["drawdown"] = compute_drawdown(equity_curve["value"])
    years = max((end_date - start_date).days / 365.25, 1 / 365.25)
    summary = PerformanceSummary(
        start_date=start_date,
        end_date=end_date,
        initial_capital=request.initial_capital,
        final_value=float(equity_curve["value"].iloc[-1]),
        total_return_pct=float((equity_curve["value"].iloc[-1] / request.initial_capital - 1) * 100),
        cagr_pct=float(annualized_return(request.initial_capital, equity_curve["value"].iloc[-1], years) * 100),
        annual_volatility_pct=float(annualized_volatility(equity_curve["return"]) * 100),
        sharpe_ratio=float(sharpe_ratio(equity_curve["return"])),
        max_drawdown_pct=float(equity_curve["drawdown"].min() * 100),
    )
    winners = []
    losers = []
    if len(price_panel.columns) > 0:
        last_prices = price_panel.iloc[-1]
        first_prices = price_panel.iloc[0]
        returns = ((last_prices - first_prices) / first_prices).dropna()
        winners_df = returns.sort_values(ascending=False).head(10).reset_index(name="return")
        losers_df = returns.sort_values(ascending=True).head(10).reset_index(name="return")
        winners = winners_df.to_dict("records")
        losers = losers_df.to_dict("records")
    result = BacktestResult(
        summary=summary,
        equity_curve=[{"date": d.strftime("%Y-%m-%d"), "value": float(v)} for d, v in equity_curve["value"].items()],
        drawdown_curve=[{"date": d.strftime("%Y-%m-%d"), "drawdown": float(v * 100)} for d, v in equity_curve["drawdown"].items()],
        top_winners=[{"ticker": r["ticker"], "return_pct": float(r["return"] * 100)} for r in winners],
        top_losers=[{"ticker": r["ticker"], "return_pct": float(r["return"] * 100)} for r in losers],
        portfolio_logs=portfolio_logs,
    )
    return result
""",
    "backend/app/data_fetch.py": """import time
from datetime import datetime
from typing import List, Dict, Optional
import requests
from bs4 import BeautifulSoup
import yfinance as yf
import pandas as pd
from sqlalchemy import select
from .database import engine, SessionLocal
from .models import Company, Price, Fundamental

NIFTY_100_TICKERS = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "ICICIBANK.NS", "INFY.NS", "HDFC.NS", "KOTAKBANK.NS", "SBIN.NS",
    "HINDUNILVR.NS", "ITC.NS", "BHARTIARTL.NS", "BAJFINANCE.NS", "LT.NS", "AXISBANK.NS", "MARUTI.NS",
]

def fetch_price_data(tickers: List[str], start: str, end: str) -> pd.DataFrame:
    raw = yf.download(tickers, start=start, end=end, group_by="ticker", auto_adjust=False, progress=False)
    if raw.empty:
        return pd.DataFrame()
    rows = []
    for ticker in tickers:
        if (ticker,) in raw.columns:
            section = raw[ticker].copy()
        else:
            section = raw.copy()
        if section.empty:
            continue
        section = section.reset_index()
        section["ticker"] = ticker
        rows.append(section[["Date", "ticker", "Open", "High", "Low", "Close", "Adj Close", "Volume"]].rename(columns={
            "Date": "date", "Adj Close": "adj_close", "Open": "open", "High": "high", "Low": "low", "Close": "close",
        }))
    if not rows:
        return pd.DataFrame()
    return pd.concat(rows, ignore_index=True)

def fetch_ticker_fundamentals(ticker: str) -> Dict[str, Optional[float]]:
    result = {"roe": None, "roce": None, "pe": None, "eps": None, "pat": None, "market_cap": None}
    try:
        yf_ticker = yf.Ticker(ticker)
        info = yf_ticker.info
        result["pe"] = info.get("trailingPE") or info.get("forwardPE")
        result["eps"] = info.get("trailingEps")
        result["market_cap"] = info.get("marketCap")
        if info.get("regularMarketPrice") and result["market_cap"]:
            result["market_cap"] = float(result["market_cap"])
    except Exception:
        pass
    return result

def create_tables():
    from .database import Base
    Base.metadata.create_all(bind=engine)

def populate_companies(tickers: List[str]):
    session = SessionLocal()
    try:
        for ticker in tickers:
            existing = session.scalar(select(Company).where(Company.ticker == ticker))
            if existing:
                continue
            company = Company(ticker=ticker, name=ticker, sector="Unknown")
            session.add(company)
        session.commit()
    finally:
        session.close()

def store_prices(price_df: pd.DataFrame):
    session = SessionLocal()
    try:
        for _, row in price_df.iterrows():
            company = session.scalar(select(Company).where(Company.ticker == row["ticker"]))
            if not company:
                continue
            exists = session.scalar(select(Price).where(Price.company_id == company.id, Price.date == row["date"]))
            if exists:
                continue
            session.add(Price(
                company_id=company.id,
                date=row["date"].date() if hasattr(row["date"], "date") else row["date"],
                open=float(row["open"] or 0),
                high=float(row["high"] or 0),
                low=float(row["low"] or 0),
                close=float(row["close"] or 0),
                adj_close=float(row["adj_close"] or 0),
                volume=float(row["volume"] or 0),
            ))
        session.commit()
    finally:
        session.close()

def store_fundamentals(ticker: str, snapshot_date: datetime, data: Dict[str, Optional[float]]):
    session = SessionLocal()
    try:
        company = session.scalar(select(Company).where(Company.ticker == ticker))
        if not company:
            return
        exists = session.scalar(select(Fundamental).where(Fundamental.company_id == company.id, Fundamental.period_end == snapshot_date.date()))
        if exists:
            return
        session.add(Fundamental(
            company_id=company.id,
            period_end=snapshot_date.date(),
            roe=data.get("roe"),
            roce=data.get("roce"),
            pe=data.get("pe"),
            eps=data.get("eps"),
            pat=data.get("pat"),
            market_cap=data.get("market_cap"),
        ))
        session.commit()
    finally:
        session.close()

def ingest_market_data(start: str = "2020-01-01", end: str = None, tickers: Optional[List[str]] = None):
    if tickers is None:
        tickers = NIFTY_100_TICKERS
    if end is None:
        end = datetime.now().strftime("%Y-%m-%d")
    create_tables()
    populate_companies(tickers)
    price_df = fetch_price_data(tickers, start, end)
    if price_df.empty:
        return
    store_prices(price_df)
    snapshot_date = datetime.strptime(start, "%Y-%m-%d")
    for ticker in tickers:
        fundamentals = fetch_ticker_fundamentals(ticker)
        store_fundamentals(ticker, snapshot_date, fundamentals)
        time.sleep(0.5)

def get_loaded_tickers() -> List[str]:
    session = SessionLocal()
    try:
        return [company.ticker for company in session.scalars(select(Company)).all()]
    finally:
        session.close()
""",
    "backend/app/api.py": """from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .schemas import BacktestRequest, BacktestResult
from .database import get_db
from .backtest import run_backtest
from .data_fetch import ingest_market_data, create_tables, get_loaded_tickers

router = APIRouter()

@router.get("/health")
def health_check():
    return {"status": "ok"}

@router.post("/init-db")
def init_db():
    create_tables()
    return {"status": "database initialized"}

@router.post("/fetch-data")
def fetch_data(start_date: str = "2020-01-01", end_date: str = None):
    ingest_market_data(start=start_date, end=end_date)
    return {"status": "data fetch started", "loaded_tickers": get_loaded_tickers()}

@router.post("/backtest", response_model=BacktestResult)
def backtest(request: BacktestRequest):
    try:
        return run_backtest(request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Backtest failed: {exc}")
""",
    "backend/app/main.py": """from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api import router
from .data_fetch import create_tables

app = FastAPI(
    title="Equity Backtesting Platform",
    description="API for equity strategy backtesting using price and fundamental data",
    version="0.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router, prefix="/api")

@app.on_event("startup")
def startup_event():
    create_tables()

@app.get("/")
def root():
    return {"message": "Equity backtesting API is online."}
""",
    "frontend/package.json": """{
  "name": "equity-backtest-frontend",
  "private": true,
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "axios": "^1.7.0",
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "recharts": "^2.7.2"
  },
  "devDependencies": {
    "@types/react": "^18.3.4",
    "@types/react-dom": "^18.3.0",
    "@vitejs/plugin-react": "^4.3.1",
    "autoprefixer": "^10.4.19",
    "postcss": "^8.4.38",
    "tailwindcss": "^3.4.4",
    "typescript": "^5.6.0",
    "vite": "^5.4.1"
  }
}
""",
    "frontend/tsconfig.json": """{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["DOM", "DOM.Iterable", "ES2020"],
    "allowJs": false,
    "skipLibCheck": true,
    "esModuleInterop": true,
    "allowSyntheticDefaultImports": true,
    "strict": true,
    "forceConsistentCasingInFileNames": true,
    "module": "ESNext",
    "moduleResolution": "Bundler",
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx"
  },
  "include": ["src"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
""",
    "frontend/tsconfig.node.json": """{
  "compilerOptions": {
    "composite": true,
    "module": "ESNext",
    "moduleResolution": "Bundler",
    "allowSyntheticDefaultImports": true
  },
  "include": ["vite.config.ts"]
}
""",
    "frontend/vite.config.ts": """import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://localhost:8000"
    }
  }
});
""",
    "frontend/tailwind.config.js": """export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}"
  ],
  theme: {
    extend: {}
  },
  plugins: []
};
""",
    "frontend/postcss.config.js": """export default {
  plugins: {
    tailwindcss: {},
    autoprefixer: {}
  }
};
""",
    "frontend/index.html": """<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Equity Backtesting</title>
  </head>
  <body class="bg-slate-950 text-slate-100">
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
""",
    "frontend/src/main.tsx": """import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./index.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
""",
    "frontend/src/index.css": """@tailwind base;
@tailwind components;
@tailwind utilities;

body {
  @apply bg-slate-950 text-slate-100 antialiased;
}

input, select, textarea, button {
  @apply border border-slate-700 bg-slate-900 text-slate-100;
}

button:hover {
  @apply bg-slate-800;
}
""",
    "frontend/src/types.ts": """export type RankingRule = {
  metric: string;
  ascending: boolean;
};

export type BacktestRequest = {
  start_date: string;
  end_date: string;
  rebalance_frequency: string;
  portfolio_size: number;
  position_sizing: string;
  filters: {
    market_cap_min: number;
    market_cap_max: number | null;
    roce_min: number;
    pat_positive: boolean;
  };
  ranking: RankingRule[];
  initial_capital: number;
};

export type BacktestResult = {
  summary: {
    start_date: string;
    end_date: string;
    initial_capital: number;
    final_value: number;
    total_return_pct: number;
    cagr_pct: number;
    annual_volatility_pct: number;
    sharpe_ratio: number;
    max_drawdown_pct: number;
  };
  equity_curve: { date: string; value: number }[];
  drawdown_curve: { date: string; drawdown: number }[];
  top_winners: { ticker: string; return_pct: number }[];
  top_losers: { ticker: string; return_pct: number }[];
  portfolio_logs: any[];
};
""",
}

def create_files(base_path, files_dict):
    for file_path, content in files_dict.items():
        full_path = base_path / file_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content, encoding='utf-8')
        print(f"Created: {full_path}")

if __name__ == "__main__":
    create_files(Path(__file__).parent, backend_files)
    print("✓ Files created")
