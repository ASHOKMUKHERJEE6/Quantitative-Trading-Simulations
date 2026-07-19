import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings('ignore')

# ═══════════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════════
STARTING_CAPITAL = 100000.0  # 1 Lakh
LEVERAGE = 1.0               # Pure ETF
ENTRY_THRESH = 0.01
CNTR_THRESH = 50
TAKE_PROFIT = 0.05
TICKER = "^NDX"              # Nasdaq 100

WITHDRAWAL_FRACTION = 0.05
WITHDRAWAL_PERIOD_DAYS = 63  

PERIODS = [
    (2018, 2024, "7 Years"),
    (2015, 2024, "10 Years"),
    (2010, 2024, "15 Years")
]

# ═══════════════════════════════════════════════════════════════
# SIMULATION ENGINE
# ═══════════════════════════════════════════════════════════════
def calculate_taxes(notional):
    brk = 40.0
    exch = notional * 0.0000345
    stt = notional * 0.001
    gst = (brk + exch) * 0.18
    stamp = notional * 0.00015
    sebi = notional * 0.000001
    return brk + exch + stt + gst + stamp + sebi

def run_simulation(df):
    capital = STARTING_CAPITAL
    total_withdrawn = 0.0
    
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
                
    yearly_data.append({
        'Year': current_year,
        'Capital': capital,
        'Cumulative_Withdrawn': total_withdrawn
    })
    
    return pd.DataFrame(yearly_data), capital, total_withdrawn

def main():
    # Download the maximum required data once
    min_year = min(y1 for y1, y2, l in PERIODS)
    print(f"Downloading data from {min_year} to 2024...")
    full_df = yf.download(TICKER, start=f"{min_year}-01-01", end=f"2024-12-31", progress=False)
    full_df['Daily_Return'] = full_df['Close'].pct_change()
    full_df.dropna(inplace=True)
    
    fig, axes = plt.subplots(1, 3, figsize=(24, 7))
    plt.suptitle('Algorithmic Growth: Rs. 1 Lakh Initial Investment (Nasdaq ETF, 1x Leverage, 5% Qtr Withdrawal)', fontsize=20, fontweight='bold')
    
    results_summary = []

    for idx, (sy, ey, label) in enumerate(PERIODS):
        print(f"Running simulation for {label} ({sy}-{ey})...")
        df_slice = full_df.loc[f"{sy}-01-01":f"{ey}-12-31"].copy()
        
        df_res, final_cap, tot_withdrawn = run_simulation(df_slice)
        
        results_summary.append({
            'Period': label,
            'Final_Capital': final_cap,
            'Total_Withdrawn': tot_withdrawn
        })
        
        ax = axes[idx]
        years = df_res['Year']
        cap = df_res['Capital']
        wd = df_res['Cumulative_Withdrawn']
        
        ax.bar(years, cap, color='#3498db', label='Portfolio Capital')
        ax.bar(years, wd, bottom=cap, color='#2ecc71', label='Cumulative Withdrawn')
        
        ax.set_title(f"{label} ({sy}-{ey})\nFinal Cap: Rs.{final_cap/100000:.1f}L | Withdrawn: Rs.{tot_withdrawn/100000:.1f}L", fontsize=14)
        ax.set_xlabel('Year', fontsize=12)
        ax.set_ylabel('Amount (Rs. in Lakhs)', fontsize=12)
        ax.set_xticks(years)
        ax.tick_params(axis='x', rotation=45)
        
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{x/100000:.1f} L'))
        ax.legend(loc='upper left')
        ax.grid(axis='y', linestyle='--', alpha=0.5)
        
        for i, (c, w) in enumerate(zip(cap, wd)):
            if i % 2 == 0 or i == len(cap)-1:
                total = c + w
                ax.text(years.iloc[i], total + (total*0.02), f'{total/100000:.1f}L', ha='center', va='bottom', fontsize=8, fontweight='bold')

    plt.tight_layout(rect=[0, 0.03, 1, 0.95])
    output_path = "C:\\Users\\ASUS\\Downloads\\MEDICO4\\multi_period_1lakh_barchart.png"
    plt.savefig(output_path, dpi=300)
    print(f"Chart saved to {output_path}")
    
    print("\n--- RESULTS SUMMARY ---")
    for r in results_summary:
        print(f"{r['Period']}:")
        print(f"  Final Capital: Rs. {r['Final_Capital']:,.0f}")
        print(f"  Total Withdrawn: Rs. {r['Total_Withdrawn']:,.0f}")
        print(f"  Total Gain: Rs. {r['Final_Capital'] + r['Total_Withdrawn']:,.0f}")

if __name__ == "__main__":
    main()
