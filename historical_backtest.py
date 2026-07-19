import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os

# Configuration
TICKER = "^BSESN"  # BSE Sensex (Proxy for Indian F&O/Market)
START_YEAR = 1999
END_YEAR = 2024
STARTING_BALANCE = 20000.0

# Best Strategy Parameters found previously
SHORT_WINDOW = 12
LONG_WINDOW = 26
RSI_THRESHOLD = 30
RSI_PERIOD = 14

def compute_rsi(data, window=14):
    delta = data['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def run_backtest():
    print(f"Fetching {TICKER} data from {START_YEAR} to {END_YEAR}...")
    df = yf.download(TICKER, start=f"{START_YEAR}-01-01", end=f"{END_YEAR}-12-31")
    
    if df.empty:
        print("Failed to fetch data.")
        return
        
    df['SMA_S'] = df['Close'].rolling(window=SHORT_WINDOW).mean()
    df['SMA_L'] = df['Close'].rolling(window=LONG_WINDOW).mean()
    df['RSI'] = compute_rsi(df, window=RSI_PERIOD)
    
    df.dropna(inplace=True)
    
    df['Signal'] = 0
    # Buy signal: Fast MA > Slow MA AND RSI is recovering
    buy_condition = (df['SMA_S'] > df['SMA_L']) & (df['RSI'] > RSI_THRESHOLD)
    df.loc[buy_condition, 'Signal'] = 1
    
    # Calculate daily returns
    df['Daily_Return'] = df['Close'].pct_change()
    
    # Calculate strategy returns (we are invested when Signal == 1 yesterday)
    df['Strategy_Return'] = df['Signal'].shift(1) * df['Daily_Return']
    
    df.dropna(inplace=True)
    
    # Calculate year-by-year PnL
    df['Year'] = df.index.year
    
    yearly_pnl = {}
    
    current_balance = STARTING_BALANCE
    
    years = sorted(df['Year'].unique())
    
    for year in years:
        year_data = df[df['Year'] == year]
        if year_data.empty:
            continue
            
        # Strategy return for the year
        # Compounding daily strategy returns
        year_multiplier = (1 + year_data['Strategy_Return']).prod()
        
        end_balance = current_balance * year_multiplier
        profit_loss = end_balance - current_balance
        
        yearly_pnl[year] = profit_loss
        current_balance = end_balance
        
    print(f"Final Balance after 50 years: {current_balance:,.2f}")
    
    # Plotting
    plot_yearly_pnl(yearly_pnl)

def plot_yearly_pnl(yearly_pnl):
    years = list(yearly_pnl.keys())
    pnls = list(yearly_pnl.values())
    
    colors = ['green' if pnl >= 0 else 'red' for pnl in pnls]
    
    plt.figure(figsize=(15, 8))
    plt.bar(years, pnls, color=colors)
    plt.title(f"25-Year Algorithmic Strategy P&L on Indian Market (Starting Capital: 20,000)", fontsize=16)
    plt.xlabel("Year", fontsize=12)
    plt.ylabel("Profit / Loss (Absolute Value)", fontsize=12)
    plt.grid(axis='y', linestyle='--', alpha=0.7)
    
    # Format Y axis with commas
    current_values = plt.gca().get_yticks()
    plt.gca().set_yticklabels(['{:,.0f}'.format(x) for x in current_values])
    
    plt.tight_layout()
    
    # Save to artifacts directory
    output_path = r"C:\Users\ASUS\.gemini\antigravity-ide\brain\2717296a-880c-4e6c-9248-19a00ce0dc81\pnl_chart.png"
    plt.savefig(output_path)
    print(f"Chart saved to {output_path}")

if __name__ == "__main__":
    run_backtest()
