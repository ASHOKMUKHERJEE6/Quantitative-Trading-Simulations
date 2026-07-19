# 📈 AI Quantitative Trading Dashboard & Simulators

This repository contains an advanced suite of Python-based quantitative finance tools designed to backtest, simulate, and optimize complex trading strategies. The core highlight is the **AI Quantitative Trading Dashboard** built using Streamlit, which analyzes real-time market data to generate optimized, historically-backtested BUY/SELL signals.

## 🌟 Key Features

1. **Interactive Trading Dashboard (`trading_dashboard.py`)**
   - Built with Streamlit and Plotly for deep visual analysis.
   - **Specific Stock Analysis**: Input a ticker (e.g., `SUZLON.NS` or `RELIANCE.NS`) to run thousands of algorithmic backtests using dynamically optimized Simple Moving Averages (SMA) and Relative Strength Index (RSI) parameters.
   - **Deep Market Scanner**: Automatically scans pre-defined market segments (like Penny Stocks, High Volatility Tech, or Nifty 50) to find the absolute best daily setups based on historical win-rates and optimal pricing.
   - **Trader Veto System**: Prevents trade recommendations if historical win-rates do not meet a strict user-defined threshold, protecting capital.

2. **Extensive Market Simulators**
   - **Monte Carlo Simulator (`monte_carlo_simulator.py`)**: Runs randomized equity appreciation curves to visualize long-term statistical probabilities of risk and reward.
   - **Matrix Backtesting (`us_matrix_sim.py`)**: High-performance grid search for optimizing parameters across multi-year datasets (like 20-year horizons).
   - **Options/F&O Simulators (`fno_simulator.py`)**: Backtests complex derivatives hedging and tax impact on cashflows.
   - **SIP & Swing Optimizers (`sip_optimizer.py`, `swing_optimizer.py`)**: Tailored modules for Systematic Investment Plans and short-to-medium term swing trading.

3. **Holy Grail Hedging Optimizers**
   - Algorithmic parameter tuners designed to find optimal strike prices, hedge ratios, and stop-loss levels (`holy_grail_optimizer.py`, `band_hedge_optimizer.py`).

## 🛠️ Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/ASHOKMUKHERJEE6/Quantitative-Trading-Simulations.git
   cd Quantitative-Trading-Simulations
   ```

2. **Install dependencies:**
   The project relies on standard data science and web libraries.
   ```bash
   pip install streamlit yfinance pandas numpy plotly scipy matplotlib
   ```

3. **Run the Dashboard:**
   ```bash
   streamlit run trading_dashboard.py
   ```

## ⚠️ Disclaimer
This software is intended for educational and research purposes only. The "AI Quantitative Trading Dashboard" and associated simulators do not constitute professional financial advice. Always consult a certified financial advisor before risking real capital in the stock market.
