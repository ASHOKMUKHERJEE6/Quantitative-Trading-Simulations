import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings('ignore')

# ═══════════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════════
STARTING_CAPITAL = 700000.0  # 7 Lakhs
WEIGHT_QQQ = 0.70
WEIGHT_TLT = 0.30

# Original Fixed Withdrawal Rule (from previous tests)
# 5% of INITIAL capital every 63 trading days (approx 1 quarter)
WITHDRAWAL_AMOUNT = STARTING_CAPITAL * 0.05  # Rs. 35,000
WITHDRAWAL_PERIOD = 63

PERIODS = [
    (2018, 2024, "7 Years"),
    (2015, 2024, "10 Years"),
    (2010, 2024, "15 Years"),
    (2005, 2024, "20 Years")
]

# ═══════════════════════════════════════════════════════════════
# SIMULATION ENGINE
# ═══════════════════════════════════════════════════════════════
def run_hedge_pair_simulation(df):
    capital = STARTING_CAPITAL
    total_withdrawn = 0.0
    
    val_qqq = capital * WEIGHT_QQQ
    val_tlt = capital * WEIGHT_TLT
    
    trading_days = 0
    current_year = df.index[0].year
    
    yearly_data = []
    
    for date, row in df.iterrows():
        # Annual Rebalance
        if date.year > current_year:
            current_capital = val_qqq + val_tlt
            val_qqq = current_capital * WEIGHT_QQQ
            val_tlt = current_capital * WEIGHT_TLT
            
            yearly_data.append({
                'Year': current_year,
                'Capital': current_capital,
                'Cumulative_Withdrawn': total_withdrawn
            })
            current_year = date.year
            
        # Daily Return
        val_qqq *= (1 + float(row['QQQ']))
        val_tlt *= (1 + float(row['TLT']))
        trading_days += 1
        
        # Fixed Quarterly Withdrawal (Just like previous tests)
        if trading_days % WITHDRAWAL_PERIOD == 0:
            current_capital = val_qqq + val_tlt
            if current_capital > WITHDRAWAL_AMOUNT:
                # Deduct withdrawal proportionally
                val_qqq -= WITHDRAWAL_AMOUNT * WEIGHT_QQQ
                val_tlt -= WITHDRAWAL_AMOUNT * WEIGHT_TLT
                total_withdrawn += WITHDRAWAL_AMOUNT
            else:
                pass # Ruin
                
    # Final state
    current_capital = val_qqq + val_tlt
    yearly_data.append({
        'Year': current_year,
        'Capital': current_capital,
        'Cumulative_Withdrawn': total_withdrawn
    })
    
    return pd.DataFrame(yearly_data), current_capital, total_withdrawn

def main():
    print("Downloading historical data for US Hedge Pair (QQQ & TLT)...")
    full_df = yf.download(["QQQ", "TLT"], start="2005-01-01", end="2024-12-31", progress=False)['Close']
    full_df = full_df.pct_change().dropna()
    
    fig, axes = plt.subplots(1, 4, figsize=(24, 6))
    plt.suptitle('Straight Backtest: Rs. 7 Lakhs in US Hedge Pair (70% QQQ / 30% TLT)\nFixed Withdrawal: Rs. 35,000 every 3 Months', fontsize=18, fontweight='bold')
    
    results_summary = []

    for idx, (sy, ey, label) in enumerate(PERIODS):
        print(f"Running simulation for {label} ({sy}-{ey})...")
        df_slice = full_df.loc[f"{sy}-01-01":f"{ey}-12-31"].copy()
        
        df_res, final_cap, tot_withdrawn = run_hedge_pair_simulation(df_slice)
        
        results_summary.append({
            'Period': label,
            'Final_Capital': final_cap,
            'Total_Withdrawn': tot_withdrawn
        })
        
        ax = axes[idx]
        years = df_res['Year']
        cap = df_res['Capital']
        wd = df_res['Cumulative_Withdrawn']
        
        ax.bar(years, cap, color='#2c3e50', label='Portfolio Capital')
        ax.bar(years, wd, bottom=cap, color='#27ae60', label='Cumulative Withdrawn')
        
        ax.set_title(f"{label} ({sy}-{ey})\nFinal Cap: Rs.{final_cap/100000:.1f}L | Withdrawn: Rs.{tot_withdrawn/100000:.1f}L", fontsize=14)
        ax.set_xlabel('Year', fontsize=12)
        ax.set_ylabel('Amount (Rs. in Lakhs)', fontsize=12)
        ax.set_xticks(years)
        if len(years) > 10:
            ax.set_xticks(years[::2])
        ax.tick_params(axis='x', rotation=45)
        
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{x/100000:.1f} L'))
        if idx == 0:
            ax.legend(loc='upper left')
        ax.grid(axis='y', linestyle='--', alpha=0.5)

    plt.tight_layout(rect=[0, 0.03, 1, 0.92])
    output_path = "C:\\Users\\ASUS\\Downloads\\MEDICO4\\straight_hedge_pair_7L.png"
    plt.savefig(output_path, dpi=300)
    
    print("\n--- RESULTS SUMMARY ---")
    for r in results_summary:
        print(f"{r['Period']}:")
        print(f"  Final Capital: Rs. {r['Final_Capital']:,.0f}")
        print(f"  Total Withdrawn: Rs. {r['Total_Withdrawn']:,.0f}")
        print(f"  Total Gain: Rs. {r['Final_Capital'] + r['Total_Withdrawn']:,.0f}")

if __name__ == "__main__":
    main()
