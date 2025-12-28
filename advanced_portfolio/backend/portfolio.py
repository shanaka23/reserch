import numpy as np
import pandas as pd
from scipy.optimize import minimize

class PortfolioOptimizer:
    def __init__(self):
        pass
        
    def calculate_portfolio(self, expected_returns: dict, risk_tolerance: str, investment_amount: float, current_prices: dict = None, company_names: dict = None, dividend_yields: dict = None, time_horizon: str = "1 Year"):
        """
        Optimizes portfolio weights considering both Growth (AI predicted) and Dividends.
        """
        tickers = list(expected_returns.keys())
        n_assets = len(tickers)
        
        if n_assets == 0:
            return {"allocation": [], "expected_annual_return": 0, "annual_volatility": 0, "total_investment": investment_amount}

        # Vector of expected total returns (Growth + Dividend)
        mus = []
        for t in tickers:
            growth = expected_returns.get(t, 0.1)
            div = (dividend_yields or {}).get(t, 0.0)
            mus.append(growth + div)
            
        mus = np.array(mus)
        
        # Simulate a covariance matrix
        np.random.seed(42)
        volatilities = np.random.uniform(0.1, 0.4, n_assets)
        corr_matrix = np.random.uniform(0.3, 0.8, (n_assets, n_assets))
        np.fill_diagonal(corr_matrix, 1.0)
        cov_matrix = np.dot(np.diag(volatilities), np.dot(corr_matrix, np.diag(volatilities)))
        
        def negative_sharpe(weights):
            p_ret = np.sum(weights * mus)
            p_vol = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))
            # Risk free rate approx 0.05
            return - (p_ret - 0.05) / (p_vol + 1e-9)

        constraints = ({'type': 'eq', 'fun': lambda w: np.sum(w) - 1})
        # Force diversification: max 25% per stock
        # Bounds: Ensure some skin in the game (min 1%) and cap at 40% for diversification
        bounds = tuple((0.01, 0.40) for _ in range(n_assets))
        init_guess = n_assets * [1. / n_assets,]
        
        result = minimize(negative_sharpe, init_guess, method='SLSQP', bounds=bounds, constraints=constraints)
        
        # In case optimization fails or gives negative values (precision issues)
        optimized_weights = np.maximum(result.x, 0.01)
        optimized_weights /= np.sum(optimized_weights)
        
        port_ret = np.sum(optimized_weights * mus)
        port_vol = np.sqrt(np.dot(optimized_weights.T, np.dot(cov_matrix, optimized_weights)))
        
        temp_allocation = []
        for i, ticker in enumerate(tickers):
            amount = optimized_weights[i] * investment_amount
            price = (current_prices or {}).get(ticker, 100.0)
            if price is None or np.isnan(price) or price <= 0: price = 100.0
            
            temp_allocation.append({
                "ticker": ticker,
                "name": (company_names or {}).get(ticker, ticker),
                "weight": optimized_weights[i],
                "price": price
            })
        
        # Take Top 3 for faster processing
        temp_allocation.sort(key=lambda x: x['weight'], reverse=True)
        top_3 = temp_allocation[:3]
        
        # Re-normalize Top 3 to 100%
        total_w = sum(x['weight'] for x in top_3)
        final_allocation = []
        for x in top_3:
            norm_w = x['weight'] / total_w
            final_amount = norm_w * investment_amount
            final_allocation.append({
                "ticker": x['ticker'],
                "name": x['name'],
                "weight": round(norm_w * 100, 2),
                "amount": round(final_amount, 2),
                "price": round(x['price'], 2),
                "shares_to_buy": int(final_amount / x['price']) if x['price'] > 0 else 0
            })
        
        return {
            "allocation": final_allocation,
            "expected_annual_return": round(port_ret * 100, 2),
            "annual_volatility": round(port_vol * 100, 2),
            "total_investment": investment_amount,
            "horizon": time_horizon
        }
