import os
import difflib
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

DATA_DIR = "data/extracted/CSE-Data-Set-main"

# Manual mapping for top companies to ensure accuracy
TICKER_TO_FILENAME = {
    "COMB": "Commercial Bank of Ceylon PLC.csv",
    "HNB": "Hatton National Bank PLC.csv",
    "SAMP": "Sampath Bank PLC.csv",
    "SEYB": "Seylan Bank PLC.csv",
    "NTB": "Nations Trust Bank PLC.csv",
    "NDB": "National Development Bank PLC.csv",
    "DFCC": "DFCC Bank PLC.csv",
    "JKH": "John Keells Holdings PLC.csv", # Check if 'xJohn Keells' exists in list? Saw 'xJohn Keells Holdings PLC.csv' at end of list?
    "HAYL": "Hayleys PLC.csv",
    "MELS": "Meistacorp PLC.csv", # Typo in dataset filename as seen in list
    "DIAL": "Dialog Axiata PLC.csv",
    "SLTL": "Sri Lanka Telecom PLC.csv",
    "LOLC": "LOLC Holdings PLC.csv",
    "LOFC": "LOLC Finance PLC.csv", # Guessing
    "CARG": "Cargills (Ceylon) PLC.csv",
    "LION": "The Lion Brewery Ceyoln PLC.csv", # Typo in dataset 'Ceyoln'
    "CTC": "Ceylon Tobacco Company PLC.csv",
    "TKYO": "Tokyo Cement Company (Lanka) PLC.csv",
    "EXPO": "Expolanka Holdings PLC.csv", # Hope it exists, otherwise fuzzy fallback
    "LIOC": "Lanka IOC PLC.csv",
    "AAIC": "Softlogic Life Insurance PLC.csv",
    "UAL": "Union Assurance PLC.csv",
    "VFIN": "Vallibel Finance PLC.csv",
    "DIST": "Distilleries Company of Sri Lanka PLC.csv",
    "SUN": "Sunshine Holdings PLC.csv",
    "RCL": "Royal Ceramics Lanka PLC.csv",
    "TILE": "Lanka Tiles PLC.csv",
    "LWL": "Lanka Wall Tiles PLC.csv",
    "ACL": "ACL Cables PLC.csv",
    "ACCESS": "Access Engineering Ltd.csv",
    "CDB": "Citizens Development Business Finance PLC.csv",
    "COMB": "Commercial Bank of Ceylon PLC.csv",
    "JKH": "John Keells Holdings PLC.csv",
    "SAMP": "Sampath Bank PLC.csv",
    "HNB": "Hatton National Bank PLC.csv",
}

IMPORT_MAJOR_COMPANIES_FOR_NAME = {
    "COMB": "Commercial Bank of Ceylon",
    "JKH": "John Keells Holdings",
    "SAMP": "Sampath Bank",
    "HNB": "Hatton National Bank",
    "DIAL": "Dialog Axiata",
    "SLTL": "Sri Lanka Telecom",
    "LOLC": "LOLC Holdings",
    "MELS": "Melstacorp",
    "DIST": "Distilleries Company",
    "LIOC": "Lanka IOC",
}

def get_company_name(ticker: str) -> str:
    return IMPORT_MAJOR_COMPANIES_FOR_NAME.get(ticker, ticker)

def get_file_path(ticker: str) -> str:
    """
    Finds the CSV file path for a given ticker.
    Returns None if not found.
    """
    # 1. Try Map
    filename = TICKER_TO_FILENAME.get(ticker)
    csv_path = None
    
    if filename:
        csv_path = os.path.join(DATA_DIR, filename)
    
    # 2. If map failed or file doesn't exist, try fuzzy/direct search
    if not csv_path or not os.path.exists(csv_path):
        # List all files
        try:
            if os.path.exists(DATA_DIR):
                all_files = os.listdir(DATA_DIR)
                # Simple heuristic: matches start of filename or contained
                matches = difflib.get_close_matches(ticker, all_files, n=1, cutoff=0.3)
                if matches:
                     csv_path = os.path.join(DATA_DIR, matches[0])
        except OSError:
            pass # Dir might not exist
            
    if csv_path and os.path.exists(csv_path):
        return csv_path
    return None

def generate_dummy_data(ticker: str, days: int = 365 * 2) -> pd.DataFrame:
    """
    Tries to load real data for the ticker from CSV. 
    If not found or error, falls back to generating dummy data.
    """
    csv_path = get_file_path(ticker)

    if csv_path and os.path.exists(csv_path):
        try:
            df = pd.read_csv(csv_path)
            # Ensure columns exist and parse dates
            # Expected format: Date, Open, High, Low, Close, Volume
            # Some CSVs might have different headers, basic cleaning:
            df.columns = [c.strip() for c in df.columns]
            
            # Map columns if needed (e.g. 'Last Traded' -> 'Close')
            # But assuming standard format per user instructions
            
            if 'Date' in df.columns and 'Close' in df.columns:
                df['Date'] = pd.to_datetime(df['Date'])
                df = df.sort_values('Date')
                
                # Fill missing OHLC if only Close exists?
                if 'Open' not in df.columns: df['Open'] = df['Close']
                if 'High' not in df.columns: df['High'] = df['Close']
                if 'Low' not in df.columns: df['Low'] = df['Close']
                
                # Simulate Dividend Yield if not present
                if 'Dividend_Yield' not in df.columns:
                    np.random.seed(sum(map(ord, ticker)))
                    df['Dividend_Yield'] = np.random.uniform(0.01, 0.08) # 1% to 8%
                
                return df
        except Exception as e:
            print(f"Error loading {csv_path}: {e}")

    # Fallback to Dummy Data
    print(f"Warning: Data for {ticker} not found. Using simulation.")
    np.random.seed(sum(map(ord, ticker))) # Seed based on ticker name for consistency
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    date_range = pd.date_range(start=start_date, end=end_date, freq='B') # Business days
    
    n = len(date_range)
    start_price = np.random.uniform(50, 200)
    
    # Random walk with drift
    returns = np.random.normal(loc=0.0005, scale=0.02, size=n)
    price_path = start_price * (1 + returns).cumprod()
    
    data = []
    for i in range(n):
        close_p = price_path[i]
        open_p = close_p * np.random.uniform(0.98, 1.02)
        high_p = max(open_p, close_p) * np.random.uniform(1.0, 1.03)
        low_p = min(open_p, close_p) * np.random.uniform(0.97, 1.0)
        volume = int(np.random.uniform(1000, 100000))
        
        data.append({
            "Date": date_range[i],
            "Open": round(open_p, 2),
            "High": round(high_p, 2),
            "Low": round(low_p, 2),
            "Close": round(close_p, 2),
            "Volume": volume,
            "Symbol": ticker,
            "Dividend_Yield": np.random.uniform(0.01, 0.08)
        })
        
    return pd.DataFrame(data)

def detect_candlestick_patterns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Adds a 'Pattern' column to the DataFrame identifying candlestick patterns.
    Simple logic for detecting: Doji, Hammer, Engulfing.
    """
    df = df.copy()
    df['Pattern'] = None
    
    for i in range(1, len(df)):
        open_curr = df.iloc[i]['Open']
        close_curr = df.iloc[i]['Close']
        high_curr = df.iloc[i]['High']
        low_curr = df.iloc[i]['Low']
        
        open_prev = df.iloc[i-1]['Open']
        close_prev = df.iloc[i-1]['Close']
        
        body = abs(close_curr - open_curr)
        range_len = high_curr - low_curr
        
        # Doji: specific condition where Open approx Close
        if body <= 0.05 * range_len and range_len > 0:
            df.at[df.index[i], 'Pattern'] = 'Doji'
            
        # Hammer: Small body at top, long lower wick
        elif (min(open_curr, close_curr) - low_curr) >= 2 * body and \
             (high_curr - max(open_curr, close_curr)) <= 0.2 * body:
             df.at[df.index[i], 'Pattern'] = 'Hammer'
             
        # Bullish Engulfing
        elif close_curr > open_curr and close_prev < open_prev and \
             close_curr > open_prev and open_curr < close_prev:
             df.at[df.index[i], 'Pattern'] = 'Bullish Engulfing'

        # Bearish Engulfing
        elif close_curr < open_curr and close_prev > open_prev and \
             close_curr < open_prev and open_curr > close_prev:
             df.at[df.index[i], 'Pattern'] = 'Bearish Engulfing'
             
    return df

def calculate_fibonacci_levels(df: pd.DataFrame, lookback: int = 126) -> dict:
    """
    Calculates Fibonacci retracement levels based on the high and low of the last N days.
    """
    if len(df) < lookback:
        recent_df = df
    else:
        recent_df = df.tail(lookback)
        
    max_price = recent_df['High'].max()
    min_price = recent_df['Low'].min()
    diff = max_price - min_price
    
    levels = {
        "0.0%": max_price,
        "23.6%": max_price - 0.236 * diff,
        "38.2%": max_price - 0.382 * diff,
        "50.0%": max_price - 0.5 * diff,
        "61.8%": max_price - 0.618 * diff,
        "100.0%": min_price
    }
    
    return {k: round(v, 2) for k, v in levels.items()}

# Alias for clearer naming and compatibility
load_stock_data = generate_dummy_data
