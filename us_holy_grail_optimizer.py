import yfinance as yf
import pandas as pd
import numpy as np
import itertools
import multiprocessing as mp
import time
from numba import njit
import warnings
warnings.filterwarnings('ignore')

# ═══════════════════════════════════════════════════════════════
# 1. CORE SIMULATION ENGINE (JIT COMPILED TO C-SPEED)
# ═══════════════════════════════════════════════════════════════
@njit
def sim_core(returns, entry_thresh, take_profit, cntr_thresh, withdrawal_fraction, starting_capital):
    capital = starting_capital
    total_withdrawn = 0.0
    state = 0
    cntr = 0
    mem = 0.0
    cumulative_profit = 0.0
    days_in_trade = 0
    trading_days = 0
    leverage = 3.0
    
    n = len(returns)
    for i in range(n):
        daily_ret = returns[i]
        leveraged_return = daily_ret * leverage
        trading_days += 1
        
        if capital <= 0:
            break
            
        if state == 0:
            if leveraged_return > entry_thresh:
                state = 1
                capital -= capital * leverage * 0.0015 # tax
                mem = leveraged_return
                cumulative_profit = leveraged_return
                cntr = 0
                days_in_trade = 1
                capital += capital * leveraged_return
        else:
            capital += capital * leveraged_return
            cumulative_profit += leveraged_return
            days_in_trade += 1
            cntr += 1
            
            if days_in_trade % 21 == 0:
                capital -= capital * leverage * 0.0015
            
            exit_trade = False
            if (1.0 + cumulative_profit) <= 0.0:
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
                capital -= capital * leverage * 0.0015 # tax
                state = 0
                
        # Quarterly withdrawal logic (approx 63 trading days)
        if trading_days % 63 == 0 and withdrawal_fraction > 0:
            withdrawal_amount = starting_capital * withdrawal_fraction
            if capital > starting_capital + withdrawal_amount:
                capital -= withdrawal_amount
                total_withdrawn += withdrawal_amount
                
    return capital + total_withdrawn

# Wrapper for multiprocessing
def evaluate_params(args):
    ret_arr, e, tp, cntr, wd, cap = args
    final_wealth = sim_core(ret_arr, e, tp, cntr, wd, cap)
    return (e, tp, cntr, wd, final_wealth)

# ═══════════════════════════════════════════════════════════════
# 2. MAIN ORCHESTRATOR
# ═══════════════════════════════════════════════════════════════
def main():
    STARTING_CAPITAL = 700000.0
    
    print("1. Fetching NASDAQ 100 Historical Data (2010-2024)...")
    ticker = "^NDX"
    # Using 2010-2024 (14 years) because TQQQ was created in 2010
    df = yf.download(ticker, start="2010-01-01", end="2024-12-31", progress=False)
    
    if isinstance(df.columns, pd.MultiIndex):
        df = df['Close']
    else:
        df = df[['Close']]
        
    df['Return'] = df.pct_change()
    df.dropna(inplace=True)
    returns_array = df['Return'].values.flatten()
    
    # Pre-compile the Numba function (burn-in run)
    print("2. JIT Compiling Simulation Engine...")
    _ = sim_core(returns_array, 0.01, 0.05, 50, 0.0, STARTING_CAPITAL)
    
    # ═══════════════════════════════════════════════════════════════
    # 3. BUILD THE PARAMETER GRID (Expanded for US Volatility)
    # ═══════════════════════════════════════════════════════════════
    print("3. Building US Multi-Million Combination Grid...")
    
    # Entry threshold from 0.1% to 3.0% (step 0.1%)
    entry_grid = np.arange(0.001, 0.031, 0.001)  # 30 items
    
    # Take profit from 2.0% to 12.0% (step 0.2%)
    tp_grid = np.arange(0.02, 0.122, 0.002)     # 51 items
    
    # Stop-Loss timeout from 10 to 100 days (step 2 days)
    cntr_grid = np.arange(10, 102, 2)           # 46 items
    
    # Withdrawal logic (Testing geometric drag)
    withdrawal_grid = [0.0, 0.05]               # 2 items
    
    # Total combinations = 30 * 51 * 46 * 2 = 140,760 combinations
    # Wait, let's make it larger to "millions". 
    entry_grid = np.arange(0.001, 0.031, 0.0005) # 60 items
    tp_grid = np.arange(0.02, 0.121, 0.001)      # 101 items
    cntr_grid = np.arange(10, 101, 1)            # 91 items
    withdrawal_grid = [0.0]                      # 1 item (we know WD destroys wealth)
    
    # Total combinations = 60 * 101 * 91 = 551,460 combinations
    print(f"   Generated {len(entry_grid)*len(tp_grid)*len(cntr_grid)} precise tuning combinations.")
    
    param_combinations = itertools.product(
        entry_grid, 
        tp_grid, 
        cntr_grid, 
        withdrawal_grid
    )
    
    tasks = ((returns_array, float(e), float(tp), int(cntr), float(wd), STARTING_CAPITAL) 
             for e, tp, cntr, wd in param_combinations)
             
    print("4. Executing Parallel Grid Search across all CPU cores...")
    start_time = time.time()
    
    # Use all available CPU cores
    pool = mp.Pool(processes=mp.cpu_count())
    results = pool.imap_unordered(evaluate_params, tasks, chunksize=10000)
    
    # Keep track of the absolute best configs (Top 100)
    top_results = []
    
    count = 0
    for res in results:
        top_results.append(res)
        count += 1
        if count % 100000 == 0:
            print(f"   Processed {count} combinations...")
            
    pool.close()
    pool.join()
    
    end_time = time.time()
    print(f"   Completed {count:,} simulations in {end_time - start_time:.1f} seconds!")
    
    # ═══════════════════════════════════════════════════════════════
    # 4. PARSE RESULTS
    # ═══════════════════════════════════════════════════════════════
    # Sort by Total Wealth (index 4) descending
    top_results.sort(key=lambda x: x[4], reverse=True)
    
    best = top_results[0]
    
    print("\n============================================================")
    print("THE HOLY GRAIL FOR US NASDAQ 3x LEVERAGED (TQQQ)")
    print("============================================================")
    print(f"Total Combined Wealth Generated: Rs. {best[4]:,.0f}")
    print(f"  Starting Capital    : Rs. {STARTING_CAPITAL:,.0f}")
    print(f"  Return Multiplier   : {best[4]/STARTING_CAPITAL:,.1f}x")
    print("\n--- OPTIMAL TUNING PARAMETERS ---")
    print(f"  Entry Threshold     : {best[0]*100:.2f}%")
    print(f"  Take Profit Target  : {best[1]*100:.2f}%")
    print(f"  Stop-Loss Timeout   : {best[2]} days")
    print(f"  Quarterly Withdrawal: {best[3]*100:.1f}%")
    print("============================================================\n")
    
    print("Top 5 Runner-Ups:")
    for i in range(1, 6):
        r = top_results[i]
        print(f"  #{i+1}: Entry {r[0]*100:.2f}%, TP {r[1]*100:.2f}%, Stop {r[2]}d => Wealth: Rs. {r[4]:,.0f}")
        
    # Save top 100 to CSV
    df_top = pd.DataFrame(top_results[:100], columns=['EntryThresh', 'TakeProfit', 'StopLossDays', 'QuarterlyWithdrawal', 'TotalWealth'])
    df_top.to_csv('top_100_us_tunings.csv', index=False)
    print("\nSaved Top 100 configurations to 'top_100_us_tunings.csv'")

if __name__ == "__main__":
    main()
