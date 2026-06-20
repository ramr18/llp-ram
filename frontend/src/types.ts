export type RankingRule = {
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
