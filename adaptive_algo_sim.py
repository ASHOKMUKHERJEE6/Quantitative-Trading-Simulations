import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings('ignore')

LEVERAGE = 2.0
STARTING_CAPITAL = 700000.0

# -------------------------------------
# ENGINE A: SWING TRADER (BULL MARKET)
# -------------------------------------
SWING_ENTRY = 0.005
SWING_TP = 0.02
SWING_STOP = 5

# -------------------------------------
# ENGINE B: HOLY GRAIL SCALPER (BEAR/CRASH MARKET)
# -------------------------------------
SCALP_ENTRY = 0.0115
SCALP_TP = 0.0210
SCALP_STOP = 10

def calculate_taxes(notional):
    return notional * 0.0015

def run_adaptive_simulation(df):
    capital = STARTING_CAPITAL
    state = 0; cntr = 0; mem = 0; cumulative_profit = 0
    days_in_trade = 0
    trading_days = 0
    
    # We will determine regime dynamically. 
    # But since we enter and hold, the regime at ENTRY dictates the rules of that specific trade.
    current_regime = "BULL" # Default
    current_tp = SWING_TP
    current_stop = SWING_STOP
    
    for date, row in df.iterrows():
        daily_ret = float(row['Daily_Return'])
        leveraged_return = daily_ret * LEVERAGE
        close_price = float(row['Close'])
        sma_200 = float(row['SMA_200'])
        
        # Determine current regime if not in a trade
        if state == 0:
            if pd.isna(sma_200):
                current_regime = "BULL"
            else:
                if close_price >= sma_200:
                    current_regime = "BULL"
                    current_entry = SWING_ENTRY
                    current_tp = SWING_TP
                    current_stop = SWING_STOP
                else:
                    current_regime = "BEAR"
                    current_entry = SCALP_ENTRY
                    current_tp = SCALP_TP
                    current_stop = SCALP_STOP
                    
        trading_days += 1
        
        if capital <= 0:
            break
            
        if state == 0:
            if leveraged_return > current_entry:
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
            elif cumulative_profit >= current_tp:
                exit_trade = True
            elif leveraged_return < 0:
                if mem + leveraged_return < 0:
                    if cntr > current_stop:
                        exit_trade = True
                else:
                    exit_trade = True
                    
            if exit_trade:
                capital -= calculate_taxes(capital * LEVERAGE)
                state = 0
                
    return capital

def main():
    print("Downloading US Nasdaq Data (1999-2024)...")
    # Fetching from 1999 to allow the 200 SMA to populate by year 2000
    df = yf.download("^NDX", start="1999-01-01", end="2024-12-31", progress=False)
    if isinstance(df.columns, pd.MultiIndex): 
        df = df['Close'].copy()
    else: 
        df = df[['Close']].copy()
    
    if isinstance(df, pd.Series):
        df = df.to_frame(name='Close')
    else:
        df.columns = ['Close']
        
    df['Daily_Return'] = df['Close'].pct_change()
    df['SMA_200'] = df['Close'].rolling(window=200).mean()
    df = df.loc["2000-01-01":].copy() # Cut off 1999 so windows start properly
    
    windows = [
        {"name": "2000-2004", "start": "2000-01-01", "end": "2004-12-31"},
        {"name": "2005-2009", "start": "2005-01-01", "end": "2009-12-31"},
        {"name": "2010-2014", "start": "2010-01-01", "end": "2014-12-31"},
        {"name": "2015-2019", "start": "2015-01-01", "end": "2019-12-31"},
        {"name": "2020-2024", "start": "2020-01-01", "end": "2024-12-31"}
    ]
    
    final_capitals = []
    labels = []
    colors = []
    
    print("\n--- ADAPTIVE ALGO RESULTS (SWING + SCALP) ---")
    for w in windows:
        df_slice = df.loc[w["start"]:w["end"]].copy()
        
        final_cap = run_adaptive_simulation(df_slice)
        final_capitals.append(final_cap)
        labels.append(w["name"])
        
        if final_cap < STARTING_CAPITAL: colors.append("#e74c3c")
        else: colors.append("#2ecc71")
            
        print(f"  {w['name']}: Rs. {final_cap:,.0f} ({(final_cap/STARTING_CAPITAL):.1f}x)")
        
    # Plotting
    plt.figure(figsize=(10, 6))
    bars = plt.bar(labels, final_capitals, color=colors)
    
    plt.axhline(y=STARTING_CAPITAL, color='k', linestyle='--', label="Starting Capital (7 Lakhs)")
    plt.title("Adaptive Regime-Switching Algorithm\n(QLD 2x Leverage - Dual Engine)", fontsize=14, fontweight='bold', pad=20)
    plt.ylabel("Final Capital (Log Scale)", fontsize=12)
    plt.yscale('log')
    
    for bar in bars:
        yval = bar.get_height()
        if yval >= 10000000:
            text = f"₹ {yval/10000000:.1f} Cr"
        else:
            text = f"₹ {yval/100000:.1f} L"
            
        plt.text(bar.get_x() + bar.get_width()/2, yval, text, 
                 ha='center', va='bottom', fontsize=10, fontweight='bold')
                 
    plt.legend()
    plt.tight_layout()
    output_path = "C:\\Users\\ASUS\\Downloads\\MEDICO4\\adaptive_algo_sim.png"
    plt.savefig(output_path, dpi=300)
    print(f"\nChart saved to {output_path}")

if __name__ == "__main__":
    main()
