import yfinance as yf
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

# US HOLY GRAIL PARAMETERS
LEVERAGE = 2.0
ENTRY_THRESH = 0.0115
TAKE_PROFIT = 0.0210
CNTR_THRESH = 10
STARTING_CAPITAL = 700000.0

def calculate_taxes(notional):
    return notional * 0.0015

def get_drawdowns(df):
    capital = STARTING_CAPITAL
    state = 0; cntr = 0; mem = 0; cumulative_profit = 0
    days_in_trade = 0
    trading_days = 0
    
    capital_curve = []
    
    for date, row in df.iterrows():
        daily_ret = float(row['Daily_Return'])
        leveraged_return = daily_ret * LEVERAGE
        trading_days += 1
        
        if capital <= 0:
            capital_curve.append(0)
            break
            
        if state == 0:
            if leveraged_return > ENTRY_THRESH:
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
            elif cumulative_profit >= TAKE_PROFIT:
                exit_trade = True
            elif leveraged_return < 0:
                if mem + leveraged_return < 0:
                    if cntr > CNTR_THRESH:
                        exit_trade = True
                else:
                    exit_trade = True
                    
            if exit_trade:
                capital -= calculate_taxes(capital * LEVERAGE)
                state = 0
                
        capital_curve.append(capital)
        
    return capital_curve

def main():
    print("Downloading US Nasdaq Data (2000-2024)...")
    df = yf.download("^NDX", start="2000-01-01", end="2024-12-31", progress=False)
    if isinstance(df.columns, pd.MultiIndex): df = df['Close']
    else: df = df[['Close']]
    df['Daily_Return'] = df.pct_change()
    df.dropna(inplace=True)
    
    capital_curve = get_drawdowns(df)
    
    # Calculate Drawdowns
    cap_series = pd.Series(capital_curve)
    rolling_peak = cap_series.cummax()
    drawdowns = (cap_series - rolling_peak) / rolling_peak
    
    max_drawdown = drawdowns.min() * 100
    
    print("\n=======================================================")
    print("RISK ANALYSIS: MAX CAPITAL EROSION (2000 - 2024)")
    print("Instrument: QLD Proxy (2x Leverage Nasdaq)")
    print("=======================================================")
    print(f"Maximum Drawdown (Capital Erosion): {max_drawdown:.2f}%")
    
    # Find when this happened
    min_idx = drawdowns.idxmin()
    peak_before = cap_series[:min_idx].max()
    trough = cap_series[min_idx]
    date_of_max_drawdown = df.index[min_idx].strftime('%Y-%m-%d')
    
    print(f"Occurred On: {date_of_max_drawdown}")
    print(f"Capital dropped from Rs. {peak_before:,.0f} down to Rs. {trough:,.0f}")
    
    # Check the top 5 worst drawdowns
    print("\nTop 5 Worst Capital Erosions in the last 24 years:")
    # Group by drops
    is_zero = drawdowns == 0
    periods = is_zero.cumsum()
    worst_per_period = drawdowns.groupby(periods).min()
    top_5 = worst_per_period.sort_values().head(5) * 100
    
    for i, val in enumerate(top_5):
        print(f"  #{i+1}: {val:.2f}%")
    print("=======================================================\n")

if __name__ == "__main__":
    main()
