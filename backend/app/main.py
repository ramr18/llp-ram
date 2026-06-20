from fastapi import FastAPI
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
