import yfinance as yf
import pandas as pd
import numpy as np
import itertools

TICKER = "^BSESN"
START_YEAR = 1999
END_YEAR = 2024
STARTING_BALANCE = 20000.0

def run_strategy(ser, entry_thresh, cntr_thresh, use_trailing, take_profit):
    current_balance = STARTING_BALANCE
    state = 0
    cntr = 0
    mem = 0
    cumulative_profit = 0
    
    for x in ser:
        if state == 0:
            if x < 0:
                state = 0
            if x > entry_thresh:
                state = 1
                current_balance = current_balance * (1 + x)
                mem = x
                cumulative_profit = x
                cntr = 0
        elif state == 1:
            cumulative_profit += x
            
            # Take Profit Logic
            if take_profit is not None and cumulative_profit >= take_profit:
                state = 0
                current_balance = current_balance * (1 + x)
                continue
                
            if x > 0:
                if use_trailing:
                    mem = max(mem, cumulative_profit) # track peak
            if x < 0:
                if mem + x < 0:
                    if cntr > cntr_thresh:
                        state = 0
                        current_balance = current_balance * (1 + x)
                    else:
                        pass
                else:
                    state = 0
                    current_balance = current_balance * (1 + x)
        cntr += 1
        
    return current_balance

def run_optimizer():
    print("Downloading dataset...")
    df = yf.download(TICKER, start=f"{START_YEAR}-01-01", end=f"{END_YEAR}-12-31")
    df['Daily_Return'] = df['Close'].pct_change()
    df.dropna(inplace=True)
    ser = df['Daily_Return'].values
    
    # Grid Search Parameters
    entry_thresholds = [0.0, 0.005, 0.01, 0.02]
    cntr_thresholds = [10, 50, 100, 500, 1000, 2520]
    trailing_logic = [False, True]
    take_profits = [None, 0.05, 0.10, 0.20, 0.50]
    
    combinations = list(itertools.product(entry_thresholds, cntr_thresholds, trailing_logic, take_profits))
    print(f"Testing {len(combinations)} combinations...")
    
    best_balance = -1
    best_params = None
    
    for combo in combinations:
        entry_thresh, cntr_thresh, use_trailing, take_profit = combo
        balance = run_strategy(ser, entry_thresh, cntr_thresh, use_trailing, take_profit)
        
        if balance > best_balance:
            best_balance = balance
            best_params = combo
            
    print("="*50)
    print("OPTIMIZATION RESULTS")
    print("="*50)
    print(f"Original User Strategy Balance: Rs. 351,041.81")
    print(f"TUNED USER STRATEGY BALANCE: Rs. {best_balance:,.2f}")
    print("\nBest Parameters Found:")
    print(f"- Entry Threshold: {best_params[0]*100:.2f}%")
    print(f"- Time Delay (cntr): {best_params[1]} days")
    print(f"- Use Trailing Peak: {best_params[2]}")
    print(f"- Take Profit Target: {best_params[3]*100:.2f}%" if best_params[3] is not None else "- Take Profit Target: None")
    
    diff = best_balance - 351041.81
    print(f"\nExtra Profit Generated from Tuning: Rs. +{diff:,.2f}")
    print(f"Percentage Increase: +{(diff/351041.81)*100:.2f}%")

if __name__ == "__main__":
    run_optimizer()
