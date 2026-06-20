from sqlalchemy import Column, Integer, String, Date, Float, ForeignKey, Index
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
