import yfinance as yf
import pandas as pd

SIP_AMOUNT = 50000.0
TAX_RATE = 0.0015
BULL_RUN_THRESHOLD = 0.40
BAND_B = 0.50

def run_mixed_sim(df):
    # Equal Cash Allocation
    cash_long = 0.0
    cash_short = 0.0
    
    current_month = -1
    
    count_divergence = 0
    count_reversion = 0
    count_bull_run = 0
    
    # We track total deployed capital to calculate Net Gain
    total_deployed_capital = 0.0
    
    # To track normalization for the Band Engine
    cycle_start_value_long = 0.0
    cycle_start_value_short = 0.0
    
    armed_for_reversion = False
    
    for date, row in df.iterrows():
        ret = float(row['Daily_Return'])
        
        # 2x Leverage Market Move
        cash_long *= (1 + 2 * ret)
        cash_short *= (1 - 2 * ret)
        
        # SIP Injection
        if date.month != current_month:
            current_month = date.month
            half_sip = SIP_AMOUNT / 2.0
            
            cash_long += half_sip
            cash_short += half_sip
            
            total_deployed_capital += SIP_AMOUNT
            
            # Adjust normalization bases proportionally
            cycle_start_value_long += half_sip
            cycle_start_value_short += half_sip
            
        total_value = cash_long + cash_short
        
        # Calculate Normalization (Growth Factors) for Band Strategy
        growth_long = (cash_long / cycle_start_value_long) if cycle_start_value_long > 0 else 1.0
        growth_short = (cash_short / cycle_start_value_short) if cycle_start_value_short > 0 else 1.0
        norm_spread = abs(growth_long - growth_short)
        
        # Calculate Net Gain for Bull Run Strategy
        net_gain = total_value - total_deployed_capital
        
        trigger = False
        trigger_type = ""
        
        # ENGINE 2: Bull Run Override
        if total_deployed_capital > 0 and net_gain >= (BULL_RUN_THRESHOLD * total_deployed_capital):
            trigger = True
            trigger_type = "BULL_RUN"
            count_bull_run += 1
            
        # ENGINE 1: Normal Band Strategy (if not overridden)
        if not trigger:
            if norm_spread >= (BAND_B / 2):
                armed_for_reversion = True
                
            if norm_spread >= BAND_B:
                trigger = True
                trigger_type = "DIVERGENCE"
                count_divergence += 1
                
            elif armed_for_reversion and norm_spread <= 0.02:
                trigger = True
                trigger_type = "REVERSION"
                count_reversion += 1
                
        # SETTLEMENT (Perfect 50/50 Rebalancing)
        if trigger:
            # Pay taxes
            taxes = total_value * TAX_RATE
            available_cash = total_value - taxes
            
            # 50/50 Rebalance
            cash_long = available_cash / 2.0
            cash_short = available_cash / 2.0
            
            # Reset Total Deployed Capital ONLY if it was a Bull Run Settlement
            if trigger_type == "BULL_RUN":
                total_deployed_capital = available_cash
            
            # Reset Normalization Bases for the Micro Band Strategy
            cycle_start_value_long = cash_long
            cycle_start_value_short = cash_short
            
            armed_for_reversion = False
            
    final_value = cash_long + cash_short
    return final_value, count_divergence, count_reversion, count_bull_run

def main():
    print("Downloading US Nasdaq Data (2010-2019)...")
    df = yf.download("^NDX", start="2010-01-01", end="2019-12-31", progress=False)
    
    if isinstance(df.columns, pd.MultiIndex): df = df['Close'].copy()
    else: df = df[['Close']].copy()
    
    if isinstance(df, pd.Series): df = df.to_frame(name='Close')
    else: df.columns = ['Close']
        
    df['Daily_Return'] = df['Close'].pct_change()
    df = df.dropna()
    
    print("\n--- MIXED HEDGE + SPOT SETTLEMENT SIMULATION ---")
    print(f"Period: 2010-2019 (10-Year Bull Market)")
    print(f"Total out-of-pocket SIP: Rs. {120 * SIP_AMOUNT:,.0f}")
    print(f"Bull Run Threshold: {BULL_RUN_THRESHOLD}x")
    print(f"Normal Band B: {BAND_B} \n")
    
    final_cap, d_count, r_count, b_count = run_mixed_sim(df)
    
    print(f"Final Capital: Rs. {final_cap:,.0f}")
    print(f"  -> Bull Run Spot Settlements: {b_count}")
    print(f"  -> Divergence Settlements: {d_count}")
    print(f"  -> Reversion Settlements: {r_count}")
    
if __name__ == "__main__":
    main()
