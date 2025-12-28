import yfinance as yf
import pandas as pd
from data_loader import load_stock_data, get_file_path

def get_live_price(ticker: str):
    """
    Fetches the latest price for a CSE ticker.
    Tries yfinance first (with .CM suffix).
    Falls back to the latest close price from the local CSV dataset.
    """
    # 1. Try yfinance
    try:
        yf_ticker = f"{ticker}.CM"
        stock = yf.Ticker(yf_ticker)
        # Get fast 1-day history with timeout
        hist = stock.history(period="1d", timeout=5)
        if not hist.empty:
            latest_price = hist['Close'].iloc[-1]
            return {
                "ticker": ticker,
                "price": round(float(latest_price), 2),
                "source": "Live (Yahoo Finance)",
                "date": str(hist.index[-1].date())
            }
    except Exception as e:
        print(f"yfinance failed for {ticker}: {e}")

    # 2. Fallback to CSV
    try:
        # We use the existing load_stock_data to get the dataframe
        df = load_stock_data(ticker)
        if df is not None and not df.empty:
            latest_row = df.iloc[-1]
            latest_price = latest_row['Close']
            latest_date = latest_row['Date']
            return {
                "ticker": ticker,
                "price": round(float(latest_price), 2),
                "source": "Latest Close (CSV)",
                "date": str(latest_date.date()) if hasattr(latest_date, 'date') else str(latest_date)
            }
    except Exception as e:
        print(f"CSV fallback failed for {ticker}: {e}")

    return {
        "ticker": ticker,
        "price": 0.0,
        "source": "Unavailable",
        "date": "N/A"
    }
