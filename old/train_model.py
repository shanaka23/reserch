import os
import pandas as pd
import numpy as np
import joblib
from sklearn.preprocessing import MinMaxScaler
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense

# Define input/output folders
data_folder = "excel_data"
model_folder = "models"
scaler_folder = "scalers"

os.makedirs(model_folder, exist_ok=True)
os.makedirs(scaler_folder, exist_ok=True)

# Loop through all Excel files
for file in os.listdir(data_folder):
    if file.endswith(".xlsx"):
        stock_name = os.path.splitext(file)[0]
        print(f"Training model for {stock_name}...")

        # Load Excel file
        file_path = os.path.join(data_folder, file)
        data = pd.read_excel(file_path)

        # Ensure Date column
        data['Date'] = pd.to_datetime(data['Date'])
        data.set_index('Date', inplace=True)

        # Use only Close prices
        close_prices = data[['Close']]

        # Scaling
        scaler = MinMaxScaler(feature_range=(0,1))
        scaled_data = scaler.fit_transform(close_prices)

        # Create training sequences
        x_data, y_data = [], []
        for i in range(100, len(scaled_data)):
            x_data.append(scaled_data[i-100:i])
            y_data.append(scaled_data[i])

        x_data, y_data = np.array(x_data), np.array(y_data)

        # Skip if not enough data
        if x_data.shape[0] == 0:
            print(f"Skipping {stock_name} (not enough data)")
            continue

        # Build model
        model = Sequential([
            LSTM(50, return_sequences=True, input_shape=(x_data.shape[1], 1)),
            LSTM(50, return_sequences=False),
            Dense(25),
            Dense(1)
        ])
        model.compile(optimizer="adam", loss="mean_squared_error")

        # Train
        model.fit(x_data, y_data, epochs=5, batch_size=32, verbose=0)

        # Save model & scaler
        model.save(f"{model_folder}/{stock_name}_model.keras")
        joblib.dump(scaler, f"{scaler_folder}/{stock_name}_scaler.save")

print("All stock models trained and saved!")
