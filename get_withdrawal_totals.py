import yfinance as yf
import pandas as pd
import numpy as np
from fno_tax_simulator import get_strategy_daily_pnl, STARTING_BALANCE

def run_accurate_summary():
    df = get_strategy_daily_pnl()
    bi_monthly = df['Strategy_Return'].resample('2ME').apply(lambda x: (1 + x).prod() - 1)
    
    scenarios = [
        {"name": "Scenario 1: 0% Withdrawal", "w_pct": 0.0, "threshold": 0},
        {"name": "Scenario 2: 10% Withdrawal", "w_pct": 0.10, "threshold": 0},
        {"name": "Scenario 3: 30% Withdrawal", "w_pct": 0.30, "threshold": 0},
        {"name": "Scenario 4: 60% (After 10x)", "w_pct": 0.60, "threshold": STARTING_BALANCE * 10},
        {"name": "Scenario 5: 100% (After 10x)", "w_pct": 1.00, "threshold": STARTING_BALANCE * 10},
    ]
    
    for s in scenarios:
        capital = STARTING_BALANCE
        total_withdrawn = 0
        for date, pct_return in bi_monthly.items():
            if capital <= 0:
                capital = 0
                continue
                
            period_pnl = capital * pct_return
            capital += period_pnl
            
            if period_pnl > 0:
                if capital >= s['threshold']:
                    withdrawal_amount = period_pnl * s['w_pct']
                    capital -= withdrawal_amount
                    total_withdrawn += withdrawal_amount
                    
        print(f"\n{s['name']}")
        print(f"Total Cash Withdrawn: Rs. {total_withdrawn:,.2f}")
        print(f"Final Capital: Rs. {capital if capital > 0 else 0:,.2f}")

if __name__ == "__main__":
    run_accurate_summary()
