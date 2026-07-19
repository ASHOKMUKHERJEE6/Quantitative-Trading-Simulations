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
MONTHLY_DEPOSIT = 50000.0  # SIP Amount

def calculate_taxes(notional):
    return notional * 0.0015

def run_simulation_sip(df):
    # Start with the first monthly deposit of 8000
    capital = MONTHLY_DEPOSIT
    state = 0; cntr = 0; mem = 0; cumulative_profit = 0
    days_in_trade = 0
    trading_days = 0
    
    monthly_records = []
    
    last_ym = None
    for date, row in df.iterrows():
        daily_ret = float(row['Daily_Return'])
        leveraged_return = daily_ret * LEVERAGE
        trading_days += 1
        
        # Monthly deposit logic: 
        # When month changes, add another 8,000 to the trading capital
        ym = date.to_period('M')
        if last_ym is not None and ym != last_ym:
            capital += MONTHLY_DEPOSIT
            # Record previous month's final capital before the new deposit
            monthly_records.append({"YearMonth": str(last_ym), "Capital": capital - MONTHLY_DEPOSIT})
            
        last_ym = ym
        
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
    
    print("\nProcessing monthly SIP appreciation for each window...")
    for w in windows:
        df_slice = df.loc[w["start"]:w["end"]].copy()
        m_df = run_simulation_sip(df_slice)
        m_df['Window'] = w["name"]
        m_df['Month_Number'] = range(1, len(m_df) + 1)
        all_windows_df = pd.concat([all_windows_df, m_df], ignore_index=True)
        
    # Pivot
    pivot_df = all_windows_df.pivot(index='Month_Number', columns='Window', values='Capital')
    pivot_df.to_csv("sip_appreciation_50k_sip.csv")
    print("Saved complete monthly SIP data to 'sip_appreciation_50k_sip.csv'")
    
    # Print yearly milestones to stdout
    print("\n--- YEARLY MILESTONES (Monthly Deposit: Rs. 50,000) ---")
    milestones = [12, 24, 36, 48, 60]
    for m in milestones:
        year_num = m // 12
        total_invested = MONTHLY_DEPOSIT * m
        row_str = f"End of Year {year_num} (Month {m}) | Total Invested: Rs. {total_invested:,.0f}"
        print(row_str)
        for col in pivot_df.columns:
            if m in pivot_df.index:
                val = pivot_df.loc[m, col]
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
