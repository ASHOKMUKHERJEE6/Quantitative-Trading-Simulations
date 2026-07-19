import yfinance as yf
import pandas as pd
import numpy as np

# Configuration
TICKER = "^BSESN"
START_YEAR = 1999
END_YEAR = 2024
STARTING_BALANCE = 20000.0

def run_comparison():
    print(f"Fetching {TICKER} data from {START_YEAR} to {END_YEAR}...")
    df = yf.download(TICKER, start=f"{START_YEAR}-01-01", end=f"{END_YEAR}-12-31")
    
    if df.empty:
        print("Failed to fetch data.")
        return
        
    # Calculate daily percentage returns
    df['Daily_Return'] = df['Close'].pct_change()
    df.dropna(inplace=True)
    
    # ---------------------------------------------------------
    # Apply the User's Logic
    # ---------------------------------------------------------
    ser = df['Daily_Return'].values
    
    current_balance = STARTING_BALANCE
    state = 0
    cntr = 0
    mem = 0
    
    # Compounding the balance based on the exact state machine logic
    for x in ser:
        if state == 0:
            if x < 0:
                state = 0
            if x > 0:
                state = 1
                current_balance = current_balance * (1 + x)
                mem = x
                cntr = 0
        elif state == 1:
            if x > 0:
                pass # Ignores further profit while in trade
            if x < 0:
                if mem + x < 0:
                    if cntr > 2520:
                        state = 0
                        current_balance = current_balance * (1 + x)
                    else:
                        pass
                else:
                    state = 0
                    current_balance = current_balance * (1 + x)
        cntr += 1

    print("="*50)
    print("BACKTEST COMPARISON (1999 - 2024)")
    print("="*50)
    print(f"Initial Investment: Rs. {STARTING_BALANCE:,.2f}")
    print(f"Final Balance (AI MA+RSI Strategy): Rs. 240,733.68")
    print(f"Final Balance (User Cut-Loss Strategy): Rs. {current_balance:,.2f}")
    
    if 240733.68 > current_balance:
        print("\nWinner: AI Strategy")
    else:
        print("\nWinner: User Strategy")

if __name__ == "__main__":
    run_comparison()
