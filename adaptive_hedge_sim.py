import yfinance as yf
import pandas as pd

SIP_AMOUNT = 50000.0
TAX_RATE = 0.0015
THRESHOLD = 0.8          # Net gain threshold to trigger settlement
REVERSAL_DROP = 0.10     # 10% drop from peak → re-enter hedge mode

def run_adaptive_sim(df):
    """
    Adaptive Mode-Switching Algorithm:
    - HEDGE MODE: 50/50 Long/Short. Normal settlement with replenishment.
    - When settlement triggers and Long wins (bull detected):
      DON'T feed the loser. Go 100% Long.
    - BULL MODE: All capital in Long. SIP goes to Long only.
    - When market drops REVERSAL_DROP% from peak: re-enter Hedge Mode (50/50 split).
    - When settlement triggers and Short wins (bear detected):
      Normal replenishment (feed the Long loser). Stay in Hedge Mode.
    """
    cap_long = 0.0
    cap_short = 0.0
    base_long = 0.0
    base_short = 0.0
    
    mode = "HEDGE"  # Start in hedge mode
    peak_value = 0.0  # Track peak for reversal detection in bull mode
    
    current_month = -1
    
    count_hedge_settle = 0
    count_bull_enter = 0
    count_bull_exit = 0
    
    log = []
    
    for date, row in df.iterrows():
        ret = float(row['Daily_Return'])
        
        # ─── Market Move (2x Leverage) ───
        if mode == "HEDGE":
            cap_long *= (1 + 2 * ret)
            cap_short *= (1 - 2 * ret)
        elif mode == "BULL":
            cap_long *= (1 + 2 * ret)
            # cap_short stays at 0 (no short position)
        
        # ─── SIP Injection ───
        if date.month != current_month:
            current_month = date.month
            if mode == "HEDGE":
                half_sip = SIP_AMOUNT / 2.0
                cap_long += half_sip
                cap_short += half_sip
                base_long += half_sip
                base_short += half_sip
            elif mode == "BULL":
                # All SIP goes to Long — DON'T FEED THE LOSER
                cap_long += SIP_AMOUNT
                base_long += SIP_AMOUNT
        
        total_cap = cap_long + cap_short
        total_base = base_long + base_short
        net_gain = total_cap - total_base
        
        # ═══════════════════════════════════════
        # MODE: HEDGE — Check for settlement
        # ═══════════════════════════════════════
        if mode == "HEDGE":
            if total_base > 0 and net_gain >= (THRESHOLD * total_base):
                profit_long = cap_long - base_long
                profit_short = cap_short - base_short
                taxes = total_cap * TAX_RATE
                available = total_cap - taxes
                
                if profit_long > 0 and profit_short < 0:
                    # ━━━ BULL DETECTED ━━━
                    # Long won, Short lost. DON'T feed the loser!
                    # Liquidate Short, go 100% Long.
                    count_bull_enter += 1
                    cap_long = available  # ALL capital to Long
                    cap_short = 0.0
                    base_long = cap_long
                    base_short = 0.0
                    mode = "BULL"
                    peak_value = cap_long
                    log.append(f"  [{date.strftime('%Y-%m-%d')}] BULL DETECTED -> 100% Long | Capital: Rs. {available:,.0f}")
                    
                elif profit_short > 0 and profit_long < 0:
                    # ━━━ BEAR DETECTED ━━━
                    # Short won, Long lost. Feed the Long loser (hedge is working!)
                    count_hedge_settle += 1
                    shortfall = abs(profit_long)
                    cap_short = cap_short - shortfall - taxes
                    cap_long = base_long  # Replenished
                    base_long = cap_long
                    base_short = cap_short
                    log.append(f"  [{date.strftime('%Y-%m-%d')}] BEAR SETTLE -> Replenish Long | Capital: Rs. {cap_long + cap_short:,.0f}")
                    
                else:
                    # Both won (rare) — just deduct taxes, stay hedged
                    count_hedge_settle += 1
                    cap_long -= taxes * (cap_long / total_cap)
                    cap_short -= taxes * (cap_short / total_cap)
                    base_long = cap_long
                    base_short = cap_short
                    log.append(f"  [{date.strftime('%Y-%m-%d')}] BOTH WON -> Settle | Capital: Rs. {cap_long + cap_short:,.0f}")
        
        # ═══════════════════════════════════════
        # MODE: BULL — Check for reversal
        # ═══════════════════════════════════════
        elif mode == "BULL":
            if cap_long > peak_value:
                peak_value = cap_long
            
            drawdown = (peak_value - cap_long) / peak_value if peak_value > 0 else 0
            
            if drawdown >= REVERSAL_DROP:
                # ━━━ BULL RUN OVER ━━━
                # Market dropped from peak. Re-establish 50/50 hedge.
                count_bull_exit += 1
                taxes = cap_long * TAX_RATE
                available = cap_long - taxes
                cap_long = available / 2.0
                cap_short = available / 2.0
                base_long = cap_long
                base_short = cap_short
                mode = "HEDGE"
                log.append(f"  [{date.strftime('%Y-%m-%d')}] REVERSAL -> Re-hedge 50/50 | Capital: Rs. {available:,.0f}")
    
    final_value = cap_long + cap_short
    return final_value, count_hedge_settle, count_bull_enter, count_bull_exit, mode, log

def main():
    print("Downloading US Nasdaq Data (2010-2019)...")
    df = yf.download("^NDX", start="2010-01-01", end="2019-12-31", progress=False)
    
    if isinstance(df.columns, pd.MultiIndex): df = df['Close'].copy()
    else: df = df[['Close']].copy()
    
    if isinstance(df, pd.Series): df = df.to_frame(name='Close')
    else: df.columns = ['Close']
        
    df['Daily_Return'] = df['Close'].pct_change()
    df = df.dropna()
    
    print(f"\n{'='*65}")
    print(f" ADAPTIVE MODE-SWITCHING HEDGING SIMULATION")
    print(f" Period: 2010-2019 (10-Year Bull Market)")
    print(f" Total out-of-pocket SIP: Rs. {120 * SIP_AMOUNT:,.0f}")
    print(f" Settlement Threshold: {THRESHOLD}x")
    print(f" Reversal Drop to re-hedge: {REVERSAL_DROP*100:.0f}%")
    print(f"{'='*65}\n")
    
    final_cap, h_count, b_enter, b_exit, final_mode, log = run_adaptive_sim(df)
    
    print("EVENT LOG:")
    for entry in log:
        print(entry)
    
    print(f"\n{'-'*65}")
    print(f" Final Mode: {final_mode}")
    print(f" Final Capital: Rs. {final_cap:,.0f}")
    print(f"{'-'*65}")
    print(f" Hedge Settlements (Bear/Both): {h_count}")
    print(f" Bull Mode Entries:             {b_enter}")
    print(f" Bull Mode Exits (Reversals):   {b_exit}")
    print(f"{'-'*65}")
    
if __name__ == "__main__":
    main()
