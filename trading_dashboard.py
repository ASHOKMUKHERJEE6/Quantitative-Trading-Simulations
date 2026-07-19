import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import itertools
import time

st.set_page_config(page_title="AI Trading Dashboard", layout="wide")

# --- CORE ALGORITHM ---
@st.cache_data(ttl=3600)  # Cache data for 1 hour
def fetch_data(ticker, period="1y"):
    data = yf.download(ticker, period=period, progress=False)
    if data.empty:
        return None
    if isinstance(data.columns, pd.MultiIndex):
        try:
            data.columns = data.columns.droplevel(1)
        except:
            pass
    return data

@st.cache_data
def optimize_stock(data_df):
    """Runs the vectorized backtest to find the absolute best parameters for this stock."""
    df = data_df.copy()
    
    short_windows = list(range(2, 31, 2))
    long_windows = list(range(10, 101, 5))
    rsi_thresholds = list(range(30, 80, 10))
    
    combinations = list(itertools.product(short_windows, long_windows, rsi_thresholds))
    valid_combinations = [(s, l, r) for s, l, r in combinations if s < l]
    
    best_profit_pct = -float('inf')
    best_params = (16, 20, 30) # Default fallback
    
    # We use a purely percentage-based evaluation here
    for short_w, long_w, rsi_thresh in valid_combinations:
        temp_df = df.copy()
        temp_df['SMA_Short'] = temp_df['Close'].rolling(window=short_w).mean()
        temp_df['SMA_Long'] = temp_df['Close'].rolling(window=long_w).mean()
        
        delta = temp_df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        temp_df['RSI'] = 100 - (100 / (1 + rs))
        
        temp_df['Signal'] = np.where((temp_df['SMA_Short'] > temp_df['SMA_Long']) & (temp_df['RSI'] > rsi_thresh), 1.0, 0.0)
        temp_df['Position'] = temp_df['Signal'].shift(1)
        temp_df['Market_Returns'] = temp_df['Close'].pct_change()
        temp_df['Strategy_Returns'] = temp_df['Position'] * temp_df['Market_Returns']
        
        # Calculate total return percentage
        cum_returns = (1 + temp_df['Strategy_Returns']).cumprod()
        valid_returns = cum_returns.dropna()
        if not valid_returns.empty:
            total_return = valid_returns.iloc[-1] - 1
            if total_return > best_profit_pct:
                best_profit_pct = total_return
                best_params = (short_w, long_w, rsi_thresh)
                
    return best_params, best_profit_pct

def get_current_signal(df, short_w, long_w, rsi_thresh):
    """Applies the best parameters to the data to get the signal for TODAY."""
    data = df.copy()
    data['SMA_Short'] = data['Close'].rolling(window=short_w).mean()
    data['SMA_Long'] = data['Close'].rolling(window=long_w).mean()
    
    delta = data['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    data['RSI'] = 100 - (100 / (1 + rs))
    
    # The signal generated today will be executed tomorrow morning
    last_row = data.iloc[-1]
    
    signal_text = "HOLD"
    if last_row['SMA_Short'] > last_row['SMA_Long'] and last_row['RSI'] > rsi_thresh:
        # Check if we just crossed over recently (to avoid buying at the top of a long trend)
        prev_row = data.iloc[-2]
        if prev_row['SMA_Short'] <= prev_row['SMA_Long'] or prev_row['RSI'] <= rsi_thresh:
            signal_text = "BUY"
        else:
            signal_text = "HOLD (Already in Uptrend)"
    elif last_row['SMA_Short'] < last_row['SMA_Long']:
        signal_text = "SELL"
        
    return signal_text, data

# --- UI DASHBOARD ---
st.title("📈 AI Quantitative Trading Dashboard")
st.markdown("Professional-grade algorithmic analysis. Do not use for real financial decisions without consultation.")

st.sidebar.header("Your Portfolio")
capital = st.sidebar.number_input("Available Capital (Rs.)", min_value=100.0, value=1000.0, step=100.0)

st.sidebar.header("Navigation")
app_mode = st.sidebar.radio("Select Mode", ["Option 1: Analyze Specific Stock", "Option 2: Market Scanner"])

if app_mode == "Option 1: Analyze Specific Stock":
    st.header("🔍 Specific Stock Analysis")
    st.markdown("Enter a stock ticker (use `.NS` for Indian stocks, e.g., `SUZLON.NS`, `RELIANCE.NS`).")
    
    col1, col2 = st.columns([1, 2])
    with col1:
        ticker = st.text_input("Stock Ticker", "SUZLON.NS").upper()
        analyze_btn = st.button("Analyze Now")
        
    if analyze_btn:
        with st.spinner(f"Fetching live data and running {15*19*5:,} algorithmic backtests on {ticker}..."):
            df = fetch_data(ticker)
            
            if df is None or df.empty:
                st.error(f"Could not fetch data for {ticker}. Please check the ticker symbol.")
            else:
                best_params, best_profit = optimize_stock(df)
                short_w, long_w, rsi_thresh = best_params
                
                signal, df_annotated = get_current_signal(df, short_w, long_w, rsi_thresh)
                current_price = df_annotated['Close'].iloc[-1]
                
                st.success("Analysis Complete!")
                
                # Metrics Row
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Current Price", f"Rs. {current_price:.2f}")
                m2.metric("Historical Strategy Profit", f"{best_profit*100:.2f}%")
                m3.metric("Optimal Parameters", f"{short_w}S / {long_w}L (RSI>{rsi_thresh})")
                
                # Signal logic
                if "BUY" in signal:
                    m4.metric("Live Signal", "🟢 BUY", delta="High Conviction")
                    entry_price = current_price
                    stop_loss = entry_price * 0.95  # 5% Stop loss
                    target = entry_price * 1.15     # 15% Target
                    
                    st.info(f"### Trade Plan for {ticker}")
                    st.markdown(f"""
                    * **Action:** Place a Buy Limit/Market order tomorrow at market open.
                    * **Entry Price:** ~ Rs. {entry_price:.2f}
                    * **Stop Loss:** Rs. {stop_loss:.2f} *(Exit immediately if it drops here to protect capital)*
                    * **Target Exit:** Rs. {target:.2f} *(Sell here to lock in profits)*
                    * **Position Sizing:** With Rs. {capital:,.2f}, you can buy **{int(capital//entry_price)}** shares.
                    """)
                elif "SELL" in signal:
                    m4.metric("Live Signal", "🔴 SELL", delta="-Downtrend")
                    st.warning(f"### Trade Plan for {ticker}\nThe algorithm indicates a downward trend. Do not buy right now. If you hold shares, consider selling.")
                else:
                    m4.metric("Live Signal", "🟡 HOLD", delta="Wait")
                    st.warning(f"### Trade Plan for {ticker}\nThe stock is currently mid-trend or consolidating. Wait for a clear Buy signal.")

                # Plotly Chart
                st.subheader(f"Live Candlestick Chart: {ticker}")
                fig = go.Figure(data=[go.Candlestick(x=df_annotated.index,
                                open=df_annotated['Open'],
                                high=df_annotated['High'],
                                low=df_annotated['Low'],
                                close=df_annotated['Close'],
                                name='Price')])
                
                # Add Moving Averages
                fig.add_trace(go.Scatter(x=df_annotated.index, y=df_annotated['SMA_Short'], 
                                         line=dict(color='orange', width=2), name=f'{short_w}-Day SMA'))
                fig.add_trace(go.Scatter(x=df_annotated.index, y=df_annotated['SMA_Long'], 
                                         line=dict(color='blue', width=2), name=f'{long_w}-Day SMA'))
                
                fig.update_layout(xaxis_rangeslider_visible=False, height=600, template="plotly_dark")
                st.plotly_chart(fig, use_container_width=True)


elif app_mode == "Option 2: Market Scanner":
    st.header("🔭 Deep Market Scanner")
    st.markdown(f"Scanning the market to find the best possible investment for your **Rs. {capital:,.2f}** today.")
    
    # Scanner Settings
    with st.expander("Scanner Settings", expanded=True):
        market_segment = st.selectbox("Select Market Segment", [
            "The Penny Stock Universe (50+ Ultra-Cheap Stocks)",
            "High Volatility Tech & Growth",
            "Nifty 50 (Large Cap)",
            "Custom List"
        ])
        
        max_price = st.slider("Max Price Filter (Rs.)", min_value=1, max_value=5000, value=50, 
                              help="Skip running the heavy algorithmic backtest on any stock that currently costs more than this amount. Crucial for penny stock hunting!")
                              
        min_profit_threshold = st.slider("Trader Minimum Profit Rule (%)", min_value=0, max_value=200, value=20, 
                                         help="The AI will 'think like a trader' and refuse to recommend a stock if its optimal historical profit doesn't at least hit this threshold.") / 100.0
                              
        custom_list = ""
        if market_segment == "Custom List":
            custom_list = st.text_area("Enter Tickers (comma separated)", "SUZLON.NS, YESBANK.NS, IDEA.NS")
            
    # Pre-defined Lists
    SEGMENTS = {
        "The Penny Stock Universe (50+ Ultra-Cheap Stocks)": [
            "SUZLON.NS", "YESBANK.NS", "IDEA.NS", "GTLINFRA.NS", "JPPOWER.NS", "URJA.NS", "FCSSOFT.NS", 
            "INVENTURE.NS", "VIKASECO.NS", "RTNPOWER.NS", "SOUTHBANK.NS", "ALOKINDS.NS", "HCC.NS",
            "RELCAPITAL.NS", "RCOM.NS", "VAKRANGEE.NS", "DISHTV.NS", "PCJEWELLER.NS", "TRIDENT.NS",
            "UCOBANK.NS", "MAHABANK.NS", "IRB.NS", "INFIBEAM.NS", "LLOYDSENGG.NS", "RENUKA.NS",
            "NHPC.NS", "SJVN.NS", "HATHWAY.NS", "TV18BRDCST.NS", "BOMDYEING.NS", "NBCC.NS", "NLCINDIA.NS",
            "HFCL.NS", "MARKSANS.NS", "MOREPENLAB.NS", "EQUITASBNK.NS", "CSBBANK.NS", "DCBBANK.NS",
            "SOUTHBANK.NS", "KTKBANK.NS", "J&KBANK.NS", "FEDERALBNK.NS", "PNB.NS", "BANKINDIA.NS",
            "CENTRALBK.NS", "IOB.NS", "UCOBANK.NS", "BANKBARODA.NS", "UNIONBANK.NS", "CANBK.NS"
        ],
        "High Volatility Tech & Growth": [
            "ZOMATO.NS", "PAYTM.NS", "NYKAA.NS", "POLICYBZR.NS", "DELHIVERY.NS", "IRCTC.NS", "IRFC.NS",
            "RVNL.NS", "IREDA.NS", "JIOFIN.NS", "ADANIENT.NS", "ADANIPOWER.NS", "ADANIPORTS.NS", "AWL.NS"
        ],
        "Nifty 50 (Large Cap)": [
            "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "ICICIBANK.NS", "HUL.NS", "SBI.NS", "ITC.NS"
        ] # Shortened for brevity
    }
    
    if st.button("Start Deep Market Scan", type="primary"):
        if market_segment == "Custom List":
            scan_list = [x.strip().upper() for x in custom_list.split(",") if x.strip()]
        else:
            scan_list = SEGMENTS[market_segment]
            
        # Deduplicate
        scan_list = list(set(scan_list))
            
        progress_text = f"Scanning {len(scan_list)} stocks..."
        my_bar = st.progress(0, text=progress_text)
        
        best_stock_to_buy = None
        highest_historical_return = -1
        trade_details = {}
        
        stocks_scanned = 0
        stocks_skipped = 0
        
        for i, ticker in enumerate(scan_list):
            my_bar.progress((i) / len(scan_list), text=f"Analyzing {ticker} ({i+1}/{len(scan_list)})...")
            
            # Fast fetch for just the last few days to check current price first
            fast_data = fetch_data(ticker, period="5d")
            if fast_data is None or fast_data.empty:
                continue
                
            current_price = fast_data['Close'].iloc[-1]
            if current_price > max_price:
                stocks_skipped += 1
                continue # Skip heavy backtest!
                
            # Now fetch full 1 year data for the heavy backtest
            df = fetch_data(ticker, period="1y")
            if df is not None and not df.empty:
                stocks_scanned += 1
                best_params, best_profit = optimize_stock(df)
                short_w, long_w, rsi_thresh = best_params
                signal, df_annotated = get_current_signal(df, short_w, long_w, rsi_thresh)
                
                # We only want to recommend stocks that currently have a "BUY" signal
                if "BUY" in signal and best_profit > highest_historical_return:
                    highest_historical_return = best_profit
                    best_stock_to_buy = ticker
                    trade_details = {
                        "price": current_price,
                        "params": best_params,
                        "profit": best_profit
                    }
                    
        my_bar.progress(100, text="Scan Complete!")
        st.write(f"**Scan Summary:** {stocks_scanned} heavily backtested, {stocks_skipped} skipped (Price > Rs. {max_price}).")
        
        if best_stock_to_buy:
            if highest_historical_return < min_profit_threshold:
                st.warning(f"### 🛑 Trader Veto Activated")
                st.markdown(f"I analyzed the market and found that **{best_stock_to_buy}** is triggering a BUY signal today. However, even with algorithmic optimization, its historical profit was only **{highest_historical_return*100:.2f}%**.")
                st.markdown(f"Because this is below your strict minimum threshold of **{min_profit_threshold*100:.0f}%**, I am thinking like a professional trader and **vetoing this trade**. Do not risk your capital on low-quality setups. Wait for a better opportunity tomorrow.")
            else:
                st.balloons()
                st.success(f"### 🔥 Top Recommendation: {best_stock_to_buy}")
                
                entry = trade_details['price']
                sl = entry * 0.95
                tgt = entry * 1.15
                shares = int(capital // entry)
                
                st.markdown(f"""
                Based on deep algorithmic backtests across the universe, **{best_stock_to_buy}** is the absolute best stock under Rs. {max_price} that is mathematically optimized for high returns (historically **{trade_details['profit']*100:.2f}%** per year) AND is currently triggering a fresh **BUY** signal today!
                
                #### Execution Plan for Tomorrow 8:00 AM:
                1. **Allocate:** Use your Rs. {capital:,.2f} to buy **{shares}** shares.
                2. **Entry Price:** Limit Order at Rs. {entry:.2f}
                3. **Stop-Loss:** Rs. {sl:.2f} (Extremely important!)
                4. **Exit Target:** Rs. {tgt:.2f}
                """)
        else:
            st.warning(f"⚠️ No stocks in the {market_segment} (under Rs. {max_price}) are currently triggering a fresh BUY signal. The market might be overextended. Save your capital and check again tomorrow!")
