import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler
# Avoid importing TensorFlow at module import time — it is heavy and slows startup/tests.
# We will import TensorFlow lazily inside functions that need it.
import datetime

# Global scaler for simplicity in this demo, though ideally per-ticker
scaler = MinMaxScaler(feature_range=(0, 1))

def create_dataset(dataset, time_step=60):
    dataX, dataY = [], []
    for i in range(len(dataset) - time_step - 1):
        a = dataset[i:(i + time_step), 0]
        dataX.append(a)
        dataY.append(dataset[i + time_step, 0])
    return np.array(dataX), np.array(dataY)

def build_and_train_lstm(df: pd.DataFrame, ticker: str):
    """
    Builds and trains a simple LSTM model for a given ticker's close price.
    Returns the model and the scaler used.
    """
    # Local import to avoid heavy startup cost when module is imported
    try:
        import tensorflow as tf
        from tensorflow.keras.models import Sequential
        from tensorflow.keras.layers import Dense, LSTM
    except Exception as e:
        raise RuntimeError("TensorFlow is required to build and train the LSTM model.") from e

    # Use Close price
    data = df['Close'].values.reshape(-1, 1)
    scaled_data = scaler.fit_transform(data)
    
    # Split into train/test (though for this forecast we use all data to train)
    training_size = int(len(scaled_data) * 0.95)
    train_data = scaled_data[0:training_size, :]
    
    time_step = 60
    X_train, y_train = create_dataset(train_data, time_step)
    
    # Reshape input to be [samples, time steps, features]
    X_train = X_train.reshape(X_train.shape[0], X_train.shape[1], 1)
    
    model = Sequential()
    model.add(LSTM(50, return_sequences=True, input_shape=(time_step, 1)))
    model.add(LSTM(50, return_sequences=False))
    model.add(Dense(25))
    model.add(Dense(1))
    
    model.compile(optimizer='adam', loss='mean_squared_error')
    model.fit(X_train, y_train, batch_size=64, epochs=1, verbose=0) # Epochs=1 for speed in demo
    
    return model, scaled_data

def predict_future_price(df: pd.DataFrame, days_to_predict: int = 126):
    """
    Predicts the next N days (approx 6 months) of prices.
    Returns list of predicted prices.
    """
    if len(df) < 70:
        return [] # Not enough data
        
    # Try to import TensorFlow lazily — if unavailable, use the lightweight fallback
    tf_available = True
    try:
        import tensorflow as _tf  # noqa: F401
    except Exception:
        tf_available = False

    if not tf_available:
        # Fallback: Simple Moving Average projection + Random Noise if no TF
        last_closes = df['Close'].tail(60).values
        avg_change = np.mean(np.diff(last_closes))
        last_price = last_closes[-1]
        
        predictions = []
        for _ in range(days_to_predict):
             change = np.random.normal(avg_change, last_price * 0.01) # 1% vol
             last_price += change
             predictions.append(last_price)
        return predictions

    # If TensorFlow is available, build/train and predict
    model, scaled_data = build_and_train_lstm(df, "TEMP")
    
    # Start prediction from the last 60 days
    time_step = 60
    # temp_input list for the rolling window
    last_60_days = scaled_data[-time_step:].reshape(1, -1)
    temp_input = list(last_60_days)
    temp_input = temp_input[0].tolist()
    
    lst_output = []
    
    for i in range(days_to_predict):
        if len(temp_input) > time_step:
            x_input = np.array(temp_input[1:])
            # x_input = x_input.reshape(1, -1)
            x_input = x_input.reshape((1, time_step, 1))
            
            yhat = model.predict(x_input, verbose=0)
            
            temp_input.extend(yhat[0].tolist())
            temp_input = temp_input[1:]
            lst_output.extend(yhat.tolist())
        else:
            x_input = np.array(temp_input).reshape((1, time_step, 1))
            yhat = model.predict(x_input, verbose=0)
            temp_input.extend(yhat[0].tolist())
            lst_output.extend(yhat.tolist())
            
    # Inverse transform
    predicted_prices = scaler.inverse_transform(np.array(lst_output).reshape(-1, 1))
    return predicted_prices.flatten().tolist()
