import yfinance as yf
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

SIP_AMOUNT = 50000.0
TAX_RATE = 0.0015

def run_band_sim(df, b_outer):
    price_long = 100.0
    price_short = 100.0
    
    units_long = 0.0
    units_short = 0.0
    
    current_month = -1
    settlement_count = 0
    
    armed_for_reversion = False
    
    divergence_count = 0
    reversion_count = 0
    
    cycle_start_value_long = 0.0
    cycle_start_value_short = 0.0
    
    for date, row in df.iterrows():
        ret = float(row['Daily_Return'])
        
        price_long *= (1 + 2 * ret)
        price_short *= (1 - 2 * ret)
        
        if date.month != current_month:
            current_month = date.month
            cost_per_pair = price_long + price_short
            new_units = SIP_AMOUNT / cost_per_pair
            
            units_long += new_units
            units_short += new_units
            
            # When we add SIP, we must proportionally adjust the cycle_start_values to prevent sudden spread jumps
            cycle_start_value_long += (new_units * price_long)
            cycle_start_value_short += (new_units * price_short)
            
        value_long = units_long * price_long
        value_short = units_short * price_short
        
        # Calculate Growth Factors since start of cycle
        if cycle_start_value_long > 0:
            growth_long = value_long / cycle_start_value_long
        else:
            growth_long = 1.0
            
        if cycle_start_value_short > 0:
            growth_short = value_short / cycle_start_value_short
        else:
            growth_short = 1.0
            
        # norm_spread is the absolute difference in growth factors
        norm_spread = abs(growth_long - growth_short)
        
        trigger = False
        
        if norm_spread >= (b_outer / 2):
            armed_for_reversion = True
            
        if norm_spread >= b_outer:
            trigger = True
            divergence_count += 1
        elif armed_for_reversion and norm_spread <= 0.02:
            trigger = True
            reversion_count += 1
                
        if trigger:
            settlement_count += 1
            total_value = value_long + value_short
            taxes = total_value * TAX_RATE
            available_cash = total_value - taxes
            
            cost_per_pair = price_long + price_short
            new_units = available_cash / cost_per_pair
            units_long = new_units
            units_short = new_units
            
            # Reset cycle baselines
            cycle_start_value_long = units_long * price_long
            cycle_start_value_short = units_short * price_short
            
            armed_for_reversion = False
            
    final_value = (units_long * price_long) + (units_short * price_short)
    return final_value, divergence_count, reversion_count

def main():
    print("Downloading US Nasdaq Data (2010-2019) for Bull Market...")
    df = yf.download("^NDX", start="2010-01-01", end="2019-12-31", progress=False)
    
    if isinstance(df.columns, pd.MultiIndex): df = df['Close'].copy()
    else: df = df[['Close']].copy()
    
    if isinstance(df, pd.Series): df = df.to_frame(name='Close')
    else: df.columns = ['Close']
        
    df['Daily_Return'] = df['Close'].pct_change()
    df = df.dropna()
    
    band_thresholds = [0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90]
    
    print("\n--- GRID SEARCH: BAND-BASED HEDGING (2010-2019 BULL MARKET) ---")
    print(f"Total out-of-pocket SIP: Rs. {120 * SIP_AMOUNT:,.0f} (10 years)\n")
    
    best_cap = 0
    best_t = 0
    
    for t in band_thresholds:
        final_cap, div_count, rev_count = run_band_sim(df, t)
        print(f"Outer Band B: {t:.2f} | Final Cap: Rs. {final_cap:,.0f} | Divergences: {div_count} | Reversions: {rev_count}")
        if final_cap > best_cap:
            best_cap = final_cap
            best_t = t
            
    print(f"\nBest Band B: {best_t:.2f} with Rs. {best_cap:,.0f}")
        
if __name__ == "__main__":
    main()
