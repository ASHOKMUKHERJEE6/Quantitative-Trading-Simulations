import sys
import time
sys.path.append("c:/Users/ASUS/Downloads/algo_trading_sims")
from combined_mega_optimizer import fetch_stock_data, engine1_sma_rsi, engine2_holy_grail, engine3_adaptive_regime, engine4_hedged_longshort, INITIAL_BALANCE

def test_rites():
    name = "RITES"
    ticker = "RITES.NS"
    print(f"Fetching data for {ticker}...")
    df = fetch_stock_data(name, ticker)
    if df is None:
        print("Failed to fetch data")
        return
        
    print(f"Running optimizer for {name} ({len(df)} days)...")
    best_for_stock = {'name': name, 'market': 'IND', 'ticker': ticker,
                      'best_engine': '', 'best_params': '', 'best_balance': INITIAL_BALANCE}
                      
    sma_shorts = [5, 8, 10, 12, 16, 20]
    sma_longs  = [15, 20, 25, 30, 40, 50]
    rsi_thresholds = [25, 30, 35, 40, 50]
    
    hg_entries = [0.002, 0.005, 0.008, 0.01, 0.015]
    hg_tps     = [0.02, 0.03, 0.05, 0.08, 0.10]
    hg_stops   = [3, 5, 10, 15, 20]
    
    # Engine 1
    for sw in sma_shorts:
        for lw in sma_longs:
            if sw >= lw: continue
            for rsi in rsi_thresholds:
                balance = engine1_sma_rsi(df, sw, lw, rsi)
                if balance > best_for_stock['best_balance']:
                    best_for_stock['best_balance'] = balance
                    best_for_stock['best_engine'] = 'E1:SMA+RSI'
                    best_for_stock['best_params'] = f"SMA({sw}/{lw}) RSI>{rsi}"
                    
    # Engine 2
    for entry in hg_entries:
        for tp in hg_tps:
            for stop in hg_stops:
                for lev in [1.0, 2.0]:
                    balance = engine2_holy_grail(df, entry, tp, stop, leverage=lev)
                    if balance > best_for_stock['best_balance']:
                        best_for_stock['best_balance'] = balance
                        best_for_stock['best_engine'] = 'E2:HolyGrail'
                        best_for_stock['best_params'] = f"Entry={entry} TP={tp} Stop={stop}d Lev={lev}x"
                        
    # Engine 3
    for lev in [1.0, 2.0]:
        balance = engine3_adaptive_regime(df, leverage=lev)
        if balance > best_for_stock['best_balance']:
            best_for_stock['best_balance'] = balance
            best_for_stock['best_engine'] = 'E3:Adaptive'
            best_for_stock['best_params'] = f"Regime-Switch Lev={lev}x"
            
    # Engine 4
    for lev in [1.0, 2.0]:
        balance = engine4_hedged_longshort(df, leverage=lev)
        if balance > best_for_stock['best_balance']:
            best_for_stock['best_balance'] = balance
            best_for_stock['best_engine'] = 'E4:HedgedL/S'
            best_for_stock['best_params'] = f"50/50 Hedge Lev={lev}x"
            
    profit = best_for_stock['best_balance'] - INITIAL_BALANCE
    pct = (profit / INITIAL_BALANCE) * 100
    print(f"Results for {name}:")
    print(f"Best Engine: {best_for_stock['best_engine']}")
    print(f"Best Params: {best_for_stock['best_params']}")
    print(f"Final Balance: Rs. {best_for_stock['best_balance']:.2f}")
    print(f"Profit: {pct:.1f}%")

if __name__ == '__main__':
    test_rites()
