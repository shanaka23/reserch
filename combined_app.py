import streamlit as st
import pandas as pd
import numpy as np
import os
import joblib
from tensorflow.keras.models import load_model
import plotly.graph_objects as go
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# -----------------------
# Folders
# -----------------------
data_folder = "data"
gru_model_folder = "gru/models_gru"
gru_scaler_folder = "gru/scalers_gru"
lstm_model_folder = "lstm/models_lstm"
lstm_scaler_folder = "lstm/scalers_lstm"

st.set_page_config(page_title="Stock Predictor GRU vs LSTM Comparison", page_icon="📈", layout="wide")
st.title("Stock Price Predictor (GRU vs LSTM Comparison)")

# -----------------------
# Load available models
# -----------------------
available_gru = [f.replace("_gru_model.keras", "") for f in os.listdir(gru_model_folder) if f.endswith("_gru_model.keras")]
available_lstm = [f.replace("_model.keras", "") for f in os.listdir(lstm_model_folder) if f.endswith("_model.keras")]

common_stocks = sorted(list(set(available_gru).intersection(set(available_lstm))))
if len(common_stocks) == 0:
    st.error("No stocks found with both GRU and LSTM models available.")
    st.stop()

stock_choice = st.selectbox("Select Stock for Comparison", common_stocks)

# -----------------------
# Load CSV data
# -----------------------
csv_path = os.path.join(data_folder, stock_choice + ".csv")
if not os.path.exists(csv_path):
    st.error(f"CSV file for '{stock_choice}' not found in {data_folder}.")
    st.stop()

data = pd.read_csv(csv_path)
data.columns = [c.strip().capitalize() for c in data.columns]
data['Date'] = pd.to_datetime(data['Date'], errors='coerce')
data = data.dropna(subset=['Date'])
data.set_index('Date', inplace=True)
close_prices = data[['Close']]

# -----------------------
# Function to load model & predict
# -----------------------
def load_and_predict(model_folder, scaler_folder, model_suffix, scaler_suffix):
    model_path = os.path.join(model_folder, stock_choice + model_suffix)
    scaler_path = os.path.join(scaler_folder, stock_choice + scaler_suffix)
    model = load_model(model_path)
    scaler = joblib.load(scaler_path)

    scaled_data = scaler.transform(close_prices)
    x_data = [scaled_data[i - 100:i] for i in range(100, len(scaled_data))]
    if len(x_data) == 0:
        return None, None
    x_data = np.array(x_data).reshape((len(x_data), 100, 1))
    pred_scaled = model.predict(x_data, verbose=0)
    pred_prices = scaler.inverse_transform(pred_scaled)
    return pred_prices.flatten(), close_prices.index[100:]

# -----------------------
# Predictions
# -----------------------
gru_pred, idx = load_and_predict(gru_model_folder, gru_scaler_folder, "_gru_model.keras", "_gru_scaler.save")
lstm_pred, _ = load_and_predict(lstm_model_folder, lstm_scaler_folder, "_model.keras", "_scaler.save")

if gru_pred is None or lstm_pred is None:
    st.warning("Not enough data to make predictions.")
    st.stop()

# -----------------------
# Calculate Accuracy Metrics
# -----------------------
actual = close_prices.values[100:].flatten()

def calculate_metrics(y_true, y_pred):
    mae = mean_absolute_error(y_true, y_pred)
    mse = mean_squared_error(y_true, y_pred)
    rmse = np.sqrt(mse)
    r2 = r2_score(y_true, y_pred)
    accuracy = r2 * 100
    return mae, rmse, accuracy

gru_mae, gru_rmse, gru_acc = calculate_metrics(actual, gru_pred)
lstm_mae, lstm_rmse, lstm_acc = calculate_metrics(actual, lstm_pred)

metrics_df = pd.DataFrame({
    "Model": ["GRU", "LSTM"],
    "MAE": [gru_mae, lstm_mae],
    "RMSE": [gru_rmse, lstm_rmse],
    "Accuracy (%)": [gru_acc, lstm_acc]
})

# -----------------------
# Plot Predictions
# -----------------------
st.subheader(f"GRU vs LSTM Prediction Comparison for {stock_choice}")
fig = go.Figure()

fig.add_trace(go.Scatter(x=idx, y=actual,
                         mode='lines', name='Original', line=dict(color='blue')))
fig.add_trace(go.Scatter(x=idx, y=gru_pred,
                         mode='lines', name='GRU Prediction', line=dict(color='red', dash='dash')))
fig.add_trace(go.Scatter(x=idx, y=lstm_pred,
                         mode='lines', name='LSTM Prediction', line=dict(color='orange', dash='dot')))

fig.add_trace(go.Scatter(x=[idx[-1]], y=[gru_pred[-1]],
                         mode='markers+text', text=["GRU"], textposition="top center",
                         marker=dict(color='red', size=10), name="GRU Latest"))
fig.add_trace(go.Scatter(x=[idx[-1]], y=[lstm_pred[-1]],
                         mode='markers+text', text=["LSTM"], textposition="bottom center",
                         marker=dict(color='orange', size=10), name="LSTM Latest"))

fig.update_layout(
    title=f"{stock_choice} - GRU vs LSTM Close Price Prediction",
    xaxis_title="Date",
    yaxis_title="Price",
    hovermode="x unified",
    template="plotly_white"
)

st.plotly_chart(fig, use_container_width=True)

# -----------------------
# Show Accuracy as Text
# -----------------------
st.subheader("Model Accuracy (R² as %)")
st.write(f"**GRU Accuracy:** {gru_acc:.2f}%")
st.write(f"**LSTM Accuracy:** {lstm_acc:.2f}%")

# You can also highlight better model:
if gru_acc > lstm_acc:
    st.success(f"**GRU performed better ({gru_acc:.2f}% vs {lstm_acc:.2f}%)**")
else:
    st.success(f"**LSTM performed better ({lstm_acc:.2f}% vs {gru_acc:.2f}%)**")


# -----------------------
# Show Latest Predictions
# -----------------------
st.success(f"**GRU Predicted Next Close Price:** {gru_pred[-1]:.2f} | "
           f"**LSTM Predicted Next Close Price:** {lstm_pred[-1]:.2f}")
