import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings('ignore')

STARTING_CAPITAL = 700000.0

def calculate_taxes(notional):
    return notional * 0.0015

def run_simulation(df, leverage, entry_thresh, take_profit, cntr_thresh):
    capital = STARTING_CAPITAL
    state = 0; cntr = 0; mem = 0; cumulative_profit = 0
    days_in_trade = 0
    trading_days = 0
    
    yearly_data = []
    current_year = df.index[0].year
    
    for date, row in df.iterrows():
        if date.year > current_year:
            yearly_data.append({'Year': current_year, 'Capital': capital})
            current_year = date.year
            
        daily_ret = float(row['Daily_Return'])
        leveraged_return = daily_ret * leverage
        trading_days += 1
        
        if capital <= 0:
            break
            
        if state == 0:
            if leveraged_return > entry_thresh:
                state = 1
                capital -= calculate_taxes(capital * leverage)
                mem = leveraged_return
                cumulative_profit = leveraged_return
                cntr = 0; days_in_trade = 1
                capital += capital * leveraged_return
                
        elif state == 1:
            capital += capital * leveraged_return
            cumulative_profit += leveraged_return
            days_in_trade += 1; cntr += 1
            
            if days_in_trade % 21 == 0:
                capital -= calculate_taxes(capital * leverage)
            
            exit_trade = False
            if (1 + cumulative_profit) <= 0:
                exit_trade = True
            elif cumulative_profit >= take_profit:
                exit_trade = True
            elif leveraged_return < 0:
                if mem + leveraged_return < 0:
                    if cntr > cntr_thresh:
                        exit_trade = True
                else:
                    exit_trade = True
                    
            if exit_trade:
                capital -= calculate_taxes(capital * leverage)
                state = 0
                
    yearly_data.append({'Year': current_year, 'Capital': capital})
    return pd.DataFrame(yearly_data), capital

def main():
    print("Downloading US Nasdaq Data...")
    df = yf.download("^NDX", start="2016-01-01", end="2024-12-31", progress=False)
    if isinstance(df.columns, pd.MultiIndex): df = df['Close']
    else: df = df[['Close']]
    df['Daily_Return'] = df.pct_change()
    df.dropna(inplace=True)
    
    periods = [
        {"name": "3 Years (2022-2024)", "start": "2022"},
        {"name": "5 Years (2020-2024)", "start": "2020"},
        {"name": "7 Years (2018-2024)", "start": "2018"}
    ]
    
    scenarios = [
        {"desc": "UNTUNED", "lev": 3.0, "entry": 0.01, "tp": 0.05, "cntr": 50, "color": "#e74c3c"},
        {"desc": "HYBRID (0.2% Entry + 50d Stop)", "lev": 3.0, "entry": 0.002, "tp": 0.05, "cntr": 50, "color": "#27ae60"}
    ]
    
    fig, axes = plt.subplots(3, 2, figsize=(15, 15))
    
    print("\n--- RESULTS (US 3x LEVERAGED ETF - TQQQ) ---")
    
    for row_idx, p in enumerate(periods):
        print(f"\n[{p['name']}]")
        df_slice = df.loc[f"{p['start']}-01-01":"2024-12-31"].copy()
        
        for col_idx, sc in enumerate(scenarios):
            res_df, final_cap = run_simulation(df_slice, sc["lev"], sc["entry"], sc["tp"], sc["cntr"])
            
            print(f"  {sc['desc']}: Rs. {final_cap:,.0f} ({(final_cap/STARTING_CAPITAL):.1f}x)")
            
            ax = axes[row_idx, col_idx]
            years = res_df['Year']
            cap = res_df['Capital']
            
            ax.bar(years, cap, color=sc["color"])
            
            title = f"{p['name']} | {sc['desc']}\nFinal: Rs.{final_cap/10000000:.2f} Cr"
            ax.set_title(title, fontsize=12)
            ax.set_ylabel("Capital (Rs.)")
            ax.grid(axis='y', linestyle='--', alpha=0.5)
            ax.tick_params(axis='x', rotation=45)
            
    plt.tight_layout()
    output_path = "C:\\Users\\ASUS\\Downloads\\MEDICO4\\us_crore_sim.png"
    plt.savefig(output_path, dpi=300)
    print(f"\nChart saved to {output_path}")

if __name__ == "__main__":
    main()
