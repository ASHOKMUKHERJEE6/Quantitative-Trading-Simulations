import yfinance as yf
import pandas as pd

SIP_AMOUNT = 50000.0
TAX_RATE = 0.0015
THRESHOLD = 0.6

def run_replenish_sim(df):
    cap_long = 0.0
    cap_short = 0.0
    base_long = 0.0
    base_short = 0.0
    
    current_month = -1
    settlement_count = 0
    
    for date, row in df.iterrows():
        ret = float(row['Daily_Return'])
        
        # Market move (2x Leverage)
        cap_long *= (1 + 2 * ret)
        cap_short *= (1 - 2 * ret)
        
        # SIP Injection
        if date.month != current_month:
            current_month = date.month
            half_sip = SIP_AMOUNT / 2.0
            
            cap_long += half_sip
            cap_short += half_sip
            base_long += half_sip
            base_short += half_sip
            
        total_base = base_long + base_short
        total_cap = cap_long + cap_short
        
        net_gain = total_cap - total_base
        
        # Trigger 1: Net Gain Threshold
        if total_base > 0 and net_gain >= (THRESHOLD * total_base):
            settlement_count += 1
            
            profit_long = cap_long - base_long
            profit_short = cap_short - base_short
            taxes = total_cap * TAX_RATE
            
            if profit_long > 0 and profit_short < 0:
                # Long is winner, Short is loser
                shortfall = abs(profit_short)
                cap_long = cap_long - shortfall - taxes
                cap_short = base_short # Replenished
                
            elif profit_short > 0 and profit_long < 0:
                # Short is winner, Long is loser
                shortfall = abs(profit_long)
                cap_short = cap_short - shortfall - taxes
                cap_long = base_long # Replenished
                
            else:
                # Both won? (Rare, but possible due to compounding quirks)
                # Deduct taxes proportionally
                cap_long -= taxes * (cap_long / total_cap)
                cap_short -= taxes * (cap_short / total_cap)
                
            # Reset Bases to the new Watermarks
            base_long = cap_long
            base_short = cap_short

    return cap_long + cap_short, settlement_count

def main():
    print("Downloading US Nasdaq Data (2010-2019)...")
    df = yf.download("^NDX", start="2010-01-01", end="2019-12-31", progress=False)
    
    if isinstance(df.columns, pd.MultiIndex): df = df['Close'].copy()
    else: df = df[['Close']].copy()
    
    if isinstance(df, pd.Series): df = df.to_frame(name='Close')
    else: df.columns = ['Close']
        
    df['Daily_Return'] = df['Close'].pct_change()
    df = df.dropna()
    
    print("\n--- HEDGE REPLENISHMENT SIMULATION (2010-2019 BULL MARKET) ---")
    print(f"Threshold: {THRESHOLD}x")
    print(f"Total out-of-pocket SIP: Rs. {120 * SIP_AMOUNT:,.0f} (10 years)")
    
    final_cap, count = run_replenish_sim(df)
    print(f"Final Capital: Rs. {final_cap:,.0f} | Settlements: {count}")

if __name__ == "__main__":
    main()
