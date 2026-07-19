import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings('ignore')

START_YEAR = "2017"
END_YEAR = "2024"
STARTING_CAPITAL = 700000.0

def run_simulation(df, leverage, entry_thresh, take_profit, cntr_thresh, is_fno=False):
    capital = STARTING_CAPITAL
    state = 0; cntr = 0; mem = 0.0; cumulative_profit = 0.0
    days_in_trade = 0; trading_days = 0
    
    yearly_data = []
    current_year = df.index[0].year
    
    for date, row in df.iterrows():
        if date.year != current_year:
            yearly_data.append({'Year': current_year, 'Capital': capital})
            current_year = date.year
            
        ret = row['Return']
        leveraged_return = ret * leverage
        trading_days += 1
        
        if state == 0:
            if ret > entry_thresh:
                state = 1
                cntr = 1
                mem = leveraged_return
                cumulative_profit = leveraged_return
                days_in_trade = 1
        else:
            capital += capital * leveraged_return
            cumulative_profit += leveraged_return
            days_in_trade += 1
            cntr += 1
            
            # F&O Rollover Penalty (approx 0.5% every month for holding futures/options)
            if is_fno and days_in_trade % 21 == 0:
                capital -= capital * 0.005
                cumulative_profit -= 0.005
                
            exit_trade = False
            # Check for bankruptcy
            if capital <= 0 or (1 + cumulative_profit) <= 0:
                capital = 0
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
                if capital > 0:
                    # Minor slippage/taxes on exit
                    capital -= capital * 0.002
                state = 0
                
    yearly_data.append({'Year': current_year, 'Capital': capital})
    return pd.DataFrame(yearly_data), capital

def main():
    print("Downloading Data...")
    df_sc = yf.download("^NSEBANK", start=f"{START_YEAR}-01-01", end=f"{END_YEAR}-12-31", progress=False)
    if isinstance(df_sc.columns, pd.MultiIndex): df_sc = df_sc['Close']
    else: df_sc = df_sc[['Close']]
    df_sc['Return'] = df_sc.pct_change()
    df_sc.dropna(inplace=True)
    
    df_nifty = yf.download("^NSEI", start=f"{START_YEAR}-01-01", end=f"{END_YEAR}-12-31", progress=False)
    if isinstance(df_nifty.columns, pd.MultiIndex): df_nifty = df_nifty['Close']
    else: df_nifty = df_nifty[['Close']]
    df_nifty['Return'] = df_nifty.pct_change()
    df_nifty.dropna(inplace=True)
    
    scenarios = [
        {"name": "Opt 2 (BankNifty UNTUNED)", "df": df_sc, "lev": 1.0, "entry": 0.01, "tp": 0.05, "cntr": 50, "fno": False, "color": "#e74c3c"},
        {"name": "Opt 2 (BankNifty TUNED)", "df": df_sc, "lev": 1.0, "entry": 0.002, "tp": 0.05, "cntr": 14, "fno": False, "color": "#27ae60"},
        {"name": "Opt 3 (NIFTY 5x F&O UNTUNED)", "df": df_nifty, "lev": 5.0, "entry": 0.01, "tp": 0.05, "cntr": 50, "fno": True, "color": "#e67e22"},
        {"name": "Opt 3 (NIFTY 5x F&O TUNED)", "df": df_nifty, "lev": 5.0, "entry": 0.002, "tp": 0.05, "cntr": 14, "fno": True, "color": "#2980b9"}
    ]
    
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    axes = axes.flatten()
    
    print("\n--- RESULTS (2017 to 2024 - 7 YEARS) ---")
    for idx, sc in enumerate(scenarios):
        res_df, final_cap = run_simulation(sc["df"], sc["lev"], sc["entry"], sc["tp"], sc["cntr"], sc["fno"])
        
        print(f"\n{sc['name']}:")
        print(f"  Final Capital: Rs. {final_cap:,.0f} ({(final_cap/STARTING_CAPITAL):.1f}x Return)")
        
        ax = axes[idx]
        years = res_df['Year']
        cap = res_df['Capital']
        
        ax.bar(years, cap, color=sc["color"])
        ax.set_title(f"{sc['name']}\nFinal: Rs.{final_cap/10000000:.2f} Cr", fontsize=12)
        ax.set_ylabel("Capital (Rs.)")
        ax.grid(axis='y', linestyle='--', alpha=0.5)
        ax.tick_params(axis='x', rotation=45)
        
    plt.tight_layout()
    output_path = "C:\\Users\\ASUS\\Downloads\\MEDICO4\\crores_comparison.png"
    plt.savefig(output_path, dpi=300)
    print(f"\nChart saved to {output_path}")

if __name__ == "__main__":
    main()
