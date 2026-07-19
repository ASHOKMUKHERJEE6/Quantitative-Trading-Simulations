import yfinance as yf
import pandas as pd
import numpy as np

def run_trading_simulation(ticker="AAPL", initial_balance=10000.0, short_window=20, long_window=50):
    print(f"--- Starting Paper Trading Simulation for {ticker} ---")
    print(f"Initial Balance: ${initial_balance:,.2f}")
    
    # 1. Fetch Data
    print(f"Fetching historical data for {ticker}...")
    data = yf.download(ticker, start="2023-01-01", end="2024-01-01", progress=False)
    
    if data.empty:
        print("Error: Could not fetch data. Check your internet connection or the ticker symbol.")
        return
        
    if isinstance(data.columns, pd.MultiIndex):
        try:
            data.columns = data.columns.droplevel(1)
        except:
            pass

    # 2. Implement the Algorithm (Moving Average Crossover)
    print("Calculating Moving Averages and generating signals...")
    # Calculate Short-term and Long-term Simple Moving Averages (SMA)
    # Using 'Close' price for calculations
    close_prices = data['Close']
    
    # yfinance sometimes returns a DataFrame for Close if multiple tickers, but for one it's a Series.
    if isinstance(close_prices, pd.DataFrame):
        close_prices = close_prices.iloc[:, 0]
        
    data['SMA_Short'] = close_prices.rolling(window=short_window, min_periods=1).mean()
    data['SMA_Long'] = close_prices.rolling(window=long_window, min_periods=1).mean()
    
    # Generate Signals
    # 1.0 means Buy/Hold, 0.0 means Sell/Empty
    data['Signal'] = 0.0
    data.loc[data.index[short_window:], 'Signal'] = np.where(
        data['SMA_Short'].iloc[short_window:] > data['SMA_Long'].iloc[short_window:], 1.0, 0.0
    )
    
    # Calculate Positions (difference in signals)
    # +1 means Buy (crossed above), -1 means Sell (crossed below)
    data['Position'] = data['Signal'].diff()
    
    # 3. Simulate Trading
    balance = initial_balance
    shares_held = 0
    
    print("\n--- Trading Log ---")
    
    for index, row in data.iterrows():
        # Check if we should Buy
        if row['Position'] == 1.0:
            # Safely get the price
            if isinstance(row['Close'], pd.Series):
                price = float(row['Close'].iloc[0])
            else:
                price = float(row['Close'])
                
            # Buy as many shares as we can afford
            shares_to_buy = int(balance // price)
            if shares_to_buy > 0:
                cost = shares_to_buy * price
                balance -= cost
                shares_held += shares_to_buy
                print(f"{index.date()} | BUY  | {shares_to_buy:4d} shares @ ${price:.2f} | Balance: ${balance:,.2f}")
                
        # Check if we should Sell
        elif row['Position'] == -1.0:
            if isinstance(row['Close'], pd.Series):
                price = float(row['Close'].iloc[0])
            else:
                price = float(row['Close'])
                
            if shares_held > 0:
                revenue = shares_held * price
                balance += revenue
                print(f"{index.date()} | SELL | {shares_held:4d} shares @ ${price:.2f} | Balance: ${balance:,.2f}")
                shares_held = 0
                
    # 4. Final Calculation
    print("\n--- Simulation Results ---")
    final_close = close_prices.iloc[-1]
    final_price = float(final_close)
    final_portfolio_value = balance + (shares_held * final_price)
    
    profit = final_portfolio_value - initial_balance
    profit_percent = (profit / initial_balance) * 100
    
    print(f"Final Balance (Cash):   ${balance:,.2f}")
    print(f"Shares Held:            {shares_held} (Value: ${shares_held * final_price:,.2f})")
    print(f"Total Portfolio Value:  ${final_portfolio_value:,.2f}")
    print(f"Total Profit/Loss:      ${profit:,.2f} ({profit_percent:.2f}%)")

if __name__ == "__main__":
    # You can change the ticker to TSLA, MSFT, BTC-USD, etc.
    run_trading_simulation(ticker="AAPL", initial_balance=10000.0)
