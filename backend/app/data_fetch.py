import time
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
