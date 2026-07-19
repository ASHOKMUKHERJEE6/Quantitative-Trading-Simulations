import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings('ignore')

# ═══════════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════════
INITIAL_CAPITAL = 100000.0  # 1 Lakh INR equivalent
NUM_SIMULATIONS = 1000      # 1,000 parallel futures
YEARS_TO_SIMULATE = 30
TRADING_DAYS_PER_YEAR = 252
TOTAL_DAYS = YEARS_TO_SIMULATE * TRADING_DAYS_PER_YEAR

# Portfolio Allocation
WEIGHT_QQQ = 0.70
WEIGHT_TLT = 0.30

# Psychology Withdrawal Rules
# Calculated annually at the end of each year
def calculate_human_withdrawal(yearly_gain_pct, current_capital):
    if yearly_gain_pct > 0.25:
        # Greed: Huge win, take out 15%
        return current_capital * 0.15
    elif yearly_gain_pct >= 0.05:
        # Content: Normal win, take out 5%
        return current_capital * 0.05
    else:
        # Fear: Loss or tiny win, take out 0%
        return 0.0

# ═══════════════════════════════════════════════════════════════
# DATA FETCHING & MONTE CARLO ENGINE
# ═══════════════════════════════════════════════════════════════
def fetch_historical_returns():
    print("Fetching historical data for QQQ and TLT...")
    # Fetch since TLT inception (around 2002) to capture real correlations
    data = yf.download(["QQQ", "TLT"], start="2005-01-01", end="2024-12-31", progress=False)['Close']
    data.dropna(inplace=True)
    
    # Calculate daily returns
    returns = data.pct_change().dropna()
    return returns

def main():
    print("=" * 70)
    print("MONTE CARLO FORWARD SIMULATOR: THE NEXT 30 YEARS")
    print("=" * 70)
    
    hist_returns = fetch_historical_returns()
    
    # We will use "Block Bootstrapping" (or just random day sampling) to preserve the exact daily correlation between QQQ and TLT.
    # We create an array of indices to sample from the historical data
    num_historical_days = len(hist_returns)
    
    print(f"Generating {NUM_SIMULATIONS} parallel futures over {YEARS_TO_SIMULATE} years...")
    
    # Pre-allocate arrays for performance
    # Shape: (NUM_SIMULATIONS, TOTAL_DAYS)
    # We sample historical rows. This preserves the correlation perfectly.
    random_indices = np.random.randint(0, num_historical_days, size=(NUM_SIMULATIONS, TOTAL_DAYS))
    
    # Convert hist_returns to numpy arrays for fast lookup
    qqq_returns = hist_returns['QQQ'].values
    tlt_returns = hist_returns['TLT'].values
    
    # Map random indices to actual returns
    sim_qqq_ret = qqq_returns[random_indices]
    sim_tlt_ret = tlt_returns[random_indices]
    
    # We will track the end-of-year capital and total withdrawn for each simulation
    results_capital = np.zeros((NUM_SIMULATIONS, YEARS_TO_SIMULATE + 1))
    results_withdrawn = np.zeros((NUM_SIMULATIONS, YEARS_TO_SIMULATE + 1))
    
    results_capital[:, 0] = INITIAL_CAPITAL
    
    print("Running Human Psychology algorithm across all futures...")
    
    for sim in range(NUM_SIMULATIONS):
        capital = INITIAL_CAPITAL
        total_withdrawn = 0.0
        
        # Track units of QQQ and TLT
        # We assume starting price is normalized to 1 for simplicity of allocation
        val_qqq = capital * WEIGHT_QQQ
        val_tlt = capital * WEIGHT_TLT
        
        for year in range(1, YEARS_TO_SIMULATE + 1):
            capital_start_of_year = val_qqq + val_tlt
            
            start_day = (year - 1) * TRADING_DAYS_PER_YEAR
            end_day = year * TRADING_DAYS_PER_YEAR
            
            # Daily compounding for this year
            for day in range(start_day, end_day):
                val_qqq *= (1 + sim_qqq_ret[sim, day])
                val_tlt *= (1 + sim_tlt_ret[sim, day])
            
            # End of year logic
            capital_end_of_year = val_qqq + val_tlt
            yearly_gain_pct = (capital_end_of_year - capital_start_of_year) / capital_start_of_year
            
            # 1. Human Psychology Withdrawal
            withdrawal_amount = calculate_human_withdrawal(yearly_gain_pct, capital_end_of_year)
            total_withdrawn += withdrawal_amount
            capital_end_of_year -= withdrawal_amount
            
            # 2. Annual Rebalancing (Back to 70/30 split)
            if capital_end_of_year > 0:
                val_qqq = capital_end_of_year * WEIGHT_QQQ
                val_tlt = capital_end_of_year * WEIGHT_TLT
            else:
                val_qqq = 0
                val_tlt = 0
                capital_end_of_year = 0
                
            results_capital[sim, year] = capital_end_of_year
            results_withdrawn[sim, year] = total_withdrawn
            
            if capital_end_of_year <= 0:
                # Ruined
                break
                
    # ═══════════════════════════════════════════════════════════════
    # STATISTICAL ANALYSIS & PLOTTING
    # ═══════════════════════════════════════════════════════════════
    print("Analyzing statistical outcomes...")
    
    timeframes = [7, 10, 15, 20, 25, 30]
    stats_data = []
    
    for y in timeframes:
        caps = results_capital[:, y]
        wds = results_withdrawn[:, y]
        
        p10_cap = np.percentile(caps, 10)
        p50_cap = np.percentile(caps, 50)
        p90_cap = np.percentile(caps, 90)
        
        p50_wd = np.percentile(wds, 50)
        
        stats_data.append({
            'Year': y,
            'Worst_10%_Cap': p10_cap,
            'Median_Cap': p50_cap,
            'Top_10%_Cap': p90_cap,
            'Median_Withdrawn': p50_wd
        })
        
    print("\n" + "="*50)
    print("PROBABILITY SPREAD (INITIAL: Rs. 1 Lakh)")
    print("="*50)
    for row in stats_data:
        print(f"Year {row['Year']}:")
        print(f"  Worst Case (10th %ile) : Rs. {row['Worst_10%_Cap']/100000:.2f} Lakhs")
        print(f"  Median Case (50th %ile): Rs. {row['Median_Cap']/100000:.2f} Lakhs (Withdrawn: {row['Median_Withdrawn']/100000:.2f} Lakhs)")
        print(f"  Best Case (90th %ile)  : Rs. {row['Top_10%_Cap']/100000:.2f} Lakhs")
        print("-" * 50)

    # Plotting the Fan Chart
    plt.figure(figsize=(14, 8))
    
    years_x = np.arange(0, YEARS_TO_SIMULATE + 1)
    
    # Calculate percentiles across all years
    p10 = np.percentile(results_capital, 10, axis=0)
    p25 = np.percentile(results_capital, 25, axis=0)
    p50 = np.percentile(results_capital, 50, axis=0)
    p75 = np.percentile(results_capital, 75, axis=0)
    p90 = np.percentile(results_capital, 90, axis=0)
    
    plt.fill_between(years_x, p10, p90, color='#3498db', alpha=0.2, label='80% Probability Range')
    plt.fill_between(years_x, p25, p75, color='#3498db', alpha=0.4, label='50% Probability Range')
    plt.plot(years_x, p50, color='#e74c3c', linewidth=2.5, label='Median Expected Growth')
    plt.plot(years_x, p10, color='black', linewidth=1, linestyle='--', alpha=0.5)
    plt.plot(years_x, p90, color='black', linewidth=1, linestyle='--', alpha=0.5)
    
    plt.title('Monte Carlo: 30-Year Wealth Projection (1,000 Futures)\nRs. 1 Lakh | 70% QQQ / 30% TLT | Dynamic Human Withdrawals', fontsize=16, fontweight='bold', pad=20)
    plt.xlabel('Years into the Future', fontsize=12)
    plt.ylabel('Portfolio Capital (Log Scale)', fontsize=12)
    
    plt.yscale('log')
    plt.grid(True, which="both", ls="--", alpha=0.3)
    plt.legend(loc='upper left', fontsize=11)
    
    # Add milestone markers for the median line
    for y in timeframes:
        plt.scatter(y, p50[y], color='#e74c3c', zorder=5)
        plt.text(y, p50[y] * 1.2, f'Yr {y}\nRs.{p50[y]/100000:.1f}L', ha='center', va='bottom', fontsize=9, fontweight='bold')
    
    plt.tight_layout()
    output_path = "C:\\Users\\ASUS\\Downloads\\MEDICO4\\monte_carlo_fan_chart.png"
    plt.savefig(output_path, dpi=300)
    print(f"\nChart saved to {output_path}")

if __name__ == "__main__":
    main()
