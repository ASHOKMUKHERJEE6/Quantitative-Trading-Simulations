import yfinance as yf
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

SIP_AMOUNT = 50000.0
TAX_RATE = 0.0015

def run_hedge_sim(df, threshold):
    price_long = 100.0
    price_short = 100.0
    
    units_long = 0.0
    units_short = 0.0
    
    current_cycle_invested = 0.0
    last_post_settlement_distance = None
    
    current_month = -1
    
    settlement_count = 0
    
    for date, row in df.iterrows():
        ret = float(row['Daily_Return'])
        
        # Update synthetic prices
        price_long *= (1 + 2 * ret)
        price_short *= (1 - 2 * ret)
        
        # Handle Month Change (SIP Injection)
        if date.month != current_month:
            current_month = date.month
            
            # Buy equal units with SIP_AMOUNT
            cost_per_pair = price_long + price_short
            new_units = SIP_AMOUNT / cost_per_pair
            
            units_long += new_units
            units_short += new_units
            
            current_cycle_invested += SIP_AMOUNT
            
            # Initial setup of distance if it's the very first month
            if last_post_settlement_distance is None:
                val_l = units_long * price_long
                val_s = units_short * price_short
                last_post_settlement_distance = abs(val_l - val_s)
                
        # Calculate Current Values
        value_long = units_long * price_long
        value_short = units_short * price_short
        total_value = value_long + value_short
        
        current_distance = abs(value_long - value_short)
        
        trigger = False
        
        # TRIGGER 1: NET GAIN
        net_gain = total_value - current_cycle_invested
        if net_gain >= (threshold * current_cycle_invested):
            trigger = True
            
        # TRIGGER 2: DISTANCE REVERSION
        if last_post_settlement_distance is not None and last_post_settlement_distance > 0:
            if current_distance < (0.20 * last_post_settlement_distance):
                trigger = True
                
        if trigger:
            settlement_count += 1
            # Sell everything, pay taxes
            taxes = total_value * TAX_RATE
            available_cash = total_value - taxes
            
            # Back-to-back reinvestment
            cost_per_pair = price_long + price_short
            new_units = available_cash / cost_per_pair
            
            units_long = new_units
            units_short = new_units
            
            # Reset the cycle baseline
            current_cycle_invested = available_cash
            
            # Reset the post-settlement distance
            val_l = units_long * price_long
            val_s = units_short * price_short
            last_post_settlement_distance = abs(val_l - val_s)
            
    final_value = (units_long * price_long) + (units_short * price_short)
    return final_value, settlement_count

def main():
    print("Downloading US Nasdaq Data (2010-2019) for Bull Market Exception...")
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
    
    thresholds = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    
    print("\n--- GRID SEARCH: LONG/SHORT HEDGING (2010-2019 BULL MARKET) ---")
    print(f"Total out-of-pocket SIP: Rs. {120 * SIP_AMOUNT:,.0f} (10 years)\n")
    
    for t in thresholds:
        final_cap, count = run_hedge_sim(df, t)
        print(f"Threshold: {t}x | Final Capital: Rs. {final_cap:,.0f} | Settlements: {count}")
        
if __name__ == "__main__":
    main()
