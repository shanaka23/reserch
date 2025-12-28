import streamlit as st
import pandas as pd
import numpy as np
import cvxpy as cp
import json
import matplotlib.pyplot as plt
import seaborn as sns
from enum import Enum
from dataclasses import dataclass
from typing import List, Dict
import warnings

warnings.filterwarnings('ignore')

# ========== ENUMS ==========
class RiskTolerance(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class InvestmentHorizon(Enum):
    SHORT = "short"
    MEDIUM = "medium"
    LONG = "long"


# ========== USER PROFILE ==========
@dataclass
class UserProfile:
    budget: float
    risk_tolerance: RiskTolerance
    investment_horizon: InvestmentHorizon
    preferred_sectors: List[str] = None
    exclude_sectors: List[str] = None
    min_dividend_yield: float = 0.0

    def get_risk_parameters(self) -> Dict:
        risk_params = {
            RiskTolerance.LOW: {
                'max_volatility': 0.15,
                'target_return': 0.08,
                'max_single_weight': 0.12,
                'min_stocks': 8,
                'prefer_dividends': True,
                'min_market_cap': 10000
            },
            RiskTolerance.MEDIUM: {
                'max_volatility': 0.25,
                'target_return': 0.12,
                'max_single_weight': 0.18,
                'min_stocks': 6,
                'prefer_dividends': False,
                'min_market_cap': 5000
            },
            RiskTolerance.HIGH: {
                'max_volatility': 0.40,
                'target_return': 0.18,
                'max_single_weight': 0.25,
                'min_stocks': 4,
                'prefer_dividends': False,
                'min_market_cap': 1000
            }
        }
        return risk_params[self.risk_tolerance]


# ========== DATA PROCESSOR ==========
class CSEDataProcessor:
    def __init__(self, data_file_path=None, data_df=None):
        if data_df is not None:
            self.df = data_df.copy()
        elif data_file_path:
            if data_file_path.endswith(".xlsx") or data_file_path.endswith(".xls"):
                self.df = pd.read_excel(data_file_path)
            else:
                self.df = pd.read_csv(data_file_path)
        else:
            self.df = self._create_sample_data()
        self._preprocess_data()

    def _create_sample_data(self):
        data = {
            'Company Name': ['Commercial Bank of Ceylon PLC', 'DFCC Bank PLC', 'Hatton National Bank PLC'],
            'Symbol': ['COMB', 'DFCC', 'HNB'],
            'Sector': ['Banking', 'Banking', 'Banking'],
            'Profit for the Year (Rs. Mn)': [54073504.00, 8353.00, 41341793.00],
            'Total Assets (Rs. Mn)': [2789780.00, 703.51, 2078538.00],
            'Earnings per Share (Rs.)': [37.74, 19.51, 72.30],
            'Net Assets Value per Share (Rs.)': [170.94, 206.63, 404.81],
            'Dividend per Share (Rs.)': [4.31, 6.00, 15.00]
        }
        return pd.DataFrame(data)

    def _preprocess_data(self):
        self.df.columns = self.df.columns.str.strip()
        self.df['Market_Cap'] = self.df['Total Assets (Rs. Mn)']
        self.df['ROE'] = self.df['Profit for the Year (Rs. Mn)'] / (
                self.df['Net Assets Value per Share (Rs.)'] * self.df['Earnings per Share (Rs.)'] / 100
        )
        self.df['Dividend_Yield'] = self.df['Dividend per Share (Rs.)'] / self.df['Net Assets Value per Share (Rs.)']
        self.df['PE_Ratio'] = self.df['Net Assets Value per Share (Rs.)'] / self.df['Earnings per Share (Rs.)']
        self.df = self.df.fillna(0)
        self.df = self.df[self.df['Total Assets (Rs. Mn)'] > 0]

    def calculate_expected_returns(self):
        roe_score = (self.df['ROE'] - self.df['ROE'].mean()) / self.df['ROE'].std()
        dividend_score = (self.df['Dividend_Yield'] - self.df['Dividend_Yield'].mean()) / self.df['Dividend_Yield'].std()
        size_score = (np.log(self.df['Market_Cap']) - np.log(self.df['Market_Cap']).mean()) / np.log(
            self.df['Market_Cap']).std()

        expected_returns = (
                0.4 * roe_score * 0.15 +
                0.3 * dividend_score * 0.08 +
                0.2 * size_score * 0.05 +
                0.06
        )
        return pd.Series(expected_returns.values, index=self.df['Symbol'])

    def calculate_risk_metrics(self):
        pe_stability = 1 / (1 + abs(self.df['PE_Ratio'] - self.df['PE_Ratio'].median()))
        profit_stability = self.df['Profit for the Year (Rs. Mn)'] / self.df['Total Assets (Rs. Mn)']
        size_stability = np.log(self.df['Market_Cap']) / np.log(self.df['Market_Cap']).max()
        stability_score = (pe_stability + profit_stability + size_stability) / 3
        volatility = 0.4 - 0.3 * stability_score
        volatility = np.maximum(volatility, 0.1)
        return pd.Series(volatility.values, index=self.df['Symbol'])

    def create_covariance_matrix(self, volatilities):
        n_stocks = len(volatilities)
        np.random.seed(42)
        n_factors = max(3, n_stocks // 10)
        factor_loadings = np.random.normal(0, 0.5, (n_stocks, n_factors))

        sectors = self.df['Sector'].values
        unique_sectors = np.unique(sectors)
        for i, sector in enumerate(unique_sectors):
            sector_mask = (sectors == sector)
            if np.sum(sector_mask) > 1:
                factor_loadings[sector_mask, i % n_factors] += 0.3

        factor_cov = np.dot(factor_loadings, factor_loadings.T)
        idiosyncratic_var = np.diag(volatilities.values ** 2 * 0.3)
        covariance_matrix = factor_cov * 0.7 + idiosyncratic_var

        eigenvals, eigenvecs = np.linalg.eigh(covariance_matrix)
        eigenvals = np.maximum(eigenvals, 0.001)
        covariance_matrix = eigenvecs @ np.diag(eigenvals) @ eigenvecs.T
        return pd.DataFrame(covariance_matrix, index=volatilities.index, columns=volatilities.index)

    def get_portfolio_data(self):
        expected_returns = self.calculate_expected_returns()
        volatilities = self.calculate_risk_metrics()
        covariance_matrix = self.create_covariance_matrix(volatilities)
        return {
            'companies_df': self.df,
            'expected_returns': expected_returns,
            'volatilities': volatilities,
            'covariance_matrix': covariance_matrix
        }


# ========== OPTIMIZER ==========
class CSEPortfolioOptimizer:
    def __init__(self, portfolio_data):
        self.companies_df = portfolio_data['companies_df']
        self.expected_returns = portfolio_data['expected_returns']
        self.covariance_matrix = portfolio_data['covariance_matrix']
        self.volatilities = portfolio_data['volatilities']
        self.risk_free_rate = 0.06

    def filter_stocks(self, user_profile: UserProfile):
        risk_params = user_profile.get_risk_parameters()
        eligible_mask = pd.Series(True, index=self.companies_df.index)
        eligible_mask &= self.companies_df['Market_Cap'] >= risk_params['min_market_cap']

        if user_profile.preferred_sectors: eligible_mask &= self.companies_df['Sector'].isin(user_profile.preferred_sectors)
        if user_profile.exclude_sectors: eligible_mask &= ~self.companies_df['Sector'].isin(user_profile.exclude_sectors)
        if user_profile.min_dividend_yield > 0: eligible_mask &= self.companies_df['Dividend_Yield'] >= user_profile.min_dividend_yield
        eligible_companies = self.companies_df[eligible_mask]
        return eligible_companies['Symbol'].tolist()

    def optimize_portfolio(self, user_profile: UserProfile):
        eligible_symbols = self.filter_stocks(user_profile)
        if len(eligible_symbols) < 3: raise ValueError("Not enough eligible stocks for diversification")
        risk_params = user_profile.get_risk_parameters()
        expected_returns_filtered = self.expected_returns[eligible_symbols]
        cov_matrix_filtered = self.covariance_matrix.loc[eligible_symbols, eligible_symbols]

        n_assets = len(eligible_symbols)
        weights = cp.Variable(n_assets)
        portfolio_return = weights.T @ expected_returns_filtered.values
        portfolio_variance = cp.quad_form(weights, cov_matrix_filtered.values)

        objective = cp.Maximize(portfolio_return)
        constraints = [
            cp.sum(weights) == 1,
            weights >= 0.01,
            weights <= risk_params['max_single_weight'],
            portfolio_variance <= risk_params['max_volatility'] ** 2
        ]

        problem = cp.Problem(objective, constraints)
        problem.solve(solver=cp.SCS, verbose=False)

        if problem.status not in ['optimal', 'optimal_inaccurate']: weights_value = np.ones(n_assets) / n_assets
        else: weights_value = weights.value

        portfolio_weights = pd.Series(weights_value, index=eligible_symbols)
        portfolio_return_value = np.sum(portfolio_weights * expected_returns_filtered)
        portfolio_risk_value = np.sqrt(np.dot(portfolio_weights.values.T, np.dot(cov_matrix_filtered.values, portfolio_weights.values)))
        sharpe_ratio = (portfolio_return_value - self.risk_free_rate) / portfolio_risk_value

        return {
            'weights': portfolio_weights,
            'expected_return': portfolio_return_value,
            'expected_risk': portfolio_risk_value,
            'sharpe_ratio': sharpe_ratio,
            'eligible_symbols': eligible_symbols
        }


# ========== PORTFOLIO GENERATOR ==========
class PortfolioGenerator:
    def __init__(self, data_processor: CSEDataProcessor):
        self.data_processor = data_processor
        self.portfolio_data = data_processor.get_portfolio_data()
        self.optimizer = CSEPortfolioOptimizer(self.portfolio_data)

    def generate_portfolio(self, user_profile: UserProfile):
        optimization_result = self.optimizer.optimize_portfolio(user_profile)
        allocation = self._calculate_allocation(optimization_result['weights'], user_profile.budget)
        return {
            'user_profile': user_profile.__dict__,
            'portfolio_metrics': {
                'expected_annual_return': f"{optimization_result['expected_return']:.2%}",
                'expected_annual_risk': f"{optimization_result['expected_risk']:.2%}",
                'sharpe_ratio': f"{optimization_result['sharpe_ratio']:.2f}",
                'number_of_stocks': len(allocation)
            },
            'allocation': allocation,
            'sector_distribution': self._calculate_sector_distribution(allocation),
            'recommendations': self._generate_recommendations(optimization_result, user_profile)
        }

    def _calculate_allocation(self, weights, budget):
        allocation = {}
        companies_df = self.portfolio_data['companies_df']
        top_weights = weights.sort_values(ascending=False).head(10)
        for symbol in top_weights.index:
            company_info = companies_df[companies_df['Symbol'] == symbol].iloc[0]
            amount = top_weights[symbol] * budget
            current_price = company_info['Net Assets Value per Share (Rs.)']
            shares = int(amount / current_price) if current_price > 0 else 0
            allocation[symbol] = {
                'company_name': company_info['Company Name'],
                'sector': company_info['Sector'],
                'weight': top_weights[symbol],
                'amount': amount,
                'shares': shares,
                'price_per_share': current_price,
                'dividend_per_share': company_info['Dividend per Share (Rs.)'],
                'expected_annual_dividend': shares * company_info['Dividend per Share (Rs.)']
            }
        return allocation

    def _calculate_sector_distribution(self, allocation):
        sector_weights = {}
        for pos in allocation.values():
            sector_weights[pos['sector']] = sector_weights.get(pos['sector'], 0) + pos['weight']
        return sector_weights

    def _generate_recommendations(self, optimization_result, user_profile):
        recs = []
        if optimization_result['sharpe_ratio'] > 1.0:
            recs.append("Excellent risk-adjusted returns expected.")
        if len(optimization_result['eligible_symbols']) < 8:
            recs.append("Consider expanding sector preferences for better diversification.")
        return recs


# ========== STREAMLIT APP ==========
st.set_page_config(page_title="CSE Portfolio Generator", layout="wide")
st.title("CSE Personalized Portfolio Generator")

# Sidebar UI
st.sidebar.header("Investor Profile")
budget = st.sidebar.number_input("Investment Budget (Rs.)", min_value=10000.0, step=5000.0)
risk_choice = st.sidebar.radio("Risk Tolerance", ["Low", "Medium", "High"])
risk_mapping = {"Low": RiskTolerance.LOW, "Medium": RiskTolerance.MEDIUM, "High": RiskTolerance.HIGH}
risk_tolerance = risk_mapping[risk_choice]

horizon_choice = st.sidebar.radio("⏳ Investment Horizon", ["Short-term", "Medium-term", "Long-term"])
horizon_mapping = {"Short-term": InvestmentHorizon.SHORT, "Medium-term": InvestmentHorizon.MEDIUM,
                   "Long-term": InvestmentHorizon.LONG}
investment_horizon = horizon_mapping[horizon_choice]

st.sidebar.subheader("Preferred Sectors")
available_sectors = ["Banking", "Finance", "Insurance", "Manufacturing", "Telecommunications"]
preferred_sectors = [s for s in available_sectors if st.sidebar.checkbox(s)]

min_dividend_yield = st.sidebar.slider("Minimum Dividend Yield (%)", 0.0, 10.0, 0.0)

user_profile = UserProfile(
    budget=budget,
    risk_tolerance=risk_tolerance,
    investment_horizon=investment_horizon,
    preferred_sectors=preferred_sectors if preferred_sectors else None,
    min_dividend_yield=min_dividend_yield / 100
)

if st.button("Generate Portfolio"):
    data_processor = CSEDataProcessor(data_file_path="data_set.xlsx")
    generator = PortfolioGenerator(data_processor)
    try:
        portfolio_summary = generator.generate_portfolio(user_profile)
        st.success("Portfolio Generated Successfully!")

        st.subheader("Portfolio Metrics")
        st.json(portfolio_summary['portfolio_metrics'])

        st.subheader("Portfolio Allocation")
        allocation_df = pd.DataFrame(portfolio_summary['allocation']).T
        allocation_df['weight'] = allocation_df['weight'].apply(lambda x: f"{x:.1%}")
        st.dataframe(allocation_df)

        st.subheader("Sector Distribution")
        st.bar_chart(pd.Series(portfolio_summary['sector_distribution']))

    except Exception as e:
        st.error(f"Portfolio generation failed: {e}")
