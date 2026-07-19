"""
LIVE TRADE SIGNAL GENERATOR — Based on Mega Optimizer Results
Fetches current prices and generates exact entry/SL/target levels.
"""
import yfinance as yf
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')
from datetime import datetime

# Top stocks from our mega optimizer backtest
TOP_PICKS = [
    # (Name, Ticker, Best Engine, Entry%, TP%, Stop Days, Leverage)
    ("Vodafone Idea",     "IDEA.NS",       "HolyGrail", 0.015, 0.03, 3, 2.0),
    ("Suzlon Energy",     "SUZLON.NS",     "HolyGrail", 0.015, 0.02, 3, 2.0),
    ("Adani Enterprises", "ADANIENT.NS",   "HolyGrail", 0.015, 0.02, 3, 2.0),
    ("Tata Steel",        "TATASTEEL.NS",  "HolyGrail", 0.015, 0.02, 3, 2.0),
    ("Bajaj Finance",     "BAJFINANCE.NS", "HolyGrail", 0.01,  0.02, 3, 2.0),
    ("SBI",               "SBIN.NS",       "HolyGrail", 0.008, 0.02, 5, 2.0),
    ("NTPC",              "NTPC.NS",       "HolyGrail", 0.015, 0.03, 5, 2.0),
    ("Bharti Airtel",     "BHARTIARTL.NS", "Adaptive",  0.005, 0.02, 5, 2.0),
    ("Reliance",          "RELIANCE.NS",   "HolyGrail", 0.008, 0.02, 10, 2.0),
    ("Jindal Steel",      "JINDALSTEL.NS", "HolyGrail", 0.015, 0.02, 3, 2.0),
    ("Coal India",        "COALINDIA.NS",  "HolyGrail", 0.01,  0.02, 5, 2.0),
    ("Power Grid",        "POWERGRID.NS",  "HolyGrail", 0.01,  0.03, 5, 2.0),
    ("Infosys",           "INFY.NS",       "HolyGrail", 0.015, 0.05, 3, 2.0),
]

def compute_rsi(series, period=14):
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def analyze_stock(name, ticker, engine, entry_pct, tp_pct, stop_days, leverage):
    """Analyze a stock and generate live trading signals."""
    try:
        # Get 3 months of data for context + latest price
        df = yf.download(ticker, period="3mo", progress=False)
        if df.empty or len(df) < 20:
            return None

        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.droplevel(1)

        close = df['Close']
        if isinstance(close, pd.DataFrame):
            close = close.iloc[:, 0]

        current_price = float(close.iloc[-1])
        prev_close    = float(close.iloc[-2])
        today_change  = ((current_price - prev_close) / prev_close) * 100
        today_return  = (current_price - prev_close) / prev_close

        # Moving averages
        sma_5   = float(close.rolling(5).mean().iloc[-1])
        sma_20  = float(close.rolling(20).mean().iloc[-1])
        sma_50  = float(close.rolling(50).mean().iloc[-1]) if len(close) >= 50 else None

        # RSI
        rsi = float(compute_rsi(close).iloc[-1])

        # Day's range
        today_high = float(df['High'].iloc[-1])
        today_low  = float(df['Low'].iloc[-1])

        # 52-week (or available) high/low
        high_all = float(df['High'].max())
        low_all  = float(df['Low'].min())

        # Volume
        avg_vol  = float(df['Volume'].rolling(20).mean().iloc[-1])
        today_vol = float(df['Volume'].iloc[-1])
        vol_ratio = today_vol / avg_vol if avg_vol > 0 else 1.0

        # ATR for stoploss calculation (14-day ATR)
        high = df['High']
        low  = df['Low']
        if isinstance(high, pd.DataFrame): high = high.iloc[:, 0]
        if isinstance(low, pd.DataFrame):  low = low.iloc[:, 0]

        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = float(tr.rolling(14).mean().iloc[-1])
        atr_pct = (atr / current_price) * 100

        # --- SIGNAL GENERATION ---
        # Holy Grail entry: leveraged return > entry_thresh
        leveraged_return = today_return * leverage
        entry_signal = leveraged_return > entry_pct

        # SMA trend
        bullish_trend = sma_5 > sma_20
        rsi_ok = rsi > 30 and rsi < 75  # not overbought/oversold

        # Calculate price levels
        # Entry: Buy at current price or slightly above today's high (breakout)
        entry_price = round(current_price, 2)
        breakout_entry = round(today_high * 1.002, 2)  # 0.2% above today's high

        # Stoploss: Based on ATR (1.5x ATR below entry) + Holy Grail's time-based stop
        sl_atr = round(current_price - (1.5 * atr), 2)
        sl_pct_from_entry = round(((current_price - sl_atr) / current_price) * 100, 1)

        # Target: Based on TP% (leveraged)
        # Effective target = entry * (1 + tp_pct * leverage) for F&O
        # For cash: target = entry * (1 + tp_pct * 2) since our algo uses 2x leverage
        target_1 = round(current_price * (1 + tp_pct), 2)         # Conservative (1x)
        target_2 = round(current_price * (1 + tp_pct * 2), 2)     # Moderate (2x equivalent)
        target_3 = round(current_price * (1 + tp_pct * 3), 2)     # Aggressive

        # Risk-Reward Ratio
        risk = current_price - sl_atr
        reward = target_2 - current_price
        rr_ratio = round(reward / risk, 1) if risk > 0 else 0

        # Overall signal strength (0-100)
        signal_score = 0
        if entry_signal: signal_score += 30
        if bullish_trend: signal_score += 25
        if rsi_ok: signal_score += 15
        if vol_ratio > 1.2: signal_score += 15
        if rr_ratio >= 2.0: signal_score += 15

        # Signal label
        if signal_score >= 70:
            signal = "STRONG BUY"
        elif signal_score >= 50:
            signal = "BUY"
        elif signal_score >= 30:
            signal = "WAIT"
        else:
            signal = "NO ENTRY"

        # Shares you can buy with Rs. 20,000 (Using 4x MTF Margin)
        capital = 20000
        buying_power = capital * 4.0
        shares_possible = int(buying_power // current_price)
        investment_needed = round((shares_possible * current_price) / 4.0, 2) if shares_possible > 0 else current_price

        return {
            'name': name,
            'ticker': ticker,
            'engine': engine,
            'current_price': current_price,
            'prev_close': prev_close,
            'today_change': today_change,
            'today_high': today_high,
            'today_low': today_low,
            'sma_5': sma_5,
            'sma_20': sma_20,
            'sma_50': sma_50,
            'rsi': rsi,
            'atr': atr,
            'atr_pct': atr_pct,
            'vol_ratio': vol_ratio,
            'bullish_trend': bullish_trend,
            'entry_signal': entry_signal,
            'signal': signal,
            'signal_score': signal_score,
            'entry_price': entry_price,
            'breakout_entry': breakout_entry,
            'sl_price': sl_atr,
            'sl_pct': sl_pct_from_entry,
            'target_1': target_1,
            'target_2': target_2,
            'target_3': target_3,
            'rr_ratio': rr_ratio,
            'stop_days': stop_days,
            'shares_possible': shares_possible,
            'investment_needed': investment_needed,
        }

    except Exception as e:
        print(f"  ERROR analyzing {name}: {e}")
        return None


def main():
    now = datetime.now()
    print("=" * 76)
    print("  LIVE TRADE SIGNAL GENERATOR")
    print(f"  Generated: {now.strftime('%d %B %Y, %I:%M %p')}")
    print(f"  Capital: Rs. 20,000 (MTF 4x Leverage)")
    print("=" * 76)

    print("\n  Fetching live data for top stocks...\n")

    results = []
    for name, ticker, engine, entry, tp, stop, lev in TOP_PICKS:
        r = analyze_stock(name, ticker, engine, entry, tp, stop, lev)
        if r:
            results.append(r)
            status = r['signal']
            score = r['signal_score']
            chg = r['today_change']
            chg_symbol = "+" if chg >= 0 else ""
            print(f"  [{status:>10s}] {name:20s} @ Rs. {r['current_price']:>10.2f}  ({chg_symbol}{chg:.1f}%)  Score: {score}/100")

    # Sort by signal score
    results.sort(key=lambda x: x['signal_score'], reverse=True)

    # ═══════════════════════════════════════════════════════
    # DETAILED TRADE CARDS
    # ═══════════════════════════════════════════════════════
    print(f"\n{'='*76}")
    print("  DETAILED TRADE RECOMMENDATIONS (Ranked by Signal Strength)")
    print(f"{'='*76}")

    for i, r in enumerate(results):
        signal_emoji = {"STRONG BUY": ">>>", "BUY": ">>", "WAIT": "--", "NO ENTRY": "XX"}
        se = signal_emoji.get(r['signal'], "??")

        print(f"\n  {'─'*72}")
        print(f"  #{i+1}  {se}  {r['signal']}  |  {r['name']} ({r['ticker']})")
        print(f"  {'─'*72}")

        chg_symbol = "+" if r['today_change'] >= 0 else ""
        print(f"  Current Price:  Rs. {r['current_price']:.2f}  ({chg_symbol}{r['today_change']:.1f}% today)")
        print(f"  Day Range:      Rs. {r['today_low']:.2f} - Rs. {r['today_high']:.2f}")
        print(f"  SMA 5/20:       {r['sma_5']:.2f} / {r['sma_20']:.2f}  {'[BULLISH]' if r['bullish_trend'] else '[BEARISH]'}")
        if r['sma_50']:
            print(f"  SMA 50:         {r['sma_50']:.2f}")
        print(f"  RSI (14):       {r['rsi']:.1f}  {'[OK]' if 30 < r['rsi'] < 75 else '[CAUTION]'}")
        print(f"  ATR (14):       Rs. {r['atr']:.2f} ({r['atr_pct']:.1f}% of price)")
        print(f"  Volume:         {'HIGH' if r['vol_ratio'] > 1.2 else 'NORMAL' if r['vol_ratio'] > 0.8 else 'LOW'} ({r['vol_ratio']:.1f}x avg)")

        print(f"\n  >>> TRADE LEVELS:")
        print(f"  ┌──────────────────────────────────────────────────┐")
        print(f"  |  ENTRY PRICE:      Rs. {r['entry_price']:>10.2f}  (at market)   |")
        print(f"  |  BREAKOUT ENTRY:   Rs. {r['breakout_entry']:>10.2f}  (above high) |")
        print(f"  |                                                  |")
        print(f"  |  STOPLOSS:         Rs. {r['sl_price']:>10.2f}  (-{r['sl_pct']:.1f}%)       |")
        print(f"  |  Max Hold:         {r['stop_days']} trading days (time stop)   |")
        print(f"  |                                                  |")
        print(f"  |  TARGET 1 (Safe):  Rs. {r['target_1']:>10.2f}               |")
        print(f"  |  TARGET 2 (Main):  Rs. {r['target_2']:>10.2f}               |")
        print(f"  |  TARGET 3 (Stretch):Rs. {r['target_3']:>10.2f}              |")
        print(f"  |                                                  |")
        print(f"  |  Risk:Reward:      1:{r['rr_ratio']:.1f}                        |")
        print(f"  └──────────────────────────────────────────────────┘")

        if r['shares_possible'] > 0:
            print(f"\n  With Rs. 20,000 (MTF 4x margin) you can buy: {r['shares_possible']} shares")
            print(f"  Margin needed:              Rs. {r['investment_needed']:.2f}")
            max_loss = round(r['shares_possible'] * (r['current_price'] - r['sl_price']), 2)
            max_gain_t2 = round(r['shares_possible'] * (r['target_2'] - r['current_price']), 2)
            print(f"  If SL hits, you lose:       Rs. {max_loss:.2f}")
            print(f"  If Target 2 hits, you gain: Rs. {max_gain_t2:.2f}")
        else:
            print(f"\n  Stock price too high to buy even 1 share with available margin.")

    # ═══════════════════════════════════════════════════════
    # FINAL VERDICT
    # ═══════════════════════════════════════════════════════
    buy_signals = [r for r in results if r['signal'] in ('STRONG BUY', 'BUY')]
    wait_signals = [r for r in results if r['signal'] == 'WAIT']

    print(f"\n{'='*76}")
    print("  FINAL VERDICT FOR Rs. 20,000 RIGHT NOW")
    print(f"{'='*76}")

    if buy_signals:
        best = buy_signals[0]
        print(f"\n  >> TOP PICK: {best['name']} ({best['ticker']})")
        print(f"  >> Signal: {best['signal']} (Score: {best['signal_score']}/100)")
        print(f"  >> BUY at:     Rs. {best['entry_price']:.2f}")
        print(f"  >> STOPLOSS:   Rs. {best['sl_price']:.2f}  (-{best['sl_pct']:.1f}%)")
        print(f"  >> TARGET:     Rs. {best['target_2']:.2f}")
        if best['shares_possible'] > 0:
            print(f"  >> QUANTITY:   {best['shares_possible']} shares")
            print(f"  >> CAPITAL:    Rs. {best['investment_needed']:.2f}")

        if len(buy_signals) > 1:
            print(f"\n  Other active buy signals:")
            for r in buy_signals[1:]:
                print(f"    - {r['name']:20s} @ Rs. {r['entry_price']:.2f}  SL: Rs. {r['sl_price']:.2f}  Target: Rs. {r['target_2']:.2f}")
    else:
        print("\n  No strong buy signals right now.")
        if wait_signals:
            print(f"  {len(wait_signals)} stocks are in WAIT mode. Check again tomorrow.")
            print(f"  Closest to triggering:")
            for r in wait_signals[:3]:
                print(f"    - {r['name']:20s} @ Rs. {r['entry_price']:.2f}  (Score: {r['signal_score']}/100)")

    print(f"\n{'='*76}")
    print("  DISCLAIMER: Not financial advice. Past backtests != future results.")
    print("  Always use stoploss. Never risk more than you can afford to lose.")
    print(f"{'='*76}\n")


if __name__ == "__main__":
    main()
