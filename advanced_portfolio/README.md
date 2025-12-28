# CSE Personalized Investment Portfolio Generator

A full-stack AI application for Colombo Stock Exchange analysis.
- **Frontend**: Next.js (Dashboard)
- **Backend**: FastAPI (AI Models)

## Prerequisites
- Python 3.9+
- Node.js 18+

## Quick Start

### 1. Setup Backend
```bash
cd backend
pip install -r requirements.txt
# If you don't have GPU or want CPU-only tensorflow:
# pip install tensorflow-cpu
python main.py
```
Backend will run at: `http://localhost:8000`
*Note: On first run, it will train a dummy LSTM model automatically.*

### 2. Setup Frontend
```bash
cd frontend
npm install
npm run dev
```
Frontend will run at: `http://localhost:3000`

## Features
- **Price Prediction**: LSTM Time-series forecasting for stocks.
- **Portfolio Generation**: Modern Portfolio Theory allocation based on risk profile.
