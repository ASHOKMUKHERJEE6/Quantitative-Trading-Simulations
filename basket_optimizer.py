import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from itertools import product
import warnings
warnings.filterwarnings('ignore')

# ═══════════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════════
START_YEAR = 2018
END_YEAR = 2024
LEVERAGE = 1.0
ENTRY_THRESH = 0.01
CNTR_THRESH = 50
TAKE_PROFIT = 0.05
MAX_TOTAL_INVESTMENT = 4000000.0  # 40 Lakhs
TARGET_GAIN = 10000000000.0      # 1000 Crores

REINVESTMENT_CAPS = [
    20_00_00_000,   # 20 Crores
    50_00_00_000,   # 50 Crores
    100_00_00_000,  # 100 Crores
]

# Instruments: (Name, yfinance ticker, min margin per lot in INR)
INSTRUMENTS = [
    ("Sensex",          "^BSESN",  800000),    # 8L
    ("Nifty 50",        "^NSEI",   600000),    # 6L
    ("S&P 500 Micro",   "^GSPC",   106000),    # 1.06L
    ("Nasdaq 100 Micro","^NDX",    142000),    # 1.42L
    ("Nikkei 225 Mini", "^N225",    84000),    # 0.84L
    ("FTSE 100",        "^FTSE",   580000),    # 5.8L
]

# ═══════════════════════════════════════════════════════════════
# SIMULATION ENGINE
# ═══════════════════════════════════════════════════════════════
def calculate_taxes(notional):
    brk = 40.0
    exch = notional * 2 * 0.000019
    stt = notional * 0.000125
    gst = (brk + exch) * 0.18
    stamp = notional * 0.00002
    sebi = notional * 2 * 0.000001
    return brk + exch + stt + gst + stamp + sebi

def run_simulation(df, starting_capital, reinvestment_cap):
    """Run the F&O simulation on a single instrument. Returns (final_capital, total_withdrawn, capital_history, dates)."""
    capital = starting_capital
    total_withdrawn = 0.0
    min_capital = capital
    ever_below = False
    
    state = 0; cntr = 0; mem = 0; cumulative_profit = 0
    days_in_trade = 0; total_trade_m2m = 0
    
    last_year_end = df.index[0].year
    capital_history = []
    dates_history = []
    
    for date, row in df.iterrows():
        daily_ret = float(row['Daily_Return'])
        leveraged_return = daily_ret * LEVERAGE
        
        # Annual withdrawal at year change: withdraw 50% of initial capital
        if date.year > last_year_end:
            annual_withdrawal = starting_capital * 0.50
            if capital > starting_capital + annual_withdrawal:
                capital -= annual_withdrawal
                total_withdrawn += annual_withdrawal
            last_year_end = date.year
            
            # Reinvestment cap
            if capital > reinvestment_cap:
                excess = capital - reinvestment_cap
                capital = reinvestment_cap
                total_withdrawn += excess
        
        if capital < starting_capital:
            ever_below = True
        if capital < min_capital:
            min_capital = capital
            
        capital_history.append(capital)
        dates_history.append(date)
        
        if capital <= 0:
            break
            
        if state == 0:
            if leveraged_return > ENTRY_THRESH:
                state = 1
                capital -= calculate_taxes(capital * LEVERAGE)
                mem = leveraged_return
                cumulative_profit = leveraged_return
                cntr = 0; days_in_trade = 1
                daily_pnl = capital * leveraged_return
                capital += daily_pnl
                total_trade_m2m = daily_pnl
                
        elif state == 1:
            daily_pnl = capital * leveraged_return
            capital += daily_pnl
            total_trade_m2m += daily_pnl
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
                state = 0; total_trade_m2m = 0
                
    total_gain = capital + total_withdrawn
    return {
        'final_capital': capital,
        'total_withdrawn': total_withdrawn,
        'total_gain': total_gain,
        'ever_below': ever_below,
        'min_capital': min_capital,
        'capital_history': capital_history,
        'dates': dates_history,
    }

# ═══════════════════════════════════════════════════════════════
# DATA DOWNLOAD
# ═══════════════════════════════════════════════════════════════
def download_all_data():
    """Download historical data for all instruments."""
    data = {}
    for name, ticker, _ in INSTRUMENTS:
        print(f"  Downloading {name} ({ticker})...")
        try:
            df = yf.download(ticker, start=f"{START_YEAR}-01-01", end=f"{END_YEAR}-12-31", progress=False)
            if len(df) < 100:
                print(f"    WARNING: Only {len(df)} rows for {name}. Skipping.")
                continue
            df['Daily_Return'] = df['Close'].pct_change()
            df.dropna(inplace=True)
            data[name] = df
            print(f"    OK: {len(df)} trading days ({df.index[0].date()} to {df.index[-1].date()})")
        except Exception as e:
            print(f"    ERROR downloading {name}: {e}")
    return data

# ═══════════════════════════════════════════════════════════════
# OPTIMIZER: Enumerate all feasible baskets
# ═══════════════════════════════════════════════════════════════
def find_optimal_baskets(per_lot_gains, reinvestment_cap):
    """Find all baskets within 40L budget. Return sorted by total gain descending."""
    
    instrument_names = list(per_lot_gains.keys())
    min_margins = {name: margin for name, _, margin in INSTRUMENTS if name in per_lot_gains}
    
    # Max lots per instrument given the full budget
    max_lots = {}
    for name in instrument_names:
        max_lots[name] = int(MAX_TOTAL_INVESTMENT // min_margins[name])
    
    # Generate all combinations (0 to max_lots for each)
    lot_ranges = [range(0, max_lots[name] + 1) for name in instrument_names]
    
    feasible_baskets = []
    
    for lot_combo in product(*lot_ranges):
        total_cost = sum(lot_combo[i] * min_margins[instrument_names[i]] for i in range(len(instrument_names)))
        
        if total_cost > MAX_TOTAL_INVESTMENT or total_cost == 0:
            continue
            
        # Total gain = sum of each instrument's gain * lots
        total_gain = sum(lot_combo[i] * per_lot_gains[instrument_names[i]] for i in range(len(instrument_names)))
        
        num_instruments = sum(1 for l in lot_combo if l > 0)
        
        basket = {
            'lots': {instrument_names[i]: lot_combo[i] for i in range(len(instrument_names)) if lot_combo[i] > 0},
            'total_cost': total_cost,
            'total_gain': total_gain,
            'num_instruments': num_instruments,
        }
        
        if total_gain >= TARGET_GAIN:
            feasible_baskets.append(basket)
    
    # Sort: fewest instruments first, then highest gain
    feasible_baskets.sort(key=lambda x: (x['num_instruments'], -x['total_gain']))
    
    return feasible_baskets

# ═══════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════
def main():
    print("=" * 70)
    print("GLOBAL F&O BASKET OPTIMIZER")
    print(f"Timeframe: {START_YEAR}-{END_YEAR} (7 years)")
    print(f"Budget: Rs. {MAX_TOTAL_INVESTMENT/1e5:.0f} Lakhs")
    print(f"Target: Rs. {TARGET_GAIN/1e7:.0f} Crores")
    print("=" * 70)
    
    print("\n[1/3] Downloading market data...")
    all_data = download_all_data()
    
    available_instruments = [(n, t, m) for n, t, m in INSTRUMENTS if n in all_data]
    print(f"\n{len(available_instruments)} instruments available.")
    
    # For each reinvestment cap, compute per-lot gains and find baskets
    all_results = {}
    
    for cap in REINVESTMENT_CAPS:
        cap_label = f"{int(cap/1e7)}Cr"
        print(f"\n{'='*70}")
        print(f"[2/3] Running simulations with Reinvestment Cap = {cap_label}")
        print(f"{'='*70}")
        
        per_lot_gains = {}
        per_lot_details = {}
        
        for name, ticker, min_margin in available_instruments:
            result = run_simulation(all_data[name], float(min_margin), cap)
            gain = result['total_gain']
            per_lot_gains[name] = gain
            per_lot_details[name] = result
            print(f"  {name:20s} | 1 lot @ Rs.{min_margin/1e5:.2f}L => Total Gain: Rs.{gain/1e7:.2f}Cr  (Final: {result['final_capital']/1e7:.2f}Cr + Withdrawn: {result['total_withdrawn']/1e7:.2f}Cr)")
        
        print(f"\n[3/3] Searching for optimal baskets (Cap={cap_label})...")
        baskets = find_optimal_baskets(per_lot_gains, cap)
        
        if baskets:
            print(f"  FOUND {len(baskets)} feasible baskets meeting Rs.1000Cr target!")
            best = baskets[0]
            print(f"\n  >>> BEST BASKET (fewest instruments): <<<")
            print(f"  Instruments: {best['num_instruments']}")
            for inst, lots in best['lots'].items():
                margin = [m for n, _, m in INSTRUMENTS if n == inst][0]
                print(f"    {inst}: {lots} lots x Rs.{margin/1e5:.2f}L = Rs.{lots*margin/1e5:.2f}L")
            print(f"  Total Investment: Rs.{best['total_cost']/1e5:.2f}L")
            print(f"  Total Gain: Rs.{best['total_gain']/1e7:.2f}Cr")
        else:
            print(f"  NO basket found that meets Rs.1000Cr target with Rs.40L budget.")
            # Show the best we found
            if per_lot_gains:
                # Just show what the max possible gain is
                max_possible = 0
                for name in per_lot_gains:
                    margin = [m for n, _, m in INSTRUMENTS if n == name][0]
                    max_lots_for_inst = int(MAX_TOTAL_INVESTMENT // margin)
                    inst_max = max_lots_for_inst * per_lot_gains[name]
                    if inst_max > max_possible:
                        max_possible = inst_max
                        best_single = name
                        best_lots = max_lots_for_inst
                print(f"  Best possible single-instrument: {best_single} x{best_lots} lots = Rs.{max_possible/1e7:.2f}Cr")
        
        all_results[cap_label] = {
            'per_lot_gains': per_lot_gains,
            'per_lot_details': per_lot_details,
            'baskets': baskets,
        }
    
    # ─── Generate Comparative Chart ───
    print(f"\n{'='*70}")
    print("Generating comparative chart...")
    
    fig, axes = plt.subplots(1, 3, figsize=(30, 10), sharey=False)
    
    colors_inst = {
        'Sensex': '#e74c3c',
        'Nifty 50': '#e67e22',
        'S&P 500 Micro': '#3498db',
        'Nasdaq 100 Micro': '#9b59b6',
        'Nikkei 225 Mini': '#2ecc71',
        'FTSE 100': '#1abc9c',
    }
    
    for idx, cap in enumerate(REINVESTMENT_CAPS):
        cap_label = f"{int(cap/1e7)}Cr"
        ax = axes[idx]
        
        details = all_results[cap_label]['per_lot_details']
        gains = all_results[cap_label]['per_lot_gains']
        
        for name in details:
            r = details[name]
            color = colors_inst.get(name, '#95a5a6')
            gain_cr = gains[name] / 1e7
            ax.plot(r['dates'], r['capital_history'], linewidth=2, color=color,
                    label=f"{name} ({gain_cr:.1f}Cr)")
        
        ax.set_title(f"Cap: {cap_label}", fontsize=16, fontweight='bold')
        ax.set_xlabel('Date', fontsize=12)
        ax.set_ylabel('Capital per Lot (Rs.)', fontsize=12)
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{x/1e7:.0f}Cr' if x >= 1e7 else f'{x/1e5:.1f}L'))
        ax.xaxis.set_major_locator(mdates.YearLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
        ax.tick_params(axis='x', rotation=45)
        ax.legend(fontsize=9, loc='upper left')
        ax.grid(axis='both', linestyle='--', alpha=0.4)
        ax.axhline(0, color='black', linewidth=0.5)
    
    # Summary text below the charts
    summary = ""
    for cap in REINVESTMENT_CAPS:
        cap_label = f"{int(cap/1e7)}Cr"
        baskets = all_results[cap_label]['baskets']
        gains = all_results[cap_label]['per_lot_gains']
        
        summary += f"{'─'*40}\nCap {cap_label}: "
        if baskets:
            b = baskets[0]
            parts = [f"{lots}x {inst}" for inst, lots in b['lots'].items()]
            summary += f"TARGET MET! Best: {' + '.join(parts)} | Cost: {b['total_cost']/1e5:.1f}L | Gain: {b['total_gain']/1e7:.0f}Cr\n"
        else:
            # Find best single
            best_g = 0
            for name in gains:
                margin = [m for n, _, m in INSTRUMENTS if n == name][0]
                ml = int(MAX_TOTAL_INVESTMENT // margin)
                g = ml * gains[name]
                if g > best_g:
                    best_g = g; best_n = name; best_l = ml
            summary += f"Target NOT met. Best: {best_l}x {best_n} = {best_g/1e7:.0f}Cr\n"
    
    fig.text(0.5, -0.02, summary, ha='center', va='top', fontsize=11,
             fontfamily='monospace',
             bbox=dict(boxstyle='round,pad=0.6', facecolor='#1a1a2e', edgecolor='#e94560', alpha=0.9),
             color='#eaeaea')
    
    plt.suptitle('Global F&O Basket: Per-Lot Capital Growth (7 Years, 2x Leverage)', 
                 fontsize=20, fontweight='bold', y=1.02)
    plt.tight_layout()
    
    output_path = "C:\\Users\\ASUS\\Downloads\\MEDICO4\\basket_optimizer_results.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"Chart saved to {output_path}")

if __name__ == "__main__":
    main()
