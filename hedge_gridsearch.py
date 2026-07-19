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

class HolyGrailEngine:
    def __init__(self, capital, direction=1):
        self.capital = capital
        self.direction = direction
        self.state = 0
        self.cntr = 0
        self.mem = 0
        self.cumulative_profit = 0
        self.days_in_trade = 0
        
    def process_day(self, daily_return):
        leveraged_return = daily_return * LEVERAGE * self.direction
        if self.capital <= 0:
            self.capital = 0
            return self.capital
        if self.state == 0:
            if leveraged_return > ENTRY_THRESH:
                self.state = 1
                self.capital -= calculate_taxes(self.capital * LEVERAGE)
                self.mem = leveraged_return
                self.cumulative_profit = leveraged_return
                self.cntr = 0; self.days_in_trade = 1
                self.capital += self.capital * leveraged_return
        elif self.state == 1:
            self.capital += self.capital * leveraged_return
            self.cumulative_profit += leveraged_return
            self.days_in_trade += 1; self.cntr += 1
            if self.days_in_trade % 21 == 0:
                self.capital -= calculate_taxes(self.capital * LEVERAGE)
            exit_trade = False
            if (1 + self.cumulative_profit) <= 0:
                exit_trade = True
            elif self.cumulative_profit >= TAKE_PROFIT:
                exit_trade = True
            elif leveraged_return < 0:
                if self.mem + leveraged_return < 0:
                    if self.cntr > CNTR_THRESH:
                        exit_trade = True
                else:
                    exit_trade = True
            if exit_trade:
                self.capital -= calculate_taxes(self.capital * LEVERAGE)
                self.state = 0
        return self.capital

    def inject_capital(self, amount):
        self.capital += amount

def run_hedged_sip(df, threshold, hedge_ratio):
    long_ratio = 1.0 - hedge_ratio  # e.g., 0.7 for Long if hedge_ratio=0.3
    short_ratio = hedge_ratio        # e.g., 0.3 for Short
    
    long_engine = HolyGrailEngine(MONTHLY_DEPOSIT * long_ratio, direction=+1)
    short_engine = HolyGrailEngine(MONTHLY_DEPOSIT * short_ratio, direction=-1)
    
    base_long = long_engine.capital
    base_short = short_engine.capital
    
    current_month = -1
    settle_count = 0
    
    for date, row in df.iterrows():
        daily_ret = float(row['Daily_Return'])
        
        # SIP Injection
        if date.month != current_month:
            current_month = date.month
            long_engine.inject_capital(MONTHLY_DEPOSIT * long_ratio)
            short_engine.inject_capital(MONTHLY_DEPOSIT * short_ratio)
            base_long += MONTHLY_DEPOSIT * long_ratio
            base_short += MONTHLY_DEPOSIT * short_ratio
            # Skip double injection on first day
            if date == df.index[0]:
                pass
        
        # Run both engines
        long_engine.process_day(daily_ret)
        short_engine.process_day(daily_ret)
        
        total_val = long_engine.capital + short_engine.capital
        total_base = base_long + base_short
        net_gain = total_val - total_base
        
        # Settlement trigger
        if total_base > 0 and net_gain >= (threshold * total_base):
            settle_count += 1
            taxes = total_val * 0.0015
            available = total_val - taxes
            
            # Re-create engines with new capital allocation
            long_engine = HolyGrailEngine(available * long_ratio, direction=+1)
            short_engine = HolyGrailEngine(available * short_ratio, direction=-1)
            base_long = long_engine.capital
            base_short = short_engine.capital
    
    final_val = long_engine.capital + short_engine.capital
    return final_val, settle_count

def main():
    print("Downloading US Nasdaq Data (2000-2024)...")
    df = yf.download("^NDX", start="2000-01-01", end="2024-12-31", progress=False)
    if isinstance(df.columns, pd.MultiIndex): df = df['Close']
    else: df = df[['Close']]
    df['Daily_Return'] = df.pct_change()
    df.dropna(inplace=True)
    
    windows = [
        {"name": "2000-2004", "start": "2000-01-01", "end": "2004-12-31"},
        {"name": "2005-2009", "start": "2005-01-01", "end": "2009-12-31"},
        {"name": "2010-2014", "start": "2010-01-01", "end": "2014-12-31"},
        {"name": "2015-2019", "start": "2015-01-01", "end": "2019-12-31"},
        {"name": "2020-2024", "start": "2020-01-01", "end": "2024-12-31"}
    ]
    
    # GRID SEARCH PARAMETERS
    thresholds = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 1.0, 1.2, 1.5]
    hedge_ratios = [0.10, 0.20, 0.30, 0.40, 0.50]  # Short allocation %
    
    print(f"\n{'='*100}")
    print(f" GRID SEARCH: HEDGED HOLY GRAIL SIP (Maximize Worst-Case)")
    print(f" Monthly SIP: Rs. 50,000 | Searching {len(thresholds)} thresholds x {len(hedge_ratios)} ratios = {len(thresholds)*len(hedge_ratios)} combos")
    print(f"{'='*100}\n")
    
    results = []
    
    for t in thresholds:
        for hr in hedge_ratios:
            row = {"Threshold": t, "HedgeRatio": hr}
            worst_val = float('inf')
            
            for w in windows:
                df_slice = df.loc[w["start"]:w["end"]].copy()
                final_val, settles = run_hedged_sip(df_slice, t, hr)
                row[w["name"]] = final_val
                row[f"{w['name']}_settles"] = settles
                if final_val < worst_val:
                    worst_val = final_val
            
            row["Worst_Case"] = worst_val
            results.append(row)
            
            # Print progress
            worst_cr = worst_val / 10000000
            vals_str = " | ".join([f"{row[w['name']]/10000000:.1f}Cr" for w in windows])
            print(f"  T={t:.1f} HR={hr:.0%}: {vals_str} | WORST={worst_cr:.1f}Cr")
    
    # Sort by worst case (descending)
    results.sort(key=lambda x: x["Worst_Case"], reverse=True)
    
    print(f"\n{'='*100}")
    print(f" TOP 10 CONFIGURATIONS (Sorted by WORST-CASE)")
    print(f"{'='*100}")
    for i, r in enumerate(results[:10]):
        worst_cr = r["Worst_Case"] / 10000000
        print(f"\n  #{i+1}: Threshold={r['Threshold']:.1f}x | Short Allocation={r['HedgeRatio']:.0%}")
        for w in windows:
            val_cr = r[w["name"]] / 10000000
            settles = r[f"{w['name']}_settles"]
            print(f"       {w['name']}: Rs. {val_cr:.2f} Cr ({settles} settlements)")
        print(f"       >>> WORST CASE: Rs. {worst_cr:.2f} Cr <<<")
    
    # Save full results
    results_df = pd.DataFrame(results)
    results_df.to_csv("hedge_grid_search_results.csv", index=False)
    print(f"\nFull results saved to hedge_grid_search_results.csv")

if __name__ == "__main__":
    main()
