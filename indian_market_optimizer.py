import yfinance as yf
import pandas as pd
import numpy as np
import itertools
import time

# --- CONFIGURATION ---
TICKERS = [
    "SUZLON.NS",   # Suzlon Energy (Penny / High Volatility)
    "YESBANK.NS",  # Yes Bank (Penny Stock)
    "IDEA.NS",     # Vodafone Idea (Penny Stock)
    "IRFC.NS",     # Indian Railway Finance Corp (Massive Growth)
    "ZOMATO.NS",   # Zomato (Volatile Tech)
    "ADANIENT.NS", # Adani Enterprises (High Volatility Large Cap)
]
INITIAL_BALANCE = 1000.0  # ₹1000 INR
START_DATE = "2023-01-01"
END_DATE = "2024-01-01"

def fetch_data(ticker):
    print(f"Fetching data for {ticker}...", flush=True)
    data = yf.download(ticker, start=START_DATE, end=END_DATE, progress=False)
    
    if data.empty:
        print("Failed to fetch data.")
        return None
        
    if isinstance(data.columns, pd.MultiIndex):
        try:
            data.columns = data.columns.droplevel(1)
        except:
            pass
            
    # We only need the Close price for Moving Average calculation
    close_prices = data['Close']
    if isinstance(close_prices, pd.DataFrame):
        close_prices = close_prices.iloc[:, 0]
        
    return pd.DataFrame({'Close': close_prices})

def vectorized_backtest(df, short_window, long_window, rsi_threshold=None):
    """
    High-speed vectorized backtest using Pandas.
    Executes in milliseconds instead of seconds.
    """
    # Create a copy to avoid SettingWithCopyWarning
    data = df.copy()
    
    # Calculate Indicators
    data['SMA_Short'] = data['Close'].rolling(window=short_window).mean()
    data['SMA_Long'] = data['Close'].rolling(window=long_window).mean()
    
    if rsi_threshold is not None:
        delta = data['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        data['RSI'] = 100 - (100 / (1 + rs))
        
        # Generate Signals (1 = Buy/Hold, 0 = Sell/Flat)
        # Condition: Short > Long AND RSI > threshold (momentum)
        data['Signal'] = np.where((data['SMA_Short'] > data['SMA_Long']) & (data['RSI'] > rsi_threshold), 1.0, 0.0)
    else:
        # Generate Signals (1 = Buy/Hold, 0 = Sell/Flat)
        data['Signal'] = np.where(data['SMA_Short'] > data['SMA_Long'], 1.0, 0.0)
    
    # Shift position by 1 day to prevent lookahead bias (buy at next day's open/close)
    data['Position'] = data['Signal'].shift(1)
    
    # Calculate daily returns of the stock
    data['Market_Returns'] = data['Close'].pct_change()
    
    # Calculate strategy returns (Market return * Position)
    # If we are holding (1), we get the market return. If flat (0), we get 0 return.
    data['Strategy_Returns'] = data['Position'] * data['Market_Returns']
    
    # Calculate cumulative returns
    # +1 to returns, then cumulative product
    data['Cumulative_Returns'] = (1 + data['Strategy_Returns']).cumprod()
    
    # Final Balance
    # Drop NAs to ensure valid final value
    valid_data = data.dropna(subset=['Cumulative_Returns'])
    if valid_data.empty:
        return INITIAL_BALANCE
        
    final_multiplier = valid_data['Cumulative_Returns'].iloc[-1]
    final_balance = INITIAL_BALANCE * final_multiplier
    
    return final_balance

def run_optimizer():
    # Define Parameter Grid for testing
    short_windows = list(range(2, 31, 2))      # 2 to 30
    long_windows = list(range(10, 101, 5))     # 10 to 100
    rsi_thresholds = list(range(30, 80, 10))   # 30, 40, 50, 60, 70
    
    # Generate all combinations
    combinations = list(itertools.product(short_windows, long_windows, rsi_thresholds))
    valid_combinations = [(s, l, r) for s, l, r in combinations if s < l]
    
    print(f"\n--- Running Multi-Stock Deep Optimizer ---")
    print(f"Testing {len(TICKERS)} Stocks.")
    print(f"Combinations per Stock: {len(valid_combinations):,}")
    print(f"Total Backtests to Run: {len(TICKERS) * len(valid_combinations):,}")
    
    best_profit = -float('inf')
    best_params = None
    best_balance = 0
    best_stock = None
    
    start_time = time.time()
    
    for ticker in TICKERS:
        df = fetch_data(ticker)
        if df is None or df.empty:
            continue
            
        print(f"Optimizing {ticker}...", flush=True)
        # Run the tests for this stock
        for short_w, long_w, rsi_thresh in valid_combinations:
            balance = vectorized_backtest(df, short_w, long_w, rsi_thresh)
            profit = balance - INITIAL_BALANCE
            
            if profit > best_profit:
                best_profit = profit
                best_params = (short_w, long_w, rsi_thresh)
                best_balance = balance
                best_stock = ticker

    end_time = time.time()
    
    print(f"\n--- Multi-Stock Optimization Complete ---")
    print(f"Time Taken: {end_time - start_time:.2f} seconds")
    print(f"\n--- THE ULTIMATE STRATEGY ---")
    print(f"Winning Stock:        {best_stock}")
    print(f"Short Moving Average: {best_params[0]} days")
    print(f"Long Moving Average:  {best_params[1]} days")
    print(f"RSI Buy Threshold:    > {best_params[2]}")
    
    profit_pct = (best_profit / INITIAL_BALANCE) * 100
    print(f"\nFinancial Results (Starting with Rs. {INITIAL_BALANCE:,.2f}):")
    print(f"Final Balance: Rs. {best_balance:,.2f}")
    print(f"Total Profit:  Rs. {best_profit:,.2f} ({profit_pct:.2f}%)")

if __name__ == "__main__":
    run_optimizer()
