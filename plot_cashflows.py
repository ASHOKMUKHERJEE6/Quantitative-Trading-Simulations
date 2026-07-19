import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime

def plot_cashflows():
    # Load the CSV
    df = pd.read_csv("C:\\Users\\ASUS\\Downloads\\MEDICO4\\fno_cashflows.csv")
    
    # Convert Date to datetime
    df['Date'] = pd.to_datetime(df['Date'])
    
    # Filter out Bank Withdrawals (since they aren't trading losses)
    df_trading = df[df['Cashflow Type'] != 'Withdrawal'].copy()
    
    # Extract Year-Month for grouping
    df_trading['Month'] = df_trading['Date'].dt.to_period('M')
    
    # Group by Month and sum the amounts
    monthly_pnl = df_trading.groupby('Month')['Amount'].sum().reset_index()
    monthly_pnl['Month'] = monthly_pnl['Month'].dt.to_timestamp()
    
    # Create the plot
    plt.figure(figsize=(16, 8))
    
    # Define colors
    colors = ['green' if x >= 0 else 'red' for x in monthly_pnl['Amount']]
    
    # Plot bars
    bars = plt.bar(monthly_pnl['Month'], monthly_pnl['Amount'], width=20, color=colors, edgecolor='black')
    
    # Formatting
    plt.title('Non-Aggregated Per-Month Net Profit & Loss (Including All Taxes & Rollovers)', fontsize=16, pad=20)
    plt.xlabel('Date (Month)', fontsize=12)
    plt.ylabel('Net Profit/Loss (Rs.)', fontsize=12)
    
    # Format Y-axis to show readable numbers
    current_values = plt.gca().get_yticks()
    plt.gca().set_yticklabels(['{:,.0f}'.format(x) for x in current_values])
    
    # Add a zero line
    plt.axhline(0, color='black', linewidth=1.5)
    
    # X-axis formatting
    plt.gca().xaxis.set_major_locator(mdates.YearLocator())
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    plt.xticks(rotation=45)
    
    plt.grid(axis='y', linestyle='--', alpha=0.7)
    plt.tight_layout()
    
    # Save the chart
    output_path = "C:\\Users\\ASUS\\.gemini\\antigravity-ide\\brain\\2717296a-880c-4e6c-9248-19a00ce0dc81\\monthly_cashflow_chart.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"Chart saved to {output_path}")

if __name__ == "__main__":
    plot_cashflows()
