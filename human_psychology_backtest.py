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

# Psychology Withdrawal Rules (Annually)
def calculate_human_withdrawal(yearly_gain_pct, current_capital):
    if yearly_gain_pct > 0.25:
        return current_capital * 0.15
    elif yearly_gain_pct >= 0.05:
        return current_capital * 0.05
    else:
        return 0.0

# ═══════════════════════════════════════════════════════════════
# SIMULATION ENGINE
# ═══════════════════════════════════════════════════════════════
def fetch_data():
    print("Fetching historical data for QQQ and TLT (2005 - 2024)...")
    data = yf.download(["QQQ", "TLT"], start="2005-01-01", end="2024-12-31", progress=False)['Close']
    data.dropna(inplace=True)
    return data.pct_change().dropna()

def main():
    returns = fetch_data()
    
    capital = STARTING_CAPITAL
    total_withdrawn = 0.0
    
    yearly_data = []
    current_year = returns.index[0].year
    
    val_qqq = capital * WEIGHT_QQQ
    val_tlt = capital * WEIGHT_TLT
    capital_start_of_year = capital
    
    print("Running historical backtest with human psychology withdrawals...")
    
    for date, row in returns.iterrows():
        # End of year logic
        if date.year > current_year:
            capital_end_of_year = val_qqq + val_tlt
            yearly_gain_pct = (capital_end_of_year - capital_start_of_year) / capital_start_of_year
            
            withdrawal = calculate_human_withdrawal(yearly_gain_pct, capital_end_of_year)
            
            total_withdrawn += withdrawal
            capital_end_of_year -= withdrawal
            
            yearly_data.append({
                'Year': current_year,
                'Capital': capital_end_of_year,
                'Cumulative_Withdrawn': total_withdrawn,
                'Yearly_Gain_Pct': yearly_gain_pct,
                'Withdrawn_This_Year': withdrawal
            })
            
            # Rebalance
            val_qqq = capital_end_of_year * WEIGHT_QQQ
            val_tlt = capital_end_of_year * WEIGHT_TLT
            capital_start_of_year = capital_end_of_year
            
            current_year = date.year
            
        # Daily compounding
        val_qqq *= (1 + float(row['QQQ']))
        val_tlt *= (1 + float(row['TLT']))
        
    # Final year
    capital_end_of_year = val_qqq + val_tlt
    yearly_gain_pct = (capital_end_of_year - capital_start_of_year) / capital_start_of_year
    withdrawal = calculate_human_withdrawal(yearly_gain_pct, capital_end_of_year)
    total_withdrawn += withdrawal
    capital_end_of_year -= withdrawal
    
    yearly_data.append({
        'Year': current_year,
        'Capital': capital_end_of_year,
        'Cumulative_Withdrawn': total_withdrawn,
        'Yearly_Gain_Pct': yearly_gain_pct,
        'Withdrawn_This_Year': withdrawal
    })
    
    df_results = pd.DataFrame(yearly_data)
    
    # ─── GENERATE CHART ───
    print("Generating chart...")
    plt.figure(figsize=(14, 7))
    
    years = df_results['Year']
    cap = df_results['Capital']
    wd = df_results['Cumulative_Withdrawn']
    
    plt.bar(years, cap, color='#3498db', label='Portfolio Capital')
    plt.bar(years, wd, bottom=cap, color='#e74c3c', label='Cumulative Cash Withdrawn')
    
    plt.title(f'Historical Backtest (2005-2024): Rs. 7 Lakhs Initial\n70% QQQ / 30% TLT | Human Psychology Withdrawals', fontsize=16, fontweight='bold', pad=20)
    plt.xlabel('Year', fontsize=12)
    plt.ylabel('Amount (Rs. in Lakhs)', fontsize=12)
    plt.xticks(years, rotation=45)
    
    plt.gca().yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{x/100000:.1f} L'))
    
    plt.legend(loc='upper left', fontsize=11)
    plt.grid(axis='y', linestyle='--', alpha=0.5)
    
    for i, (c, w) in enumerate(zip(cap, wd)):
        total = c + w
        plt.text(years.iloc[i], total + (total*0.02), f'{total/100000:.1f}L', ha='center', va='bottom', fontsize=8, fontweight='bold', rotation=90)
    
    plt.tight_layout()
    output_path = "C:\\Users\\ASUS\\Downloads\\MEDICO4\\historical_human_7L_barchart.png"
    plt.savefig(output_path, dpi=300)
    print(f"Chart saved to {output_path}")
    
    print(f"\n--- 20-YEAR BACKTEST RESULTS (2005 - 2024) ---")
    print(f"Initial Capital: Rs. {STARTING_CAPITAL:,.0f}")
    print(f"Final Capital: Rs. {capital_end_of_year:,.0f}")
    print(f"Total Cash Withdrawn: Rs. {total_withdrawn:,.0f}")
    print(f"Total Combined Wealth: Rs. {(capital_end_of_year + total_withdrawn):,.0f}")

if __name__ == "__main__":
    main()
