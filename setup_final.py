#!/usr/bin/env python3
"""Generate frontend components and final project files"""
from pathlib import Path

project_root = Path(__file__).parent

final_files = {
    "frontend/src/components/BacktestForm.tsx": """import { useState } from "react";
import { BacktestRequest, RankingRule } from "../types";

const defaultRanking: RankingRule[] = [{ metric: "roce", ascending: false }];

type Props = {
  onRun: (request: BacktestRequest) => void;
  loading: boolean;
};

export default function BacktestForm({ onRun, loading }: Props) {
  const [request, setRequest] = useState<BacktestRequest>({
    start_date: "2021-01-01",
    end_date: "2024-12-31",
    rebalance_frequency: "monthly",
    portfolio_size: 20,
    position_sizing: "equal",
    filters: {
      market_cap_min: 10000000000,
      market_cap_max: null,
      roce_min: 10,
      pat_positive: true,
    },
    ranking: defaultRanking,
    initial_capital: 1000000,
  });

  const handleChange = (field: string, value: string | number | boolean) => {
    setRequest((prev) => ({
      ...prev,
      [field]: value,
    }));
  };

  const handleFilterChange = (field: string, value: string | number | boolean) => {
    setRequest((prev) => ({
      ...prev,
      filters: {
        ...prev.filters,
        [field]: value,
      },
    }));
  };

  const handleSubmit = (event: React.FormEvent) => {
    event.preventDefault();
    onRun(request);
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6 rounded-3xl border border-slate-700 bg-slate-900 p-6 shadow-xl shadow-slate-900/50">
      <div>
        <h2 className="text-2xl font-semibold text-slate-100">Backtest configuration</h2>
        <p className="mt-2 text-sm text-slate-400">Set the date range, filters, ranking, and sizing method.</p>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <label className="space-y-2">
          <span className="text-sm font-medium text-slate-200">Start date</span>
          <input type="date" value={request.start_date} onChange={(e) => handleChange("start_date", e.target.value)} className="w-full rounded-2xl px-4 py-3" />
        </label>
        <label className="space-y-2">
          <span className="text-sm font-medium text-slate-200">End date</span>
          <input type="date" value={request.end_date} onChange={(e) => handleChange("end_date", e.target.value)} className="w-full rounded-2xl px-4 py-3" />
        </label>
      </div>
      <div className="grid gap-4 md:grid-cols-3">
        <label className="space-y-2">
          <span className="text-sm font-medium text-slate-200">Rebalance</span>
          <select value={request.rebalance_frequency} onChange={(e) => handleChange("rebalance_frequency", e.target.value)} className="w-full rounded-2xl px-4 py-3">
            <option value="monthly">Monthly</option>
            <option value="quarterly">Quarterly</option>
            <option value="yearly">Yearly</option>
          </select>
        </label>
        <label className="space-y-2">
          <span className="text-sm font-medium text-slate-200">Portfolio size</span>
          <input type="number" min={1} value={request.portfolio_size} onChange={(e) => handleChange("portfolio_size", Number(e.target.value))} className="w-full rounded-2xl px-4 py-3" />
        </label>
        <label className="space-y-2">
          <span className="text-sm font-medium text-slate-200">Position sizing</span>
          <select value={request.position_sizing} onChange={(e) => handleChange("position_sizing", e.target.value)} className="w-full rounded-2xl px-4 py-3">
            <option value="equal">Equal-weighted</option>
            <option value="market_cap">Market cap-weighted</option>
            <option value="metric_weight">Metric-weighted</option>
          </select>
        </label>
      </div>
      <div className="grid gap-4 md:grid-cols-3">
        <label className="space-y-2">
          <span className="text-sm font-medium text-slate-200">Min market cap (₹)</span>
          <input type="number" value={request.filters.market_cap_min} onChange={(e) => handleFilterChange("market_cap_min", Number(e.target.value))} className="w-full rounded-2xl px-4 py-3" />
        </label>
        <label className="space-y-2">
          <span className="text-sm font-medium text-slate-200">Min ROCE (%)</span>
          <input type="number" value={request.filters.roce_min} onChange={(e) => handleFilterChange("roce_min", Number(e.target.value))} className="w-full rounded-2xl px-4 py-3" />
        </label>
        <label className="flex items-center gap-3 pt-6 text-sm text-slate-200">
          <input type="checkbox" checked={request.filters.pat_positive} onChange={(e) => handleFilterChange("pat_positive", e.target.checked)} className="h-5 w-5 rounded border-slate-700 bg-slate-900" />
          PAT > 0
        </label>
      </div>
      <div>
        <label className="space-y-2">
          <span className="text-sm font-medium text-slate-200">Ranking metric</span>
          <input type="text" value={request.ranking[0].metric} onChange={(e) => setRequest((prev) => ({ ...prev, ranking: [{ metric: e.target.value, ascending: false }] }))} className="w-full rounded-2xl px-4 py-3" placeholder="e.g. roce" />
        </label>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <label className="space-y-2">
          <span className="text-sm font-medium text-slate-200">Initial capital (₹)</span>
          <input type="number" min={1} value={request.initial_capital} onChange={(e) => handleChange("initial_capital", Number(e.target.value))} className="w-full rounded-2xl px-4 py-3" />
        </label>
        <div className="flex items-end justify-end">
          <button type="submit" disabled={loading} className="rounded-2xl bg-cyan-500 px-6 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:opacity-50">
            {loading ? "Running..." : "Run backtest"}
          </button>
        </div>
      </div>
    </form>
  );
}
""",
    "frontend/src/components/ResultsDashboard.tsx": """import { BacktestResult } from "../types";
import { LineChart, Line, CartesianGrid, XAxis, YAxis, Tooltip, ResponsiveContainer, AreaChart, Area } from "recharts";

type Props = { result: BacktestResult };

export default function ResultsDashboard({ result }: Props) {
  return (
    <section className="space-y-6 rounded-3xl border border-slate-700 bg-slate-900 p-6 shadow-xl shadow-slate-900/50">
      <div>
        <h2 className="text-2xl font-semibold text-slate-100">Backtest result</h2>
        <p className="mt-2 text-sm text-slate-400">Equity curve, drawdown, metrics and portfolio summaries.</p>
      </div>
      <div className="grid gap-4 md:grid-cols-3">
        {[
          { label: "Final value", value: result.summary.final_value.toLocaleString("en-IN", { style: "currency", currency: "INR" }) },
          { label: "Total return", value: `${result.summary.total_return_pct.toFixed(2)}%` },
          { label: "CAGR", value: `${result.summary.cagr_pct.toFixed(2)}%` },
          { label: "Sharpe", value: result.summary.sharpe_ratio.toFixed(2) },
          { label: "Max drawdown", value: `${result.summary.max_drawdown_pct.toFixed(2)}%` },
        ].map((item) => (
          <div key={item.label} className="rounded-3xl border border-slate-800 bg-slate-950 p-4">
            <p className="text-xs uppercase tracking-[0.24em] text-slate-400">{item.label}</p>
            <p className="mt-2 text-xl font-semibold text-slate-100">{item.value}</p>
          </div>
        ))}
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-3xl border border-slate-800 bg-slate-950 p-4">
          <h3 className="mb-3 text-lg font-semibold text-slate-100">Equity curve</h3>
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={result.equity_curve}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="date" tick={{ fill: "#94a3b8" }} />
              <YAxis tick={{ fill: "#94a3b8" }} />
              <Tooltip formatter={(value: number) => value.toLocaleString("en-IN", { style: "currency", currency: "INR" })} />
              <Line type="monotone" dataKey="value" stroke="#22d3ee" strokeWidth={3} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
        <div className="rounded-3xl border border-slate-800 bg-slate-950 p-4">
          <h3 className="mb-3 text-lg font-semibold text-slate-100">Drawdown</h3>
          <ResponsiveContainer width="100%" height={260}>
            <AreaChart data={result.drawdown_curve}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="date" tick={{ fill: "#94a3b8" }} />
              <YAxis tick={{ fill: "#94a3b8" }} tickFormatter={(value) => `${value.toFixed(0)}%`} />
              <Tooltip formatter={(value: number) => `${value.toFixed(2)}%`} />
              <Area type="monotone" dataKey="drawdown" stroke="#38bdf8" fill="#38bdf8" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-3xl border border-slate-800 bg-slate-950 p-4">
          <h3 className="mb-3 text-lg font-semibold text-slate-100">Top winners</h3>
          <div className="space-y-3">
            {result.top_winners.map((item) => (
              <div key={item.ticker} className="rounded-2xl bg-slate-900 p-4">
                <p className="text-sm font-semibold text-slate-100">{item.ticker}</p>
                <p className="text-sm text-emerald-400">{item.return_pct.toFixed(2)}%</p>
              </div>
            ))}
          </div>
        </div>
        <div className="rounded-3xl border border-slate-800 bg-slate-950 p-4">
          <h3 className="mb-3 text-lg font-semibold text-slate-100">Top losers</h3>
          <div className="space-y-3">
            {result.top_losers.map((item) => (
              <div key={item.ticker} className="rounded-2xl bg-slate-900 p-4">
                <p className="text-sm font-semibold text-slate-100">{item.ticker}</p>
                <p className="text-sm text-red-400">{item.return_pct.toFixed(2)}%</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
""",
    "frontend/src/App.tsx": """import { useState } from "react";
import axios from "axios";
import BacktestForm from "./components/BacktestForm";
import ResultsDashboard from "./components/ResultsDashboard";
import { BacktestResult, BacktestRequest } from "./types";

function App() {
  const [result, setResult] = useState<BacktestResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runBacktest = async (request: BacktestRequest) => {
    setLoading(true);
    setError(null);
    try {
      const response = await axios.post<BacktestResult>("/api/backtest", request);
      setResult(response.data);
    } catch (error: any) {
      setError(error?.response?.data?.detail || error.message);
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 px-4 py-8 text-slate-100 sm:px-6 lg:px-10">
      <div className="mx-auto max-w-7xl space-y-8">
        <header className="space-y-4 text-center">
          <p className="text-sm uppercase tracking-[0.3em] text-cyan-300">Equity Strategy Backtest</p>
          <h1 className="text-4xl font-semibold tracking-tight text-white sm:text-5xl">Indian equity backtesting platform</h1>
          <p className="mx-auto max-w-3xl text-base text-slate-400">Define filters, ranking rules, and position sizing to evaluate strategies using historical price and fundamentals data.</p>
        </header>
        <BacktestForm onRun={runBacktest} loading={loading} />
        {error ? (
          <div className="rounded-3xl border border-red-600 bg-red-950/80 p-6 text-red-200">Error: {error}</div>
        ) : null}
        {result ? <ResultsDashboard result={result} /> : null}
      </div>
    </div>
  );
}

export default App;
""",
}

def create_files(base_path, files_dict):
    for file_path, content in files_dict.items():
        full_path = base_path / file_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content, encoding='utf-8')
        print(f"Created: {full_path}")

if __name__ == "__main__":
    create_files(Path(__file__).parent, final_files)
    print("✓ Final files created")
