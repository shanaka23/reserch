import pandas as pd
import numpy as np
import cvxpy as cp
from scipy.optimize import minimize
import matplotlib.pyplot as plt
import seaborn as sns
from enum import Enum
from dataclasses import dataclass
from typing import Dict, List, Tuple
import warnings

warnings.filterwarnings('ignore')

# Set up plotting style
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")


class RiskTolerance(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class InvestmentHorizon(Enum):
    SHORT = "short"  # 6 months - 1 year
    MEDIUM = "medium"  # 1-3 years
    LONG = "long"  # 3+ years


@dataclass
class UserProfile:
    budget: float
    risk_tolerance: RiskTolerance
    investment_horizon: InvestmentHorizon
    preferred_sectors: List[str] = None
    exclude_sectors: List[str] = None
    min_dividend_yield: float = 0.0

    def get_risk_parameters(self) -> Dict:
        """Get risk parameters based on user's risk tolerance"""
        risk_params = {
            RiskTolerance.LOW: {
                'max_volatility': 0.15,
                'target_return': 0.08,
                'max_single_weight': 0.12,
                'min_stocks': 8,
                'prefer_dividends': True,
                'min_market_cap': 10000  # Rs. Mn
            },
            RiskTolerance.MEDIUM: {
                'max_volatility': 0.25,
                'target_return': 0.12,
                'max_single_weight': 0.18,
                'min_stocks': 6,
                'prefer_dividends': False,
                'min_market_cap': 5000  # Rs. Mn
            },
            RiskTolerance.HIGH: {
                'max_volatility': 0.40,
                'target_return': 0.18,
                'max_single_weight': 0.25,
                'min_stocks': 4,
                'prefer_dividends': False,
                'min_market_cap': 1000  # Rs. Mn
            }
        }
        return risk_params[self.risk_tolerance]


class CSEDataProcessor:
    def __init__(self, data_file_path=None, data_df=None):
        """Initialize with either Excel/CSV file path or DataFrame"""
        if data_df is not None:
            self.df = data_df.copy()
        elif data_file_path:
            if data_file_path.endswith(".xlsx") or data_file_path.endswith(".xls"):
                self.df = pd.read_excel(data_file_path)  # <-- Excel support
            else:
                self.df = pd.read_csv(data_file_path)
        else:
            self.df = self._create_sample_data()

        self.processed_data = None
        self._preprocess_data()

    def _create_sample_data(self):
        """Create sample data matching your structure"""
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
        """Clean and preprocess the CSE data"""
        # Clean column names
        self.df.columns = self.df.columns.str.strip()

        # Calculate additional financial metrics
        self.df['Market_Cap'] = self.df['Total Assets (Rs. Mn)']  # Proxy for market cap
        self.df['ROE'] = self.df['Profit for the Year (Rs. Mn)'] / (
                self.df['Net Assets Value per Share (Rs.)'] * self.df['Earnings per Share (Rs.)'] / 100
        )
        self.df['Dividend_Yield'] = self.df['Dividend per Share (Rs.)'] / self.df['Net Assets Value per Share (Rs.)']
        self.df['PE_Ratio'] = self.df['Net Assets Value per Share (Rs.)'] / self.df['Earnings per Share (Rs.)']

        # Handle missing values and outliers
        self.df = self.df.fillna(0)
        self.df = self.df[self.df['Total Assets (Rs. Mn)'] > 0]

        print(f"Processed data for {len(self.df)} companies")

    def calculate_expected_returns(self):
        """Calculate expected returns based on financial metrics"""
        roe_score = (self.df['ROE'] - self.df['ROE'].mean()) / self.df['ROE'].std()
        dividend_score = (self.df['Dividend_Yield'] - self.df['Dividend_Yield'].mean()) / self.df[
            'Dividend_Yield'].std()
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

    # Solution 1: Fix the covariance matrix generation
    def create_covariance_matrix(self, volatilities):
        """Create a proper positive semidefinite covariance matrix"""
        n_stocks = len(volatilities)

        # Method 1: Use a factor model approach (more realistic)
        np.random.seed(42)  # For reproducibility

        # Create factor loadings
        n_factors = max(3, n_stocks // 10)  # Number of risk factors
        factor_loadings = np.random.normal(0, 0.5, (n_stocks, n_factors))

        # Add sector-specific factors
        sectors = self.df['Sector'].values
        unique_sectors = np.unique(sectors)

        for i, sector in enumerate(unique_sectors):
            sector_mask = (sectors == sector)
            if np.sum(sector_mask) > 1:  # Only if multiple stocks in sector
                factor_loadings[sector_mask, i % n_factors] += 0.3

        # Create covariance from factor model: Cov = F * F' + D
        factor_cov = np.dot(factor_loadings, factor_loadings.T)

        # Add idiosyncratic risk (diagonal matrix)
        idiosyncratic_var = np.diag(volatilities.values ** 2 * 0.3)  # 30% idiosyncratic risk

        covariance_matrix = factor_cov * 0.7 + idiosyncratic_var

        # Ensure positive definiteness
        eigenvals, eigenvecs = np.linalg.eigh(covariance_matrix)
        eigenvals = np.maximum(eigenvals, 0.001)  # Set minimum eigenvalue
        covariance_matrix = eigenvecs @ np.diag(eigenvals) @ eigenvecs.T

        return pd.DataFrame(covariance_matrix,
                            index=volatilities.index,
                            columns=volatilities.index)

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


class CSEPortfolioOptimizer:
    def __init__(self, portfolio_data):
        self.companies_df = portfolio_data['companies_df']
        self.expected_returns = portfolio_data['expected_returns']
        self.covariance_matrix = portfolio_data['covariance_matrix']
        self.volatilities = portfolio_data['volatilities']
        self.risk_free_rate = 0.06  # 6% risk-free rate for Sri Lanka

    def filter_stocks(self, user_profile: UserProfile):
        """Filter stocks based on user preferences"""
        risk_params = user_profile.get_risk_parameters()

        eligible_mask = pd.Series(True, index=self.companies_df.index)
        eligible_mask &= self.companies_df['Market_Cap'] >= risk_params['min_market_cap']

        if user_profile.preferred_sectors:
            eligible_mask &= self.companies_df['Sector'].isin(user_profile.preferred_sectors)

        if user_profile.exclude_sectors:
            eligible_mask &= ~self.companies_df['Sector'].isin(user_profile.exclude_sectors)

        if user_profile.min_dividend_yield > 0:
            eligible_mask &= self.companies_df['Dividend_Yield'] >= user_profile.min_dividend_yield

        eligible_companies = self.companies_df[eligible_mask]
        eligible_symbols = eligible_companies['Symbol'].tolist()

        print(f"Filtered to {len(eligible_symbols)} eligible stocks")
        return eligible_symbols

    def optimize_portfolio(self, user_profile: UserProfile):
        """Optimize portfolio using Modern Portfolio Theory"""
        eligible_symbols = self.filter_stocks(user_profile)

        if len(eligible_symbols) < 3:
            raise ValueError("Not enough eligible stocks for diversification")

        risk_params = user_profile.get_risk_parameters()

        expected_returns_filtered = self.expected_returns[eligible_symbols]
        cov_matrix_filtered = self.covariance_matrix.loc[eligible_symbols, eligible_symbols]

        n_assets = len(eligible_symbols)
        weights = cp.Variable(n_assets)

        # Portfolio return and variance
        portfolio_return = weights.T @ expected_returns_filtered.values
        portfolio_variance = cp.quad_form(weights, cov_matrix_filtered.values)

        # ✅ Objective: maximize return (risk handled via variance constraint)
        objective = cp.Maximize(portfolio_return)

        # ✅ Constraints (variance instead of sqrt)
        constraints = [
            cp.sum(weights) == 1,
            weights >= 0.01,
            weights <= risk_params['max_single_weight'],
            portfolio_variance <= risk_params['max_volatility'] ** 2
        ]

        problem = cp.Problem(objective, constraints)
        problem.solve(solver=cp.SCS, verbose=False)  # SCS is safe fallback

        if problem.status not in ['optimal', 'optimal_inaccurate']:
            print(f"Optimization status: {problem.status}. Using equal weight fallback.")

            # Step 1: Start with equal weights
            fallback_weights = np.ones(n_assets) / n_assets

            # Step 2: Enforce max_single_weight
            max_w = risk_params['max_single_weight']
            fallback_weights = np.minimum(fallback_weights, max_w)

            # Step 3: Normalize to sum = 1
            fallback_weights /= fallback_weights.sum()

            weights_value = fallback_weights
            # Keep only top 10 weights
            top_n = 10
            top_indices = np.argsort(weights_value)[-top_n:]  # indices of top 10 weights
            weights_value_top = np.zeros_like(weights_value)
            weights_value_top[top_indices] = weights_value[top_indices]

            # Normalize to sum=1
            weights_value_top /= weights_value_top.sum()
            weights_value = weights_value_top

        else:
            weights_value = weights.value

        portfolio_weights = pd.Series(weights_value, index=eligible_symbols)

        # Calculate metrics
        portfolio_return_value = np.sum(portfolio_weights * expected_returns_filtered)
        portfolio_risk_value = np.sqrt(np.dot(portfolio_weights.values.T,
                                              np.dot(cov_matrix_filtered.values, portfolio_weights.values)))
        sharpe_ratio = (portfolio_return_value - self.risk_free_rate) / portfolio_risk_value

        return {
            'weights': portfolio_weights,
            'expected_return': portfolio_return_value,
            'expected_risk': portfolio_risk_value,
            'sharpe_ratio': sharpe_ratio,
            'eligible_symbols': eligible_symbols
        }


class PortfolioGenerator:
    def __init__(self, data_processor: CSEDataProcessor):
        self.data_processor = data_processor
        self.portfolio_data = data_processor.get_portfolio_data()
        self.optimizer = CSEPortfolioOptimizer(self.portfolio_data)

    def generate_portfolio(self, user_profile: UserProfile):
        """Generate complete personalized portfolio"""
        try:
            # Optimize portfolio
            optimization_result = self.optimizer.optimize_portfolio(user_profile)

            # Calculate monetary allocation
            allocation = self._calculate_allocation(optimization_result['weights'], user_profile.budget)

            # Generate portfolio summary
            portfolio_summary = self._create_portfolio_summary(
                optimization_result, allocation, user_profile
            )

            return portfolio_summary

        except Exception as e:
            print(f"Portfolio generation failed: {e}")
            return None

    def _calculate_allocation(self, weights, budget):
        # Convert weights to monetary allocation
        allocation = {}
        companies_df = self.portfolio_data['companies_df']

        # Get top 10 weights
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

    def _create_portfolio_summary(self, optimization_result, allocation, user_profile):
        """Create comprehensive portfolio summary"""
        total_expected_dividend = sum([pos['expected_annual_dividend'] for pos in allocation.values()])
        dividend_yield = total_expected_dividend / user_profile.budget if user_profile.budget > 0 else 0

        portfolio_summary = {
            'user_profile': {
                'budget': user_profile.budget,
                'risk_tolerance': user_profile.risk_tolerance.value,
                'investment_horizon': user_profile.investment_horizon.value,
                'preferred_sectors': user_profile.preferred_sectors,
                'exclude_sectors': user_profile.exclude_sectors
            },
            'portfolio_metrics': {
                'expected_annual_return': f"{optimization_result['expected_return']:.2%}",
                'expected_annual_risk': f"{optimization_result['expected_risk']:.2%}",
                'sharpe_ratio': f"{optimization_result['sharpe_ratio']:.2f}",
                'number_of_stocks': len(allocation),
                'total_expected_dividend': f"Rs. {total_expected_dividend:,.2f}",
                'portfolio_dividend_yield': f"{dividend_yield:.2%}"
            },
            'allocation': allocation,
            'sector_distribution': self._calculate_sector_distribution(allocation),
            'recommendations': self._generate_recommendations(optimization_result, user_profile)
        }

        return portfolio_summary

    def _calculate_sector_distribution(self, allocation):
        """Calculate sector-wise distribution"""
        sector_weights = {}
        for position in allocation.values():
            sector = position['sector']
            weight = position['weight']

            if sector in sector_weights:
                sector_weights[sector] += weight
            else:
                sector_weights[sector] = weight

        return sector_weights

    def _generate_recommendations(self, optimization_result, user_profile):
        """Generate personalized recommendations"""
        recommendations = []

        # Performance-based recommendations
        if optimization_result['sharpe_ratio'] > 1.0:
            recommendations.append("Excellent risk-adjusted returns expected. Consider this as a core holding.")
        elif optimization_result['sharpe_ratio'] < 0.5:
            recommendations.append(
                "Lower risk-adjusted returns. Consider reviewing your risk tolerance or sector preferences.")

        # Risk-based recommendations
        if user_profile.risk_tolerance == RiskTolerance.LOW:
            recommendations.append(
                "Conservative portfolio focused on stability. Consider dollar-cost averaging for regular investments.")
        elif user_profile.risk_tolerance == RiskTolerance.HIGH:
            recommendations.append(
                "Aggressive growth portfolio. Monitor regularly and be prepared for higher volatility.")

        # Diversification recommendations
        if len(optimization_result['eligible_symbols']) < 8:
            recommendations.append("Consider expanding sector preferences for better diversification.")

        return recommendations


class PortfolioVisualizer:
    def __init__(self):
        plt.style.use('default')
        sns.set_palette("husl")

    def plot_portfolio_allocation(self, portfolio_summary):
        """Create comprehensive portfolio visualization"""
        allocation = portfolio_summary['allocation']

        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))

        # 1. Stock allocation pie chart
        symbols = list(allocation.keys())
        weights = [allocation[symbol]['weight'] for symbol in symbols]

        ax1.pie(weights, labels=symbols, autopct='%1.1f%%', startangle=90)
        ax1.set_title('Portfolio Allocation by Stock')

        # 2. Sector distribution
        sector_dist = portfolio_summary['sector_distribution']
        sectors = list(sector_dist.keys())
        sector_weights = list(sector_dist.values())

        ax2.bar(sectors, sector_weights)
        ax2.set_title('Sector Distribution')
        ax2.set_ylabel('Weight')
        ax2.tick_params(axis='x', rotation=45)

        # 3. Risk-Return scatter
        expected_return = float(portfolio_summary['portfolio_metrics']['expected_annual_return'].strip('%')) / 100
        expected_risk = float(portfolio_summary['portfolio_metrics']['expected_annual_risk'].strip('%')) / 100

        ax3.scatter(expected_risk, expected_return, s=200, c='red', alpha=0.7)
        ax3.set_xlabel('Expected Risk')
        ax3.set_ylabel('Expected Return')
        ax3.set_title('Portfolio Risk-Return Profile')
        ax3.grid(True, alpha=0.3)

        # 4. Expected dividends
        companies = [allocation[symbol]['company_name'][:15] + '...' if len(allocation[symbol]['company_name']) > 15
                     else allocation[symbol]['company_name'] for symbol in symbols]
        dividends = [allocation[symbol]['expected_annual_dividend'] for symbol in symbols]

        ax4.barh(companies, dividends)
        ax4.set_title('Expected Annual Dividends')
        ax4.set_xlabel('Expected Dividend (Rs.)')

        plt.tight_layout()
        plt.show()

    def print_portfolio_report(self, portfolio_summary):
        """Print comprehensive portfolio report"""
        print("=" * 80)
        print("CSE PERSONALIZED INVESTMENT PORTFOLIO REPORT")
        print("=" * 80)

        # User Profile
        profile = portfolio_summary['user_profile']
        print(f"\nINVESTOR PROFILE:")
        print(f"{'Budget:':<25} Rs. {profile['budget']:,.2f}")
        print(f"{'Risk Tolerance:':<25} {profile['risk_tolerance'].title()}")
        print(f"{'Investment Horizon:':<25} {profile['investment_horizon'].title()}-term")

        if profile['preferred_sectors']:
            print(f"{'Preferred Sectors:':<25} {', '.join(profile['preferred_sectors'])}")

        # Portfolio Metrics
        print(f"\nPORTFOLIO PERFORMANCE METRICS:")
        metrics = portfolio_summary['portfolio_metrics']
        print(f"{'Expected Annual Return:':<25} {metrics['expected_annual_return']}")
        print(f"{'Expected Annual Risk:':<25} {metrics['expected_annual_risk']}")
        print(f"{'Sharpe Ratio:':<25} {metrics['sharpe_ratio']}")
        print(f"{'Portfolio Dividend Yield:':<25} {metrics['portfolio_dividend_yield']}")
        print(f"{'Total Expected Dividend:':<25} {metrics['total_expected_dividend']}")
        print(f"{'Number of Stocks:':<25} {metrics['number_of_stocks']}")

        # Allocation Details
        print(f"\nPORTFOLIO ALLOCATION:")
        print(
            f"{'Symbol':<8} {'Company':<30} {'Sector':<12} {'Weight':<8} {'Amount (Rs.)':<15} {'Shares':<8} {'Exp. Dividend':<12}")
        print("-" * 110)

        for symbol, details in portfolio_summary['allocation'].items():
            company_short = details['company_name'][:28] + '..' if len(details['company_name']) > 30 else details[
                'company_name']
            sector_short = details['sector'][:10] + '..' if len(details['sector']) > 12 else details['sector']

            print(f"{symbol:<8} {company_short:<30} {sector_short:<12} {details['weight']:>6.1%} "
                  f"{details['amount']:>12,.0f} {details['shares']:>6} Rs.{details['expected_annual_dividend']:>8,.0f}")

        # Sector Distribution
        print(f"\nSECTOR DISTRIBUTION:")
        for sector, weight in portfolio_summary['sector_distribution'].items():
            print(f"{'  ' + sector:<25} {weight:>6.1%}")

        # Recommendations
        print(f"\nRECOMMENDATIONS:")
        for i, recommendation in enumerate(portfolio_summary['recommendations'], 1):
            print(f"{i}. {recommendation}")

        print("\n" + "=" * 80)


# User Interface Functions
def collect_user_input(available_sectors: List[str]):
    """Interactive user input collection with industry filters"""
    print("=" * 60)
    print("CSE PERSONALIZED PORTFOLIO GENERATOR")
    print("=" * 60)

    # Budget
    while True:
        try:
            budget = float(input("\nEnter your investment budget (Rs.): "))
            if budget > 0:
                break
            else:
                print("Please enter a positive amount.")
        except ValueError:
            print("Please enter a valid number.")

    # Risk tolerance
    print("\nRisk Tolerance Levels:")
    print("1. Low - Conservative, focus on stability and dividends")
    print("2. Medium - Balanced growth and income approach")
    print("3. High - Aggressive growth, higher risk tolerance")

    while True:
        try:
            risk_choice = int(input("Select your risk tolerance (1-3): "))
            if risk_choice in [1, 2, 3]:
                risk_mapping = {1: RiskTolerance.LOW, 2: RiskTolerance.MEDIUM, 3: RiskTolerance.HIGH}
                risk_tolerance = risk_mapping[risk_choice]
                break
            else:
                print("Please select 1, 2, or 3.")
        except ValueError:
            print("Please enter a valid number.")

    # Investment horizon
    print("\nInvestment Horizon:")
    print("1. Short-term (6 months - 1 year)")
    print("2. Medium-term (1-3 years)")
    print("3. Long-term (3+ years)")

    while True:
        try:
            horizon_choice = int(input("Select your investment horizon (1-3): "))
            if horizon_choice in [1, 2, 3]:
                horizon_mapping = {1: InvestmentHorizon.SHORT, 2: InvestmentHorizon.MEDIUM, 3: InvestmentHorizon.LONG}
                investment_horizon = horizon_mapping[horizon_choice]
                break
            else:
                print("Please select 1, 2, or 3.")
        except ValueError:
            print("Please enter a valid number.")

    # Industry filters (predefined quick picks + full sector list)
    quick_sectors = ['Banking', 'Finance', 'Insurance', 'Manufacturing', 'Telecommunications']
    available = sorted(set([s.strip() for s in available_sectors if s and isinstance(s, str)]))

    print("\nIndustry Filters (optional):")
    print("Quick picks:")
    for i, s in enumerate(quick_sectors, start=1):
        print(f"  {i}. {s}")
    print(f"  {len(quick_sectors) + 1}. Choose from full available sectors")
    print("  0. Skip / No preference")

    while True:
        sel = input("Select industry by number (you can comma-separate multiple choices): ").strip()
        if not sel:
            preferred_sectors = None
            break
        try:
            choices = [c.strip() for c in sel.split(',') if c.strip()]
            selected = []
            for choice in choices:
                if choice == '0':
                    selected = []
                    break
                idx = int(choice)
                if 1 <= idx <= len(quick_sectors):
                    selected.append(quick_sectors[idx - 1])
                elif idx == len(quick_sectors) + 1:
                    # show full list
                    print("\nFull available sectors:")
                    for j, sec in enumerate(available, start=1):
                        print(f"  {j}. {sec}")
                    picked = input("Enter numbers of sectors from the list separated by commas (or press Enter to skip): ").strip()
                    if picked:
                        picked_idxs = [int(x.strip()) for x in picked.split(',') if x.strip()]
                        for pi in picked_idxs:
                            if 1 <= pi <= len(available):
                                selected.append(available[pi - 1])
                else:
                    print(f"Invalid choice: {choice}")
            preferred_sectors = selected if selected else None
            break
        except ValueError:
            print("Please enter valid numbers separated by commas.")

    # Exclude sectors (optional)
    print("\nExclude Sectors (optional):")
    print("Enter sectors to exclude separated by commas, or press Enter to skip:")
    exclude_input = input().strip()
    exclude_sectors = [s.strip() for s in exclude_input.split(',')] if exclude_input else None

    # Minimum dividend yield (optional)
    print("\nMinimum Dividend Yield (optional):")
    print("Enter minimum dividend yield as percentage (e.g., 3 for 3%), or press Enter for no minimum:")

    dividend_input = input().strip()
    min_dividend_yield = float(dividend_input) / 100 if dividend_input else 0.0

    # Normalize small variations in sector names (case-insensitive)
    def _normalize(list_in):
        if not list_in:
            return None
        normalized = []
        lower_available = {s.lower(): s for s in available}
        for item in list_in:
            if not item:
                continue
            itm = item.strip()
            # direct case-insensitive match
            if itm.lower() in lower_available:
                normalized.append(lower_available[itm.lower()])
                continue
            # substring match
            found = False
            for k_low, orig in lower_available.items():
                if itm.lower() in k_low or k_low in itm.lower():
                    normalized.append(orig)
                    found = True
                    break
            if not found:
                # keep as provided
                normalized.append(itm)
        return list(dict.fromkeys(normalized))  # deduplicate preserving order

    preferred_sectors = _normalize(preferred_sectors)
    exclude_sectors = _normalize(exclude_sectors)

    return UserProfile(
        budget=budget,
        risk_tolerance=risk_tolerance,
        investment_horizon=investment_horizon,
        preferred_sectors=preferred_sectors,
        exclude_sectors=exclude_sectors,
        min_dividend_yield=min_dividend_yield
    )


# Main Application
def main():
    """Main application function"""
    print("Loading CSE market data...")

    # Initialize data processor (you'll need to provide your CSV file path)
    # For demo purposes, using sample data
    # Load Excel file
    data_file = "data_set.xlsx"
    data_processor = CSEDataProcessor(data_file_path=data_file)

    print(f"Data loaded successfully!")

    # Collect user input
    user_profile = collect_user_input(data_processor.df['Sector'].unique())

    print("\nGenerating your personalized portfolio...")

    # Generate portfolio
    generator = PortfolioGenerator(data_processor)
    portfolio_summary = generator.generate_portfolio(user_profile)

    if portfolio_summary:
        print("\nPortfolio generated successfully!\n")

        # Display results
        visualizer = PortfolioVisualizer()
        visualizer.print_portfolio_report(portfolio_summary)

        # Ask if user wants to see charts
        show_charts = input("\nWould you like to see portfolio visualizations? (y/n): ").lower().strip()
        if show_charts == 'y':
            visualizer.plot_portfolio_allocation(portfolio_summary)

        # Save portfolio option
        save_portfolio = input("\nWould you like to save this portfolio? (y/n): ").lower().strip()
        if save_portfolio == 'y':
            import json
            filename = f"cse_portfolio_{user_profile.risk_tolerance.value}_{user_profile.budget:.0f}.json"

            # Convert to JSON-serializable format
            json_portfolio = {
                'user_profile': {
                    'budget': portfolio_summary['user_profile']['budget'],
                    'risk_tolerance': portfolio_summary['user_profile']['risk_tolerance'],
                    'investment_horizon': portfolio_summary['user_profile']['investment_horizon'],
                    'preferred_sectors': portfolio_summary['user_profile'].get('preferred_sectors'),
                    'exclude_sectors': portfolio_summary['user_profile'].get('exclude_sectors')
                },
                'portfolio_metrics': portfolio_summary['portfolio_metrics'],
                'allocation': {k: {
                    'company_name': v['company_name'],
                    'sector': v['sector'],
                    'weight': float(v['weight']),
                    'amount': float(v['amount']),
                    'shares': int(v['shares']),
                    'expected_annual_dividend': float(v['expected_annual_dividend'])
                } for k, v in portfolio_summary['allocation'].items()},
                'recommendations': portfolio_summary['recommendations']
            }

            with open(filename, 'w') as f:
                json.dump(json_portfolio, f, indent=2)

            print(f"Portfolio saved to {filename}")

    else:
        print("Failed to generate portfolio. Please try with different parameters.")


if __name__ == "__main__":
    main()