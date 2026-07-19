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
    days_in_trade = 0
    daily_strategy_returns = np.zeros(len(ser))
    
    for i, x in enumerate(ser):
        leveraged_return = x * LEVERAGE
        
        if state == 0:
            if leveraged_return < 0:
                state = 0
            if leveraged_return > ENTRY_THRESH:
                state = 1
                tax_pct = calculate_fno_tax(STARTING_BALANCE * LEVERAGE) / STARTING_BALANCE
                daily_strategy_returns[i] = leveraged_return - tax_pct
                mem = leveraged_return
                cumulative_profit = leveraged_return
                cntr = 0
                days_in_trade = 1
        elif state == 1:
            cumulative_profit += leveraged_return
            days_in_trade += 1
            
            rollover_tax = 0
            if days_in_trade % 21 == 0:
                # Deduct rollover taxes every month
                rollover_tax = calculate_fno_tax(STARTING_BALANCE * LEVERAGE) / STARTING_BALANCE
            if (1 + cumulative_profit) <= 0:
                daily_strategy_returns[i] = -1.0
                state = 0
                continue
                
            if cumulative_profit >= TAKE_PROFIT:
                state = 0
                tax_pct = calculate_fno_tax(STARTING_BALANCE * LEVERAGE) / STARTING_BALANCE
                daily_strategy_returns[i] = leveraged_return - tax_pct - rollover_tax
                continue
                
            if leveraged_return < 0:
                if mem + leveraged_return < 0:
                    if cntr > CNTR_THRESH:
                        state = 0
                        tax_pct = calculate_fno_tax(STARTING_BALANCE * LEVERAGE) / STARTING_BALANCE
                        daily_strategy_returns[i] = leveraged_return - tax_pct - rollover_tax
                    else:
                        daily_strategy_returns[i] = leveraged_return - rollover_tax
                else:
                    state = 0
                    tax_pct = calculate_fno_tax(STARTING_BALANCE * LEVERAGE) / STARTING_BALANCE
                    daily_strategy_returns[i] = leveraged_return - tax_pct - rollover_tax
            else:
                daily_strategy_returns[i] = leveraged_return - rollover_tax
        cntr += 1
        
    df['Strategy_Return'] = daily_strategy_returns
    return df

def run_grid_search(df):
    # Fortnight = 14 Days. 
    # 1 Month = ~28 Days (2 fortnights)
    # 12 Months = ~336 Days (24 fortnights)
    
    fortnight_steps = range(2, 25) # 2 to 24 fortnights
    
    results_list = []
    
    for step in fortnight_steps:
        days = step * 14
        resample_freq = f"{days}D"
        
        # Calculate periodic return
        periodic = df['Strategy_Return'].resample(resample_freq).apply(lambda x: (1 + x).prod() - 1)
        
        # We will test Scenario 5: 100% withdrawal after 10x
        capital = STARTING_BALANCE
        total_withdrawn = 0
        threshold = STARTING_BALANCE * 10
        
        for date, pct_return in periodic.items():
            if capital <= 0:
                capital = 0
                continue
                
            period_pnl = capital * pct_return
            capital += period_pnl
            
            if period_pnl > 0:
                if capital >= threshold:
                    withdrawal_amount = period_pnl * 1.00 # 100%
                    capital -= withdrawal_amount
                    total_withdrawn += withdrawal_amount
                    
        results_list.append({
            'fortnights': step,
            'months': step / 2,
            'days': days,
            'total_withdrawn': total_withdrawn,
            'final_capital': capital
        })
        
    # Sort by total withdrawn
    results_list.sort(key=lambda x: x['total_withdrawn'], reverse=True)
    
    print("="*60)
    print("GRID SEARCH: SETTLEMENT DURATION (SCENARIO 5)")
    print("="*60)
    
    for i, res in enumerate(results_list[:5]):
        print(f"Rank {i+1}: {res['months']} Months ({res['fortnights']} Fortnights / {res['days']} Days)")
        print(f"  Total Cash Withdrawn: Rs. {res['total_withdrawn']:,.2f}")
        print(f"  Final Capital Left: Rs. {res['final_capital']:,.2f}")
        print("-" * 60)

if __name__ == "__main__":
    print("Fetching data and running baseline strategy...")
    df = get_strategy_daily_pnl()
    print("Running grid search across 1 to 12 months (stepping by fortnight)...")
    run_grid_search(df)
