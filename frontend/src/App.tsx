import { useState } from "react";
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
