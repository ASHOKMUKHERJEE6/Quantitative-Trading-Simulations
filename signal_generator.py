import yfinance as yf
import pandas as pd
import numpy as np

def fetch_data(ticker, period="6mo", interval="1d"):
    """Fetch historical data for a ticker."""
    df = yf.download(ticker, period=period, interval=interval, progress=False)
    if df.empty:
        return None
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.droplevel(1)
    return df

def generate_signals(df):
    """
    Calculate indicators and generate buy/sell signals for plotting.
    Adds new columns to the dataframe in-place.
    """
    close = df['Close']
    high = df['High']
    low = df['Low']

    # 1. Moving Averages
    df['SMA_20'] = close.rolling(window=20).mean()
    df['SMA_50'] = close.rolling(window=50).mean()
    df['SMA_200'] = close.rolling(window=200).mean()
    
    # 2. RSI (14)
    delta = close.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))
    
    # 3. MACD (12, 26, 9)
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    df['MACD_Line'] = ema12 - ema26
    df['MACD_Signal'] = df['MACD_Line'].ewm(span=9, adjust=False).mean()
    df['MACD_Hist'] = df['MACD_Line'] - df['MACD_Signal']
    
    # 4. Bollinger Bands (20, 2)
    std20 = close.rolling(window=20).std()
    df['BB_Upper'] = df['SMA_20'] + (std20 * 2)
    df['BB_Lower'] = df['SMA_20'] - (std20 * 2)
    
    # 5. ATR (14)
    tr1 = high - low
    tr2 = abs(high - close.shift(1))
    tr3 = abs(low - close.shift(1))
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    df['ATR'] = tr.rolling(window=14).mean()

    # Determine Buy/Sell signals per day
    buy_signals = []
    sell_signals = []
    
    # Simple logic derived from comprehensive_tech_analysis
    for i in range(len(df)):
        if i < 20: # Not enough data
            buy_signals.append(np.nan)
            sell_signals.append(np.nan)
            continue
            
        score = 0
        c_price = close.iloc[i]
        c_rsi = df['RSI'].iloc[i]
        c_hist = df['MACD_Hist'].iloc[i]
        p_hist = df['MACD_Hist'].iloc[i-1]
        c_sma20 = df['SMA_20'].iloc[i]
        c_sma50 = df['SMA_50'].iloc[i]
        c_lower = df['BB_Lower'].iloc[i]
        c_upper = df['BB_Upper'].iloc[i]

        # RSI
        if c_rsi < 30: score += 1
        elif c_rsi > 70: score -= 1
        elif c_rsi > 50: score += 1
        
        # MACD
        if c_hist > 0 and c_hist > p_hist: score += 1
        elif c_hist > 0: score += 0.5
        elif c_hist < 0 and c_hist < p_hist: score -= 1
        elif c_hist < 0: score -= 0.5
        
        # Trend
        if pd.notna(c_sma50):
            if c_price > c_sma20 and c_sma20 > c_sma50: score += 1
            elif c_price < c_sma20 and c_sma20 < c_sma50: score -= 1
            
        # Bollinger
        if pd.notna(c_lower) and pd.notna(c_upper):
            if c_price < c_lower: score += 1
            elif c_price > c_upper: score -= 1

        if score >= 2:
            buy_signals.append(c_price * 0.99) # slightly below candle for marker
            sell_signals.append(np.nan)
        elif score <= -2:
            buy_signals.append(np.nan)
            sell_signals.append(c_price * 1.01) # slightly above candle for marker
        else:
            buy_signals.append(np.nan)
            sell_signals.append(np.nan)
            
    df['Buy_Marker'] = buy_signals
    df['Sell_Marker'] = sell_signals
    return df
