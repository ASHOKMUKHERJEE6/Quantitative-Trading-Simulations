import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

TICKER = "^BSESN"
START_YEAR = 2015
END_YEAR = 2024
STARTING_BALANCE = 1500000.0
LEVERAGE = 2.0
ENTRY_THRESH = 0.01
CNTR_THRESH = 50
TAKE_PROFIT = 0.05
ANNUAL_WITHDRAWAL = 3000000.0  # 30 Lakhs per year

REINVESTMENT_CAPS = [
    30_00_00_000,   # 30 Crores
    50_00_00_000,   # 50 Crores
    100_00_00_000,  # 100 Crores
]

def calculate_taxes(notional):
    brk = 40.0
    exch = notional * 2 * 0.000019
    stt = notional * 0.000125
    gst = (brk + exch) * 0.18
    stamp = notional * 0.00002
    sebi = notional * 2 * 0.000001
    return brk + exch + stt + gst + stamp + sebi

def run_scenario(df, reinvestment_cap):
    capital = STARTING_BALANCE
    total_withdrawn = 0.0
    capital_history = []
    dates_history = []
    ever_below_initial = False
    min_capital = capital
    min_capital_date = df.index[0]
    
    state = 0
    cntr = 0
    mem = 0
    cumulative_profit = 0
    days_in_trade = 0
    total_trade_m2m = 0
    
    last_year_end = df.index[0].year
    
    for date, row in df.iterrows():
        daily_ret = float(row['Daily_Return'])
        leveraged_return = daily_ret * LEVERAGE
        
        # Annual Withdrawal (at end of each calendar year)
        if date.year > last_year_end:
            if capital > STARTING_BALANCE + ANNUAL_WITHDRAWAL:
                capital -= ANNUAL_WITHDRAWAL
                total_withdrawn += ANNUAL_WITHDRAWAL
            last_year_end = date.year
            
            # Cap reinvestment
            if capital > reinvestment_cap:
                excess = capital - reinvestment_cap
                capital = reinvestment_cap
                total_withdrawn += excess
        
        # Track capital
        if capital < STARTING_BALANCE:
            ever_below_initial = True
        if capital < min_capital:
            min_capital = capital
            min_capital_date = date
            
        capital_history.append(capital)
        dates_history.append(date)
        
        if capital <= 0:
            break
            
        if state == 0:
            if leveraged_return > ENTRY_THRESH:
                state = 1
                notional = capital * LEVERAGE
                capital -= calculate_taxes(notional)
                
                mem = leveraged_return
                cumulative_profit = leveraged_return
                cntr = 0
                days_in_trade = 1
                
                daily_pnl = capital * leveraged_return
                capital += daily_pnl
                total_trade_m2m = daily_pnl
                
        elif state == 1:
            daily_pnl = capital * leveraged_return
            capital += daily_pnl
            total_trade_m2m += daily_pnl
            cumulative_profit += leveraged_return
            days_in_trade += 1
            cntr += 1
            
            # Rollover check
            if days_in_trade % 21 == 0:
                notional = capital * LEVERAGE
                capital -= calculate_taxes(notional)
            
            exit_trade = False
            exit_reason = ""
            
            if (1 + cumulative_profit) <= 0:
                exit_trade = True
                exit_reason = "Margin Call / Wipeout"
            elif cumulative_profit >= TAKE_PROFIT:
                exit_trade = True
                exit_reason = "Take Profit Hit"
            elif leveraged_return < 0:
                if mem + leveraged_return < 0:
                    if cntr > CNTR_THRESH:
                        exit_trade = True
                        exit_reason = "Premature Settlement Loss"
                else:
                    exit_trade = True
                    exit_reason = "Momentum Loss Exit"
                    
            if exit_trade:
                notional = capital * LEVERAGE
                capital -= calculate_taxes(notional)
                state = 0
                total_trade_m2m = 0
                
    return {
        'dates': dates_history,
        'capital': capital_history,
        'final_capital': capital,
        'total_withdrawn': total_withdrawn,
        'ever_below_initial': ever_below_initial,
        'min_capital': min_capital,
        'min_capital_date': min_capital_date,
    }

def main():
    print("Downloading 10 years of Sensex data...")
    df = yf.download(TICKER, start=f"{START_YEAR}-01-01", end=f"{END_YEAR}-12-31")
    df['Daily_Return'] = df['Close'].pct_change()
    df.dropna(inplace=True)
    print(f"Data range: {df.index[0].date()} to {df.index[-1].date()} ({len(df)} trading days)")
    
    # Run all 3 scenarios
    results = {}
    for cap in REINVESTMENT_CAPS:
        cap_label = f"{int(cap / 1e7)} Cr"
        print(f"\nRunning scenario: Reinvestment Cap = {cap_label}...")
        results[cap_label] = run_scenario(df, cap)
        r = results[cap_label]
        print(f"  Final Capital: Rs. {r['final_capital']:,.0f}")
        print(f"  Total Withdrawn: Rs. {r['total_withdrawn']:,.0f}")
        print(f"  Ever Below 15L: {r['ever_below_initial']}")
        if r['ever_below_initial']:
            print(f"  Min Capital: Rs. {r['min_capital']:,.0f} on {r['min_capital_date'].date()}")
    
    # ─── Plot Comparative Chart ───
    fig, ax = plt.subplots(figsize=(20, 12))
    
    colors = {'30 Cr': '#e74c3c', '50 Cr': '#3498db', '100 Cr': '#2ecc71'}
    
    for label, r in results.items():
        ax.plot(r['dates'], r['capital'], linewidth=2.5, color=colors[label],
                label=f"Cap {label} (Final: ₹{r['final_capital']/1e7:.1f}Cr, Withdrawn: ₹{r['total_withdrawn']/1e7:.1f}Cr)")
    
    # Draw the initial investment line
    ax.axhline(STARTING_BALANCE, color='black', linewidth=2, linestyle='--', label=f'Initial Investment (₹15L)')
    
    ax.set_title('10-Year F&O Simulation: 2x Leverage, ₹30L Annual Withdrawal\nComparative Reinvestment Caps: 30Cr vs 50Cr vs 100Cr', 
                 fontsize=18, pad=20, fontweight='bold')
    ax.set_xlabel('Date', fontsize=14)
    ax.set_ylabel('Trading Capital (Rs.)', fontsize=14)
    
    # Format y-axis in Crores
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'₹{x/1e7:.0f}Cr' if x >= 1e7 else f'₹{x/1e5:.0f}L'))
    
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    plt.xticks(rotation=45)
    
    ax.legend(fontsize=13, loc='upper left')
    ax.grid(axis='both', linestyle='--', alpha=0.5)
    
    # ─── Add Safety Report Below the Graph ───
    safety_text = "═══ CAPITAL SAFETY REPORT ═══\n"
    for label, r in results.items():
        if r['ever_below_initial']:
            safety_text += f"⚠ Cap {label}: Capital DROPPED below ₹15L!  Minimum: ₹{r['min_capital']:,.0f} on {r['min_capital_date'].date()}\n"
        else:
            safety_text += f"✅ Cap {label}: Capital NEVER dropped below ₹15L.  Lowest: ₹{r['min_capital']:,.0f} on {r['min_capital_date'].date()}\n"
    
    safety_text += f"\n{'─'*60}\n"
    safety_text += f"Starting Capital: ₹15,00,000  |  Leverage: 2x  |  Annual Withdrawal: ₹30,00,000\n"
    
    for label, r in results.items():
        safety_text += f"Cap {label}:  Final Capital = ₹{r['final_capital']/1e7:.2f}Cr  |  Total Withdrawn = ₹{r['total_withdrawn']/1e7:.2f}Cr  |  Grand Total = ₹{(r['final_capital']+r['total_withdrawn'])/1e7:.2f}Cr\n"
    
    fig.text(0.5, -0.08, safety_text, ha='center', va='top', fontsize=12, 
             fontfamily='monospace',
             bbox=dict(boxstyle='round,pad=0.8', facecolor='#1a1a2e', edgecolor='#e94560', alpha=0.95),
             color='#eaeaea')
    
    plt.tight_layout()
    
    output_path = "C:\\Users\\ASUS\\Downloads\\MEDICO4\\comparative_reinvestment_chart.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"\nChart saved to {output_path}")

if __name__ == "__main__":
    main()
