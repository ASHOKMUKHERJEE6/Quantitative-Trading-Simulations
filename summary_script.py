import yfinance as yf
import pandas as pd
import numpy as np

TICKER = "^BSESN"
START_YEAR = 2016
END_YEAR = 2024
STARTING_BALANCE = 700000.0
LEVERAGE = 5.0

# Tuned Parameters
ENTRY_THRESH = 0.01
CNTR_THRESH = 50
TAKE_PROFIT = 0.05
USE_TRAILING = False

def calculate_fno_tax(notional_value):
    brokerage = 40.0
    stt = notional_value * 0.000125
    exchange = notional_value * 2 * 0.000019
    gst = (brokerage + exchange) * 0.18
    stamp = notional_value * 0.00002
    sebi = notional_value * 2 * 0.000001
    return brokerage + stt + exchange + gst + stamp + sebi

def get_strategy_daily_pnl():
    df = yf.download(TICKER, start=f"{START_YEAR}-01-01", end=f"{END_YEAR}-12-31")
    df['Daily_Return'] = df['Close'].pct_change()
    df.dropna(inplace=True)
    
    ser = df['Daily_Return'].values
    state = 0
    cntr = 0
    mem = 0
    cumulative_profit = 0
    daily_strategy_returns = np.zeros(len(ser))
    
    for i, x in enumerate(ser):
        leveraged_return = x * LEVERAGE
        
        if state == 0:
            if leveraged_return < 0:
                state = 0
            if leveraged_return > ENTRY_THRESH:
                state = 1
                tax_pct = calculate_fno_tax(1.0 * LEVERAGE) / 1.0 
                daily_strategy_returns[i] = leveraged_return - tax_pct
                mem = leveraged_return
                cumulative_profit = leveraged_return
                cntr = 0
        elif state == 1:
            cumulative_profit += leveraged_return
            if (1 + cumulative_profit) <= 0:
                daily_strategy_returns[i] = -1.0
                state = 0
                continue
                
            if cumulative_profit >= TAKE_PROFIT:
                state = 0
                tax_pct = calculate_fno_tax(1.0 * LEVERAGE) / 1.0
                daily_strategy_returns[i] = leveraged_return - tax_pct
                continue
                
            if leveraged_return < 0:
                if mem + leveraged_return < 0:
                    if cntr > CNTR_THRESH:
                        state = 0
                        tax_pct = calculate_fno_tax(1.0 * LEVERAGE) / 1.0
                        daily_strategy_returns[i] = leveraged_return - tax_pct
                    else:
                        daily_strategy_returns[i] = leveraged_return
                else:
                    state = 0
                    tax_pct = calculate_fno_tax(1.0 * LEVERAGE) / 1.0
                    daily_strategy_returns[i] = leveraged_return - tax_pct
            else:
                daily_strategy_returns[i] = leveraged_return
        cntr += 1
        
    df['Strategy_Return'] = daily_strategy_returns
    return df

def simulate_withdrawals_summary(df):
    bi_monthly = df['Strategy_Return'].resample('2ME').apply(lambda x: (1 + x).prod() - 1)
    
    scenarios = [
        {"name": "Scenario 1: 0% Withdrawal", "w_pct": 0.0, "threshold": 0},
        {"name": "Scenario 2: 10% Withdrawal", "w_pct": 0.10, "threshold": 0},
        {"name": "Scenario 3: 30% Withdrawal", "w_pct": 0.30, "threshold": 0},
        {"name": "Scenario 4: 60% (After 10x)", "w_pct": 0.60, "threshold": STARTING_BALANCE * 10},
        {"name": "Scenario 5: 100% (After 10x)", "w_pct": 1.00, "threshold": STARTING_BALANCE * 10},
    ]
    
    print("="*60)
    print("WITHDRAWAL POLICY SUMMARY (8 YEARS)")
    print("="*60)
    
    for s in scenarios:
        capital = STARTING_BALANCE
        total_withdrawn = 0
        
        for date, pct_return in bi_monthly.items():
            if capital <= 0:
                continue
                
            period_pnl = capital * pct_return
            capital += period_pnl
            
            if period_pnl > 0:
                if capital >= s['threshold']:
                    withdrawal_amount = period_pnl * s['w_pct']
                    capital -= withdrawal_amount
                    total_withdrawn += withdrawal_amount
                    
        print(f"\n{s['name']}")
        print(f"Total Cash Withdrawn to Bank: Rs. {total_withdrawn:,.2f}")
        print(f"Final Capital left in Trading Account: Rs. {capital:,.2f}")
        print(f"Total Wealth Generated (Capital + Bank): Rs. {(capital + total_withdrawn):,.2f}")

if __name__ == "__main__":
    df = get_strategy_daily_pnl()
    simulate_withdrawals_summary(df)
