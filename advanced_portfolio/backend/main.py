from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Optional
import numpy as np
from datetime import datetime, timedelta


# Import our modules
from data_loader import generate_dummy_data, detect_candlestick_patterns, calculate_fibonacci_levels, load_stock_data
from model_utils import predict_future_price
from portfolio import PortfolioOptimizer
from live_price import get_live_price

app = FastAPI(title="CSE Portfolio AI API")

# CORS Setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow all for dev; restrict in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Pydantic Models ---
class PredictionRequest(BaseModel):
    ticker: str
    model_type: str = "gru"
    
    class Config:
        extra = "allow"

class PortfolioRequest(BaseModel):
    investment_amount: float = 100000.0
    risk_tolerance: str = "medium"
    time_horizon: str = "1 Year"
    tickers: List[str] = ["COMB", "JKH", "SAMP", "HNB"]
    model_type: str = "gru"
    use_ai_returns: bool = True

    class Config:
        extra = "allow"

# --- Endpoints ---

@app.get("/")
def read_root():
    return {"message": "CSE Portfolio AI Backend Running"}

@app.post("/predict-price")
def predict_endpoint(req: PredictionRequest):
    try:
        print(f"--- Prediction Request: {req.ticker} ---")
        # 1. Get Data (Dummy for now)
        df = generate_dummy_data(req.ticker)
        print(f"Data loaded: {len(df)} rows")
        
        # 2. Detect Patterns
        df = detect_candlestick_patterns(df)
        
        # 3. Calculate Fibonacci
        fib_levels = calculate_fibonacci_levels(df)
        
        # 4. Predict 6 Months
        print(f"Starting {req.model_type} prediction for {req.ticker} (3 epochs)...")
        prediction_result = predict_future_price(df, days_to_predict=126, model_type=req.model_type, epochs=3)
        future_prices = prediction_result["predictions"]
        metrics = prediction_result["metrics"]
        print(f"Prediction complete. Metrics: {metrics is not None}")
        
        # Format for frontend
        historical_data = df.tail(180).to_dict(orient="records") # Last 6 months history
        
        # Generate future dates
        last_date = df.iloc[-1]['Date']
        future_dates = [last_date + timedelta(days=i) for i in range(1, 127)] # approx
        
        forecast = []
        import math
        for i, price in enumerate(future_prices):
            # Ensure native int/float for JSON
            val = price
            if isinstance(val, (np.float32, np.float64)):
                val = float(val)
            forecast.append({
                "date": future_dates[i].strftime("%Y-%m-%d"),
                "price": round(val, 2)
            })

        print(f"Forecast length: {len(forecast)}")
        print(f"History length: {len(historical_data)}")

        return {
            "ticker": req.ticker,
            "current_price": float(df.iloc[-1]['Close']),
            "fibonacci_levels": fib_levels,
            "patterns": df[df['Pattern'].notnull()].tail(10).to_dict(orient="records"), # Last 10 patterns
            "forecast": forecast,
            "history": historical_data,
            "forecast": forecast,
            "history": historical_data,
            "metrics": {k: float(v) if isinstance(v, (np.float32, np.float64)) else v for k, v in metrics.items()} if metrics else None
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/generate-portfolio")
def portfolio_endpoint(request: PortfolioRequest):
    try:
        print(f"--- Portfolio Request: {len(request.tickers)} tickers using {request.model_type} ---")
        expected_returns = {}
        current_prices = {}
        company_names = {}
        dividend_yields = {}
        
        from data_loader import get_company_name
        
        # 1. First Pass: Quick Rank by historical performance
        pre_scores = []
        for t in request.tickers:
            try:
                df = load_stock_data(t)
                if df is not None and not df.empty:
                    # Use last 6 months for quick ranking
                    recent = df.tail(126)
                    rets = recent['Close'].pct_change().dropna()
                    sharpe = rets.mean() / (rets.std() + 1e-9)
                    pre_scores.append((t, sharpe, df))
                else:
                    pre_scores.append((t, -1, None))
            except:
                pre_scores.append((t, -1, None))
        
        # Take top 3 for deep AI analysis (Ultra-fast response)
        pre_scores.sort(key=lambda x: x[1], reverse=True)
        top_candidates = pre_scores[:3]
        
        print(f"Top 3 candidates for AI analysis: {[x[0] for x in top_candidates]}")

        for idx, (t, score, df) in enumerate(top_candidates):
            print(f"--- Processing {t} ({idx+1}/{len(top_candidates)}) (Score: {score:.4f}) ---")
            try:
                # Use cached df from pre_scores if possible
                if df is None:
                    print(f"Loading data for {t}...")
                    df = load_stock_data(t)
                
                if df is None or df.empty:
                    print(f"No data found for {t}, skipping AI estimation.")
                    continue

                # Use CSV price for QUICK growth estimation (avoid yfinance latency here)
                last_close_csv = float(df.iloc[-1]['Close'])
                current_prices[t] = last_close_csv # Temporary, will be updated for top 5
                
                company_names[t] = get_company_name(t)
                dividend_yields[t] = float(df.iloc[-1].get('Dividend_Yield', 0.03))
                
                if request.use_ai_returns:
                    print(f"AI estimating returns for {t} (1 epoch, 30-day forecast)...")
                    # Use 30-day forecast for speed (portfolio only needs return estimate, not full 6-month projection)
                    pred = predict_future_price(df, days_to_predict=30, model_type=request.model_type, epochs=1, include_metrics=False)
                    if pred and pred["predictions"]:
                        future_p = pred["predictions"][-1]
                        growth = (future_p - last_close_csv) / last_close_csv
                        # Annualize the 30-day growth
                        expected_returns[t] = growth * (252 / 30)  # Scale to annual
                        print(f"AI Estimated Annual Return: {expected_returns[t]*100:.2f}%")
                    else:
                        expected_returns[t] = 0.12
                else:
                    daily_ret = df['Close'].pct_change().tail(126).mean()
                    expected_returns[t] = daily_ret * 252
            except Exception as e:
                print(f"Ticker Error {t}: {e}")
                expected_returns[t] = 0.1

        # Final Update: Fetch live prices for candidates to ensure correct Qty
        print("Finalizing live prices for candidates...")
        for t in expected_returns.keys():
            live_info = get_live_price(t)
            if live_info['price'] > 0:
                current_prices[t] = live_info['price']

        optimizer = PortfolioOptimizer()
        result = optimizer.calculate_portfolio(
            expected_returns=expected_returns,
            risk_tolerance=request.risk_tolerance, 
            investment_amount=request.investment_amount,
            current_prices=current_prices,
            company_names=company_names,
            dividend_yields=dividend_yields,
            time_horizon=request.time_horizon
        )
        
        print("Portfolio generation complete!")
        return result
    except Exception as e:
        print(f"Portfolio Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/live-price/{ticker}")
def get_live_price_endpoint(ticker: str):
    try:
        return get_live_price(ticker)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

