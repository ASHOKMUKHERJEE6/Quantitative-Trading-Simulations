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
LEVERAGE = 3.0               # Pure ETF
ENTRY_THRESH = 0.01
CNTR_THRESH = 50
TAKE_PROFIT = 0.05
TICKER = "^NDX"              # Nasdaq 100 (USA Hedge Pair Primary Engine)

WITHDRAWAL_FRACTION = 0.0
WITHDRAWAL_PERIOD_DAYS = 63  

PERIODS = [
    (2020, 2024, "5 Years")
]

# ═══════════════════════════════════════════════════════════════
# SIMULATION ENGINE
# ═══════════════════════════════════════════════════════════════
def calculate_taxes(notional):
    return notional * 0.0015

def run_simulation(df):
    capital = STARTING_CAPITAL
    total_withdrawn = 0.0
    total_trades = 0
    successful_trades = 0
    
    state = 0; cntr = 0; mem = 0; cumulative_profit = 0
    days_in_trade = 0
    trading_days = 0
    
    yearly_data = []
    current_year = df.index[0].year
    
    for date, row in df.iterrows():
        if date.year > current_year:
            yearly_data.append({
                'Year': current_year,
                'Capital': capital,
                'Cumulative_Withdrawn': total_withdrawn
            })
            current_year = date.year
            
        daily_ret = float(row['Daily_Return'])
        leveraged_return = daily_ret * LEVERAGE
        trading_days += 1
        
        if trading_days % WITHDRAWAL_PERIOD_DAYS == 0:
            withdrawal_amount = STARTING_CAPITAL * WITHDRAWAL_FRACTION
            if capital > STARTING_CAPITAL + withdrawal_amount:
                capital -= withdrawal_amount
                total_withdrawn += withdrawal_amount
                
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
                total_trades += 1
                if cumulative_profit > 0:
                    successful_trades += 1
                
    yearly_data.append({
        'Year': current_year,
        'Capital': capital,
        'Cumulative_Withdrawn': total_withdrawn
    })
    
    return pd.DataFrame(yearly_data), capital, total_withdrawn, total_trades, successful_trades

def main():
    print("Downloading data from 2005 to 2024...")
    full_df = yf.download(TICKER, start="2005-01-01", end="2024-12-31", progress=False)
    full_df['Daily_Return'] = full_df['Close'].pct_change()
    full_df.dropna(inplace=True)
    
    fig, axes = plt.subplots(1, 4, figsize=(24, 7))
    plt.suptitle('Original Trading Algorithm (No Human Psychology): Rs. 7 Lakhs in Nasdaq 100 ETF (1x Leverage)', fontsize=20, fontweight='bold')
    
    results_summary = []

    for idx, (sy, ey, label) in enumerate(PERIODS):
        print(f"Running simulation for {label} ({sy}-{ey})...")
        df_slice = full_df.loc[f"{sy}-01-01":f"{ey}-12-31"].copy()
        
        df_res, final_cap, tot_withdrawn, tot_trades, succ_trades = run_simulation(df_slice)
        
        results_summary.append({
            'Period': label,
            'Final_Capital': final_cap,
            'Total_Withdrawn': tot_withdrawn,
            'Total_Trades': tot_trades,
            'Successful_Trades': succ_trades
        })
        
        ax = axes[idx]
        years = df_res['Year']
        cap = df_res['Capital']
        wd = df_res['Cumulative_Withdrawn']
        
        ax.bar(years, cap, color='#9b59b6', label='Portfolio Capital')
        ax.bar(years, wd, bottom=cap, color='#f1c40f', label='Cumulative Withdrawn')
        
        ax.set_title(f"{label} ({sy}-{ey})\nFinal Cap: Rs.{final_cap/10000000:.1f} Cr | Withdrawn: Rs.{tot_withdrawn/100000:.1f}L\nWin Rate: {succ_trades}/{tot_trades}", fontsize=12)
        ax.set_xlabel('Year', fontsize=12)
        ax.set_ylabel('Amount (Rs.)', fontsize=12)
        ax.set_xticks(years)
        if len(years) > 10:
            ax.set_xticks(years[::2])
        ax.tick_params(axis='x', rotation=45)
        
        # ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{x/10000000:.1f} Cr'))
        if idx == 0:
            ax.legend(loc='upper left')
        ax.grid(axis='y', linestyle='--', alpha=0.5)

    plt.tight_layout(rect=[0, 0.03, 1, 0.95])
    output_path = "C:\\Users\\ASUS\\Downloads\\MEDICO4\\algo_7L_barchart.png"
    plt.savefig(output_path, dpi=300)
    print(f"Chart saved to {output_path}")
    
    print("\n--- ALGO RESULTS SUMMARY (7 LAKHS) ---")
    for r in results_summary:
        print(f"{r['Period']}:")
        print(f"  Final Capital: Rs. {r['Final_Capital']:,.0f}")
        print(f"  Total Withdrawn: Rs. {r['Total_Withdrawn']:,.0f}")
        print(f"  Total Gain: Rs. {r['Final_Capital'] + r['Total_Withdrawn']:,.0f}")
        print(f"  Successful Settlements: {r['Successful_Trades']} out of {r['Total_Trades']} trades")

if __name__ == "__main__":
    main()
