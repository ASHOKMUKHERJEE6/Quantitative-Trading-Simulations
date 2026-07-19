# Quantitative Trading Simulations & Optimizations ðŸ“ˆðŸ¤–

An advanced suite of Python-based quantitative finance tools designed to backtest, simulate, and optimize complex trading strategies over multi-year datasets (including 20-year horizons). 

This repository contains robust Monte Carlo simulations, holy-grail option hedge optimizers, and matrix-based risk assessment frameworks designed to evaluate drawdowns, appreciation, and absolute returns for the US and Indian equity markets.

## ðŸš€ Key Features
- **Sliding Window Simulations**: Evaluates strategies across rolling timeframes to ensure robustness against various market regimes (bull, bear, flat).
- **Holy Grail Optimizers**: Algorithmic parameter tuners designed to find the optimal strike prices, hedge ratios, and stop-loss levels.
- **SIP & Swing Optimizers**: Specifically tailored modules for Systematic Investment Plans and Swing Trading models.
- **Matrix Simulators**: High-performance backtesting grids (us_matrix_sim.py) for massive parallel evaluations.
- **Extensive Data Integration**: Contains 20-year NIFTY/US historical datasets and live market feeds.

## ðŸ› ï¸ Usage
1. **Clone the repository:**
   \\\ash
   git clone https://github.com/ASHOKMUKHERJEE6/Quantitative-Trading-Simulations.git
   cd Quantitative-Trading-Simulations
   \\\
2. **Install dependencies:**
   Ensure you have Pandas, NumPy, Matplotlib, and other scientific computing libraries installed.
   \\\ash
   pip install pandas numpy matplotlib scipy
   \\\
3. **Run a Simulation:**
   \\\ash
   python us_crore_sim.py
   # Or run an optimizer
   python us_holy_grail_optimizer.py
   \\\
"@

 = @"
# ðŸ”¬ GENESIS: Deep Research Agent

A powerful, autonomous Python-based multi-agent orchestration system that utilizes **DeepSeek V4 Pro** (via NVIDIA NIM API) to perform comprehensive academic/scientific research, complex reasoning, and structured problem-solving.

## ðŸŒŸ Features
- **Multi-Source Academic Search**: Automatically queries arXiv, Semantic Scholar, DuckDuckGo, IEEE Xplore, and Wikipedia.
- **6 Specialized Sub-Agents**:
  - **Planner**: Breaks complex questions into actionable sub-tasks.
  - **Searcher**: Dispatches highly-optimized queries across databases.
  - **Analyzer**: Extracts key findings and identifies knowledge gaps.
  - **Deep Thinker**: Executes extended Chain-of-Thought (CoT) reasoning.
  - **Verifier**: Cross-checks claims and hallucinatory patterns.
  - **Synthesizer**: Produces publication-quality Markdown reports.
- **Claim Verification & Confidence Rating**: Rigorously cross-checks findings against primary sources.
- **Rich CLI UI**: Beautiful terminal interface with color-coded outputs and live progress panels.

## ðŸš€ Quick Start
1. **Clone the repository:**
   \\\ash
   git clone https://github.com/ASHOKMUKHERJEE6/GENESIS-Deep-Research-Agent.git
   cd GENESIS-Deep-Research-Agent
   \\\
2. **Setup environment & dependencies:**
   \\\ash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   \\\
3. **Configuration:**
   Add your NVIDIA NIM API key to the .env file.
   \\\
   NVIDIA_API_KEY=your_key_here
   IEEE_API_KEY=your_key_here
   \\\
4. **Run the Agent:**
   \\\ash
   python -m research_agent "What are the latest approaches to the P vs NP problem?"
   # Deep reasoning mode
   python -m research_agent --deep "Prove or disprove: P = NP"
   \\\

*Built with DeepSeek V4 Pro on NVIDIA NIM â€¢ All free APIs â€¢ No paid services required*
