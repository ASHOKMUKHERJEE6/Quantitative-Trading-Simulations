import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

def plot_cumulative_colored_cashflows():
    df = pd.read_csv("C:\\Users\\ASUS\\Downloads\\MEDICO4\\fno_cashflows_20y.csv")
    df['Date'] = pd.to_datetime(df['Date'])
    
    df_trading = df.copy()
    # Group by exactly 10 weeks (70 days)
    monthly_pivot = df_trading.groupby([pd.Grouper(key='Date', freq='70D'), 'Cashflow Type'])['Amount'].sum().unstack(fill_value=0)
    
    cumulative_pivot = monthly_pivot.cumsum()
    
    color_map = {
        'Trading Profit': '#2ecc71', # Green
        'Brokerage': '#3498db', # Blue
        'Exchange Charges': '#f1c40f', # Yellow
        'Tax': '#e84393', # Pink
        'Premature Settlement Loss': '#e74c3c', # Red
        'Momentum Loss Exit': '#e67e22', # Orange
        'Margin Call / Wipeout': '#34495e', # Dark Grey/Black
        'Take Profit Hit': '#1abc9c', # Teal
    }
    
    # We will plot withdrawals separately as scatter points
    if 'Withdrawal' in cumulative_pivot.columns:
        withdrawals = monthly_pivot['Withdrawal']
        cumulative_pivot = cumulative_pivot.drop(columns=['Withdrawal'])
    else:
        withdrawals = None
        
    fig, ax = plt.subplots(figsize=(18, 10))
    
    cols = cumulative_pivot.columns
    
    pos_bottom = pd.Series(0.0, index=cumulative_pivot.index)
    neg_bottom = pd.Series(0.0, index=cumulative_pivot.index)
    
    for col in cols:
        col_data = cumulative_pivot[col]
        color = color_map.get(col, 'gray')
        
        pos_data = col_data.clip(lower=0)
        neg_data = col_data.clip(upper=0)
        
        if pos_data.sum() > 0:
            ax.bar(cumulative_pivot.index, pos_data, width=20, bottom=pos_bottom, label=col, color=color, edgecolor='black', linewidth=0.5)
            pos_bottom += pos_data
            
        if neg_data.sum() < 0:
            ax.bar(cumulative_pivot.index, neg_data, width=20, bottom=neg_bottom, label=col, color=color, edgecolor='black', linewidth=0.5)
            neg_bottom += neg_data
            
    # Plot Withdrawals as non-cumulative red drops (stars)
    if withdrawals is not None:
        withdrawal_points = withdrawals[withdrawals < 0]
        if not withdrawal_points.empty:
            ax.scatter(withdrawal_points.index, withdrawal_points, color='red', marker='v', s=300, edgecolor='black', zorder=5, label='Bank Withdrawal (Partial Sweep)')
            
    # Add a line plot for Net Capital
    net_cashflow = cumulative_pivot.sum(axis=1)
    capital_line = 1500000 + net_cashflow
    ax.plot(cumulative_pivot.index, capital_line, color='black', linewidth=3, label='Net Trading Capital', marker='o')
            
    plt.title('20-Year F&O Simulation: 2x Leverage, 12-Week 7.5L Sweeps, 20Cr Cap', fontsize=16, pad=20)
    plt.xlabel('Date (12-Week Periods)', fontsize=14)
    plt.ylabel('Cumulative Amount (Rs.)', fontsize=14)
    
    current_values = ax.get_yticks()
    ax.set_yticklabels(['{:,.0f}'.format(x) for x in current_values])
    
    plt.axhline(0, color='black', linewidth=1.5)
    
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    plt.xticks(rotation=45)
    
    plt.grid(axis='y', linestyle='--', alpha=0.7)
    
    handles, labels = ax.get_legend_handles_labels()
    by_label = dict(zip(labels, handles))
    ax.legend(by_label.values(), by_label.keys(), title='Cashflow Type', bbox_to_anchor=(1.01, 1), loc='upper left')
    
    plt.tight_layout()
    
    output_path = "C:\\Users\\ASUS\\Downloads\\MEDICO4\\cumulative_cashflow_chart.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"Chart saved to {output_path}")

if __name__ == "__main__":
    plot_cumulative_colored_cashflows()
