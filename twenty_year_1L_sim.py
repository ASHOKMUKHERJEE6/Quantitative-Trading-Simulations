import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings('ignore')

# ═══════════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════════
START_YEAR = 2005
END_YEAR = 2024
STARTING_CAPITAL = 100000.0  # 1 Lakh
LEVERAGE = 1.0               # Pure ETF, no leverage
ENTRY_THRESH = 0.01
CNTR_THRESH = 50
TAKE_PROFIT = 0.05
TICKER = "^NDX"              # Nasdaq 100

# Withdrawal Rule: 5% of initial capital every 63 trading days (approx 3 months)
# Which equates to Rs. 5,000 every quarter (Rs. 20,000 per year)
WITHDRAWAL_FRACTION = 0.05
WITHDRAWAL_PERIOD_DAYS = 63  

# ═══════════════════════════════════════════════════════════════
# SIMULATION ENGINE
# ═══════════════════════════════════════════════════════════════
def calculate_taxes(notional):
    # Standard transaction taxes (ETF/Cash market taxes are slightly different but we'll use a conservative estimate)
    brk = 40.0
    exch = notional * 0.0000345
    stt = notional * 0.001 # STT on delivery is 0.1%
    gst = (brk + exch) * 0.18
    stamp = notional * 0.00015
    sebi = notional * 0.000001
    return brk + exch + stt + gst + stamp + sebi

def main():
    print(f"Downloading 20 years of {TICKER} data...")
    df = yf.download(TICKER, start=f"{START_YEAR}-01-01", end=f"{END_YEAR}-12-31", progress=False)
    df['Daily_Return'] = df['Close'].pct_change()
    df.dropna(inplace=True)
    
    capital = STARTING_CAPITAL
    total_withdrawn = 0.0
    
    state = 0; cntr = 0; mem = 0; cumulative_profit = 0
    days_in_trade = 0
    trading_days = 0
    
    yearly_data = []
    current_year = df.index[0].year
    
    print("Running simulation...")
    for date, row in df.iterrows():
        # Save yearly snapshot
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
        
        # Quarterly Withdrawal (Every 63 days)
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
    
    # Add final year
    yearly_data.append({
        'Year': current_year,
        'Capital': capital,
        'Cumulative_Withdrawn': total_withdrawn
    })
    
    df_results = pd.DataFrame(yearly_data)
    
    # ─── GENERATE BAR CHART ───
    print("Generating chart...")
    plt.figure(figsize=(14, 7))
    
    years = df_results['Year']
    cap = df_results['Capital']
    wd = df_results['Cumulative_Withdrawn']
    
    p1 = plt.bar(years, cap, color='#3498db', label='Portfolio Capital')
    p2 = plt.bar(years, wd, bottom=cap, color='#2ecc71', label='Cumulative Withdrawn')
    
    plt.title(f'20-Year Algorithmic Growth: Rs. 1 Lakh Initial Investment\n(Nasdaq 100 ETF, 1x Leverage, 5% Quarterly Withdrawals)', fontsize=16, fontweight='bold', pad=20)
    plt.xlabel('Year', fontsize=12)
    plt.ylabel('Amount (Rs.)', fontsize=12)
    plt.xticks(years, rotation=45)
    
    # Format y-axis to show Lakhs
    plt.gca().yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{x/100000:.1f} L'))
    
    plt.legend(loc='upper left', fontsize=11)
    plt.grid(axis='y', linestyle='--', alpha=0.5)
    
    # Add data labels to the top of the bars (every 2 years to avoid clutter)
    for i, (c, w) in enumerate(zip(cap, wd)):
        if i % 2 == 0 or i == len(cap)-1:
            total = c + w
            plt.text(years[i], total + (total*0.02), f'{(total)/100000:.1f}L', ha='center', va='bottom', fontsize=9, fontweight='bold')
    
    plt.tight_layout()
    output_path = "C:\\Users\\ASUS\\Downloads\\MEDICO4\\20yr_1lakh_barchart.png"
    plt.savefig(output_path, dpi=300)
    print(f"Chart saved to {output_path}")
    
    print(f"\nFINAL RESULTS (20 Years):")
    print(f"Initial Capital: Rs. {STARTING_CAPITAL:,.0f}")
    print(f"Final Capital: Rs. {capital:,.0f}")
    print(f"Total Withdrawn: Rs. {total_withdrawn:,.0f}")
    print(f"Total Gain: Rs. {(capital + total_withdrawn):,.0f}")

if __name__ == "__main__":
    main()
