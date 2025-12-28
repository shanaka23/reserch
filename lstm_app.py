import streamlit as st
import pandas as pd
import numpy as np
import os
import joblib
from tensorflow.keras.models import load_model
import plotly.graph_objects as go
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score


# -----------------------
# Folders
# -----------------------
data_folder = "data"
model_folder = "lstm/models_lstm"
scaler_folder = "lstm/scalers_lstm"

st.set_page_config(page_title="Stock Predictor - LSTM", page_icon="📈", layout="wide")
st.title("Stock Price Predictor (LSTM Models)")

# -----------------------
# Load available models
# -----------------------
available_models = [f.replace("_model.keras", "") for f in os.listdir(model_folder) if f.endswith("_model.keras")]

if len(available_models) == 0:
    st.error("No trained LSTM models found in the models_lstm folder!")
    st.stop()

stock_choice = st.selectbox("Select Stock", available_models)

# -----------------------
# Load CSV data
# -----------------------
csv_name = stock_choice + ".csv"
file_path = os.path.join(data_folder, csv_name)

if not os.path.exists(file_path):
    st.error(f"CSV file for '{stock_choice}' not found in {data_folder} folder.")
    st.stop()

data = pd.read_csv(file_path)
data.columns = [c.strip().capitalize() for c in data.columns]
data['Date'] = pd.to_datetime(data['Date'], errors='coerce')
data = data.dropna(subset=['Date'])
data.set_index('Date', inplace=True)

# -----------------------
# Load model & scaler
# -----------------------
model_path = os.path.join(model_folder, stock_choice + "_model.keras")
scaler_path = os.path.join(scaler_folder, stock_choice + "_scaler.save")

model = load_model(model_path)
scaler = joblib.load(scaler_path)

# -----------------------
# Prepare data for prediction
# -----------------------
close_prices = data[['Close']]
scaled_data = scaler.transform(close_prices)

x_data = []
for i in range(100, len(scaled_data)):
    x_data.append(scaled_data[i - 100:i])

if len(x_data) == 0:
    st.warning("Not enough data to make predictions (need > 100 rows).")
    st.stop()

x_data = np.array(x_data).reshape((len(x_data), 100, 1))

# -----------------------
# Prediction
# -----------------------
pred_scaled = model.predict(x_data, verbose=0)
pred_prices = scaler.inverse_transform(pred_scaled)

# -----------------------
# Calculate Accuracy
# -----------------------
actual = close_prices.values[100:].flatten()
y_pred = pred_prices.flatten()
idx = close_prices.index[100:]  # dates for plotting

mae = mean_absolute_error(actual, y_pred)
mse = mean_squared_error(actual, y_pred)
rmse = np.sqrt(mse)
r2 = r2_score(actual, y_pred)
accuracy_percent = r2 * 100

# -----------------------
# Plot with Plotly
# -----------------------
st.subheader("Original vs Predicted Close Prices (Interactive)")
fig = go.Figure()

fig.add_trace(go.Scatter(x=idx, y=actual,
                         mode='lines', name='Original', line=dict(color='blue')))
fig.add_trace(go.Scatter(x=idx, y=y_pred,
                         mode='lines', name='Predicted', line=dict(color='red', dash='dash')))

# Highlight last prediction
fig.add_trace(go.Scatter(x=[idx[-1]], y=[y_pred[-1]],
                         mode='markers+text',
                         text=["Predicted"],
                         textposition="top center",
                         marker=dict(color='green', size=10),
                         name="Latest Prediction"))

fig.update_layout(
    title=f"{stock_choice} - Close Price Prediction (LSTM)",
    xaxis_title="Date",
    yaxis_title="Price",
    hovermode="x unified",
    template="plotly_white"
)

st.plotly_chart(fig, use_container_width=True)

# -----------------------
# Show Accuracy & Latest Prediction
# -----------------------
st.subheader("Model Performance")
st.write(f"Mean Absolute Error (MAE): {mae:.4f}")
st.write(f"Root Mean Squared Error (RMSE): {rmse:.4f}")
st.write(f"R² Score: {r2:.4f}")
st.write(f"Accuracy (based on R²): {accuracy_percent:.2f}%")

latest_pred = y_pred[-1]
st.write(f"Predicted Next Close Price: {latest_pred:.2f}")

mae = mean_absolute_error(actual, y_pred)
mse = mean_squared_error(actual, y_pred)
rmse = np.sqrt(mse)
r2 = r2_score(actual, y_pred)
accuracy_percent = r2 * 100

# -----------------------
# Classification Metrics (Price Direction)
# -----------------------
# Convert continuous predictions to UP (1) or DOWN (0)
actual_classes = np.where(np.diff(actual, prepend=actual[0]) > 0, 1, 0)
pred_classes = np.where(np.diff(y_pred, prepend=y_pred[0]) > 0, 1, 0)

# Compute metrics
acc = accuracy_score(actual_classes, pred_classes)
prec = precision_score(actual_classes, pred_classes, zero_division=0)
rec = recall_score(actual_classes, pred_classes, zero_division=0)
f1 = f1_score(actual_classes, pred_classes, zero_division=0)


# st.subheader("Classification Metrics (Price Direction)")
# st.write(f"Accuracy: {acc:.4f}")
# st.write(f"Precision: {prec:.4f}")
# st.write(f"Recall: {rec:.4f}")
# st.write(f"F1-Score: {f1:.4f}")