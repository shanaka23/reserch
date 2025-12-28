from portfolio_generator.main import CSEDataProcessor, PortfolioGenerator, UserProfile, RiskTolerance, InvestmentHorizon

# Demo: Non-interactive run to validate sector filtering
if __name__ == '__main__':
    dp = CSEDataProcessor()  # uses sample data inside the class
    gen = PortfolioGenerator(dp)

    profile = UserProfile(
        budget=1000000,
        risk_tolerance=RiskTolerance.MEDIUM,
        investment_horizon=InvestmentHorizon.MEDIUM,
        preferred_sectors=['Banking']
    )

    summary = gen.generate_portfolio(profile)
    if summary:
        from pprint import pprint
        pprint(summary)
    else:
        print("Failed to generate demo portfolio")
