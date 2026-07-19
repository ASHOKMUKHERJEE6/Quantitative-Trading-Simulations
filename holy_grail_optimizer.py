import yfinance as yf
import pandas as pd
import numpy as np
import itertools
import multiprocessing as mp
import time
from numba import njit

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
    
    n = len(returns)
    for i in range(n):
        ret = returns[i]
        trading_days += 1
        
        if state == 0:
            if ret > entry_thresh:
                state = 1
                cntr = 1
                mem = ret
                cumulative_profit = ret
                days_in_trade = 1
        else:
            capital += capital * ret
            cumulative_profit += ret
            days_in_trade += 1
            cntr += 1
            
            exit_trade = False
            if (1.0 + cumulative_profit) <= 0.0:
                exit_trade = True
            elif cumulative_profit >= take_profit:
                exit_trade = True
            elif ret < 0:
                if mem + ret < 0:
                    if cntr > cntr_thresh:
                        exit_trade = True
                else:
                    exit_trade = True
                    
            if exit_trade:
                # Apply a small 0.1% tax/slippage/brokerage factor on exit
                capital -= capital * 0.001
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
    # args = (returns_array, entry, take_profit, cntr, wd, cap)
    ret_arr, e, tp, cntr, wd, cap = args
    final_wealth = sim_core(ret_arr, e, tp, cntr, wd, cap)
    return (e, tp, cntr, wd, final_wealth)

# ═══════════════════════════════════════════════════════════════
# 2. MAIN ORCHESTRATOR
# ═══════════════════════════════════════════════════════════════
def main():
    STARTING_CAPITAL = 700000.0
    
    print("1. Fetching NIFTY 50 Historical Data (2007-2024)...")
    ticker = "^NSEI"
    df = yf.download(ticker, start="2007-01-01", end="2024-12-31", progress=False)
    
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
    # 3. BUILD THE PARAMETER GRID (500,000 Combinations)
    # ═══════════════════════════════════════════════════════════════
    print("3. Building 5 Lakh Combination Grid...")
    # 50 values from 0.1% to 5.0%
    entry_grid = np.linspace(0.001, 0.05, 50)
    # 50 values from 1% to 50%
    tp_grid = np.linspace(0.01, 0.50, 50)
    # 50 values from 1 day to 50 days
    cntr_grid = np.arange(1, 51)
    # 4 withdrawal strategies: 0%, 2%, 5%, 10%
    wd_grid = np.array([0.0, 0.02, 0.05, 0.10])
    
    # itertools product creates all permutations
    all_combos = list(itertools.product(entry_grid, tp_grid, cntr_grid, wd_grid))
    
    # Package arguments for multiprocessing
    print(f"   Generated {len(all_combos):,} precise tuning combinations.")
    
    task_args = [ (returns_array, c[0], c[1], c[2], c[3], STARTING_CAPITAL) for c in all_combos ]
    
    # ═══════════════════════════════════════════════════════════════
    # 4. PARALLEL GRID SEARCH (USING ALL CORES)
    # ═══════════════════════════════════════════════════════════════
    print("4. Executing Parallel Grid Search across all CPU cores...")
    start_time = time.time()
    
    # Use 90% of available cores
    num_cores = max(1, int(mp.cpu_count() * 0.9))
    
    with mp.Pool(num_cores) as pool:
        # Use chunksize for massive speedup
        results = pool.map(evaluate_params, task_args, chunksize=5000)
        
    elapsed = time.time() - start_time
    print(f"   Completed {len(results):,} simulations in {elapsed:.1f} seconds!")
    
    # ═══════════════════════════════════════════════════════════════
    # 5. SORT AND EXTRACT THE HOLY GRAIL
    # ═══════════════════════════════════════════════════════════════
    # Sort by final wealth descending
    results.sort(key=lambda x: x[4], reverse=True)
    
    print("\n" + "="*60)
    print("THE HOLY GRAIL FOR NIFTY 50 (INDIAN MARKET)")
    print("="*60)
    
    top = results[0]
    print(f"Total Combined Wealth Generated: Rs. {top[4]:,.0f}")
    print(f"  Starting Capital    : Rs. {STARTING_CAPITAL:,.0f}")
    print(f"  Return Multiplier   : {top[4]/STARTING_CAPITAL:.1f}x")
    print("\n--- OPTIMAL TUNING PARAMETERS ---")
    print(f"  Entry Threshold     : {top[0]*100:.2f}%")
    print(f"  Take Profit Target  : {top[1]*100:.2f}%")
    print(f"  Stop-Loss Timeout   : {top[2]} days")
    print(f"  Quarterly Withdrawal: {top[3]*100:.1f}%")
    print("="*60)
    
    print("\nTop 5 Runner-Ups:")
    for i in range(1, 6):
        r = results[i]
        print(f"  #{i+1}: Entry {r[0]*100:.2f}%, TP {r[1]*100:.2f}%, Stop {r[2]}d, WD {r[3]*100:.1f}% => Wealth: Rs. {r[4]:,.0f}")

    # Save top 100 to CSV
    df_res = pd.DataFrame(results[:100], columns=['EntryThresh', 'TakeProfit', 'StopLossDays', 'QuarterlyWithdrawal', 'TotalWealth'])
    df_res.to_csv('top_100_indian_tunings.csv', index=False)
    print("\nSaved Top 100 configurations to 'top_100_indian_tunings.csv'")

if __name__ == '__main__':
    # Required for Windows multiprocessing
    mp.freeze_support()
    main()
