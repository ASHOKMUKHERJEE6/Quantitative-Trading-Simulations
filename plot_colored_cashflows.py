import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

def plot_colored_cashflows():
    df = pd.read_csv("C:\\Users\\ASUS\\Downloads\\MEDICO4\\fno_cashflows.csv")
    df['Date'] = pd.to_datetime(df['Date'])
    
    # Filter out withdrawals
    df_trading = df[df['Cashflow Type'] != 'Withdrawal'].copy()
    
    df_trading['Month'] = df_trading['Date'].dt.to_period('M')
    
    # Pivot the data: rows = Month, cols = Cashflow Type, values = sum of Amount
    pivot_df = df_trading.groupby(['Month', 'Cashflow Type'])['Amount'].sum().unstack(fill_value=0)
    pivot_df.index = pivot_df.index.to_timestamp()
    
    # Define colors for specific types
    color_map = {
        'Trading Profit': '#2ecc71', # Green
        'Brokerage': '#3498db', # Blue
        'Exchange Charges': '#f1c40f', # Yellow
        'Tax': '#9b59b6', # Purple
        'Premature Settlement Loss': '#e74c3c', # Red
        'Momentum Loss Exit': '#e67e22', # Orange
        'Margin Call / Wipeout': '#34495e', # Dark Grey/Black
        'Take Profit Hit': '#1abc9c', # Teal
    }
    
    # Create the plot
    fig, ax = plt.subplots(figsize=(18, 10))
    
    cols = pivot_df.columns
    
    pos_bottom = pd.Series(0.0, index=pivot_df.index)
    neg_bottom = pd.Series(0.0, index=pivot_df.index)
    
    for col in cols:
        col_data = pivot_df[col]
        color = color_map.get(col, 'gray')
        
        pos_data = col_data.clip(lower=0)
        neg_data = col_data.clip(upper=0)
        
        if pos_data.sum() > 0:
            ax.bar(pivot_df.index, pos_data, width=20, bottom=pos_bottom, label=col, color=color, edgecolor='black', linewidth=0.5)
            pos_bottom += pos_data
            
        if neg_data.sum() < 0:
            ax.bar(pivot_df.index, neg_data, width=20, bottom=neg_bottom, label=col, color=color, edgecolor='black', linewidth=0.5)
            neg_bottom += neg_data
            
    # Formatting
    plt.title('Monthly F&O Cashflow Breakdown (Losses & Expenses Colored)', fontsize=18, pad=20)
    plt.xlabel('Date (Month)', fontsize=14)
    plt.ylabel('Amount (Rs.)', fontsize=14)
    
    current_values = ax.get_yticks()
    ax.set_yticklabels(['{:,.0f}'.format(x) for x in current_values])
    
    plt.axhline(0, color='black', linewidth=1.5)
    
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    plt.xticks(rotation=45)
    
    plt.grid(axis='y', linestyle='--', alpha=0.7)
    
    # Legend
    handles, labels = ax.get_legend_handles_labels()
    by_label = dict(zip(labels, handles))
    ax.legend(by_label.values(), by_label.keys(), title='Cashflow Type', bbox_to_anchor=(1.01, 1), loc='upper left')
    
    plt.tight_layout()
    
    # Save directly to the MEDICO4 folder
    output_path = "C:\\Users\\ASUS\\Downloads\\MEDICO4\\monthly_cashflow_chart_colored.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"Chart saved to {output_path}")

if __name__ == "__main__":
    plot_colored_cashflows()
