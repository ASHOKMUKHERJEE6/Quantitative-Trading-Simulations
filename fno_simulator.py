import yfinance as yf
import pandas as pd
import numpy as np

TICKER = "^BSESN"
START_YEAR = 1999
END_YEAR = 2024
STARTING_BALANCE = 20000.0
LEVERAGE = 5.0 # 5x Leverage

def run_fno_simulation(ser, entry_thresh, cntr_thresh, use_trailing, take_profit):
    current_balance = STARTING_BALANCE
    state = 0
    cntr = 0
    mem = 0
    cumulative_profit = 0
    blown_up = False
    
    for x in ser:
        # Apply leverage to daily returns
        leveraged_return = x * LEVERAGE
        
        if state == 0:
            if leveraged_return < 0:
                state = 0
            if leveraged_return > entry_thresh:
                state = 1
                current_balance = current_balance * (1 + leveraged_return)
                mem = leveraged_return
                cumulative_profit = leveraged_return
                cntr = 0
        elif state == 1:
            cumulative_profit += leveraged_return
            
            # Check for Margin Call / Account Blow up
            # If the trade goes so far against us that the balance hits 0
            if current_balance * (1 + leveraged_return) <= 0:
                current_balance = 0
                blown_up = True
                break
                
            # Take Profit Logic
            if take_profit is not None and cumulative_profit >= take_profit:
                state = 0
                current_balance = current_balance * (1 + leveraged_return)
                continue
                
            if leveraged_return > 0:
                if use_trailing:
                    mem = max(mem, cumulative_profit)
            if leveraged_return < 0:
                if mem + leveraged_return < 0:
                    if cntr > cntr_thresh:
                        state = 0
                        current_balance = current_balance * (1 + leveraged_return)
                    else:
                        pass
                else:
                    state = 0
                    current_balance = current_balance * (1 + leveraged_return)
        cntr += 1
        
    return current_balance, blown_up

def run_simulator():
    print("Downloading dataset...")
    df = yf.download(TICKER, start=f"{START_YEAR}-01-01", end=f"{END_YEAR}-12-31")
    df['Daily_Return'] = df['Close'].pct_change()
    df.dropna(inplace=True)
    ser = df['Daily_Return'].values
    
    # Best Parameters from Optimization
    entry_thresh = 0.01   # 1%
    cntr_thresh = 50      # 50 days
    use_trailing = False
    take_profit = 0.05    # 5%
    
    balance, blown_up = run_fno_simulation(ser, entry_thresh, cntr_thresh, use_trailing, take_profit)
    
    print("="*50)
    print("F&O SYNTHETIC BACKTEST (1999 - 2024)")
    print(f"Leverage: {LEVERAGE}x")
    print("="*50)
    print(f"Initial Investment: Rs. {STARTING_BALANCE:,.2f}")
    
    if blown_up:
        print("\n🚨 MARGIN CALL DETECTED! 🚨")
        print("The market dropped too fast against your leveraged position.")
        print("Your account was completely wiped out.")
        print(f"Final Balance: Rs. 0.00")
    else:
        print(f"\nFinal Balance (F&O 5x): Rs. {balance:,.2f}")
        
    
if __name__ == "__main__":
    run_simulator()
