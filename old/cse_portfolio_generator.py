import pandas as pd
import numpy as np
import cvxpy as cp
import matplotlib.pyplot as plt
import seaborn as sns
from enum import Enum
from dataclasses import dataclass
from typing import Dict, List
import warnings
import json

warnings.filterwarnings('ignore')
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")

# -----------------------------
# Enums & UserProfile
# -----------------------------
class RiskTolerance(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class InvestmentHorizon(Enum):
    SHORT = "short"
    MEDIUM = "medium"
    LONG = "long"

@dataclass
class UserProfile:
    budget: float
    risk_tolerance: RiskTolerance
    investment_horizon: InvestmentHorizon
    preferred_sectors: List[str] = None
    exclude_sectors: List[str] = None
    min_dividend_yield: float = 0.0

    def get_risk_parameters(self):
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

# -----------------------------
# CSE Data Processor
# -----------------------------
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
            'Company Name': ['Ceylon Land & Equity PLC','Asia Siyaka Commodities PLC','Ceylon Printers PLC','John Keells PLC','Ceylon Tea Brokers PLC','Paragon Ceylon PLC','Mercantile Shipping Company PLC','Lake House Printers and Publishers PLC','Sri Lanka Telecom PLC','Dialog Axiata PLC'],
            'Symbol': ['KZOO','ASIY','CPRT','JKL','CTBL','PARA','MSL','LPRT','SLTL','DIAL'],
            'Sector': ['Services','Services','Services','Services','Services','Services','Services','Services','Telecommunications','Telecommunications'],
            'Profit for the Year (Rs. Mn)': [150,120,130,200,90,110,50,100,180,140],
            'Total Assets (Rs. Mn)': [2000,1500,1600,2500,1200,1400,900,1300,2100,1900],
            'Earnings per Share (Rs.)':[15,12,13,20,9,11,5,10,18,14],
            'Net Assets Value per Share (Rs.)':[150,120,130,200,90,110,50,100,180,140],
            'Dividend per Share (Rs.)':[4.0,3.5,3.8,5.0,2.0,3.0,0.5,2.5,4.8,2.1]
        }
        return pd.DataFrame(data)

    def _preprocess_data(self):
        self.df.columns = self.df.columns.str.strip()
        self.df['Market_Cap'] = self.df['Total Assets (Rs. Mn)']
        self.df['ROE'] = self.df['Profit for the Year (Rs. Mn)'] / self.df['Net Assets Value per Share (Rs.)']
        self.df['Dividend_Yield'] = self.df['Dividend per Share (Rs.)'] / self.df['Net Assets Value per Share (Rs.)']
        self.df['PE_Ratio'] = self.df['Net Assets Value per Share (Rs.)'] / self.df['Earnings per Share (Rs.)']
        self.df = self.df.fillna(0)
        self.df = self.df[self.df['Total Assets (Rs. Mn)'] > 0]
        print(f"Processed data for {len(self.df)} companies")

    def calculate_expected_returns(self):
        roe_score = (self.df['ROE'] - self.df['ROE'].mean()) / self.df['ROE'].std()
        dividend_score = (self.df['Dividend_Yield'] - self.df['Dividend_Yield'].mean()) / self.df['Dividend_Yield'].std()
        size_score = (np.log(self.df['Market_Cap']) - np.log(self.df['Market_Cap']).mean()) / np.log(self.df['Market_Cap']).std()
        expected_returns = 0.4*roe_score*0.15 + 0.3*dividend_score*0.08 + 0.2*size_score*0.05 + 0.06
        return pd.Series(expected_returns.values,index=self.df['Symbol'])

    def calculate_risk_metrics(self):
        pe_stability = 1 / (1 + abs(self.df['PE_Ratio'] - self.df['PE_Ratio'].median()))
        profit_stability = self.df['Profit for the Year (Rs. Mn)'] / self.df['Total Assets (Rs. Mn)']
        size_stability = np.log(self.df['Market_Cap']) / np.log(self.df['Market_Cap']).max()
        stability_score = (pe_stability + profit_stability + size_stability)/3
        volatility = 0.4 - 0.3*stability_score
        volatility = np.maximum(volatility,0.1)
        return pd.Series(volatility.values,index=self.df['Symbol'])

    def create_covariance_matrix(self, volatilities):
        n = len(volatilities)
        np.random.seed(42)
        F = np.random.normal(0,0.5,(n,3))
        D = np.diag(volatilities.values**2*0.3)
        cov_matrix = F @ F.T*0.7 + D
        eigvals,eigvecs = np.linalg.eigh(cov_matrix)
        eigvals = np.maximum(eigvals,0.001)
        cov_matrix = eigvecs @ np.diag(eigvals) @ eigvecs.T
        return pd.DataFrame(cov_matrix,index=volatilities.index,columns=volatilities.index)

    def get_portfolio_data(self):
        expected_returns = self.calculate_expected_returns()
        volatilities = self.calculate_risk_metrics()
        covariance_matrix = self.create_covariance_matrix(volatilities)
        return {'companies_df':self.df,'expected_returns':expected_returns,'volatilities':volatilities,'covariance_matrix':covariance_matrix}

# -----------------------------
# Portfolio Optimizer
# -----------------------------
class CSEPortfolioOptimizer:
    def __init__(self, portfolio_data):
        self.df = portfolio_data['companies_df']
        self.returns = portfolio_data['expected_returns']
        self.cov_matrix = portfolio_data['covariance_matrix']
        self.risk_free = 0.06

    def filter_stocks(self, profile:UserProfile):
        mask = self.df['Market_Cap']>=profile.get_risk_parameters()['min_market_cap']
        if profile.preferred_sectors:
            mask &= self.df['Sector'].isin(profile.preferred_sectors)
        if profile.exclude_sectors:
            mask &= ~self.df['Sector'].isin(profile.exclude_sectors)
        if profile.min_dividend_yield>0:
            mask &= self.df['Dividend_Yield']>=profile.min_dividend_yield
        return self.df[mask]['Symbol'].tolist()

    def optimize_portfolio(self,profile:UserProfile):
        symbols = self.filter_stocks(profile)
        if len(symbols)<3: raise ValueError("Not enough eligible stocks")
        n = len(symbols)
        w = cp.Variable(n)
        mu = self.returns[symbols].values
        Sigma = self.cov_matrix.loc[symbols,symbols].values
        objective = cp.Maximize(w.T @ mu)
        constraints = [cp.sum(w)==1, w>=0.01, w<=profile.get_risk_parameters()['max_single_weight'],
                       cp.quad_form(w,Sigma)<=profile.get_risk_parameters()['max_volatility']**2]
        prob = cp.Problem(objective,constraints)
        prob.solve(solver=cp.SCS,verbose=False)
        weights = w.value if w.value is not None else np.ones(n)/n
        weights /= weights.sum()
        port_return = np.sum(weights*mu)
        port_risk = np.sqrt(weights.T @ Sigma @ weights)
        sharpe = (port_return-self.risk_free)/port_risk
        return {'weights':pd.Series(weights,index=symbols),
                'expected_return':port_return,
                'expected_risk':port_risk,
                'sharpe_ratio':sharpe,
                'eligible_symbols':symbols}

# -----------------------------
# Portfolio Generator & Visualizer
# -----------------------------
class PortfolioGenerator:
    def __init__(self, processor:CSEDataProcessor):
        self.data = processor.get_portfolio_data()
        self.optimizer = CSEPortfolioOptimizer(self.data)

    def generate_portfolio(self,profile:UserProfile):
        opt = self.optimizer.optimize_portfolio(profile)
        allocation = self._calculate_allocation(opt['weights'],profile.budget)
        return {'optimization':opt,'allocation':allocation}

    def _calculate_allocation(self,weights,budget):
        df = self.data['companies_df']
        top_weights = weights.sort_values(ascending=False).head(10)
        allocation = {}
        for symbol,w in top_weights.items():
            c = df[df['Symbol']==symbol].iloc[0]
            amt = w*budget
            shares = int(amt/c['Net Assets Value per Share (Rs.)'])
            allocation[symbol] = {'company_name':c['Company Name'],
                                  'sector':c['Sector'],
                                  'weight':w,
                                  'amount':amt,
                                  'shares':shares,
                                  'price_per_share':c['Net Assets Value per Share (Rs.)'],
                                  'dividend_per_share':c['Dividend per Share (Rs.)'],
                                  'expected_annual_dividend':shares*c['Dividend per Share (Rs.)']}
        return allocation

class PortfolioVisualizer:
    def plot_portfolio_allocation(self,allocation):
        symbols = list(allocation.keys())
        weights = [allocation[s]['weight'] for s in symbols]
        plt.figure(figsize=(8,5))
        plt.pie(weights,labels=symbols,autopct='%1.1f%%')
        plt.title("Top 10 Stock Allocation")
        plt.show()


# ----------------------------
# Main Application
# ----------------------------
def main():
    data_file = "data_set.xlsx"

    processor = CSEDataProcessor(data_file_path=data_file)
    profile = UserProfile(budget=100000, risk_tolerance=RiskTolerance.MEDIUM, investment_horizon=InvestmentHorizon.MEDIUM)
    generator = PortfolioGenerator(processor)
    allocation = generator.generate_portfolio(profile)

    print("Top 10 Stock Allocation:")
    for sym, info in allocation.items():
        print(f"{sym}: {info['weight']*100:.2f}% -> Rs.{info['amount']:.2f}, Shares: {info['shares']}")

    visualizer = PortfolioVisualizer()
    visualizer.plot_allocation(allocation)

if __name__ == "__main__":
    main()
