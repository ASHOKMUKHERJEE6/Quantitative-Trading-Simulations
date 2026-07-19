"""
═══════════════════════════════════════════════════════════════════════
  COMBINED MEGA OPTIMIZER — Rs. 1,000 Investment Advisor
═══════════════════════════════════════════════════════════════════════

  Combines ALL 5 algorithms from your algo_trading_sims toolkit:

  ENGINE 1: SMA Crossover + RSI         (from indian_market_optimizer.py)
  ENGINE 2: Holy Grail Swing Trader     (from holy_grail_optimizer.py)
  ENGINE 3: Adaptive Regime Switcher    (from adaptive_algo_sim.py)
  ENGINE 4: Hedged Long/Short           (from adaptive_hedge_sim.py)
  ENGINE 5: Cross-Market Hedge Pair     (from fixed_hedge_pair_sim.py)

  Tests Indian AND US stocks with Rs. 1,000 starting capital.
═══════════════════════════════════════════════════════════════════════
"""

import yfinance as yf
import pandas as pd
import numpy as np
import itertools
import time
import warnings
warnings.filterwarnings('ignore')

# ═══════════════════════════════════════════════════════════════
# GLOBAL CONFIG
# ═══════════════════════════════════════════════════════════════
INITIAL_BALANCE = 1000.0   # Rs. 1,000
START_DATE = "2025-01-01"
END_DATE   = "2026-07-03"

# Indian Stocks
INDIAN_TICKERS = [
    ("Suzlon Energy",    "SUZLON.NS"),
    ("Yes Bank",         "YESBANK.NS"),
    ("Vodafone Idea",    "IDEA.NS"),
    ("IRFC",             "IRFC.NS"),
    ("Adani Enterprises","ADANIENT.NS"),
    ("Tata Motors",      "TATAMOTORS.NS"),
    ("Reliance",         "RELIANCE.NS"),
    ("HDFC Bank",        "HDFCBANK.NS"),
    ("Infosys",          "INFY.NS"),
    ("TCS",              "TCS.NS"),
    ("ITC",              "ITC.NS"),
    ("SBI",              "SBIN.NS"),
    ("Bajaj Finance",    "BAJFINANCE.NS"),
    ("Bharti Airtel",    "BHARTIARTL.NS"),
    ("ICICI Bank",       "ICICIBANK.NS"),
    ("Wipro",            "WIPRO.NS"),
    ("Power Grid",       "POWERGRID.NS"),
    ("NTPC",             "NTPC.NS"),
    ("Coal India",       "COALINDIA.NS"),
    ("Jindal Steel",     "JINDALSTEL.NS"),
    ("Tata Steel",       "TATASTEEL.NS"),
    ("HCL Tech",         "HCLTECH.NS"),
]

# US/Foreign Stocks (for hedge pair analysis)
FOREIGN_TICKERS = [
    ("Nvidia",    "NVDA"),
    ("Tesla",     "TSLA"),
    ("Apple",     "AAPL"),
    ("Amazon",    "AMZN"),
    ("Microsoft", "MSFT"),
    ("Meta",      "META"),
    ("Google",    "GOOG"),
    ("Netflix",   "NFLX"),
]

# ═══════════════════════════════════════════════════════════════
# DATA DOWNLOAD
# ═══════════════════════════════════════════════════════════════
def fetch_stock_data(name, ticker):
    """Download and prepare stock data."""
    try:
        data = yf.download(ticker, start=START_DATE, end=END_DATE, progress=False)
        if data.empty or len(data) < 30:
            return None
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.droplevel(1)
        close = data['Close']
        if isinstance(close, pd.DataFrame):
            close = close.iloc[:, 0]
        df = pd.DataFrame({'Close': close})
        df['Daily_Return'] = df['Close'].pct_change()
        df['SMA_5']   = df['Close'].rolling(5).mean()
        df['SMA_10']  = df['Close'].rolling(10).mean()
        df['SMA_20']  = df['Close'].rolling(20).mean()
        df['SMA_50']  = df['Close'].rolling(50).mean()
        df['SMA_200'] = df['Close'].rolling(200).mean()
        # RSI
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))
        df.dropna(subset=['Daily_Return'], inplace=True)
        return df
    except Exception as e:
        return None


# ═══════════════════════════════════════════════════════════════
# ENGINE 1: SMA CROSSOVER + RSI (from indian_market_optimizer.py)
# ═══════════════════════════════════════════════════════════════
def engine1_sma_rsi(df, short_window, long_window, rsi_threshold=30):
    """Vectorized SMA crossover + RSI backtest."""
    data = df.copy()
    sma_s = data['Close'].rolling(window=short_window).mean()
    sma_l = data['Close'].rolling(window=long_window).mean()

    if rsi_threshold is not None and 'RSI' in data.columns:
        data['Signal'] = np.where((sma_s > sma_l) & (data['RSI'] > rsi_threshold), 1.0, 0.0)
    else:
        data['Signal'] = np.where(sma_s > sma_l, 1.0, 0.0)

    data['Position'] = data['Signal'].shift(1)
    data['Market_Returns'] = data['Close'].pct_change()
    data['Strategy_Returns'] = data['Position'] * data['Market_Returns']
    data['Cumulative_Returns'] = (1 + data['Strategy_Returns']).cumprod()

    valid = data.dropna(subset=['Cumulative_Returns'])
    if valid.empty:
        return INITIAL_BALANCE
    return INITIAL_BALANCE * valid['Cumulative_Returns'].iloc[-1]


# ═══════════════════════════════════════════════════════════════
# ENGINE 2: HOLY GRAIL SWING TRADER (from holy_grail_optimizer.py)
# ═══════════════════════════════════════════════════════════════
def engine2_holy_grail(df, entry_thresh, take_profit, cntr_thresh, leverage=1.0):
    """The Holy Grail state-machine swing trading engine."""
    capital = INITIAL_BALANCE
    state = 0; cntr = 0; mem = 0.0; cumulative_profit = 0.0
    days_in_trade = 0

    returns = df['Daily_Return'].values
    for i in range(len(returns)):
        ret = returns[i]
        leveraged_return = ret * leverage

        if capital <= 0:
            return 0.0

        if state == 0:
            if leveraged_return > entry_thresh:
                state = 1
                capital -= capital * 0.001  # tax/slippage
                mem = leveraged_return
                cumulative_profit = leveraged_return
                cntr = 0; days_in_trade = 1
                capital += capital * leveraged_return
        else:
            capital += capital * leveraged_return
            cumulative_profit += leveraged_return
            days_in_trade += 1; cntr += 1

            exit_trade = False
            if (1.0 + cumulative_profit) <= 0.0:
                exit_trade = True
            elif cumulative_profit >= take_profit:
                exit_trade = True
            elif leveraged_return < 0:
                if mem + leveraged_return < 0:
                    if cntr > cntr_thresh:
                        exit_trade = True
                else:
                    exit_trade = True

            if exit_trade:
                capital -= capital * 0.001  # tax/slippage
                state = 0

    return capital


# ═══════════════════════════════════════════════════════════════
# ENGINE 3: ADAPTIVE REGIME SWITCHER (from adaptive_algo_sim.py)
# ═══════════════════════════════════════════════════════════════
# Bull = Swing (low entry, low TP, fast stop)
# Bear = Scalp (high entry, tight TP, wider stop)
SWING_ENTRY = 0.005;  SWING_TP = 0.02;  SWING_STOP = 5
SCALP_ENTRY = 0.0115; SCALP_TP = 0.021; SCALP_STOP = 10

def engine3_adaptive_regime(df, leverage=1.0):
    """Switches between Swing (bull) and Scalp (bear) based on 200 SMA."""
    capital = INITIAL_BALANCE
    state = 0; cntr = 0; mem = 0; cumulative_profit = 0
    days_in_trade = 0

    current_tp = SWING_TP
    current_stop = SWING_STOP
    current_entry = SWING_ENTRY

    for date, row in df.iterrows():
        daily_ret = float(row['Daily_Return'])
        leveraged_return = daily_ret * leverage
        close_price = float(row['Close'])
        sma_200 = row.get('SMA_200', np.nan)

        if state == 0:
            if pd.isna(sma_200) or close_price >= sma_200:
                current_entry = SWING_ENTRY
                current_tp = SWING_TP
                current_stop = SWING_STOP
            else:
                current_entry = SCALP_ENTRY
                current_tp = SCALP_TP
                current_stop = SCALP_STOP

        if capital <= 0:
            return 0.0

        if state == 0:
            if leveraged_return > current_entry:
                state = 1
                capital -= capital * 0.001
                mem = leveraged_return
                cumulative_profit = leveraged_return
                cntr = 0; days_in_trade = 1
                capital += capital * leveraged_return
        elif state == 1:
            capital += capital * leveraged_return
            cumulative_profit += leveraged_return
            days_in_trade += 1; cntr += 1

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
                capital -= capital * 0.001
                state = 0

    return capital


# ═══════════════════════════════════════════════════════════════
# ENGINE 4: HEDGED LONG/SHORT MODE SWITCHER (from adaptive_hedge_sim.py)
# ═══════════════════════════════════════════════════════════════
HEDGE_THRESHOLD = 0.8
REVERSAL_DROP = 0.10

def engine4_hedged_longshort(df, leverage=2.0):
    """Adaptive hedge: 50/50 long/short, switches to 100% long on bull detection."""
    cap_long = INITIAL_BALANCE / 2.0
    cap_short = INITIAL_BALANCE / 2.0
    base_long = cap_long
    base_short = cap_short

    mode = "HEDGE"
    peak_value = 0.0

    for date, row in df.iterrows():
        ret = float(row['Daily_Return'])

        if mode == "HEDGE":
            cap_long  *= (1 + leverage * ret)
            cap_short *= (1 - leverage * ret)
        elif mode == "BULL":
            cap_long *= (1 + leverage * ret)

        total_cap = cap_long + cap_short
        total_base = base_long + base_short
        net_gain = total_cap - total_base

        if mode == "HEDGE":
            if total_base > 0 and net_gain >= (HEDGE_THRESHOLD * total_base):
                profit_long = cap_long - base_long
                profit_short = cap_short - base_short
                taxes = total_cap * 0.0015
                available = total_cap - taxes

                if profit_long > 0 and profit_short < 0:
                    # Bull detected
                    cap_long = available
                    cap_short = 0.0
                    base_long = cap_long
                    base_short = 0.0
                    mode = "BULL"
                    peak_value = cap_long
                elif profit_short > 0 and profit_long < 0:
                    # Bear - replenish
                    cap_long = available / 2.0
                    cap_short = available / 2.0
                    base_long = cap_long
                    base_short = cap_short
                else:
                    cap_long = available / 2.0
                    cap_short = available / 2.0
                    base_long = cap_long
                    base_short = cap_short

        elif mode == "BULL":
            if cap_long > peak_value:
                peak_value = cap_long
            drawdown = (peak_value - cap_long) / peak_value if peak_value > 0 else 0
            if drawdown >= REVERSAL_DROP:
                taxes = cap_long * 0.0015
                available = cap_long - taxes
                cap_long = available / 2.0
                cap_short = available / 2.0
                base_long = cap_long
                base_short = cap_short
                mode = "HEDGE"

    return cap_long + cap_short


# ═══════════════════════════════════════════════════════════════
# ENGINE 5: CROSS-MARKET HEDGE PAIR (inspired by fixed_hedge_pair_sim.py)
#  Uses the best Indian stock paired with best US stock
# ═══════════════════════════════════════════════════════════════
def engine5_hedge_pair(df_stock1, df_stock2, weight1=0.70, weight2=0.30):
    """Cross-market hedge pair: weight1 in stock1, weight2 in stock2."""
    val1 = INITIAL_BALANCE * weight1
    val2 = INITIAL_BALANCE * weight2

    # Align dates
    common = df_stock1.index.intersection(df_stock2.index)
    if len(common) < 10:
        return INITIAL_BALANCE

    for date in common:
        ret1 = float(df_stock1.loc[date, 'Daily_Return'])
        ret2 = float(df_stock2.loc[date, 'Daily_Return'])
        val1 *= (1 + ret1)
        val2 *= (1 + ret2)

    return val1 + val2


# ═══════════════════════════════════════════════════════════════
# MEGA OPTIMIZER — RUNS ALL ENGINES ON ALL STOCKS
# ═══════════════════════════════════════════════════════════════
def main():
    print("=" * 72)
    print("  COMBINED MEGA OPTIMIZER — Rs. 1,000 Investment Advisor")
    print(f"  Period: {START_DATE} to {END_DATE}")
    print(f"  Engines: SMA+RSI | Holy Grail | Adaptive Regime | Hedged L/S | Hedge Pair")
    print("=" * 72)

    # ─── Phase 1: Download All Data ───
    print("\n[PHASE 1] Downloading market data for all stocks...\n")
    all_data = {}
    all_tickers = INDIAN_TICKERS + FOREIGN_TICKERS

    for name, ticker in all_tickers:
        df = fetch_stock_data(name, ticker)
        if df is not None:
            all_data[name] = {'ticker': ticker, 'df': df}
            print(f"  ✓ {name:25s} ({ticker:15s}) — {len(df)} days")
        else:
            print(f"  ✗ {name:25s} ({ticker:15s}) — FAILED / Insufficient data")

    if not all_data:
        print("\nERROR: No data available. Check internet connection.")
        return

    # ─── Phase 2: Run All 4 Single-Stock Engines ───
    print(f"\n{'='*72}")
    print("[PHASE 2] Running all 4 engines on every stock...")
    print(f"{'='*72}\n")

    all_results = []
    start_time = time.time()

    # ENGINE 1: SMA+RSI Grid
    sma_shorts = [5, 8, 10, 12, 16, 20]
    sma_longs  = [15, 20, 25, 30, 40, 50]
    rsi_thresholds = [25, 30, 35, 40, 50]

    # ENGINE 2: Holy Grail Grid
    hg_entries = [0.002, 0.005, 0.008, 0.01, 0.015]
    hg_tps     = [0.02, 0.03, 0.05, 0.08, 0.10]
    hg_stops   = [3, 5, 10, 15, 20]

    total_tests = 0

    for name, info in all_data.items():
        df = info['df']
        ticker = info['ticker']
        is_indian = ticker.endswith('.NS')
        market = "🇮🇳 IND" if is_indian else "🇺🇸 US"

        best_for_stock = {'name': name, 'market': market, 'ticker': ticker,
                          'best_engine': '', 'best_params': '', 'best_balance': INITIAL_BALANCE}

        # --- ENGINE 1: SMA + RSI ---
        for sw in sma_shorts:
            for lw in sma_longs:
                if sw >= lw:
                    continue
                for rsi in rsi_thresholds:
                    balance = engine1_sma_rsi(df, sw, lw, rsi)
                    total_tests += 1
                    if balance > best_for_stock['best_balance']:
                        best_for_stock['best_balance'] = balance
                        best_for_stock['best_engine'] = 'E1:SMA+RSI'
                        best_for_stock['best_params'] = f"SMA({sw}/{lw}) RSI>{rsi}"

        # --- ENGINE 2: Holy Grail ---
        for entry in hg_entries:
            for tp in hg_tps:
                for stop in hg_stops:
                    # Test with 1x and 2x leverage
                    for lev in [1.0, 2.0]:
                        balance = engine2_holy_grail(df, entry, tp, stop, leverage=lev)
                        total_tests += 1
                        if balance > best_for_stock['best_balance']:
                            best_for_stock['best_balance'] = balance
                            best_for_stock['best_engine'] = 'E2:HolyGrail'
                            best_for_stock['best_params'] = f"Entry={entry} TP={tp} Stop={stop}d Lev={lev}x"

        # --- ENGINE 3: Adaptive Regime ---
        for lev in [1.0, 2.0]:
            balance = engine3_adaptive_regime(df, leverage=lev)
            total_tests += 1
            if balance > best_for_stock['best_balance']:
                best_for_stock['best_balance'] = balance
                best_for_stock['best_engine'] = 'E3:Adaptive'
                best_for_stock['best_params'] = f"Regime-Switch Lev={lev}x"

        # --- ENGINE 4: Hedged Long/Short ---
        for lev in [1.0, 2.0]:
            balance = engine4_hedged_longshort(df, leverage=lev)
            total_tests += 1
            if balance > best_for_stock['best_balance']:
                best_for_stock['best_balance'] = balance
                best_for_stock['best_engine'] = 'E4:HedgedL/S'
                best_for_stock['best_params'] = f"50/50 Hedge Lev={lev}x"

        profit = best_for_stock['best_balance'] - INITIAL_BALANCE
        pct = (profit / INITIAL_BALANCE) * 100
        best_for_stock['profit'] = profit
        best_for_stock['pct'] = pct

        all_results.append(best_for_stock)

        indicator = "🟢" if profit > 0 else "🔴"
        print(f"  {indicator} {market} {name:25s} | Best: {best_for_stock['best_engine']:15s} | Rs. {best_for_stock['best_balance']:>10,.2f} ({pct:>+7.1f}%) | {best_for_stock['best_params']}")

    elapsed = time.time() - start_time

    # ─── Phase 3: Cross-Market Hedge Pairs ───
    print(f"\n{'='*72}")
    print("[PHASE 3] Testing cross-market hedge pairs (Indian × Foreign)...")
    print(f"{'='*72}\n")

    indian_stocks = {r['name']: all_data[r['name']] for r in all_results if r['market'] == "🇮🇳 IND" and r['name'] in all_data}
    us_stocks     = {r['name']: all_data[r['name']] for r in all_results if r['market'] == "🇺🇸 US" and r['name'] in all_data}

    hedge_pair_results = []
    weights = [(0.50, 0.50), (0.60, 0.40), (0.70, 0.30), (0.80, 0.20)]

    for ind_name, ind_info in indian_stocks.items():
        for us_name, us_info in us_stocks.items():
            for w1, w2 in weights:
                balance = engine5_hedge_pair(ind_info['df'], us_info['df'], w1, w2)
                total_tests += 1
                profit = balance - INITIAL_BALANCE
                pct = (profit / INITIAL_BALANCE) * 100
                if profit > 0:
                    hedge_pair_results.append({
                        'pair': f"{ind_name} + {us_name}",
                        'weights': f"{int(w1*100)}/{int(w2*100)}",
                        'balance': balance,
                        'profit': profit,
                        'pct': pct,
                    })

    hedge_pair_results.sort(key=lambda x: x['balance'], reverse=True)

    if hedge_pair_results:
        print("  Top 10 Hedge Pairs:")
        for i, hp in enumerate(hedge_pair_results[:10]):
            print(f"  #{i+1:2d} {hp['pair']:45s} | Split: {hp['weights']} | Rs. {hp['balance']:>10,.2f} ({hp['pct']:>+7.1f}%)")

    # ═══════════════════════════════════════════════════════════════
    # FINAL RANKINGS
    # ═══════════════════════════════════════════════════════════════
    print(f"\n{'='*72}")
    print(f"  FINAL RANKINGS — Rs. 1,000 → ???")
    print(f"  Total Backtests Run: {total_tests:,}")
    print(f"  Time Taken: {elapsed:.1f} seconds")
    print(f"{'='*72}\n")

    # Sort all single-stock results
    all_results.sort(key=lambda x: x['best_balance'], reverse=True)

    print("  ┌─────────────────────────────────────────────────────────────────────┐")
    print("  │                    TOP 10 SINGLE-STOCK PICKS                       │")
    print("  ├─────┬────────┬──────────────────────────┬──────────┬────────────────┤")
    print("  │ Rank│ Market │ Stock                    │ Balance  │ Return         │")
    print("  ├─────┼────────┼──────────────────────────┼──────────┼────────────────┤")

    for i, r in enumerate(all_results[:10]):
        bal_str = f"Rs.{r['best_balance']:,.0f}"
        pct_str = f"{r['pct']:+.1f}%"
        engine_str = r['best_engine']
        print(f"  │ #{i+1:<3d}│ {r['market']} │ {r['name']:<24s} │ {bal_str:>8s} │ {pct_str:>7s} {engine_str:>5s} │")

    print("  └─────┴────────┴──────────────────────────┴──────────┴────────────────┘")

    # The ultimate winner
    winner = all_results[0]
    print(f"\n  {'🏆'*5}")
    print(f"\n  THE #1 STOCK TO INVEST Rs. 1,000 IN:")
    print(f"  ══════════════════════════════════════")
    print(f"  Stock:         {winner['name']} ({winner['ticker']})")
    print(f"  Market:        {winner['market']}")
    print(f"  Best Engine:   {winner['best_engine']}")
    print(f"  Strategy:      {winner['best_params']}")
    print(f"  Starting:      Rs. {INITIAL_BALANCE:,.0f}")
    print(f"  Final Balance: Rs. {winner['best_balance']:,.2f}")
    print(f"  Profit:        Rs. {winner['profit']:,.2f} ({winner['pct']:+.1f}%)")

    if hedge_pair_results:
        best_hp = hedge_pair_results[0]
        print(f"\n  BEST HEDGE PAIR (for safety):")
        print(f"  ══════════════════════════════")
        print(f"  Pair:          {best_hp['pair']}")
        print(f"  Split:         {best_hp['weights']}")
        print(f"  Final Balance: Rs. {best_hp['balance']:,.2f}")
        print(f"  Profit:        Rs. {best_hp['profit']:,.2f} ({best_hp['pct']:+.1f}%)")

    # Indian only ranking
    indian_results = [r for r in all_results if r['market'] == "🇮🇳 IND" and r['profit'] > 0]
    if indian_results:
        best_ind = indian_results[0]
        print(f"\n  BEST INDIAN STOCK (NSE only):")
        print(f"  ══════════════════════════════")
        print(f"  Stock:         {best_ind['name']} ({best_ind['ticker']})")
        print(f"  Best Engine:   {best_ind['best_engine']}")
        print(f"  Strategy:      {best_ind['best_params']}")
        print(f"  Final Balance: Rs. {best_ind['best_balance']:,.2f}")
        print(f"  Profit:        Rs. {best_ind['profit']:,.2f} ({best_ind['pct']:+.1f}%)")

    print(f"\n{'='*72}")
    print("  ⚠️  DISCLAIMER: This is a BACKTEST on historical data.")
    print("  Past performance does NOT guarantee future returns.")
    print("  Always do your own research before investing real money.")
    print(f"{'='*72}\n")


if __name__ == "__main__":
    main()
