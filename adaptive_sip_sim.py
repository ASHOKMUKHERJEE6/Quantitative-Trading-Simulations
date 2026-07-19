import yfinance as yf
import pandas as pd
import numpy as np

LEVERAGE = 2.0
SIP_AMOUNT = 50000.0

# SWING TRADER (BULL MARKET)
SWING_ENTRY = 0.01
SWING_TP = 0.0210
SWING_STOP = 10

# HOLY GRAIL SCALPER (BEAR/CRASH MARKET)
SCALP_ENTRY = 0.0115
SCALP_TP = 0.0210
SCALP_STOP = 10

def calculate_taxes(notional):
    return notional * 0.0015

def run_adaptive_sip(df):
    capital = 0.0 # Start with 0, first day of month 1 adds SIP
    state = 0; cntr = 0; mem = 0; cumulative_profit = 0
    days_in_trade = 0
    current_month = -1
    
    current_entry = SWING_ENTRY
    current_tp = SWING_TP
    current_stop = SWING_STOP
    
    yearly_results = {}
    start_year = df.index[0].year
    
    for date, row in df.iterrows():
        # Add SIP on the first trading day of a new month
        if date.month != current_month:
            # If in a trade, we can't easily inject capital into the same trade position without messing up the average price.
            # In our simulation, capital is cash when state=0, and fully deployed when state=1.
            # To be realistic, we just add the SIP to the total capital. 
            # If state=1, the new capital is "cash" until the trade exits, or we assume we buy more.
            # For simplicity, we just add it to 'capital', and it will compound with the ongoing trade return daily.
            capital += SIP_AMOUNT
            current_month = date.month
            
        daily_ret = float(row['Daily_Return'])
        leveraged_return = daily_ret * LEVERAGE
        close_price = float(row['Close'])
        sma_200 = float(row['SMA_200'])
        
        if state == 0:
            if pd.isna(sma_200):
                pass
            else:
                if close_price >= sma_200:
                    current_entry = SWING_ENTRY
                    current_tp = SWING_TP
                    current_stop = SWING_STOP
                else:
                    current_entry = SCALP_ENTRY
                    current_tp = SCALP_TP
                    current_stop = SCALP_STOP
                    
        if capital <= 0:
            capital = 0 # Can't go below 0, but we still add SIP next month
            
        if capital > 0:
            if state == 0:
                if leveraged_return > current_entry:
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
                elif cumulative_profit >= current_tp:
                    exit_trade = True
                elif leveraged_return < 0:
                    if mem + leveraged_return < 0:
                        if cntr > current_stop:
                            exit_trade = True
                    else:
                        exit_trade = True
                        
                if exit_trade:
                    capital -= calculate_taxes(capital * LEVERAGE)
                    state = 0
                    
        # Record yearly results (last day of the year)
        # We check if it's the last trading day of the year in our dataset
        # Actually, simpler: if the next row's year is different, or it's the very last row
        
    # We will compute yearly milestones by grouping by year after the loop.
    # To do this accurately, let's track daily capital
    pass

def run_adaptive_sip_with_tracking(df):
    capital = 0.0 
    state = 0; cntr = 0; mem = 0; cumulative_profit = 0
    days_in_trade = 0
    current_month = -1
    
    current_entry = SWING_ENTRY
    current_tp = SWING_TP
    current_stop = SWING_STOP
    
    yearly_milestones = []
    current_year = df.index[0].year
    year_counter = 1
    
    for i in range(len(df)):
        date = df.index[i]
        row = df.iloc[i]
        
        if date.month != current_month:
            capital += SIP_AMOUNT
            current_month = date.month
            
        daily_ret = float(row['Daily_Return'])
        leveraged_return = daily_ret * LEVERAGE
        close_price = float(row['Close'])
        sma_200 = float(row['SMA_200'])
        
        if state == 0:
            if not pd.isna(sma_200):
                if close_price >= sma_200:
                    current_entry = SWING_ENTRY
                    current_tp = SWING_TP
                    current_stop = SWING_STOP
                else:
                    current_entry = SCALP_ENTRY
                    current_tp = SCALP_TP
                    current_stop = SCALP_STOP
                    
        if capital > 0:
            if state == 0:
                if leveraged_return > current_entry:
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
                elif cumulative_profit >= current_tp:
                    exit_trade = True
                elif leveraged_return < 0:
                    if mem + leveraged_return < 0:
                        if cntr > current_stop:
                            exit_trade = True
                    else:
                        exit_trade = True
                        
                if exit_trade:
                    capital -= calculate_taxes(capital * LEVERAGE)
                    state = 0
                    
        # Check if year changed or end of dataframe
        is_last_day_of_year = False
        if i == len(df) - 1:
            is_last_day_of_year = True
        elif df.index[i+1].year != current_year:
            is_last_day_of_year = True
            
        if is_last_day_of_year:
            yearly_milestones.append(capital)
            if i < len(df) - 1:
                current_year = df.index[i+1].year
                year_counter += 1
                
    return yearly_milestones

def main():
    print("Downloading US Nasdaq Data (1999-2024)...")
    df = yf.download("^NDX", start="1999-01-01", end="2024-12-31", progress=False)
    
    if isinstance(df.columns, pd.MultiIndex): 
        df = df['Close'].copy()
    else: 
        df = df[['Close']].copy()
    
    if isinstance(df, pd.Series):
        df = df.to_frame(name='Close')
    else:
        df.columns = ['Close']
        
    df['Daily_Return'] = df['Close'].pct_change()
    df['SMA_200'] = df['Close'].rolling(window=200).mean()
    df = df.loc["2000-01-01":].copy()
    
    windows = [
        {"name": "2000-2004", "start": "2000-01-01", "end": "2004-12-31"},
        {"name": "2005-2009", "start": "2005-01-01", "end": "2009-12-31"},
        {"name": "2010-2014", "start": "2010-01-01", "end": "2014-12-31"},
        {"name": "2015-2019", "start": "2015-01-01", "end": "2019-12-31"},
        {"name": "2020-2024", "start": "2020-01-01", "end": "2024-12-31"}
    ]
    
    results = []
    
    print(f"\n--- ADAPTIVE SIP RESULTS (Rs. {SIP_AMOUNT:,.0f}/month) ---")
    
    for w in windows:
        df_slice = df.loc[w["start"]:w["end"]].copy()
        milestones = run_adaptive_sip_with_tracking(df_slice)
        
        row = {"Window": w["name"]}
        for y in range(5):
            if y < len(milestones):
                row[f"Year {y+1}"] = milestones[y]
            else:
                row[f"Year {y+1}"] = 0.0
                
        results.append(row)
        
    res_df = pd.DataFrame(results)
    
    def format_currency(val):
        if val >= 10000000:
            return f"Rs. {val/10000000:.2f} Cr"
        elif val >= 100000:
            return f"Rs. {val/100000:.2f} L"
        else:
            return f"Rs. {val:,.0f}"
            
    # Format the dataframe for display
    display_df = res_df.copy()
    for y in range(1, 6):
        display_df[f"Year {y}"] = display_df[f"Year {y}"].apply(format_currency)
        
    print(display_df.to_string(index=False))
    
    display_df.to_csv("C:\\Users\\ASUS\\Downloads\\MEDICO4\\adaptive_sip_50k_results.csv", index=False)
    print("\nResults saved to C:\\Users\\ASUS\\Downloads\\MEDICO4\\adaptive_sip_50k_results.csv")

if __name__ == "__main__":
    main()
