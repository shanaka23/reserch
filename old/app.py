# gru_app.py
import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import yfinance as yf
import joblib
from keras.models import load_model
from datetime import datetime
from sklearn.preprocessing import MinMaxScaler

st.title("📈 Stock Price Predictor App")

# ---------------- USER INPUT ----------------
stock = st.text_input("Enter the Stock ID", "GOOG")
end = datetime.now()
start = datetime(end.year - 20, end.month, end.day)

# ---------------- LOAD DATA ----------------
df = yf.download(stock, start, end)
st.subheader("Stock Data")
st.write(df)

# ---------------- LOAD MODEL & SCALER ----------------
@st.cache_resource
def load_my_model():
    return load_model("Latest_stock_price_model.keras")

@st.cache_resource
def load_scaler():
    return joblib.load("scaler.save")

model = load_my_model()
scaler = load_scaler()

# ---------------- MOVING AVERAGES ----------------
def plot_graph(figsize, values, full_data, extra_data=0, extra_dataset=None):
    fig = plt.figure(figsize=figsize)
    plt.plot(values, 'Orange')
    plt.plot(full_data.Close, 'b')
    if extra_data:
        plt.plot(extra_dataset)
    return fig

st.subheader('Original Close Price and MA for 250 days')
df['MA_250'] = df.Close.rolling(250).mean()
st.pyplot(plot_graph((15,6), df['MA_250'], df))

st.subheader('Original Close Price and MA for 200 days')
df['MA_200'] = df.Close.rolling(200).mean()
st.pyplot(plot_graph((15,6), df['MA_200'], df))

st.subheader('Original Close Price and MA for 100 days')
df['MA_100'] = df.Close.rolling(100).mean()
st.pyplot(plot_graph((15,6), df['MA_100'], df))

st.subheader('MA 100 vs MA 250')
st.pyplot(plot_graph((15,6), df['MA_100'], df, 1, df['MA_250']))

# ---------------- PREDICTION ----------------
# Use last 100 days as input for prediction
lookback = 100
data = df[['Close']].copy()
scaled_data = scaler.transform(data)

X_test, y_test = [], []
for i in range(lookback, len(scaled_data)):
    X_test.append(scaled_data[i-lookback:i])
    y_test.append(scaled_data[i])
X_test, y_test = np.array(X_test), np.array(y_test)

predictions = model.predict(X_test)
inv_pred = scaler.inverse_transform(predictions)
inv_y_test = scaler.inverse_transform(y_test)

# ---------------- DISPLAY RESULTS ----------------
plot_df = pd.DataFrame({
    "Original": inv_y_test.reshape(-1),
    "Predicted": inv_pred.reshape(-1)
}, index=df.index[lookback:])

st.subheader("Original vs Predicted Prices")
st.line_chart(plot_df)

st.subheader("Predicted Close Price Today")
st.write(inv_pred[-1][0])
