import streamlit as st
import pandas as pd
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
import json
from signal_generator import fetch_data, generate_signals

st.set_page_config(page_title="Live Trading Algo Dashboard", layout="wide")

PORTFOLIO_FILE = "portfolio.json"

def load_portfolio():
    if os.path.exists(PORTFOLIO_FILE):
        with open(PORTFOLIO_FILE, "r") as f:
            return json.load(f)
    return {}

def save_portfolio(portfolio):
    with open(PORTFOLIO_FILE, "w") as f:
        json.dump(portfolio, f, indent=4)

portfolio = load_portfolio()

st.title("📈 Live Algorithmic Trading Dashboard")
st.markdown("Live price tracking and dynamic Buy/Sell indicators directly on the chart.")

# --- SIDEBAR: Portfolio Management ---
st.sidebar.header("Manage Portfolio")
with st.sidebar.form("add_stock_form"):
    ticker_input = st.text_input("Ticker (e.g., RITES.NS)", value="")
    buy_price_input = st.number_input("Buy Price (Rs.)", min_value=0.0, value=0.0)
    qty_input = st.number_input("Quantity", min_value=1, value=1)
    add_btn = st.form_submit_button("Add to Portfolio")
    
    if add_btn and ticker_input:
        portfolio[ticker_input.upper()] = {
            "buy_price": buy_price_input,
            "quantity": qty_input
        }
        save_portfolio(portfolio)
        st.success(f"Added {ticker_input.upper()} to portfolio.")
        st.rerun()

if st.sidebar.button("Refresh Data"):
    st.rerun()

# --- MAIN AREA: Portfolio Overview ---
if portfolio:
    st.subheader("Your Portfolio Overview")
    portfolio_data = []
    total_investment = 0
    total_value = 0
    
    for ticker, info in portfolio.items():
        try:
            # Quick fetch for current price
            ticker_obj = yf.Ticker(ticker)
            hist = ticker_obj.history(period="1d")
            current_price = hist['Close'].iloc[-1] if not hist.empty else info['buy_price']
            
            invested = info['buy_price'] * info['quantity']
            current_val = current_price * info['quantity']
            pnl = current_val - invested
            pnl_pct = (pnl / invested) * 100 if invested > 0 else 0
            
            total_investment += invested
            total_value += current_val
            
            portfolio_data.append({
                "Ticker": ticker,
                "Buy Price": round(info['buy_price'], 2),
                "Quantity": info['quantity'],
                "Current Price": round(current_price, 2),
                "Invested Value": round(invested, 2),
                "Current Value": round(current_val, 2),
                "P&L (Rs.)": round(pnl, 2),
                "P&L (%)": round(pnl_pct, 2)
            })
        except Exception as e:
            continue
            
    if portfolio_data:
        df_port = pd.DataFrame(portfolio_data)
        st.dataframe(df_port.style.applymap(
            lambda val: 'color: green' if val > 0 else 'color: red' if val < 0 else '', 
            subset=['P&L (Rs.)', 'P&L (%)']
        ), use_container_width=True)
        
        total_pnl = total_value - total_investment
        total_pnl_pct = (total_pnl / total_investment) * 100 if total_investment > 0 else 0
        
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Investment", f"Rs. {total_investment:,.2f}")
        col2.metric("Total Current Value", f"Rs. {total_value:,.2f}")
        col3.metric("Total P&L", f"Rs. {total_pnl:,.2f}", f"{total_pnl_pct:.2f}%")

st.divider()

# --- MAIN AREA: Live Charting & Signals ---
st.subheader("Live Chart & Algo Signals")

all_tickers = list(portfolio.keys())
if not all_tickers:
    all_tickers = ["RITES.NS", "RELIANCE.NS"]
    
selected_ticker = st.selectbox("Select Stock to Analyze", options=all_tickers + ["Other"])
if selected_ticker == "Other":
    selected_ticker = st.text_input("Enter Ticker (e.g., INFY.NS)")

interval = st.selectbox("Chart Interval", options=["1d", "1h", "15m"], index=0)
period_map = {"1d": "6mo", "1h": "1mo", "15m": "5d"}
selected_period = period_map.get(interval, "3mo")

if selected_ticker:
    with st.spinner(f"Fetching data and generating signals for {selected_ticker}..."):
        df = fetch_data(selected_ticker, period=selected_period, interval=interval)
        
        if df is not None and not df.empty:
            df = generate_signals(df)
            
            # Create Plotly Figure
            fig = go.Figure()
            
            # 1. Candlestick
            fig.add_trace(go.Candlestick(
                x=df.index,
                open=df['Open'],
                high=df['High'],
                low=df['Low'],
                close=df['Close'],
                name="Price"
            ))
            
            # 2. Moving Averages
            fig.add_trace(go.Scatter(x=df.index, y=df['SMA_20'], line=dict(color='blue', width=1), name='SMA 20'))
            fig.add_trace(go.Scatter(x=df.index, y=df['SMA_50'], line=dict(color='orange', width=1), name='SMA 50'))
            
            # 3. Buy Markers
            fig.add_trace(go.Scatter(
                x=df.index, y=df['Buy_Marker'],
                mode='markers',
                marker=dict(symbol='triangle-up', color='green', size=15, line=dict(width=1, color='DarkSlateGrey')),
                name='BUY Signal'
            ))
            
            # 4. Sell Markers
            fig.add_trace(go.Scatter(
                x=df.index, y=df['Sell_Marker'],
                mode='markers',
                marker=dict(symbol='triangle-down', color='red', size=15, line=dict(width=1, color='DarkSlateGrey')),
                name='SELL Signal'
            ))
            
            fig.update_layout(
                title=f"{selected_ticker} Live Price & Algo Signals",
                yaxis_title="Price (Rs.)",
                xaxis_title="Date/Time",
                height=600,
                xaxis_rangeslider_visible=False,
                template="plotly_dark"
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Show latest signal explicitly
            latest = df.iloc[-1]
            st.write(f"**Latest Close:** Rs. {latest['Close']:.2f}")
            if pd.notna(latest['Buy_Marker']):
                st.success(f"🟢 **CURRENT LIVE SIGNAL: STRONG BUY!** Based on indicators (RSI: {latest['RSI']:.1f}, MACD Hist: {latest['MACD_Hist']:.2f})")
            elif pd.notna(latest['Sell_Marker']):
                st.error(f"🔴 **CURRENT LIVE SIGNAL: STRONG SELL!** Based on indicators (RSI: {latest['RSI']:.1f}, MACD Hist: {latest['MACD_Hist']:.2f})")
            else:
                st.info("🟡 **CURRENT LIVE SIGNAL: HOLD / WAIT.** No strong entry or exit indicated right now.")
                
        else:
            st.error(f"Failed to fetch data for {selected_ticker}. Check ticker symbol.")

import time
st.sidebar.divider()
st.sidebar.header("Live Feed Settings")
auto_refresh = st.sidebar.checkbox("Enable Auto-Refresh", value=False, help="Automatically fetches new market data.")
refresh_rate = st.sidebar.slider("Refresh Rate (seconds)", min_value=0.1, max_value=10.0, value=1.0, step=0.1)

if auto_refresh:
    time.sleep(refresh_rate)
    st.rerun()
