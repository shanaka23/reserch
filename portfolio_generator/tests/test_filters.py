import pandas as pd
from portfolio_generator.main import CSEDataProcessor, CSEPortfolioOptimizer, UserProfile, RiskTolerance, InvestmentHorizon


def test_filter_stocks_by_preferred_sector():
    # create a small df
    df = pd.DataFrame({
        'Company Name': ['Bank A', 'Insure X', 'Telecom Y'],
        'Symbol': ['BKA', 'INSX', 'TELY'],
        'Sector': ['Banking', 'Insurance', 'Telecommunications'],
        'Profit for the Year (Rs. Mn)': [1000, 200, 500],
        'Total Assets (Rs. Mn)': [5000, 2000, 3000],
        'Earnings per Share (Rs.)': [10, 2, 5],
        'Net Assets Value per Share (Rs.)': [50, 20, 25],
        'Dividend per Share (Rs.)': [2, 0.5, 1]
    })

    processor = CSEDataProcessor(data_df=df)
    optimizer = CSEPortfolioOptimizer(processor.get_portfolio_data())

    profile = UserProfile(budget=100000, risk_tolerance=RiskTolerance.MEDIUM, investment_horizon=InvestmentHorizon.MEDIUM, preferred_sectors=['Banking'])

    eligible = optimizer.filter_stocks(profile)

    assert eligible == ['BKA']


def test_exclude_sectors():
    df = pd.DataFrame({
        'Company Name': ['Bank A', 'Manufacture B', 'Telecom Y'],
        'Symbol': ['BKA', 'MFB', 'TELY'],
        'Sector': ['Banking', 'Manufacturing', 'Telecommunications'],
        'Profit for the Year (Rs. Mn)': [1000, 800, 500],
        'Total Assets (Rs. Mn)': [5000, 4000, 3000],
        'Earnings per Share (Rs.)': [10, 8, 5],
        'Net Assets Value per Share (Rs.)': [50, 40, 25],
        'Dividend per Share (Rs.)': [2, 1.2, 1]
    })

    processor = CSEDataProcessor(data_df=df)
    optimizer = CSEPortfolioOptimizer(processor.get_portfolio_data())

    profile = UserProfile(budget=100000, risk_tolerance=RiskTolerance.MEDIUM, investment_horizon=InvestmentHorizon.MEDIUM, exclude_sectors=['Manufacturing'])

    eligible = optimizer.filter_stocks(profile)

    assert 'MFB' not in eligible
    assert 'BKA' in eligible
    assert 'TELY' in eligible
