import yfinance as yf

tickers = ["JKH.CM", "COMB.CM", "SAMP.CM"]
print(f"Testing tickers: {tickers}")

for ticker in tickers:
    try:
        data = yf.Ticker(ticker)
        hist = data.history(period="1d")
        if not hist.empty:
            print(f"SUCCESS: Found data for {ticker}")
            print(hist)
        else:
            print(f"FAILED: No data for {ticker}")
    except Exception as e:
        print(f"ERROR: {e}")
