import yfinance as yf
import pandas as pd
import numpy as np

def comprehensive_analysis(ticker="RITES.NS"):
    print(f"==================================================")
    print(f" COMPREHENSIVE TECHNICAL ANALYSIS FOR {ticker}")
    print(f"==================================================")

    # Fetch Data
    df = yf.download(ticker, period="1y", progress=False)
    if df.empty:
        print(f"Failed to fetch data for {ticker}")
        return

    # Flatten MultiIndex columns if necessary
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.droplevel(1)
        
    close = df['Close'].squeeze()
    high = df['High'].squeeze()
    low = df['Low'].squeeze()
    
    current_price = close.iloc[-1]
    
    # 1. Moving Averages
    sma20 = close.rolling(window=20).mean()
    sma50 = close.rolling(window=50).mean()
    sma200 = close.rolling(window=200).mean()
    
    # 2. RSI (14)
    delta = close.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    
    # 3. MACD (12, 26, 9)
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    macd_line = ema12 - ema26
    signal_line = macd_line.ewm(span=9, adjust=False).mean()
    macd_histogram = macd_line - signal_line
    
    # 4. Bollinger Bands (20, 2)
    std20 = close.rolling(window=20).std()
    upper_band = sma20 + (std20 * 2)
    lower_band = sma20 - (std20 * 2)
    
    # 5. ATR (14)
    tr1 = high - low
    tr2 = abs(high - close.shift(1))
    tr3 = abs(low - close.shift(1))
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(window=14).mean()
    
    # Get latest values
    cur_sma20 = sma20.iloc[-1]
    cur_sma50 = sma50.iloc[-1]
    cur_rsi = rsi.iloc[-1]
    cur_macd = macd_line.iloc[-1]
    cur_signal = signal_line.iloc[-1]
    cur_hist = macd_histogram.iloc[-1]
    cur_upper = upper_band.iloc[-1]
    cur_lower = lower_band.iloc[-1]
    cur_atr = atr.iloc[-1]
    
    print(f"\n--- CURRENT METRICS (Price: {current_price:.2f}) ---")
    print(f"RSI (14)    : {cur_rsi:.2f} (Overbought >70, Oversold <30)")
    print(f"MACD        : {cur_macd:.2f} (Signal: {cur_signal:.2f}, Hist: {cur_hist:.2f})")
    print(f"SMA (20/50) : {cur_sma20:.2f} / {cur_sma50:.2f}")
    print(f"Bollinger   : Upper {cur_upper:.2f}, Lower {cur_lower:.2f}")
    
    # Generating Signals
    score = 0
    max_score = 5
    
    # RSI Signal
    rsi_signal = "NEUTRAL"
    if cur_rsi < 30: rsi_signal = "BUY (Oversold)"; score += 1
    elif cur_rsi > 70: rsi_signal = "SELL (Overbought)"; score -= 1
    elif cur_rsi > 50: rsi_signal = "BULLISH"; score += 1
    
    # MACD Signal
    macd_signal = "NEUTRAL"
    if cur_hist > 0 and cur_hist > macd_histogram.iloc[-2]: 
        macd_signal = "STRONG BUY (Momentum Up)"
        score += 1
    elif cur_hist > 0:
        macd_signal = "BUY (Bullish Crossover)"
        score += 0.5
    elif cur_hist < 0 and cur_hist < macd_histogram.iloc[-2]:
        macd_signal = "STRONG SELL (Momentum Down)"
        score -= 1
    elif cur_hist < 0:
        macd_signal = "SELL (Bearish Crossover)"
        score -= 0.5
        
    # Trend Signal
    trend_signal = "NEUTRAL"
    if current_price > cur_sma20 and cur_sma20 > cur_sma50:
        trend_signal = "STRONG UPTREND"
        score += 1
    elif current_price < cur_sma20 and cur_sma20 < cur_sma50:
        trend_signal = "STRONG DOWNTREND"
        score -= 1
        
    # Bollinger Signal
    bb_signal = "NEUTRAL"
    if current_price < cur_lower:
        bb_signal = "BUY (Near Lower Band)"
        score += 1
    elif current_price > cur_upper:
        bb_signal = "SELL (Near Upper Band)"
        score -= 1
        
    print(f"\n--- INDICATOR SIGNALS ---")
    print(f"RSI       : {rsi_signal}")
    print(f"MACD      : {macd_signal}")
    print(f"Trend     : {trend_signal}")
    print(f"Bollinger : {bb_signal}")
    
    # FINAL VERDICT
    print(f"\n==================================================")
    print(f" FINAL VERDICT: ", end="")
    if score >= 2:
        print("🟢 BUY")
        buy_price = current_price
        target = current_price + (cur_atr * 2) # Target 2 ATRs away
        stop_loss = current_price - (cur_atr * 1.5) # Stop 1.5 ATRs away
        
        print(f"-> You should consider BUYING right now.")
        print(f"-> Optimal Entry Range: {current_price*0.99:.2f} to {current_price*1.01:.2f}")
        print(f"-> TARGET TO SELL: Rs. {target:.2f} (Take Profit)")
        print(f"-> STRICT STOP LOSS: Rs. {stop_loss:.2f} (Exit immediately if hit)")
        
    elif score <= -2:
        print("🔴 SELL / DO NOT BUY")
        print(f"-> The indicators are overwhelmingly bearish or overbought.")
        print(f"-> Action: SELL your holdings or WAIT if you don't have any.")
    else:
        print("🟡 HOLD / WAIT")
        if current_price > cur_sma20:
            print("-> You are holding, keep trailing your stop loss.")
            print(f"-> Recommended Trailing Stop: Rs. {current_price - cur_atr*1.5:.2f}")
        else:
            print("-> Indecisive market. Wait for clearer signals before buying.")
            
    print(f"==================================================")

if __name__ == '__main__':
    comprehensive_analysis()
