import yfinance as yf
import pandas as pd
import numpy as np

TICKER = "^BSESN"
START_YEAR = 2005
END_YEAR = 2024
STARTING_BALANCE = 1500000.0
REINVESTMENT_CAP = 200000000.0  # 20 Crores
WITHDRAWAL_AMOUNT = STARTING_BALANCE * 0.50  # 50% of initial capital = 7.5 Lakhs
ENTRY_THRESH = 0.01
CNTR_THRESH = 50
TAKE_PROFIT = 0.05

def run_simulation():
    df = yf.download(TICKER, start=f"{START_YEAR}-01-01", end=f"{END_YEAR}-12-31")
    df['Daily_Return'] = df['Close'].pct_change()
    df.dropna(inplace=True)
    
    cashflows = []
    capital = STARTING_BALANCE
    total_withdrawn = 0
    
    state = 0
    cntr = 0
    mem = 0
    cumulative_profit = 0
    days_in_trade = 0
    total_trade_m2m = 0
    
    last_12wk_date = df.index[0]
    
    def log_taxes(date_str, desc_prefix, cap, lev):
        notional = cap * lev
        brk = 40.0
        exch = notional * 2 * 0.000019
        stt = notional * 0.000125
        gst = (brk + exch) * 0.18
        stamp = notional * 0.00002
        sebi = notional * 2 * 0.000001
        taxes = stt + gst + stamp + sebi
        
        cap -= brk
        cashflows.append({"Date": date_str, "Description": f"{desc_prefix} Brokerage", "Cashflow Type": "Brokerage", "Amount": round(-brk, 2), "Final Capital": round(cap, 2)})
        cap -= exch
        cashflows.append({"Date": date_str, "Description": f"{desc_prefix} Exchange Charges", "Cashflow Type": "Exchange Charges", "Amount": round(-exch, 2), "Final Capital": round(cap, 2)})
        cap -= taxes
        cashflows.append({"Date": date_str, "Description": f"{desc_prefix} Taxes (STT/GST/Stamp/SEBI)", "Cashflow Type": "Tax", "Amount": round(-taxes, 2), "Final Capital": round(cap, 2)})
        return cap

    for date, row in df.iterrows():
        daily_ret = float(row['Daily_Return'])
        
        # Leverage
        current_leverage = 2.0
            
        leveraged_return = daily_ret * current_leverage
        date_str = date.strftime("%Y-%m-%d")
        
        # 12-Week (84 days) Withdrawal: sweep 50% of initial capital (7.5L)
        if (date - last_12wk_date).days >= 84:
            # Only withdraw if capital can sustain it (stay above starting balance)
            if capital > STARTING_BALANCE + WITHDRAWAL_AMOUNT:
                capital -= WITHDRAWAL_AMOUNT
                total_withdrawn += WITHDRAWAL_AMOUNT
                cashflows.append({
                    "Date": date_str,
                    "Description": "12-Week Sweep (50% of Initial Capital)",
                    "Cashflow Type": "Withdrawal",
                    "Amount": round(-WITHDRAWAL_AMOUNT, 2),
                    "Final Capital": round(capital, 2)
                })
            last_12wk_date = date
            
            # Cap reinvestment at 20 Crores
            if capital > REINVESTMENT_CAP:
                excess = capital - REINVESTMENT_CAP
                capital = REINVESTMENT_CAP
                total_withdrawn += excess
                cashflows.append({
                    "Date": date_str,
                    "Description": "Reinvestment Cap Excess Sweep (20Cr limit)",
                    "Cashflow Type": "Withdrawal",
                    "Amount": round(-excess, 2),
                    "Final Capital": round(capital, 2)
                })
            
        if capital <= 0:
            break
            
        if state == 0:
            if leveraged_return > ENTRY_THRESH:
                state = 1
                capital = log_taxes(date_str, "Trade Entry", capital, current_leverage)
                
                mem = leveraged_return
                cumulative_profit = leveraged_return
                cntr = 0
                days_in_trade = 1
                
                daily_pnl = capital * leveraged_return
                capital += daily_pnl
                total_trade_m2m = daily_pnl
                
        elif state == 1:
            daily_pnl = capital * leveraged_return
            capital += daily_pnl
            total_trade_m2m += daily_pnl
            cumulative_profit += leveraged_return
            days_in_trade += 1
            cntr += 1
            
            # Rollover check
            if days_in_trade % 21 == 0:
                capital = log_taxes(date_str, "Rollover Penalty", capital, current_leverage)
            
            exit_trade = False
            exit_reason = ""
            
            if (1 + cumulative_profit) <= 0:
                exit_trade = True
                exit_reason = "Margin Call / Wipeout"
            elif cumulative_profit >= TAKE_PROFIT:
                exit_trade = True
                exit_reason = "Take Profit Hit"
            elif leveraged_return < 0:
                if mem + leveraged_return < 0:
                    if cntr > CNTR_THRESH:
                        exit_trade = True
                        exit_reason = "Premature Settlement Loss"
                    else:
                        pass
                else:
                    exit_trade = True
                    exit_reason = "Momentum Loss Exit"
                    
            if exit_trade:
                ctype = "Trading Profit" if total_trade_m2m >= 0 else exit_reason
                cashflows.append({
                    "Date": date_str, 
                    "Description": f"Trade Exit: {exit_reason}", 
                    "Cashflow Type": ctype, 
                    "Amount": round(total_trade_m2m, 2), 
                    "Final Capital": round(capital, 2)
                })
                
                capital = log_taxes(date_str, "Trade Exit", capital, current_leverage)
                state = 0
                total_trade_m2m = 0
                
    df_cf = pd.DataFrame(cashflows)
    csv_path = "C:\\Users\\ASUS\\Downloads\\MEDICO4\\fno_cashflows_20y.csv"
    df_cf.to_csv(csv_path, index=False)
    print(f"Saved to {csv_path}")

if __name__ == "__main__":
    run_simulation()
