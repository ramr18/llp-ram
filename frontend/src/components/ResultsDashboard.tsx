import { BacktestResult } from "../types";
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
