import yfinance as yf
import pandas as pd
import numpy as np

LEVERAGE = 2.0
STARTING_CAPITAL = 700000.0

def calculate_taxes(notional):
    return notional * 0.0015

def run_swing_simulation(df, entry, tp, stop):
    capital = STARTING_CAPITAL
    state = 0; cntr = 0; mem = 0; cumulative_profit = 0
    days_in_trade = 0
    
    for date, row in df.iterrows():
        daily_ret = float(row['Daily_Return'])
        leveraged_return = daily_ret * LEVERAGE
        
        if capital <= 0:
            break
            
        if state == 0:
            if leveraged_return > entry:
                state = 1
                capital -= calculate_taxes(capital * LEVERAGE)
                mem = leveraged_return
                cumulative_profit = leveraged_return
                cntr = 0; days_in_trade = 1
                capital += capital * leveraged_return
                
        elif state == 1:
            capital += capital * leveraged_return
            cumulative_profit += leveraged_return
            days_in_trade += 1; cntr += 1
            
            if days_in_trade % 21 == 0:
                capital -= calculate_taxes(capital * LEVERAGE)
            
            exit_trade = False
            if (1 + cumulative_profit) <= 0:
                exit_trade = True
            elif cumulative_profit >= tp:
                exit_trade = True
            elif leveraged_return < 0:
                if mem + leveraged_return < 0:
                    if cntr > stop:
                        exit_trade = True
                else:
                    exit_trade = True
                    
            if exit_trade:
                capital -= calculate_taxes(capital * LEVERAGE)
                state = 0
                
    return capital

def main():
    print("Downloading US Nasdaq Data (2010-2019)...")
    df = yf.download("^NDX", start="2010-01-01", end="2019-12-31", progress=False)
    
    if isinstance(df.columns, pd.MultiIndex): 
        df = df['Close'].copy()
    else: 
        df = df[['Close']].copy()
    
    if isinstance(df, pd.Series):
        df = df.to_frame(name='Close')
    else:
        df.columns = ['Close']
        
    df['Daily_Return'] = df['Close'].pct_change()
    df = df.dropna()
    
    entries = [0.0, 0.005, 0.01, 0.015]
    tps = [0.02, 0.03, 0.05, 0.10, 0.15]
    stops = [5, 10, 20, 30]
    
    best_cap = 0
    best_params = {}
    
    for e in entries:
        for t in tps:
            for s in stops:
                cap = run_swing_simulation(df, e, t, s)
                if cap > best_cap:
                    best_cap = cap
                    best_params = {'entry': e, 'tp': t, 'stop': s}
                    print(f"New Best! Cap: {cap:,.0f} | Entry: {e} | TP: {t} | Stop: {s}")
                    
if __name__ == "__main__":
    main()
