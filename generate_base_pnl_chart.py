import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

TICKER = "^BSESN"
START_YEAR = 2016
END_YEAR = 2024
STARTING_BALANCE = 700000.0
LEVERAGE = 5.0

# Tuned Parameters
ENTRY_THRESH = 0.01
CNTR_THRESH = 50
TAKE_PROFIT = 0.05

def calculate_fno_tax(notional_value):
    brokerage = 40.0
    stt = notional_value * 0.000125
    exchange = notional_value * 2 * 0.000019
    gst = (brokerage + exchange) * 0.18
    stamp = notional_value * 0.00002
    sebi = notional_value * 2 * 0.000001
    return brokerage + stt + exchange + gst + stamp + sebi

def get_base_bi_monthly_pnl():
    df = yf.download(TICKER, start=f"{START_YEAR}-01-01", end=f"{END_YEAR}-12-31")
    df['Daily_Return'] = df['Close'].pct_change()
    df.dropna(inplace=True)
    
    ser = df['Daily_Return'].values
    state = 0
    cntr = 0
    mem = 0
    cumulative_profit = 0
    daily_strategy_returns = np.zeros(len(ser))
    
    for i, x in enumerate(ser):
        leveraged_return = x * LEVERAGE
        if state == 0:
            if leveraged_return < 0:
                state = 0
            if leveraged_return > ENTRY_THRESH:
                state = 1
                tax_pct = calculate_fno_tax(1.0 * LEVERAGE) / 1.0 
                daily_strategy_returns[i] = leveraged_return - tax_pct
                mem = leveraged_return
                cumulative_profit = leveraged_return
                cntr = 0
        elif state == 1:
            cumulative_profit += leveraged_return
            if (1 + cumulative_profit) <= 0:
                daily_strategy_returns[i] = -1.0
                state = 0
                continue
                
            if cumulative_profit >= TAKE_PROFIT:
                state = 0
                tax_pct = calculate_fno_tax(1.0 * LEVERAGE) / 1.0
                daily_strategy_returns[i] = leveraged_return - tax_pct
                continue
            
            if leveraged_return < 0:
                if mem + leveraged_return < 0:
                    if cntr > CNTR_THRESH:
                        state = 0
                        tax_pct = calculate_fno_tax(1.0 * LEVERAGE) / 1.0
                        daily_strategy_returns[i] = leveraged_return - tax_pct
                    else:
                        daily_strategy_returns[i] = leveraged_return
                else:
                    state = 0
                    tax_pct = calculate_fno_tax(1.0 * LEVERAGE) / 1.0
                    daily_strategy_returns[i] = leveraged_return - tax_pct
            else:
                daily_strategy_returns[i] = leveraged_return
        cntr += 1
        
    df['Strategy_Return'] = daily_strategy_returns
    
    # Resample to 2-month periods
    # Get the % return for each 2-month block
    bi_monthly = df['Strategy_Return'].resample('2ME').apply(lambda x: (1 + x).prod() - 1)
    
    # Calculate NON-AGGREGATED absolute profit in Rs.
    # We apply the % return strictly to a fresh 700,000 base every 2 months
    absolute_pnl = bi_monthly * STARTING_BALANCE
    return absolute_pnl

def generate_non_aggregated_chart(absolute_pnl):
    plt.figure(figsize=(14, 6))
    
    dates = absolute_pnl.index
    values = absolute_pnl.values
    colors = ['green' if val >= 0 else 'red' for val in values]
    
    plt.bar(dates, values, width=40, color=colors, alpha=0.8, edgecolor='black', linewidth=0.5)
    
    plt.title('Non-Aggregated 2-Month Net Profit (Fixed Rs. 7,00,000 Base Capital)', fontsize=16)
    plt.ylabel('Net Profit / Loss (Rs.)', fontsize=12)
    plt.xlabel('Year', fontsize=12)
    
    # Format Y axis
    current_values = plt.gca().get_yticks()
    plt.gca().set_yticklabels(['{:,.0f}'.format(x) for x in current_values])
    
    plt.grid(axis='y', linestyle='--', alpha=0.5)
    plt.axhline(0, color='black', linewidth=1)
    plt.tight_layout()
    
    output_path = r"C:\Users\ASUS\.gemini\antigravity-ide\brain\2717296a-880c-4e6c-9248-19a00ce0dc81\pure_pnl_chart.png"
    plt.savefig(output_path)
    print(f"Chart saved to {output_path}")

if __name__ == "__main__":
    pnl_data = get_base_bi_monthly_pnl()
    generate_non_aggregated_chart(pnl_data)
