import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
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

def run_simulation(df):
    capital = STARTING_CAPITAL
    state = 0; cntr = 0; mem = 0; cumulative_profit = 0
    days_in_trade = 0
    trading_days = 0
    
    yearly_data = []
    current_year = df.index[0].year
    
    for date, row in df.iterrows():
        daily_ret = float(row['Daily_Return'])
        leveraged_return = daily_ret * LEVERAGE
        trading_days += 1
        
        if capital <= 0:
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
                
    return capital

def main():
    print("Downloading US Nasdaq Data (2000-2024)...")
    df = yf.download("^NDX", start="2000-01-01", end="2024-12-31", progress=False)
    if isinstance(df.columns, pd.MultiIndex): df = df['Close']
    else: df = df[['Close']]
    df['Daily_Return'] = df.pct_change()
    df.dropna(inplace=True)
    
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
    
    print("\n--- SLIDING WINDOW RESULTS (5-YEAR BLOCKS) ---")
    for w in windows:
        df_slice = df.loc[w["start"]:w["end"]].copy()
        if len(df_slice) < 100:
            print(f"Skipping {w['name']}, insufficient data.")
            continue
            
        final_cap = run_simulation(df_slice)
        final_capitals.append(final_cap)
        labels.append(w["name"])
        
        # Color red if loss, green if profit
        if final_cap < STARTING_CAPITAL:
            colors.append("#e74c3c")
        else:
            colors.append("#2ecc71")
            
        print(f"  {w['name']}: Rs. {final_cap:,.0f} ({(final_cap/STARTING_CAPITAL):.1f}x)")
        
    # Plotting
    plt.figure(figsize=(10, 6))
    bars = plt.bar(labels, final_capitals, color=colors)
    
    # Formatting
    plt.axhline(y=STARTING_CAPITAL, color='k', linestyle='--', label="Starting Capital (7 Lakhs)")
    plt.title("5-Year Sliding Window Performance\n(QLD 2x Leverage - US Holy Grail Algo)", fontsize=14, fontweight='bold', pad=20)
    plt.ylabel("Final Capital (Log Scale)", fontsize=12)
    plt.yscale('log') # Use log scale because returns are massive
    
    # Add labels on top of bars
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
    
    output_path = "C:\\Users\\ASUS\\Downloads\\MEDICO4\\sliding_window_sim.png"
    plt.savefig(output_path, dpi=300)
    print(f"\nChart saved to {output_path}")

if __name__ == "__main__":
    main()
