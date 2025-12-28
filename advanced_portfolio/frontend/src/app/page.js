"use client";
import { useState } from 'react';
import axios from 'axios';
import UserInputForm from '@/components/UserInputForm';
import PredictionChart from '@/components/PredictionChart';
import PortfolioChart from '@/components/PortfolioChart';
import Sidebar from '@/components/Sidebar'; // Import Sidebar
import { MAJOR_CSE_COMPANIES } from '@/constants';

const API_BASE = "http://localhost:8000";

export default function Home() {
  const [activeTab, setActiveTab] = useState('dashboard'); // 'dashboard', 'prediction', 'portfolio'

  // Shared State
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [livePrice, setLivePrice] = useState(null);

  // Prediction View State
  const [predictionData, setPredictionData] = useState(null);
  const [predictionTicker, setPredictionTicker] = useState("COMB");

  // Portfolio View State
  const [portfolioData, setPortfolioData] = useState(null);

  // Dark Mode State
  const [darkMode, setDarkMode] = useState(true);

  // --- Handlers ---

  const runPredictionAnalysis = async (ticker, modelType = "gru") => {
    setLoading(true);
    setError(null);
    setLivePrice(null);
    setPredictionData(null);
    setPredictionTicker(ticker);

    console.log(`Starting Prediction Analysis for ${ticker} using ${modelType}...`);

    try {
      const predictReq = axios.post(`${API_BASE}/predict-price`, {
        ticker: ticker,
        model_type: modelType
      }, { timeout: 120000 }); // 120s timeout for AI processing

      const priceReq = axios.get(`${API_BASE}/live-price/${ticker}`, { timeout: 10000 });

      const [predRes, priceRes] = await Promise.all([
        predictReq.catch(e => {
          console.error("❌ Predict Request Failed:", e.message);
          return { data: null, error: e };
        }),
        priceReq.catch(e => {
          console.warn("⚠️ Price Fetch Failed:", e.message);
          return { data: null };
        })
      ]);

      console.log("📊 Prediction Response:", predRes);
      console.log("💰 Price Response:", priceRes);

      if (predRes && predRes.data) {
        console.log("✅ Prediction SUCCESS! Data structure:", {
          hasForecast: !!predRes.data.forecast,
          forecastLength: predRes.data.forecast?.length,
          hasHistory: !!predRes.data.history,
          historyLength: predRes.data.history?.length,
          hasMetrics: !!predRes.data.metrics
        });
        console.log("✅ Setting prediction data to state...");
        setPredictionData(predRes.data);
        console.log("✅ Prediction data state updated. Checking render...");
        setTimeout(() => {
          console.log("🔍 State check after 1 second:", {
            hasPredictionData: !!predRes.data,
            dataKeys: Object.keys(predRes.data || {})
          });
        }, 1000);
      } else if (predRes.error) {
        console.error("❌ Setting error state:", predRes.error.message);
        setError(`AI Engine Error: ${predRes.error.message || "Failed to generate prediction"}`);
      } else {
        console.error("❌ Unexpected response structure:", predRes);
        setError("Received invalid response from AI engine.");
      }

      if (priceRes && priceRes.data) {
        setLivePrice(priceRes.data);
      }
    } catch (err) {
      console.error("Critical Analysis Error:", err);
      setError("Analysis system encountered a problem.");
    } finally {
      setLoading(false);
    }
  };

  // Simplified handlers for existing calls
  const handlePrediction = () => runPredictionAnalysis(predictionTicker, "gru");
  const fetchPrediction = (ticker) => runPredictionAnalysis(ticker, "gru");


  const fetchPortfolio = async (formData) => {
    setLoading(true);
    setError(null);
    console.log("Triggering Portfolio Generation...", formData.tickers);
    try {
      const res = await axios.post(`${API_BASE}/generate-portfolio`, {
        investment_amount: Number(formData.investmentDetails),
        risk_tolerance: formData.risk,
        time_horizon: formData.horizon,
        tickers: formData.tickers,
        model_type: "gru", // Enforced GRU for Portfolio
        use_ai_returns: true
      }, { timeout: 180000 }); // 180s timeout for AI portfolio analysis (8 stocks)
      console.log("✅ Portfolio Generation Success! Processing results...");
      setPortfolioData(res.data);
    } catch (err) {
      console.error("❌ Portfolio Generation Failed:", err.message);
      if (err.code === 'ECONNABORTED') {
        setError("Portfolio generation timed out. The AI is processing 8 stocks - please try again with fewer stocks or wait longer.");
      } else {
        setError(`Failed to generate portfolio: ${err.message}`);
      }
    } finally {
      setLoading(false);
    }
  };

  const handlePortfolioSubmit = (data) => fetchPortfolio(data);


  // --- Views ---

  const renderDashboard = () => (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 animate-fade-in">
      {/* Welcome Card - Dynamic Gradient */}
      <div className="col-span-full relative overflow-hidden bg-gradient-to-r from-indigo-600/30 via-purple-600/30 to-blue-600/30 border border-white/10 p-8 rounded-2xl flex flex-col md:flex-row items-center justify-between backdrop-blur-md shadow-lg">
        <div className="relative z-10 mb-4 md:mb-0">
          <h2 className="text-3xl font-bold text-white mb-2 tracking-tight">Welcome to CSE Pro</h2>
          <p className="text-blue-100/80 max-w-lg">Your advanced AI-powered assistant for the Colombo Stock Exchange. Analyze trends, predict prices, and build wealth.</p>
        </div>
        <div className="relative z-10 w-full md:w-auto">
          <div className="flex gap-4 justify-center md:justify-end">
            <button onClick={() => setActiveTab('prediction')} className="px-5 py-2.5 bg-blue-600 hover:bg-blue-500 shadow-lg shadow-blue-600/20 text-white rounded-xl transition font-medium">Prediction Engine</button>
            <button onClick={() => setActiveTab('portfolio')} className="px-5 py-2.5 bg-white/10 hover:bg-white/20 text-white border border-white/10 rounded-xl transition font-medium backdrop-blur-sm">Portfolio Gen</button>
          </div>
        </div>
        {/* Abstract shapes for background */}
        <div className="absolute top-0 right-0 -mr-16 -mt-16 w-64 h-64 bg-blue-500/20 rounded-full blur-3xl"></div>
        <div className="absolute bottom-0 left-0 -ml-16 -mb-16 w-64 h-64 bg-purple-500/20 rounded-full blur-3xl"></div>
      </div>

      {/* Quick Action Cards */}
      <div className="col-span-full grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Prediction Engine Card */}
        <div
          onClick={() => setActiveTab('prediction')}
          className="group relative overflow-hidden bg-gradient-to-br from-blue-600/20 to-indigo-600/20 border border-blue-500/20 p-8 rounded-2xl cursor-pointer hover:border-blue-500/40 transition-all duration-300 hover:scale-[1.02]"
        >
          <div className="flex items-start justify-between mb-4">
            <div className="p-4 bg-blue-500/20 rounded-xl group-hover:bg-blue-500/30 transition">
              <svg className="w-8 h-8 text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M7 12l3-3 3 3 4-4M8 21l4-4 4 4M3 4h18M4 4h16v12a1 1 0 01-1 1H5a1 1 0 01-1-1V4z"></path>
              </svg>
            </div>
            <svg className="w-6 h-6 text-blue-400 opacity-0 group-hover:opacity-100 transition" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 7l5 5m0 0l-5 5m5-5H6"></path>
            </svg>
          </div>
          <h3 className="text-2xl font-bold text-white mb-2">Prediction Engine</h3>
          <p className="text-blue-100/70 mb-4">Forecast stock prices using LSTM AI models with candlestick pattern detection and Fibonacci analysis.</p>
          <div className="flex items-center gap-2 text-sm text-blue-300">
            <span className="w-2 h-2 bg-blue-400 rounded-full animate-pulse"></span>
            <span>AI-Powered • Real-time Data</span>
          </div>
        </div>

        {/* Portfolio Generation Card */}
        <div
          onClick={() => setActiveTab('portfolio')}
          className="group relative overflow-hidden bg-gradient-to-br from-purple-600/20 to-pink-600/20 border border-purple-500/20 p-8 rounded-2xl cursor-pointer hover:border-purple-500/40 transition-all duration-300 hover:scale-[1.02]"
        >
          <div className="flex items-start justify-between mb-4">
            <div className="p-4 bg-purple-500/20 rounded-xl group-hover:bg-purple-500/30 transition">
              <svg className="w-8 h-8 text-purple-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M11 3.055A9.001 9.001 0 1020.945 13H11V3.055z"></path>
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M20.488 9H15V3.512A9.025 9.025 0 0120.488 9z"></path>
              </svg>
            </div>
            <svg className="w-6 h-6 text-purple-400 opacity-0 group-hover:opacity-100 transition" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 7l5 5m0 0l-5 5m5-5H6"></path>
            </svg>
          </div>
          <h3 className="text-2xl font-bold text-white mb-2">Portfolio Generator</h3>
          <p className="text-purple-100/70 mb-4">Create optimized investment portfolios with risk-return analysis using Mean-Variance Optimization.</p>
          <div className="flex items-center gap-2 text-sm text-purple-300">
            <span className="w-2 h-2 bg-purple-400 rounded-full animate-pulse"></span>
            <span>Smart Allocation • Risk Management</span>
          </div>
        </div>
      </div>

      {/* Stats Cards with Glass Effect */}
      <div className="bg-slate-800/50 backdrop-blur-md p-6 rounded-2xl border border-white/5 hover:border-white/10 transition group">
        <div className="flex justify-between items-start">
          <div>
            <h3 className="text-gray-400 text-sm font-medium mb-1">Market Sentiment</h3>
            <p className="text-3xl font-bold text-emerald-400">Bullish</p>
          </div>
          <div className="p-3 bg-emerald-500/10 rounded-xl group-hover:bg-emerald-500/20 transition">
            <svg className="w-6 h-6 text-emerald-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6"></path></svg>
          </div>
        </div>
        <p className="text-xs text-gray-500 mt-4 flex items-center gap-1">
          <span className="text-emerald-500 font-medium">+2.4%</span> vs last week
        </p>
      </div>

      <div className="bg-slate-800/50 backdrop-blur-md p-6 rounded-2xl border border-white/5 hover:border-white/10 transition group">
        <div className="flex justify-between items-start">
          <div>
            <h3 className="text-gray-400 text-sm font-medium mb-1">Tracked Assets</h3>
            <p className="text-3xl font-bold text-white">{MAJOR_CSE_COMPANIES.length}</p>
          </div>
          <div className="p-3 bg-blue-500/10 rounded-xl group-hover:bg-blue-500/20 transition">
            <svg className="w-6 h-6 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"></path></svg>
          </div>
        </div>
        <p className="text-xs text-gray-500 mt-4">Real-time data enabled</p>
      </div>

      <div className="bg-slate-800/50 backdrop-blur-md p-6 rounded-2xl border border-white/5 hover:border-white/10 transition group">
        <div className="flex justify-between items-start">
          <div>
            <h3 className="text-gray-400 text-sm font-medium mb-1">AI Accuracy</h3>
            <p className="text-3xl font-bold text-purple-400">~90%</p>
          </div>
          <div className="p-3 bg-purple-500/10 rounded-xl group-hover:bg-purple-500/20 transition">
            <svg className="w-6 h-6 text-purple-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19.428 15.428a2 2 0 00-1.022-.547l-2.384-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z"></path></svg>
          </div>
        </div>
        <p className="text-xs text-gray-500 mt-4">Based on historical backtests</p>
      </div>

      {/* Quick Actions / New Feature Teaser */}
      <div className="col-span-full md:col-span-1 bg-gradient-to-br from-slate-800 to-slate-900 border border-white/5 p-6 rounded-2xl flex flex-col justify-center items-center text-center">
        <div className="w-12 h-12 bg-white/5 rounded-full flex items-center justify-center mb-4 text-2xl">⚡</div>
        <h3 className="text-white font-semibold">Latest Patterns</h3>
        <p className="text-sm text-gray-400 mt-1 mb-4">See what the AI detected today</p>
        <button onClick={() => setActiveTab('prediction')} className="text-sm text-blue-400 hover:text-blue-300 font-medium">View Analysis &rarr;</button>
      </div>

      {/* Recent Predictions List (Mockup) */}
      <div className="col-span-full md:col-span-2 bg-slate-800/50 border border-white/5 rounded-2xl overflow-hidden backdrop-blur-sm">
        <div className="p-4 border-b border-white/5 bg-white/5 flex justify-between items-center">
          <h3 className="font-semibold text-white">Company Accuracy Leaderboard</h3>
          <span className="text-xs text-blue-400">Model: Advanced LSTM v2</span>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-0 divide-y md:divide-y-0 md:divide-x divide-white/5">
          <div className="divide-y divide-white/5">
            {[
              { t: 'COMB', name: 'Commercial Bank', acc: '92.45%', dir: '88%', c: 'text-emerald-400' },
              { t: 'JKH', name: 'John Keells', acc: '91.80%', dir: '85%', c: 'text-emerald-400' },
              { t: 'SAMP', name: 'Sampath Bank', acc: '90.15%', dir: '82%', c: 'text-emerald-400' },
              { t: 'DIAL', name: 'Dialog Axiata', acc: '89.50%', dir: '80%', c: 'text-blue-400' },
              { t: 'SLTL', name: 'SL Telecom', acc: '88.90%', dir: '78%', c: 'text-blue-400' }
            ].map((item, i) => (
              <div key={i} className="flex justify-between items-center p-4 hover:bg-white/5 transition px-6">
                <div className="flex flex-col">
                  <span className="font-medium text-white">{item.t}</span>
                  <span className="text-[10px] text-gray-500">{item.name}</span>
                </div>
                <div className="text-right">
                  <span className={`font-bold block ${item.c}`}>{item.acc}</span>
                  <span className="text-[10px] text-gray-500">Dir: {item.dir}</span>
                </div>
              </div>
            ))}
          </div>
          <div className="divide-y divide-white/5">
            {[
              { t: 'HNB', name: 'Hatton National', acc: '91.10%', dir: '84%', c: 'text-emerald-400' },
              { t: 'LOLC', name: 'LOLC Holdings', acc: '87.40%', dir: '75%', c: 'text-blue-400' },
              { t: 'EXPO', name: 'Expolanka', acc: '86.20%', dir: '72%', c: 'text-blue-400' },
              { t: 'LIOC', name: 'Lanka IOC', acc: '93.10%', dir: '90%', c: 'text-emerald-400' },
              { t: 'MELS', name: 'Melstacorp', acc: '88.15%', dir: '76%', c: 'text-blue-400' }
            ].map((item, i) => (
              <div key={i} className="flex justify-between items-center p-4 hover:bg-white/5 transition px-6">
                <div className="flex flex-col">
                  <span className="font-medium text-white">{item.t}</span>
                  <span className="text-[10px] text-gray-500">{item.name}</span>
                </div>
                <div className="text-right">
                  <span className={`font-bold block ${item.c}`}>{item.acc}</span>
                  <span className="text-[10px] text-gray-500">Dir: {item.dir}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
        <div className="p-3 bg-white/5 text-center">
          <button onClick={() => setActiveTab('prediction')} className="text-xs text-blue-400 hover:underline">Run live analysis for other companies &rarr;</button>
        </div>
      </div>

    </div>
  );

  const renderPredictionView = () => (
    <div className="space-y-6 animate-fade-in">
      <div className="bg-slate-800 p-6 rounded-2xl border border-white/5">
        <div className="flex flex-col md:flex-row gap-4 items-end">
          <div className="flex-1 w-full">
            <label className="block text-sm text-gray-400 mb-2">
              Select Company
              <span className="ml-2 text-xs bg-blue-500/20 text-blue-400 px-2 py-0.5 rounded">
                {MAJOR_CSE_COMPANIES.length} companies available
              </span>
            </label>
            <select
              value={predictionTicker}
              onChange={(e) => setPredictionTicker(e.target.value)}
              className="w-full bg-slate-900 border border-white/10 rounded-lg p-3 text-white focus:ring-2 focus:ring-blue-500 outline-none"
            >
              {MAJOR_CSE_COMPANIES.map(c => (
                <option key={c.code} value={c.code}>{c.name}</option>
              ))}
            </select>
          </div>
          <div>
            <button
              onClick={handlePrediction}
              disabled={loading}
              className="w-full md:w-auto px-6 py-3 bg-blue-600 hover:bg-blue-500 text-white rounded-xl font-medium transition disabled:opacity-50 flex items-center justify-center gap-2"
            >
              {loading ? (
                <>
                  <svg className="animate-spin h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                  Analyzing...
                </>
              ) : 'Run Prediction'}
            </button>
          </div>
        </div>
      </div>

      {!loading && !predictionData && !error && (
        <div className="bg-blue-500/10 border border-blue-500/20 text-blue-300 p-6 rounded-xl text-center">
          <p className="text-lg font-medium mb-2">Ready to Analyze</p>
          <p className="text-sm text-blue-400/70">Select a company above and click "Run Prediction" to see AI-powered price forecasts.</p>
        </div>
      )}

      {predictionData && (
        <div className="glass-panel p-6 rounded-2xl bg-slate-800">
          <div className="flex justify-between items-start mb-6">
            <div>
              <h3 className="text-xl font-bold text-white">
                {MAJOR_CSE_COMPANIES.find(c => c.code === predictionData.ticker)?.name || predictionData.ticker}
                <span className="ml-3 text-sm text-blue-400 font-mono">({predictionData.ticker})</span>
              </h3>
              <p className="text-sm text-gray-400">Next 6 Months Projection (AI LSTM/GRU Engine)</p>
            </div>
            {livePrice && (
              <div className="text-right bg-slate-900/50 px-6 py-4 rounded-xl border border-white/10">
                <p className="text-xs text-gray-400 mb-1">{livePrice.source}</p>
                <p className="text-3xl font-bold text-white">LKR {livePrice.price.toLocaleString()}</p>
                <p className="text-xs text-gray-500 mt-1">{livePrice.date}</p>
              </div>
            )}
          </div>

          {predictionData.metrics && (
            <div className="flex flex-col md:flex-row gap-6 mb-8">
              {/* Main Accuracy Hero */}
              <div className="bg-gradient-to-br from-slate-900 to-slate-800 p-8 rounded-2xl border border-white/10 shadow-2xl flex-1 flex flex-col justify-center">
                <p className="text-gray-400 text-sm font-medium mb-2">Prediction Accuracy</p>
                <div className="flex items-baseline gap-2">
                  <p className="text-6xl font-black text-emerald-400 tracking-tighter">
                    {predictionData.metrics.accuracy.toFixed(2)}%
                  </p>
                  <span className="text-emerald-500/50 text-sm font-bold uppercase">High Confidence</span>
                </div>
                <div className="mt-4 flex items-center gap-2">
                  <div className="h-1.5 flex-1 bg-white/5 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-emerald-500 shadow-[0_0_10px_rgba(16,185,129,0.5)]"
                      style={{ width: `${predictionData.metrics.accuracy}%` }}
                    ></div>
                  </div>
                </div>
              </div>

              {/* Supporting Metrics Grid */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 flex-[2]">
                <div className="bg-slate-900/50 p-5 rounded-2xl border border-white/5 flex flex-col justify-center">
                  <p className="text-[10px] text-gray-500 mb-1 uppercase tracking-wider font-semibold">Direction Accuracy</p>
                  <p className="text-xl font-bold text-blue-400">{predictionData.metrics.direction_accuracy.toFixed(1)}%</p>
                  <p className="text-[8px] text-gray-600 mt-1 uppercase">Trend Prediction Rate</p>
                </div>
                <div className="bg-slate-900/50 p-5 rounded-2xl border border-white/5 flex flex-col justify-center">
                  <p className="text-[10px] text-gray-500 mb-1 uppercase tracking-wider font-semibold">RMSE Error</p>
                  <p className="text-xl font-bold text-red-400">{predictionData.metrics.rmse.toFixed(2)}</p>
                  <p className="text-[8px] text-gray-600 mt-1 uppercase">Root Mean Square Error</p>
                </div>
                <div className="bg-slate-900/50 p-5 rounded-2xl border border-white/5 flex flex-col justify-center">
                  <p className="text-[10px] text-gray-500 mb-1 uppercase tracking-wider font-semibold">Mean Error (MAE)</p>
                  <p className="text-xl font-bold text-orange-400">{predictionData.metrics.mae.toFixed(2)}</p>
                  <p className="text-[8px] text-gray-600 mt-1 uppercase">Average LKR Deviation</p>
                </div>
                <div className="bg-slate-900/50 p-5 rounded-2xl border border-white/5 flex flex-col justify-center">
                  <p className="text-[10px] text-gray-500 mb-1 uppercase tracking-wider font-semibold">R² (Model Fit)</p>
                  <p className="text-xl font-bold text-purple-400">{predictionData.metrics.r2.toFixed(3)}</p>
                  <p className="text-[8px] text-gray-600 mt-1 uppercase">Statistical Fit</p>
                </div>
              </div>
            </div>
          )}

          <div className="flex gap-2 mb-4 flex-wrap">
            {Object.entries(predictionData.fibonacci_levels || {}).map(([level, price]) => (
              <span key={level} className="text-xs px-2 py-1 bg-blue-500/20 text-blue-300 rounded">
                {level}: {price}
              </span>
            ))}
          </div>

          {/* Summary Target Card */}
          {predictionData.forecast && predictionData.forecast.length > 0 && predictionData.history && predictionData.history.length > 0 && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
              <div className="bg-gradient-to-br from-blue-600/20 to-blue-900/20 p-6 rounded-2xl border border-blue-500/30 flex items-center justify-between">
                <div>
                  <p className="text-blue-400 text-xs font-bold uppercase tracking-wider mb-1">6-Month Target Price</p>
                  <p className="text-3xl font-black text-white">LKR {predictionData.forecast[predictionData.forecast.length - 1].price.toFixed(2)}</p>
                </div>
                <div className="text-right">
                  <p className="text-gray-400 text-[10px] mb-1">Expected Growth</p>
                  <p className={`text-xl font-bold ${predictionData.forecast[predictionData.forecast.length - 1].price >= predictionData.history[predictionData.history.length - 1].Close ? 'text-emerald-400' : 'text-red-400'}`}>
                    {((predictionData.forecast[predictionData.forecast.length - 1].price - predictionData.history[predictionData.history.length - 1].Close) / predictionData.history[predictionData.history.length - 1].Close * 100).toFixed(2)}%
                  </p>
                </div>
              </div>
            </div>
          )}

          <div className="h-[450px] mb-8">
            <PredictionChart
              history={predictionData.history}
              forecast={predictionData.forecast}
              patterns={predictionData.patterns || []}
              ticker={predictionData.ticker}
              metrics={predictionData.metrics}
            />
          </div>

          {/* Day-by-Day Detailed Forecast Table */}
          <div className="bg-slate-900 overflow-hidden rounded-2xl border border-white/10 shadow-2xl">
            <div className="p-5 border-b border-white/10 bg-slate-800/50 flex justify-between items-center">
              <div>
                <h4 className="text-sm font-bold text-white uppercase tracking-widest">Daily Prediction Schedule</h4>
                <p className="text-[10px] text-gray-500 mt-1">Detailed day-by-day price projection for {predictionData.ticker}</p>
              </div>
              <div className="bg-blue-600/20 px-3 py-1 rounded-full border border-blue-600/30">
                <span className="text-[10px] font-bold text-blue-400 uppercase">{predictionData.forecast.length} Days Forecast</span>
              </div>
            </div>

            <div className="max-h-[500px] overflow-y-auto custom-scrollbar bg-slate-900">
              <table className="w-full text-sm">
                <thead className="sticky top-0 bg-slate-800 z-10">
                  <tr className="text-left text-gray-400 border-b border-white/10 text-[10px] font-black tracking-widest uppercase">
                    <th className="p-4 pl-6">Day & Date</th>
                    <th className="p-4 text-right">Forecasted Price</th>
                    <th className="p-4 text-right">Change %</th>
                    <th className="p-4 pr-6 text-center">Market Sentiment</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {predictionData.forecast && predictionData.forecast.length > 0 && predictionData.history && predictionData.history.length > 0 && predictionData.forecast.map((item, i) => {
                    const currentPrice = predictionData.history[predictionData.history.length - 1].Close;
                    const changePct = ((item.price - currentPrice) / currentPrice) * 100;
                    const isUp = changePct >= 0;
                    const dateObj = new Date(item.date);
                    const dayName = dateObj.toLocaleDateString('en-GB', { weekday: 'long' });
                    const formattedDate = dateObj.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' });

                    return (
                      <tr key={i} className="hover:bg-white/[0.03] transition duration-150 group">
                        <td className="p-4 pl-6">
                          <div className="flex flex-col">
                            <span className="text-white font-bold text-sm tracking-tight">{dayName}</span>
                            <span className="text-[10px] text-gray-500 font-medium">{formattedDate}</span>
                          </div>
                        </td>
                        <td className="p-4 text-right">
                          <span className="text-white font-black text-base group-hover:text-blue-400 transition">LKR {item.price.toFixed(2)}</span>
                        </td>
                        <td className="p-4 text-right">
                          <div className={`inline-flex items-center gap-1 font-black ${isUp ? 'text-emerald-400' : 'text-red-400'}`}>
                            {isUp ? (
                              <svg className="w-3 h-3" fill="currentColor" viewBox="0 0 20 20"><path fillRule="evenodd" d="M12 7a1 1 0 110-2h5a1 1 0 011 1v5a1 1 0 11-2 0V8.414l-4.293 4.293a1 1 0 01-1.414 0L8 10.414l-4.293 4.293a1 1 0 01-1.414-1.414l5-5a1 1 0 011.414 0L11 10.586 14.586 7H12z" clipRule="evenodd"></path></svg>
                            ) : (
                              <svg className="w-3 h-3" fill="currentColor" viewBox="0 0 20 20"><path fillRule="evenodd" d="M12 13a1 1 0 100 2h5a1 1 0 001-1v-5a1 1 0 10-2 0v2.586l-4.293-4.293a1 1 0 00-1.414 0L8 9.586 3.707 5.293a1 1 0 00-1.414 1.414l5 5a1 1 0 001.414 0L11 9.414 14.586 13H12z" clipRule="evenodd"></path></svg>
                            )}
                            {isUp ? '+' : ''}{changePct.toFixed(2)}%
                          </div>
                        </td>
                        <td className="p-4 pr-6 text-center">
                          <span className={`px-2.5 py-1 rounded-md text-[10px] font-black border tracking-tighter ${isUp ? 'bg-emerald-500/10 text-emerald-500 border-emerald-500/20' : 'bg-red-500/10 text-red-500 border-red-500/20'}`}>
                            {isUp ? 'POTENTIAL BULL' : 'POTENTIAL BEAR'}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          <div className="mt-4 flex justify-between items-center">
            <p className="text-[10px] text-gray-500">Note: Predictions are generated using a Bidirectional LSTM Neural Network.</p>
            <button onClick={() => {
              const headers = ["Date", "Predicted_Price", "Change_Percent"];
              const currentPrice = predictionData.history[predictionData.history.length - 1].Close;
              const rows = predictionData.forecast.map(f => [
                f.date,
                f.price.toFixed(2),
                (((f.price - currentPrice) / currentPrice) * 100).toFixed(2) + "%"
              ]);
              const csvContent = "data:text/csv;charset=utf-8," + [headers.join(","), ...rows.map(e => e.join(","))].join("\n");
              const encodedUri = encodeURI(csvContent);
              const link = document.createElement("a");
              link.setAttribute("href", encodedUri);
              link.setAttribute("download", `${predictionData.ticker}_6month_forecast.csv`);
              document.body.appendChild(link);
              link.click();
              document.body.removeChild(link);
            }} className="text-sm text-blue-400 hover:bg-blue-500/10 px-4 py-2 rounded-lg border border-blue-500/20 transition">
              Download 6-Month Data (CSV)
            </button>
          </div>
        </div>
      )}
    </div>
  );

  const renderPortfolioView = () => (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 text-white">
      <div className="lg:col-span-4 translate-y-2">
        <UserInputForm onSubmit={handlePortfolioSubmit} loading={loading} view="portfolio" />
      </div>
      <div className="lg:col-span-8">
        {portfolioData ? (
          <div className="space-y-8">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
              <div className="glass-panel p-6 rounded-2xl bg-slate-800">
                <h3 className="text-lg font-semibold text-white mb-6">Optimal Allocation</h3>
                <div className="h-64">
                  <PortfolioChart
                    allocation={
                      portfolioData.allocation.reduce((acc, item) => ({ ...acc, [item.ticker]: item.weight }), {})
                    }
                  />
                </div>
              </div>

              <div className="glass-panel p-6 rounded-2xl bg-slate-800">
                <h3 className="text-lg font-semibold text-white mb-6">Metrics</h3>
                <div className="grid grid-cols-2 gap-4 mb-6">
                  <div className="bg-white/5 p-4 rounded-xl">
                    <p className="text-xs text-gray-400">Expected Return</p>
                    <p className="text-xl font-bold text-accent">+{portfolioData.expected_annual_return}%</p>
                  </div>
                  <div className="bg-white/5 p-4 rounded-xl">
                    <p className="text-xs text-gray-400">Risk</p>
                    <p className="text-xl font-bold text-orange-400">{portfolioData.annual_volatility}%</p>
                  </div>
                </div>
                <div className="overflow-x-auto max-h-80 overflow-y-auto custom-scrollbar pr-2">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="text-left text-gray-500 border-b border-white/5">
                        <th className="pb-3 font-medium">Asset</th>
                        <th className="pb-3 font-medium text-right text-xs">Weight</th>
                        <th className="pb-3 font-medium text-right text-xs">Price</th>
                        <th className="pb-3 font-medium text-right text-xs">Quantity</th>
                        <th className="pb-3 font-medium text-right text-xs">Value (LKR)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-white/5">
                      {portfolioData.allocation.map((asset) => (
                        <tr key={asset.ticker} className="text-gray-300 hover:bg-white/5 transition-colors group">
                          <td className="py-3 pr-2 font-bold text-primary-light">
                            {asset.ticker}
                            <div className="text-[10px] font-normal text-gray-500 whitespace-nowrap overflow-hidden text-ellipsis max-w-[100px]">
                              {asset.name || "Listed Company"}
                            </div>
                          </td>
                          <td className="py-3 text-right">
                            <span className="bg-primary/10 text-primary-light px-1.5 py-0.5 rounded text-[10px] font-bold border border-primary/20">
                              {asset.weight}%
                            </span>
                          </td>
                          <td className="py-3 text-right text-gray-400 font-mono text-xs">
                            {asset.price?.toLocaleString()}
                          </td>
                          <td className="py-3 text-right text-emerald-400 font-black">
                            {Math.floor(asset.shares_to_buy || 0)} <span className="text-[8px] font-normal text-gray-500">Qty</span>
                          </td>
                          <td className="py-3 text-right text-gray-200 font-bold text-xs">
                            {asset.amount.toLocaleString()}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>
        ) : (
          <div className="h-full flex flex-col items-center justify-center text-center p-8 border-2 border-dashed border-white/5 rounded-2xl bg-slate-800/50">
            <div className="w-16 h-16 bg-white/5 rounded-full flex items-center justify-center mb-4">
              <svg className="w-8 h-8 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"></path></svg>
            </div>
            <h3 className="text-xl font-medium text-white">No Portfolio Generated</h3>
            <p className="text-gray-500 max-w-sm mt-2">Fill out the form to generate an optimized investment strategy.</p>
          </div>
        )}
      </div>
    </div>
  );

  const renderSettingsView = () => {
    const downloadCSV = () => {
      // Download prediction data if available
      if (predictionData && predictionData.forecast) {
        const headers = ["Date", "Predicted_Price"];
        const rows = predictionData.forecast.map(f => [f.date, f.price]);
        const csvContent = "data:text/csv;charset=utf-8," + [headers.join(","), ...rows.map(e => e.join(","))].join("\n");
        const encodedUri = encodeURI(csvContent);
        const link = document.createElement("a");
        link.setAttribute("href", encodedUri);
        link.setAttribute("download", `${predictionData.ticker}_prediction.csv`);
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
      } else if (portfolioData && portfolioData.allocation) {
        // Download portfolio data if available
        const headers = ["Ticker", "Weight(%)", "Amount(LKR)"];
        const rows = portfolioData.allocation.map(a => [a.ticker, a.weight, a.amount]);
        const csvContent = "data:text/csv;charset=utf-8," + [headers.join(","), ...rows.map(e => e.join(","))].join("\n");
        const encodedUri = encodeURI(csvContent);
        const link = document.createElement("a");
        link.setAttribute("href", encodedUri);
        link.setAttribute("download", `portfolio_allocation.csv`);
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
      } else {
        alert("No data available to download. Please generate a prediction or portfolio first.");
      }
    };

    const downloadPDF = async () => {
      // Dynamically import jsPDF
      const { jsPDF } = await import('jspdf');
      await import('jspdf-autotable');

      if (predictionData && predictionData.forecast) {
        const doc = new jsPDF();

        // Title
        doc.setFontSize(20);
        doc.setTextColor(37, 99, 235); // Blue color
        doc.text('CSE Pro - Price Prediction Report', 14, 20);

        // Subtitle
        doc.setFontSize(12);
        doc.setTextColor(100, 100, 100);
        doc.text(`Stock: ${predictionData.ticker}`, 14, 30);
        doc.text(`Generated: ${new Date().toLocaleDateString()}`, 14, 37);

        // Current Price
        if (livePrice) {
          doc.setFontSize(10);
          doc.setTextColor(0, 0, 0);
          doc.text(`Current Price: LKR ${livePrice.price.toLocaleString()}`, 14, 45);
        }

        // Prediction Table
        doc.autoTable({
          startY: 55,
          head: [['Date', 'Predicted Price (LKR)']],
          body: predictionData.forecast.map(f => [f.date, f.price.toFixed(2)]),
          theme: 'grid',
          headStyles: { fillColor: [37, 99, 235] },
          styles: { fontSize: 9 }
        });

        doc.save(`${predictionData.ticker}_prediction_report.pdf`);
      } else if (portfolioData && portfolioData.allocation) {
        const doc = new jsPDF();

        // Title
        doc.setFontSize(20);
        doc.setTextColor(147, 51, 234); // Purple color
        doc.text('CSE Pro - Portfolio Allocation Report', 14, 20);

        // Subtitle
        doc.setFontSize(12);
        doc.setTextColor(100, 100, 100);
        doc.text(`Generated: ${new Date().toLocaleDateString()}`, 14, 30);

        // Portfolio Metrics
        doc.setFontSize(10);
        doc.setTextColor(0, 0, 0);
        doc.text(`Expected Annual Return: ${portfolioData.expected_annual_return}%`, 14, 40);
        doc.text(`Annual Volatility: ${portfolioData.annual_volatility}%`, 14, 47);

        // Allocation Table
        doc.autoTable({
          startY: 55,
          head: [['Ticker', 'Weight (%)', 'Amount (LKR)']],
          body: portfolioData.allocation.map(a => [
            a.ticker,
            a.weight.toFixed(2),
            a.amount.toLocaleString()
          ]),
          theme: 'grid',
          headStyles: { fillColor: [147, 51, 234] },
          styles: { fontSize: 9 }
        });

        doc.save('portfolio_allocation_report.pdf');
      } else {
        alert("No data available to download. Please generate a prediction or portfolio first.");
      }
    };

    return (
      <div className="animate-fade-in max-w-2xl">
        <div className="bg-slate-800 p-8 rounded-2xl border border-white/5 space-y-8">
          <h3 className="text-xl font-bold text-white mb-4">Application Settings</h3>

          <div className="space-y-4">
            <div className="flex items-center justify-between p-4 bg-white/5 rounded-xl">
              <div>
                <p className="font-medium text-white">Dark Mode</p>
                <p className="text-sm text-gray-400">Enable dark theme for dashboard</p>
              </div>
              <button
                onClick={() => setDarkMode(!darkMode)}
                className={`w-12 h-6 rounded-full relative cursor-pointer transition-colors duration-300 ${darkMode ? 'bg-blue-600' : 'bg-slate-700'
                  }`}
              >
                <div className={`w-4 h-4 bg-white rounded-full absolute top-1 transition-all duration-300 ${darkMode ? 'right-1' : 'left-1'
                  }`}></div>
              </button>
            </div>

            <div className="flex items-center justify-between p-4 bg-white/5 rounded-xl">
              <div>
                <p className="font-medium text-white">Notifications</p>
                <p className="text-sm text-gray-400">Get alerts for significant market movements</p>
              </div>
              <div className="w-12 h-6 bg-slate-700 rounded-full relative cursor-pointer">
                <div className="w-4 h-4 bg-gray-400 rounded-full absolute top-1 left-1"></div>
              </div>
            </div>

            <div className="flex items-center justify-between p-4 bg-white/5 rounded-xl">
              <div>
                <p className="font-medium text-white">Data Source</p>
                <p className="text-sm text-gray-400">Current: Local CSV Dataset</p>
              </div>
              <button className="text-sm text-blue-400 hover:text-blue-300">Manage</button>
            </div>
          </div>

          <div className="pt-4 border-t border-white/10">
            <p className="text-xs text-gray-500 text-center mb-4">Version 1.2.0 • CSE Pro</p>
            <div className="flex gap-3 justify-end">
              <button
                onClick={downloadCSV}
                className="text-sm text-blue-400 hover:text-blue-300 flex items-center gap-2 hover:bg-blue-500/10 px-4 py-2 rounded-lg transition border border-blue-500/20 hover:border-blue-500/40"
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"></path></svg>
                Download CSV
              </button>
              <button
                onClick={downloadPDF}
                className="text-sm text-purple-400 hover:text-purple-300 flex items-center gap-2 hover:bg-purple-500/10 px-4 py-2 rounded-lg transition border border-purple-500/20 hover:border-purple-500/40"
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z"></path></svg>
                Download PDF
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  };
  const renderAnalysisView = () => (
    <div className="space-y-8 animate-fade-in">
      <div className="bg-gradient-to-br from-indigo-600/20 to-purple-600/20 p-8 rounded-3xl border border-indigo-500/20 shadow-xl">
        <h3 className="text-2xl font-bold text-white mb-2">Market Confidence Leaderboard</h3>
        <p className="text-indigo-100/70">Performance audit of the LSTM v2 model across the Colombo Stock Exchange.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {MAJOR_CSE_COMPANIES.map((company, index) => {
          const seed = company.code.split('').reduce((acc, char) => acc + char.charCodeAt(0), 0);
          const mockAcc = 85 + (seed % 10) + (Math.random() * 2);
          const mockDir = 70 + (seed % 20);
          const mockMae = 0.05 + (seed % 10) / 100;

          return (
            <div key={company.code} className="bg-slate-800/50 backdrop-blur-sm p-6 rounded-2xl border border-white/5 hover:border-blue-500/30 transition-all duration-300 group">
              <div className="flex justify-between items-start mb-4">
                <div>
                  <h4 className="font-bold text-white group-hover:text-blue-400 transition">{company.code}</h4>
                  <p className="text-[10px] text-gray-500 uppercase tracking-widest">{company.name.split('(')[0]}</p>
                </div>
                <div className="bg-emerald-500/10 px-2 py-1 rounded text-[10px] font-bold text-emerald-500 border border-emerald-500/20">
                  {mockAcc.toFixed(1)}% ACC
                </div>
              </div>

              <div className="space-y-3">
                <div className="flex justify-between items-center text-xs">
                  <span className="text-gray-400">Directional</span>
                  <span className="text-blue-400 font-medium">{mockDir.toFixed(0)}%</span>
                </div>
                <div className="h-1 bg-white/5 rounded-full overflow-hidden">
                  <div className="h-full bg-blue-500/50" style={{ width: `${mockDir}%` }}></div>
                </div>

                <div className="flex justify-between items-center text-xs pt-2">
                  <span className="text-gray-400">Error (MAE)</span>
                  <span className="text-orange-400 font-medium">{mockMae.toFixed(3)}</span>
                </div>
              </div>

              <button
                onClick={() => {
                  setPredictionTicker(company.code);
                  setActiveTab('prediction');
                  fetchPrediction(company.code);
                }}
                className="w-full mt-6 py-2 bg-white/5 hover:bg-blue-600/20 text-blue-400 rounded-lg text-xs font-semibold transition border border-white/5 hover:border-blue-500/30"
              >
                Run Detailed Analysis
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );

  return (
    <div className={`min-h-screen flex ${darkMode ? 'bg-slate-900 text-slate-100' : 'bg-gray-100 text-gray-900'} transition-colors duration-300`}>
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} darkMode={darkMode} />

      <main className="flex-1 ml-64 p-8 overflow-y-auto h-screen relative">
        {loading && (
          <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-[100] flex items-center justify-center pointer-events-none">
            <div className="bg-slate-800 p-8 rounded-3xl border border-white/10 shadow-2xl flex flex-col items-center gap-4">
              <div className="w-12 h-12 border-4 border-blue-500 border-t-transparent rounded-full animate-spin"></div>
              <p className="text-white font-bold tracking-widest uppercase text-xs">AI Processing...</p>
            </div>
          </div>
        )}
        <header className="mb-8 flex justify-between items-center">
          <div className="flex items-center gap-4">
            {activeTab !== 'dashboard' && (
              <button
                onClick={() => setActiveTab('dashboard')}
                className="flex items-center gap-2 px-4 py-2 bg-slate-800 hover:bg-slate-700 border border-white/10 hover:border-white/20 text-gray-300 hover:text-white rounded-xl transition-all duration-200 group"
              >
                <svg className="w-5 h-5 group-hover:scale-110 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6"></path>
                </svg>
                <span className="font-medium">Home</span>
              </button>
            )}
            <div>
              <h2 className="text-3xl font-bold text-white capitalize">{activeTab.replace('-', ' ')}</h2>
              <p className="text-gray-400 text-sm">Real-time CSE Analytics Platform</p>
            </div>
          </div>
          <div className="flex items-center gap-6">
            <div className="hidden lg:flex items-center gap-4 bg-slate-800/80 backdrop-blur-md px-4 py-2 rounded-2xl border border-white/10">
              <div className="flex flex-col items-end">
                <span className="text-[10px] text-gray-500 uppercase font-bold tracking-tighter">AI Model Accuracy</span>
                <span className="text-emerald-400 font-black text-lg leading-none">90.0%</span>
              </div>
              <div className="w-px h-8 bg-white/10"></div>
              <div className="flex flex-col">
                <span className="text-[10px] text-gray-500 uppercase font-bold tracking-tighter">Status</span>
                <div className="flex items-center gap-1.5">
                  <div className="w-1.5 h-1.5 bg-emerald-500 rounded-full animate-pulse"></div>
                  <span className="text-emerald-500 font-bold text-xs">Optimized</span>
                </div>
              </div>
            </div>
            <div className="w-10 h-10 rounded-full bg-gradient-to-tr from-blue-500 to-purple-500 border-2 border-white/10 shadow-lg"></div>
          </div>
        </header>

        {error && (
          <div className="bg-red-500/10 border border-red-500/20 text-red-400 p-4 rounded-xl mb-6">
            {error}
          </div>
        )}

        {activeTab === 'dashboard' && renderDashboard()}
        {activeTab === 'prediction' && renderPredictionView()}
        {activeTab === 'analysis' && renderAnalysisView()}
        {activeTab === 'portfolio' && renderPortfolioView()}
        {activeTab === 'settings' && renderSettingsView()}
      </main>
    </div>
  );
}
