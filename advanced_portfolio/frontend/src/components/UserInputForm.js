"use client";
import { useState, useMemo } from 'react';
import { MAJOR_CSE_COMPANIES } from '../constants';

export default function UserInputForm({ onSubmit, loading, view = "prediction" }) {
    const [formData, setFormData] = useState({
        ticker: "COMB",
        tickers: ["COMB", "JKH", "SAMP", "HNB", "LOLC", "HAYL", "MELS", "DIST"], // Top 8 for balanced speed/diversity
        investmentDetails: 100000,
        risk: "medium",
        horizon: "1 Year",
        model_type: "gru"
    });

    const [searchTerm, setSearchTerm] = useState("");
    const [showDropdown, setShowDropdown] = useState(false);

    // Filter companies based on search
    const filteredCompanies = useMemo(() => {
        if (!searchTerm) return MAJOR_CSE_COMPANIES;
        const lowerSearch = searchTerm.toLowerCase();
        return MAJOR_CSE_COMPANIES.filter(c =>
            c.code.toLowerCase().includes(lowerSearch) ||
            c.name.toLowerCase().includes(lowerSearch)
        );
    }, [searchTerm]);

    const handleChange = (e) => {
        const { name, value } = e.target;
        setFormData(prev => ({ ...prev, [name]: value }));
    };

    const toggleTicker = (code) => {
        setFormData(prev => {
            const isSelected = prev.tickers.includes(code);
            const newTickers = isSelected
                ? prev.tickers.filter(t => t !== code)
                : [...prev.tickers, code];
            return { ...prev, tickers: newTickers };
        });
    };

    const handleSelectAll = () => {
        setFormData(prev => ({ ...prev, tickers: MAJOR_CSE_COMPANIES.map(c => c.code) }));
    };

    const handleDeselectAll = () => {
        setFormData(prev => ({ ...prev, tickers: [] }));
    };

    const handleSubmit = (e) => {
        e.preventDefault();
        onSubmit(formData);
    };

    return (
        <form onSubmit={handleSubmit} className="glass-panel p-6 rounded-2xl space-y-6">
            <h2 className="text-xl font-bold text-white mb-4 border-b border-white/10 pb-2">
                {view === "prediction" ? "Prediction Parameters" : "Investment Strategy"}
            </h2>

            {/* Stock Selection - Logic depends on view */}
            {view === "prediction" && (
                <div className="space-y-2">
                    <label className="text-sm text-gray-400">
                        Select Stock (CSE)
                        <span className="ml-2 text-xs bg-blue-500/20 text-blue-400 px-2 py-0.5 rounded">
                            {MAJOR_CSE_COMPANIES.length} available
                        </span>
                    </label>
                    <div className="relative">
                        <input
                            type="text"
                            placeholder="Search company or code..."
                            value={searchTerm}
                            onChange={(e) => {
                                setSearchTerm(e.target.value);
                                setShowDropdown(true);
                            }}
                            onFocus={() => setShowDropdown(true)}
                            className="w-full input-glass p-3 rounded-lg text-sm"
                        />
                        {showDropdown && (
                            <div className="absolute z-50 w-full mt-1 max-h-60 overflow-y-auto bg-slate-900 border border-white/10 rounded-lg shadow-2xl custom-scrollbar">
                                {filteredCompanies.length > 0 ? (
                                    filteredCompanies.map(stock => (
                                        <div
                                            key={stock.code}
                                            onClick={() => {
                                                setFormData(prev => ({ ...prev, ticker: stock.code }));
                                                setSearchTerm(stock.name);
                                                setShowDropdown(false);
                                            }}
                                            className="p-3 hover:bg-primary/20 cursor-pointer text-sm text-gray-300 border-b border-white/5 last:border-0"
                                        >
                                            <span className="font-bold text-primary-light mr-2">{stock.code}</span>
                                            {stock.name}
                                        </div>
                                    ))
                                ) : (
                                    <div className="p-3 text-sm text-gray-500">No results found</div>
                                )}
                            </div>
                        )}
                    </div>
                </div>
            )}

            {/* Investment Amount */}
            <div className="space-y-2">
                <label className="text-sm text-gray-400 flex justify-between">
                    <span>Investment Amount</span>
                    <span className="text-primary-light font-bold">Rs. {Number(formData.investmentDetails).toLocaleString()}</span>
                </label>
                <div className="flex gap-4 items-center">
                    <input
                        type="range"
                        name="investmentDetails"
                        min="10000"
                        max="10000000"
                        step="10000"
                        value={formData.investmentDetails}
                        onChange={handleChange}
                        className="flex-1 h-2 bg-slate-700 rounded-lg appearance-none cursor-pointer accent-primary"
                    />
                </div>
                <div className="relative">
                    <span className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500 text-xs">Rs.</span>
                    <input
                        type="number"
                        name="investmentDetails"
                        value={formData.investmentDetails}
                        onChange={handleChange}
                        className="w-full input-glass p-2 pl-10 rounded text-sm font-bold text-white shadow-inner"
                    />
                </div>
            </div>

            {/* Risk Tolerance */}
            <div className="space-y-2">
                <label className="text-sm text-gray-400">Risk Profile</label>
                <div className="grid grid-cols-3 gap-2">
                    {['low', 'medium', 'high'].map((level) => (
                        <button
                            key={level}
                            type="button"
                            onClick={() => setFormData(prev => ({ ...prev, risk: level }))}
                            className={`p-2.5 rounded-xl text-xs font-bold capitalize transition-all duration-300 border ${formData.risk === level
                                ? 'bg-primary border-primary text-white shadow-[0_0_15px_rgba(59,130,246,0.5)] scale-105'
                                : 'bg-white/5 border-white/5 text-gray-500 hover:border-white/20 hover:text-gray-300'
                                }`}
                        >
                            {level === 'low' ? '🛡️ Low' : level === 'medium' ? '⚖️ Medium' : '🚀 High'}
                        </button>
                    ))}
                </div>
            </div>

            {/* Investment Horizon */}
            <div className="space-y-2">
                <label className="text-sm text-gray-400 flex items-center gap-2">
                    <span>Target Horizon</span>
                    <span className="text-[10px] text-primary bg-primary/10 px-1.5 py-0.5 rounded italic">AI Optimized</span>
                </label>
                <select
                    name="horizon"
                    value={formData.horizon}
                    onChange={handleChange}
                    className="w-full input-glass p-3 rounded-lg text-sm bg-slate-900 border border-white/5 focus:border-primary transition-all outline-none"
                >
                    <option value="6 Months" className="bg-slate-900">⚡ Short Term (6 Months)</option>
                    <option value="1 Year" className="bg-slate-900">📅 Mid Term (1 Year)</option>
                    <option value="3 Years" className="bg-slate-900">🏗️ Strategic (3 Years)</option>
                    <option value="5 Years" className="bg-slate-900">💎 Legacy (5 Years)</option>
                </select>
            </div>

            {/* Model Selection - Enforced GRU */}
            <div className="space-y-2">
                <label className="text-sm text-gray-400">AI Model Architecture</label>
                <div className="p-3 rounded-xl bg-indigo-600/20 border border-indigo-500/30 text-indigo-400 text-xs font-black uppercase flex items-center gap-2">
                    <span className="w-2 h-2 bg-indigo-500 rounded-full animate-pulse"></span>
                    ⚡ GRU Engine Active (High-Precision)
                </div>
            </div>

            {/* Submit Button */}
            <button
                type="submit"
                disabled={loading || (view === "portfolio" && formData.tickers.length === 0)}
                className="w-full relative group overflow-hidden bg-white text-slate-900 font-black py-4 rounded-xl shadow-[0_10px_30px_rgba(255,255,255,0.1)] hover:shadow-[0_10px_40px_rgba(59,130,246,0.3)] transition-all duration-500 disabled:opacity-30 disabled:cursor-not-allowed transform hover:-translate-y-1 active:translate-y-0"
            >
                <div className="absolute inset-0 bg-gradient-to-r from-primary to-blue-400 opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
                <span className="relative z-10 flex items-center justify-center gap-2 group-hover:text-white transition-colors">
                    {loading ? (
                        <>
                            <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
                                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                            </svg>
                            {view === "prediction" ? "Processing AI..." : "AI Multi-Asset Analysis (~60s)..."}
                        </>
                    ) : (
                        <>
                            {view === "prediction" ? "Run Prediction Engine" : "Generate Portfolio Strategy"}
                            <svg className="w-5 h-5 group-hover:translate-x-1 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 7l5 5m0 0l-5 5m5-5H6"></path></svg>
                        </>
                    )}
                </span>
            </button>
        </form>
    );
}
