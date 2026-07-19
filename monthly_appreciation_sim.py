import yfinance as yf
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

# US HOLY GRAIL PARAMETERS
LEVERAGE = 2.0
ENTRY_THRESH = 0.0115
TAKE_PROFIT = 0.0210
CNTR_THRESH = 10
STARTING_CAPITAL = 50000.0  # 50k

def calculate_taxes(notional):
    return notional * 0.0015

def run_simulation_monthly(df):
    capital = STARTING_CAPITAL
    state = 0; cntr = 0; mem = 0; cumulative_profit = 0
    days_in_trade = 0
    trading_days = 0
    
    monthly_records = []
    
    # We will record capital at the end of each month
    df['YearMonth'] = df.index.to_period('M')
    grouped = df.groupby('YearMonth')
    
    # Let's iterate day by day, and when the month changes, we record the capital.
    last_ym = None
    for date, row in df.iterrows():
        daily_ret = float(row['Daily_Return'])
        leveraged_return = daily_ret * LEVERAGE
        trading_days += 1
        
        if capital <= 0:
            capital = 0
            
        if capital > 0:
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
        
        # Record at end of day, but we will group/filter for the last day of each month
        ym = date.to_period('M')
        if last_ym is not None and ym != last_ym:
            # Month has changed, record capital for the previous month
            monthly_records.append({"YearMonth": str(last_ym), "Capital": capital})
        last_ym = ym
        
    # Append the very last day
    if last_ym is not None:
        monthly_records.append({"YearMonth": str(last_ym), "Capital": capital})
        
    return pd.DataFrame(monthly_records)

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
    
    all_windows_df = pd.DataFrame()
    
    print("\nProcessing monthly appreciation for each window...")
    for w in windows:
        df_slice = df.loc[w["start"]:w["end"]].copy()
        m_df = run_simulation_monthly(df_slice)
        m_df['Window'] = w["name"]
        # Add relative Month number (1 to 60)
        m_df['Month_Number'] = range(1, len(m_df) + 1)
        all_windows_df = pd.concat([all_windows_df, m_df], ignore_index=True)
        
    # Pivot to create a nice comparison table
    pivot_df = all_windows_df.pivot(index='Month_Number', columns='Window', values='Capital')
    pivot_df.to_csv("monthly_appreciation_50k.csv")
    print("Saved complete monthly data to 'monthly_appreciation_50k.csv'")
    
    # Print yearly milestones to stdout
    print("\n--- YEARLY MILESTONES (Initial Capital: Rs. 50,000) ---")
    milestones = [12, 24, 36, 48, 60]
    for m in milestones:
        year_num = m // 12
        row_str = f"End of Year {year_num} (Month {m}):"
        print(row_str)
        for col in pivot_df.columns:
            if m in pivot_df.index:
                val = pivot_df.loc[m, col]
                # Format to Crores or Lakhs
                if val >= 10000000:
                    val_str = f"Rs. {val/10000000:.2f} Cr"
                elif val >= 100000:
                    val_str = f"Rs. {val/100000:.2f} L"
                else:
                    val_str = f"Rs. {val:,.0f}"
                print(f"  - {col}: {val_str}")
            else:
                print(f"  - {col}: N/A")
                
if __name__ == "__main__":
    main()
