import yfinance as yf
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

# ===================================================================
# HOLY GRAIL PARAMETERS (EXACT COPY FROM sip_appreciation_sim.py)
# ===================================================================
LEVERAGE = 2.0
ENTRY_THRESH = 0.0115
TAKE_PROFIT = 0.0210
CNTR_THRESH = 10
MONTHLY_DEPOSIT = 50000.0

# ===================================================================
# HEDGING PARAMETERS
# ===================================================================
NET_GAIN_THRESHOLD = 0.8    # 0.8x = 80% net gain triggers settlement
HEDGE_RATIO = 0.5           # How much of capital goes to Short engine

def calculate_taxes(notional):
    return notional * 0.0015

# ===================================================================
# THE HOLY GRAIL ENGINE (runs identically for Long or Short)
# ===================================================================
class HolyGrailEngine:
    """
    Exact replica of the Holy Grail swing trading state machine.
    direction = +1 for Long, -1 for Short
    """
    def __init__(self, capital, direction=1):
        self.capital = capital
        self.direction = direction  # +1 = Long, -1 = Short (inverts returns)
        self.state = 0
        self.cntr = 0
        self.mem = 0
        self.cumulative_profit = 0
        self.days_in_trade = 0
        
    def process_day(self, daily_return):
        """Process one day of market data. Returns updated capital."""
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
                self.cntr = 0
                self.days_in_trade = 1
                self.capital += self.capital * leveraged_return
                
        elif self.state == 1:
            self.capital += self.capital * leveraged_return
            self.cumulative_profit += leveraged_return
            self.days_in_trade += 1
            self.cntr += 1
            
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
        """Add SIP capital."""
        self.capital += amount

# ===================================================================
# ADAPTIVE HEDGED SIP SIMULATION
# ===================================================================
def run_hedged_sip(df):
    """
    MODE 1 (HEDGE): Split capital 50/50 between Long engine and Short engine.
                     Both run the Holy Grail state machine independently.
                     When net gain >= threshold, settle and check direction.
    
    MODE 2 (BULL):  All capital in Long engine only. No Short engine.
                     When drawdown from peak >= 10%, re-enter hedge.
    """
    mode = "HEDGE"
    
    # Initialize engines
    long_engine = HolyGrailEngine(MONTHLY_DEPOSIT * HEDGE_RATIO, direction=+1)
    short_engine = HolyGrailEngine(MONTHLY_DEPOSIT * (1 - HEDGE_RATIO), direction=-1)
    
    base_long = long_engine.capital
    base_short = short_engine.capital
    
    peak_value = 0.0
    REVERSAL_DROP = 0.10
    
    current_month = -1
    
    count_bull_enter = 0
    count_bull_exit = 0
    count_hedge_settle = 0
    
    log = []
    monthly_records = []
    last_ym = None
    
    for date, row in df.iterrows():
        daily_ret = float(row['Daily_Return'])
        
        # Record month change
        ym = date.to_period('M')
        if last_ym is not None and ym != last_ym:
            total_val = long_engine.capital + short_engine.capital
            monthly_records.append({"YearMonth": str(last_ym), "Capital": total_val})
        last_ym = ym
        
        # SIP Injection
        if date.month != current_month:
            current_month = date.month
            if mode == "HEDGE":
                long_engine.inject_capital(MONTHLY_DEPOSIT * HEDGE_RATIO)
                short_engine.inject_capital(MONTHLY_DEPOSIT * (1 - HEDGE_RATIO))
                base_long += MONTHLY_DEPOSIT * HEDGE_RATIO
                base_short += MONTHLY_DEPOSIT * (1 - HEDGE_RATIO)
            elif mode == "BULL":
                long_engine.inject_capital(MONTHLY_DEPOSIT)
                base_long += MONTHLY_DEPOSIT
            # Skip injection on very first day (already initialized)
            if len(monthly_records) == 0 and date == df.index[0]:
                pass  # Already injected in __init__
        
        # Run engines
        if mode == "HEDGE":
            long_engine.process_day(daily_ret)
            short_engine.process_day(daily_ret)
            
            total_val = long_engine.capital + short_engine.capital
            total_base = base_long + base_short
            net_gain = total_val - total_base
            
            # Check settlement trigger
            if total_base > 0 and net_gain >= (NET_GAIN_THRESHOLD * total_base):
                profit_long = long_engine.capital - base_long
                profit_short = short_engine.capital - base_short
                taxes = total_val * 0.0015
                available = total_val - taxes
                
                if profit_long > 0 and profit_short < 0:
                    # BULL DETECTED - Long won, Short lost
                    # DON'T feed the loser. Go 100% Long.
                    count_bull_enter += 1
                    long_engine = HolyGrailEngine(available, direction=+1)
                    short_engine = HolyGrailEngine(0, direction=-1)
                    base_long = available
                    base_short = 0
                    mode = "BULL"
                    peak_value = available
                    log.append(f"  [{date.strftime('%Y-%m-%d')}] BULL DETECTED -> 100% Long | Capital: Rs. {available:,.0f}")
                    
                elif profit_short > 0 and profit_long < 0:
                    # BEAR/CRASH - Short won, Long lost
                    # Feed the Long loser (hedge worked!) and stay hedged
                    count_hedge_settle += 1
                    long_engine = HolyGrailEngine(available * HEDGE_RATIO, direction=+1)
                    short_engine = HolyGrailEngine(available * (1 - HEDGE_RATIO), direction=-1)
                    base_long = long_engine.capital
                    base_short = short_engine.capital
                    log.append(f"  [{date.strftime('%Y-%m-%d')}] BEAR SETTLE -> Re-hedge | Capital: Rs. {available:,.0f}")
                    
                else:
                    # Both won
                    count_hedge_settle += 1
                    long_engine = HolyGrailEngine(available * HEDGE_RATIO, direction=+1)
                    short_engine = HolyGrailEngine(available * (1 - HEDGE_RATIO), direction=-1)
                    base_long = long_engine.capital
                    base_short = short_engine.capital
                    log.append(f"  [{date.strftime('%Y-%m-%d')}] BOTH WON -> Re-hedge | Capital: Rs. {available:,.0f}")
                    
        elif mode == "BULL":
            long_engine.process_day(daily_ret)
            
            if long_engine.capital > peak_value:
                peak_value = long_engine.capital
            
            drawdown = (peak_value - long_engine.capital) / peak_value if peak_value > 0 else 0
            
            if drawdown >= REVERSAL_DROP:
                # Bull run over. Re-establish hedge.
                count_bull_exit += 1
                taxes = long_engine.capital * 0.0015
                available = long_engine.capital - taxes
                long_engine = HolyGrailEngine(available * HEDGE_RATIO, direction=+1)
                short_engine = HolyGrailEngine(available * (1 - HEDGE_RATIO), direction=-1)
                base_long = long_engine.capital
                base_short = short_engine.capital
                mode = "HEDGE"
                peak_value = 0
                log.append(f"  [{date.strftime('%Y-%m-%d')}] REVERSAL -> Re-hedge 50/50 | Capital: Rs. {available:,.0f}")
    
    # Append final month
    if last_ym is not None:
        total_val = long_engine.capital + short_engine.capital
        monthly_records.append({"YearMonth": str(last_ym), "Capital": total_val})
    
    final_val = long_engine.capital + short_engine.capital
    return final_val, count_hedge_settle, count_bull_enter, count_bull_exit, mode, log, pd.DataFrame(monthly_records)

# ===================================================================
# MAIN
# ===================================================================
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
    
    print(f"\n{'='*70}")
    print(f" HEDGED HOLY GRAIL SIP SIMULATION (Adaptive Mode-Switching)")
    print(f" Monthly SIP: Rs. {MONTHLY_DEPOSIT:,.0f}")
    print(f" Net Gain Threshold: {NET_GAIN_THRESHOLD}x")
    print(f" Hedge Ratio: {HEDGE_RATIO*100:.0f}% Long / {(1-HEDGE_RATIO)*100:.0f}% Short")
    print(f"{'='*70}")
    
    milestones = [12, 24, 36, 48, 60]
    
    for w in windows:
        df_slice = df.loc[w["start"]:w["end"]].copy()
        final_val, h_count, b_enter, b_exit, final_mode, log, m_df = run_hedged_sip(df_slice)
        
        print(f"\n--- {w['name']} ---")
        for entry in log:
            print(entry)
        print(f"  Final Mode: {final_mode}")
        print(f"  Hedge Settlements: {h_count} | Bull Entries: {b_enter} | Bull Exits: {b_exit}")
        
        # Yearly milestones
        for m in milestones:
            if m <= len(m_df):
                val = m_df.iloc[m-1]['Capital']
                total_invested = MONTHLY_DEPOSIT * m
                if val >= 10000000:
                    val_str = f"Rs. {val/10000000:.2f} Cr"
                elif val >= 100000:
                    val_str = f"Rs. {val/100000:.2f} L"
                else:
                    val_str = f"Rs. {val:,.0f}"
                print(f"  Year {m//12} (Month {m}): {val_str} (Invested: Rs. {total_invested/100000:.1f} L)")

if __name__ == "__main__":
    main()
