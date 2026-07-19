import yfinance as yf
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

# ===================================================================
# HOLY GRAIL PARAMETERS (EXACT COPY)
# ===================================================================
LEVERAGE = 2.0
ENTRY_THRESH = 0.0115
TAKE_PROFIT = 0.0210
CNTR_THRESH = 10
MONTHLY_DEPOSIT = 50000.0

def calculate_taxes(notional):
    return notional * 0.0015

def run_sim_with_withdrawal(df, monthly_withdrawal=0, withdrawal_start_month=4):
    """
    Run the Holy Grail SIP algo for the given dataframe.
    - Deposits MONTHLY_DEPOSIT every month.
    - Withdraws monthly_withdrawal every month starting from withdrawal_start_month.
    - Returns final capital.
    """
    capital = MONTHLY_DEPOSIT
    state = 0; cntr = 0; mem = 0; cumulative_profit = 0
    days_in_trade = 0
    
    last_ym = None
    month_count = 1  # We start with month 1 (first deposit already done)
    
    for date, row in df.iterrows():
        daily_ret = float(row['Daily_Return'])
        leveraged_return = daily_ret * LEVERAGE
        
        ym = date.to_period('M')
        if last_ym is not None and ym != last_ym:
            month_count += 1
            # Deposit SIP
            capital += MONTHLY_DEPOSIT
            # Withdraw if applicable
            if month_count >= withdrawal_start_month and monthly_withdrawal > 0:
                capital -= monthly_withdrawal
                if capital < 0:
                    capital = 0
        last_ym = ym
        
        if capital <= 0:
            capital = 0
            continue
            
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
    
    total_deposited = MONTHLY_DEPOSIT * month_count
    total_withdrawn = monthly_withdrawal * max(0, month_count - withdrawal_start_month + 1)
    return capital, month_count, total_deposited, total_withdrawn

def fmt(val):
    if val >= 10000000:
        return f"Rs. {val/10000000:.2f} Cr"
    elif val >= 100000:
        return f"Rs. {val/100000:.2f} L"
    else:
        return f"Rs. {val:,.0f}"

def main():
    print("Downloading US Nasdaq Data (2000-2024)...")
    df = yf.download("^NDX", start="2000-01-01", end="2024-12-31", progress=False)
    if isinstance(df.columns, pd.MultiIndex): df = df['Close']
    else: df = df[['Close']]
    df['Daily_Return'] = df.pct_change()
    df.dropna(inplace=True)
    
    # 15-year windows
    windows = [
        {"name": "2000-2014", "start": "2000-01-01", "end": "2014-12-31"},
        {"name": "2005-2019", "start": "2005-01-01", "end": "2019-12-31"},
        {"name": "2010-2024", "start": "2010-01-01", "end": "2024-12-31"},
    ]
    
    print(f"\n{'='*80}")
    print(f" 15-YEAR HOLY GRAIL SIP: SAFE MONTHLY WITHDRAWAL FINDER")
    print(f" Monthly SIP: Rs. {MONTHLY_DEPOSIT:,.0f}")
    print(f" Withdrawal starts: Month 4")
    print(f" Constraint: Final capital >= 90% of no-withdrawal baseline")
    print(f"{'='*80}")
    
    for w in windows:
        df_slice = df.loc[w["start"]:w["end"]].copy()
        
        # Step 1: Get baseline (no withdrawal)
        baseline_cap, months, total_dep, _ = run_sim_with_withdrawal(df_slice, 0, 4)
        target_cap = baseline_cap * 0.90  # 90% of baseline
        
        print(f"\n--- {w['name']} ({months} months) ---")
        print(f"  Baseline (No Withdrawal): {fmt(baseline_cap)}")
        print(f"  Total Deposited: {fmt(total_dep)}")
        print(f"  Target (90% of baseline): {fmt(target_cap)}")
        
        # Step 2: Binary search for max safe withdrawal
        lo = 0
        hi = baseline_cap / (months - 3)  # Upper bound: withdraw everything evenly
        hi = min(hi, 50000000)  # Cap at 5 Cr/month to be reasonable
        
        best_withdrawal = 0
        
        for _ in range(50):  # 50 iterations of binary search = very precise
            mid = (lo + hi) / 2
            final_cap, _, _, total_wd = run_sim_with_withdrawal(df_slice, mid, 4)
            
            if final_cap >= target_cap:
                best_withdrawal = mid
                lo = mid
            else:
                hi = mid
        
        # Verify the best withdrawal
        final_cap, _, _, total_wd = run_sim_with_withdrawal(df_slice, best_withdrawal, 4)
        pct_retained = (final_cap / baseline_cap) * 100
        
        print(f"  Safe Monthly Withdrawal: {fmt(best_withdrawal)}")
        print(f"  Total Withdrawn (15 yrs): {fmt(total_wd)}")
        print(f"  Final Capital After Withdrawals: {fmt(final_cap)} ({pct_retained:.1f}% of baseline)")
        print(f"  Net Wealth = Final Capital + Total Withdrawn = {fmt(final_cap + total_wd)}")
    
    # Step 3: Find the WORST-CASE safe withdrawal (safe across ALL windows)
    print(f"\n{'='*80}")
    print(f" FINDING UNIVERSALLY SAFE WITHDRAWAL (Works in ALL 15-year windows)")
    print(f"{'='*80}")
    
    lo = 0
    hi = 10000000  # 1 Cr/month upper bound
    
    for _ in range(50):
        mid = (lo + hi) / 2
        safe_for_all = True
        
        for w in windows:
            df_slice = df.loc[w["start"]:w["end"]].copy()
            baseline_cap, _, _, _ = run_sim_with_withdrawal(df_slice, 0, 4)
            target_cap = baseline_cap * 0.90
            final_cap, _, _, _ = run_sim_with_withdrawal(df_slice, mid, 4)
            
            if final_cap < target_cap:
                safe_for_all = False
                break
        
        if safe_for_all:
            lo = mid
        else:
            hi = mid
    
    universal_safe = lo
    
    print(f"\n  UNIVERSALLY SAFE Monthly Withdrawal: {fmt(universal_safe)}")
    print(f"\n  Verification across all windows:")
    
    for w in windows:
        df_slice = df.loc[w["start"]:w["end"]].copy()
        baseline_cap, months, _, _ = run_sim_with_withdrawal(df_slice, 0, 4)
        final_cap, _, _, total_wd = run_sim_with_withdrawal(df_slice, universal_safe, 4)
        pct = (final_cap / baseline_cap) * 100
        print(f"    {w['name']}: Baseline={fmt(baseline_cap)} | After Withdrawal={fmt(final_cap)} ({pct:.1f}%) | Total Withdrawn={fmt(total_wd)}")

if __name__ == "__main__":
    main()
