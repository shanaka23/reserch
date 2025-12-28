
import sys
import traceback
import pandas as pd
from data_loader import generate_dummy_data, detect_candlestick_patterns, calculate_fibonacci_levels
from model_utils import predict_future_price

def test_prediction(ticker="COMB", model_type="gru"):
    print(f"--- Testing Prediction for {ticker} ---")
    try:
        # 1. Get Data
        print("1. Loading Data...")
        df = generate_dummy_data(ticker)
        print(f"   Data loaded: {len(df)} rows")
        if df.empty:
            print("   ERROR: DataFrame is empty")
            return

        # 2. Detect Patterns
        print("2. Detecting Patterns...")
        df = detect_candlestick_patterns(df)
        print("   Patterns detected.")

        # 3. Calculate Fibonacci
        print("3. Calculating Fibonacci...")
        fib_levels = calculate_fibonacci_levels(df)
        print(f"   Fib Levels: {fib_levels}")

        # 4. Predict 6 Months
        print(f"4. Running Prediction ({model_type})...")
        prediction_result = predict_future_price(df, days_to_predict=126, model_type=model_type, epochs=1)
        
        print(f"   Result Type: {type(prediction_result)}")
        if isinstance(prediction_result, dict):
            print(f"   Keys: {prediction_result.keys()}")
            if "predictions" in prediction_result:
                print(f"   Predictions Count: {len(prediction_result['predictions'])}")
            if "metrics" in prediction_result:
                print(f"   Metrics: {prediction_result['metrics']}")
        else:
            print(f"   Result: {prediction_result}")

        print("--- TEST SUCCESS ---")

    except Exception:
        print("--- TEST FAILED ---")
        traceback.print_exc()

if __name__ == "__main__":
    test_prediction("CPRT")
