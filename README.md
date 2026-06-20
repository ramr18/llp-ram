# Equity Backtesting Platform

This repository contains an end-to-end equity backtesting platform for Indian-listed companies. It includes:

- Python backend with FastAPI, SQLAlchemy, and backtest engine logic
- PostgreSQL database schema for price and fundamental data
- React + Tailwind frontend for configuring and running strategies
- Data ingestion scripts using Yahoo Finance and Screener

## What is implemented

- Data model with normalized tables for companies, prices, and fundamentals
- Backtest engine supporting:
  - user-defined date range
  - monthly / quarterly / yearly rebalance frequencies
  - portfolio size filtering
  - equal-weighted, market cap-weighted, and metric-weighted sizing
  - fundamental filters: market cap range, ROCE, PAT > 0
  - ranking by a single metric and composite rank support
  - equity curve and drawdown output
  - performance summary metrics
- Frontend with parameter form and results dashboard
- API endpoints to run backtests and load data

## Setup

### Option 1: Docker

1. Install Docker Desktop.
2. From the repository root:
   ```powershell
   docker compose up --build
   ```
3. Backend will be available at `http://localhost:8000`.
4. Frontend development server can be started separately.

### Option 2: Local development

#### Backend

1. Create a Python environment.
2. Install packages:
   ```powershell
   cd backend
   python -m pip install -r requirements.txt
   ```
3. Create tables and run the app:
   ```powershell
   python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```
4. Use the `/api/init-db` endpoint to initialize the database.

#### Frontend

1. Install Node dependencies:
   ```powershell
   cd frontend
   npm install
   ```
2. Start the app:
   ```powershell
   npm run dev
   ```
3. Open the URL shown in the console.

## Running a backtest

1. Start the backend and frontend.
2. Open the frontend in your browser.
3. Configure the date range, rebalance, portfolio size, filters, and ranking metric.
4. Click `Run backtest`.

## Notes

- Data ingestion is implemented in `backend/app/data_fetch.py`.
- Backend API is in `backend/app/api.py`.
- Core strategy logic is in `backend/app/backtest.py`.
- Frontend pages are in `frontend/src`.

## What is missing / known limitations

- Full automated import of 100 companies and complete financial statements is scaffolded but may require additional setup or rate-limit handling.
- Screener scraping is best-effort and may need update if the website changes.
- Export to CSV/Excel is not yet implemented in the UI.
- Strategy comparison vs benchmark is not implemented.
- The app currently supports one ranking metric in the UI; composite ranking can be extended from the backend schema.
