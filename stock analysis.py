import numpy as np
import pandas as pd
import yfinance as yf
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
import warnings
from scipy import stats
from scipy.optimize import minimize
import requests
from io import StringIO
from sklearn.metrics import mean_squared_error
import plotly.graph_objects as go
from plotly.subplots import make_subplots

warnings.filterwarnings('ignore')
plt.style.use('seaborn-v0_8')

class StockPredictor:
    def __init__(self, tickers, start_date, end_date, market_ticker='^GSPC'):
        """
        Initialize the StockPredictor with stock tickers and date range.
        
        Args:
            tickers (list): List of stock tickers for the portfolio.
            start_date (datetime): The start date for fetching data.
            end_date (datetime): The end date for fetching data.
            market_ticker (str): The ticker for the market index (e.g., S&P 500).
        """
        self.tickers = tickers
        self.market_ticker = market_ticker
        # Combine portfolio tickers and market ticker for a single download process
        self.all_tickers = tickers + [market_ticker]
        self.start_date = start_date
        self.end_date = end_date
        self.stock_data = {}
        self.returns = pd.DataFrame()
        self.ff_factors = pd.DataFrame()
        self.risk_free_rate = 0.02  # Default 2% annual risk-free rate
        
    def fetch_stock_data(self):
        """
        Fetch stock and market price data from Yahoo Finance using a single, robust method.
        """
        print("Fetching stock data...")
        for ticker in self.all_tickers:
            try:
                stock = yf.download(
                    ticker,
                    start=self.start_date,
                    end=self.end_date,
                    auto_adjust=False, # Keep 'Adj Close' for compatibility
                    progress=False
                )
                if stock.empty or 'Adj Close' not in stock.columns:
                    raise ValueError("Data is empty or 'Adj Close' column is missing")
                
                self.stock_data[ticker] = stock['Adj Close'].dropna()
                print(f"✓ {ticker} data fetched successfully")
            except Exception as e:
                print(f"✗ Error fetching {ticker}: {e}")

        # Validate that the market series was successfully fetched before proceeding
        if self.market_ticker not in self.stock_data:
            raise RuntimeError("Market data could not be fetched; cannot compute Market returns.")

    def calculate_returns(self):
        """
        Calculate daily returns for all stocks and the market index.
        """
        print("Calculating returns...")
        
        # ⚠️ Check if stock_data dictionary is empty
        if not self.stock_data:
            raise ValueError("Stock data is empty. Cannot calculate returns.")

        # Consolidate all 'Adj Close' series into a single DataFrame.
        # This is a more robust method as pandas handles index alignment.
        prices_df = pd.concat(self.stock_data, axis=1)
        
        # Rename the market ticker column to 'Market' for consistency.
        if self.market_ticker in prices_df.columns:
            prices_df = prices_df.rename(columns={self.market_ticker: 'Market'})
        
        # Ensure there are at least two rows to calculate a return.
        if len(prices_df) < 2:
            raise ValueError("Not enough data to calculate returns. Need at least two data points.")
            
        # Calculate returns on the entire DataFrame at once and drop the first NaN row.
        self.returns = prices_df.pct_change().dropna()

        # Ensure the required columns exist after calculation
        if 'Market' not in self.returns.columns:
             raise RuntimeError("Market returns column is missing after calculation.")
        
        print(f"✓ Returns calculated for {len(self.returns)} trading days")

    def create_synthetic_ff_factors(self):
        """
        Create synthetic Fama-French factors for demonstration.
        In practice, you would download these from Kenneth French's website.
        """
        print("Creating synthetic Fama-French factors...")
        
        dates = self.returns.index
        n_periods = len(dates)
        
        np.random.seed(42)
        
        # Market factor (Rm - Rf)
        # ⚠️ FIX: Use .squeeze() to ensure the result is 1-dimensional.
        market_excess_returns = self.returns['Market'] - self.risk_free_rate/252
        mkt_rf = market_excess_returns.squeeze()

        # Other factors are generated synthetically
        smb = np.random.normal(0.0002, 0.008, n_periods)
        hml = np.random.normal(0.0001, 0.006, n_periods)
        rmw = np.random.normal(0.0001, 0.005, n_periods)
        cma = np.random.normal(-0.0001, 0.004, n_periods)
        
        self.ff_factors = pd.DataFrame({
            'Mkt-RF': mkt_rf,
            'SMB': smb,
            'HML': hml,
            'RMW': rmw,
            'CMA': cma,
            'RF': self.risk_free_rate/252
        }, index=dates)
        
        print("✓ Fama-French factors created")

    def capm_regression(self, ticker):
        """
        Perform CAPM regression for a single stock.
        Returns: alpha, beta, r_squared, predictions, residuals.
        """
        # ⚠️ FIX: Add a check at the beginning to ensure there are enough data points
        # to perform a regression. This prevents errors if self.returns has only one row.
        if len(self.returns) < 2:
            print(f"⚠️ Warning: Not enough returns data ({len(self.returns)} rows) to run regression for {ticker}.")
            return {
                'alpha': np.nan, 'beta': np.nan, 'r_squared': np.nan, 'p_value': np.nan,
                'predictions': pd.Series(), 'residuals': pd.Series(), 'actual': pd.Series()
            }

        stock_returns = self.returns[ticker]
        market_returns = self.returns['Market']
        
        # Calculate excess returns
        stock_excess = stock_returns - self.risk_free_rate/252
        market_excess = market_returns - self.risk_free_rate/252
        
        # Combine into a DataFrame to ensure alignment and remove any NaNs
        data = pd.DataFrame({
            'stock_excess': stock_excess,
            'market_excess': market_excess
        }).dropna()
        
        # This second check is still valuable for handling non-overlapping data
        if len(data) < 2:
            print(f"⚠️ Warning: Not enough overlapping data for {ticker} to run CAPM regression.")
            return {
                'alpha': np.nan, 'beta': np.nan, 'r_squared': np.nan, 'p_value': np.nan,
                'predictions': pd.Series(), 'residuals': pd.Series(), 'actual': pd.Series()
            }

        # Perform linear regression on the cleaned, aligned data
        slope, intercept, r_value, p_value, std_err = stats.linregress(
            x=data['market_excess'], 
            y=data['stock_excess']
        )
        
        beta = slope
        alpha = intercept
        r_squared = r_value ** 2
        
        # Get predictions and residuals based on the

    def fama_french_regression(self, ticker, model='3factor'):
        """
        Perform Fama-French regression.
        model: '3factor' or '5factor'.
        """
        stock_returns = self.returns[ticker]
        stock_excess = stock_returns - self.ff_factors['RF']
        
        if model == '3factor':
            factor_names = ['Mkt-RF', 'SMB', 'HML']
        else:  # 5factor
            factor_names = ['Mkt-RF', 'SMB', 'HML', 'RMW', 'CMA']
            
        X = self.ff_factors[factor_names].values
        
        # Add an intercept to the model
        X = np.column_stack([np.ones(len(X)), X])
        
        # OLS regression to find coefficients
        coeffs = np.linalg.lstsq(X, stock_excess, rcond=None)[0]
        
        alpha = coeffs[0]
        factor_loadings = coeffs[1:]
        
        # Calculate predictions, residuals, and R-squared
        predictions = X @ coeffs
        residuals = stock_excess - predictions
        ss_res = np.sum(residuals ** 2)
        ss_tot = np.sum((stock_excess - np.mean(stock_excess)) ** 2)
        r_squared = 1 - (ss_res / ss_tot)
        
        return {
            'alpha': alpha,
            'factor_loadings': dict(zip(factor_names, factor_loadings)),
            'r_squared': r_squared,
            'predictions': pd.Series(predictions, index=stock_excess.index),
            'residuals': pd.Series(residuals, index=stock_excess.index),
            'actual': stock_excess
        }

    def run_all_models(self):
        """
        Run CAPM and Fama-French models for all portfolio stocks.
        """
        print("Running model regressions...")
        
        self.capm_results = {}
        self.ff3_results = {}
        self.ff5_results = {}
        
        for ticker in self.tickers:
            if ticker in self.returns.columns:
                print(f"Processing {ticker}...")
                self.capm_results[ticker] = self.capm_regression(ticker)
                self.ff3_results[ticker] = self.fama_french_regression(ticker, '3factor')
                self.ff5_results[ticker] = self.fama_french_regression(ticker, '5factor')
        
        print("✓ All models completed")

    def calculate_model_accuracy(self):
        """
        Calculate accuracy metrics (R-squared, MSE) for all models.
        """
        accuracy_results = {}
        
        for ticker in self.tickers:
            if ticker in self.capm_results:
                # CAPM accuracy
                capm_r2 = self.capm_results[ticker]['r_squared']
                capm_mse = mean_squared_error(
                    self.capm_results[ticker]['actual'],
                    self.capm_results[ticker]['predictions']
                )
                
                # FF3 accuracy
                ff3_r2 = self.ff3_results[ticker]['r_squared']
                ff3_mse = mean_squared_error(
                    self.ff3_results[ticker]['actual'],
                    self.ff3_results[ticker]['predictions']
                )
                
                # FF5 accuracy
                ff5_r2 = self.ff5_results[ticker]['r_squared']
                ff5_mse = mean_squared_error(
                    self.ff5_results[ticker]['actual'],
                    self.ff5_results[ticker]['predictions']
                )
                
                accuracy_results[ticker] = {
                    'CAPM_R2': capm_r2, 'CAPM_Accuracy': capm_r2 * 100, 'CAPM_MSE': capm_mse,
                    'FF3_R2': ff3_r2, 'FF3_Accuracy': ff3_r2 * 100, 'FF3_MSE': ff3_mse,
                    'FF5_R2': ff5_r2, 'FF5_Accuracy': ff5_r2 * 100, 'FF5_MSE': ff5_mse
                }
        
        self.accuracy_results = pd.DataFrame(accuracy_results).T
        return self.accuracy_results

    def portfolio_optimization(self):
        """
        Perform portfolio optimization to find weights for the maximum Sharpe ratio.
        """
        print("Optimizing portfolio...")
        
        returns_data = self.returns[self.tickers]
        expected_returns = returns_data.mean() * 252  # Annualized
        cov_matrix = returns_data.cov() * 252       # Annualized
        
        n_assets = len(self.tickers)
        
        def portfolio_stats(weights):
            p_return = np.sum(expected_returns * weights)
            p_volatility = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))
            sharpe = (p_return - self.risk_free_rate) / p_volatility
            return p_return, p_volatility, sharpe
        
        def negative_sharpe(weights):
            return -portfolio_stats(weights)[2]
        
        # Constraints: weights must sum to 1. Bounds: weights are between 0 and 1.
        constraints = {'type': 'eq', 'fun': lambda x: np.sum(x) - 1}
        bounds = tuple((0, 1) for _ in range(n_assets))
        initial_guess = np.array([1/n_assets] * n_assets)
        
        # Optimization using Sequential Least Squares Programming (SLSQP)
        result = minimize(negative_sharpe, initial_guess, method='SLSQP',
                          bounds=bounds, constraints=constraints)
        
        optimal_weights = result.x
        opt_return, opt_volatility, opt_sharpe = portfolio_stats(optimal_weights)
        
        self.optimal_portfolio = {
            'weights': dict(zip(self.tickers, optimal_weights)),
            'expected_return': opt_return,
            'volatility': opt_volatility,
            'sharpe_ratio': opt_sharpe
        }
        
        print(f"✓ Optimal Sharpe Ratio: {opt_sharpe:.2f}")
        return self.optimal_portfolio

    def generate_efficient_frontier(self, num_portfolios=100):
        """
        Generate the efficient frontier by minimizing volatility for a range of target returns.
        """
        print("Generating efficient frontier...")
        
        returns_data = self.returns[self.tickers]
        expected_returns = returns_data.mean() * 252
        cov_matrix = returns_data.cov() * 252
        n_assets = len(self.tickers)

        target_returns = np.linspace(expected_returns.min(), expected_returns.max(), num_portfolios)
        efficient_portfolios = []

        for target in target_returns:
            def objective(weights):
                return np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))

            constraints = [
                {'type': 'eq', 'fun': lambda x: np.sum(x) - 1},
                {'type': 'eq', 'fun': lambda x: np.sum(expected_returns * x) - target}
            ]
            bounds = tuple((0, 1) for _ in range(n_assets))
            initial_guess = np.array([1/n_assets] * n_assets)
            
            result = minimize(objective, initial_guess, method='SLSQP', bounds=bounds, constraints=constraints)
            
            if result.success:
                efficient_portfolios.append({'return': target, 'volatility': result.fun})
        
        self.efficient_frontier = pd.DataFrame(efficient_portfolios)
        print("✓ Efficient frontier generated")
        return self.efficient_frontier

    def plot_results(self):
        """
        Create a comprehensive dashboard of visualizations using Plotly.
        """
        fig = make_subplots(
            rows=3, cols=2,
            subplot_titles=[
                'Stock Price Performance (Normalized)', 'Model R-Squared Comparison',
                'CAPM: Beta vs. Annualized Return', 'Efficient Frontier & Optimal Portfolio',
                'Fama-French 5-Factor Loadings', 'Optimal Portfolio Weights'
            ],
            specs=[[{}, {}], [{}, {}], [{}, {}]]
        )

        # 1. Stock price performance
        for ticker in self.tickers:
            if ticker in self.stock_data:
                normalized = self.stock_data[ticker] / self.stock_data[ticker].iloc[0] * 100
                fig.add_trace(go.Scatter(x=normalized.index, y=normalized, mode='lines', name=ticker), row=1, col=1)

        # 2. Model accuracy comparison
        accuracy_data = self.accuracy_results
        models = ['CAPM_R2', 'FF3_R2', 'FF5_R2']
        model_names = ['CAPM', 'FF3', 'FF5']
        for ticker in accuracy_data.index:
            fig.add_trace(go.Bar(x=model_names, y=accuracy_data.loc[ticker, models], name=ticker), row=1, col=2)
        fig.update_layout(barmode='group', row=1, col=2)

        # 3. CAPM Beta vs Returns
        betas = [self.capm_results[t]['beta'] for t in self.tickers]
        returns = [self.returns[t].mean() * 252 for t in self.tickers]
        fig.add_trace(go.Scatter(
            x=betas, y=returns, mode='markers+text', text=self.tickers,
            textposition="top center", marker=dict(size=10)
        ), row=2, col=1)

        # 4. Efficient frontier
        if hasattr(self, 'efficient_frontier'):
            fig.add_trace(go.Scatter(
                x=self.efficient_frontier['volatility'], y=self.efficient_frontier['return'],
                mode='lines', name='Efficient Frontier', line=dict(color='blue', width=2)
            ), row=2, col=2)
            fig.add_trace(go.Scatter(
                x=[self.optimal_portfolio['volatility']], y=[self.optimal_portfolio['expected_return']],
                mode='markers', name='Optimal Portfolio',
                marker=dict(size=15, color='red', symbol='star')
            ), row=2, col=2)

        # 5. Factor loadings for FF5 model
        if hasattr(self, 'ff5_results'):
            ff5_loadings = pd.DataFrame({t: r['factor_loadings'] for t, r in self.ff5_results.items()}).T
            for factor in ff5_loadings.columns:
                fig.add_trace(go.Bar(x=ff5_loadings.index, y=ff5_loadings[factor], name=factor), row=3, col=1)
            fig.update_layout(barmode='group', row=3, col=1)

        # 6. Portfolio weights
        if hasattr(self, 'optimal_portfolio'):
            weights = pd.Series(self.optimal_portfolio['weights'])
            fig.add_trace(go.Bar(x=weights.index, y=weights.values * 100, name='Weights'), row=3, col=2)

        # Update layout and axes
        fig.update_layout(height=1200, title_text="Comprehensive Financial Model Analysis", showlegend=True)
        fig.update_yaxes(title_text="Normalized Price", row=1, col=1)
        fig.update_yaxes(title_text="R-Squared", row=1, col=2)
        fig.update_xaxes(title_text="Beta", row=2, col=1)
        fig.update_yaxes(title_text="Annualized Return", row=2, col=1, tickformat='.2%')
        fig.update_xaxes(title_text="Volatility (Std. Dev)", row=2, col=2, tickformat='.2%')
        fig.update_yaxes(title_text="Expected Return", row=2, col=2, tickformat='.2%')
        fig.update_yaxes(title_text="Factor Loading", row=3, col=1)
        fig.update_xaxes(title_text="Stock", row=3, col=2)
        fig.update_yaxes(title_text="Weight in Portfolio (%)", row=3, col=2)
        
        fig.show()

    def print_results_summary(self):
        """
        Print a comprehensive summary of the analysis results.
        """
        print("\n" + "="*80)
        print("FINANCIAL MODEL ANALYSIS - RESULTS SUMMARY")
        print("="*80)
        
        # Model accuracy summary
        print("\n📊 MODEL ACCURACY COMPARISON (R-Squared):")
        print("-" * 40)
        if not hasattr(self, 'accuracy_results'):
            self.calculate_model_accuracy()
        
        avg_capm_acc = self.accuracy_results['CAPM_R2'].mean()
        avg_ff3_acc = self.accuracy_results['FF3_R2'].mean()
        avg_ff5_acc = self.accuracy_results['FF5_R2'].mean()
        
        print(f"Average CAPM R-Squared:      {avg_capm_acc:.3f}")
        print(f"Average FF3 R-Squared:       {avg_ff3_acc:.3f}")
        print(f"Average FF5 R-Squared:       {avg_ff5_acc:.3f}")
        
        print("\nDetailed R-Squared by Stock:")
        print(self.accuracy_results[['CAPM_R2', 'FF3_R2', 'FF5_R2']].round(3))
        
        # CAPM Results
        print("\n🎯 CAPM RESULTS:")
        print("-" * 40)
        capm_summary = pd.DataFrame({
            ticker: {
                'Alpha (annual %)': self.capm_results[ticker]['alpha'] * 252 * 100,
                'Beta': self.capm_results[ticker]['beta'],
                'R-Squared': self.capm_results[ticker]['r_squared']
            } for ticker in self.capm_results.keys()
        }).T
        print(capm_summary.round(3))
        
        # Portfolio Optimization Results
        print("\n💼 PORTFOLIO OPTIMIZATION RESULTS:")
        print("-" * 40)
        print(f"Optimal Sharpe Ratio:        {self.optimal_portfolio['sharpe_ratio']:.3f}")
        print(f"Expected Annual Return:      {self.optimal_portfolio['expected_return']*100:.2f}%")
        print(f"Annual Volatility:           {self.optimal_portfolio['volatility']*100:.2f}%")
        
        print("\nOptimal Portfolio Weights:")
        for ticker, weight in self.optimal_portfolio['weights'].items():
            print(f"  {ticker:<8}: {weight*100:>6.2f}%")
        
        # Risk Analysis
        print("\n⚠️ RISK ANALYSIS:")
        print("-" * 40)
        portfolio_beta = sum(
            self.capm_results[ticker]['beta'] * self.optimal_portfolio['weights'][ticker]
            for ticker in self.tickers if ticker in self.capm_results
        )
        print(f"Portfolio Beta:              {portfolio_beta:.3f}")
        
        high_beta_stocks = [t for t, r in self.capm_results.items() if r['beta'] > 1.2]
        print(f"High Beta Stocks (>1.2):     {', '.join(high_beta_stocks) if high_beta_stocks else 'None'}")
        print("\n" + "="*80)


# Main execution block
def main():
    """
    Main execution function to run the entire analysis pipeline.
    """
    print("🚀 Starting Stock Prediction Analysis")
    print("="*50)
    
    # Define parameters
    tickers = ['AAPL', 'GOOGL', 'MSFT', 'TSLA', 'AMZN', 'NVDA']
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365*5)  # Use 5 years of data for more robust stats
    
    # Initialize predictor
    predictor = StockPredictor(tickers, start_date, end_date, market_ticker='^GSPC')
    
    try:
        # 1. Data collection
        predictor.fetch_stock_data()
        
        # 2. Preprocessing
        predictor.calculate_returns()
        
        # 3. Factor Creation
        predictor.create_synthetic_ff_factors()
        
        # 4. Modeling
        predictor.run_all_models()
        
        # 5. Optimization
        predictor.portfolio_optimization()
        predictor.generate_efficient_frontier()
        
        # 6. Reporting
        predictor.print_results_summary()
        predictor.plot_results()
        
        print("\n✅ Analysis completed successfully!")
        
    except Exception as e:
        print(f"❌ A critical error occurred during analysis: {e}")
        raise

if __name__ == "__main__":
    main()