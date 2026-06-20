from fastapi import APIRouter, Depends, HTTPException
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
