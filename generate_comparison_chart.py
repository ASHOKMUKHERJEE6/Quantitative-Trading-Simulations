import matplotlib.pyplot as plt
import numpy as np

# Data
strategies = ['AI Strategy (MA+RSI)', 'Your Original Strategy', 'Your Tuned Strategy']
profits = [240733.68, 351041.81, 9977246974.88]

# Create figure
plt.figure(figsize=(10, 6))

# Plotting on a logarithmic scale because the Tuned Strategy is vastly larger
bars = plt.bar(strategies, profits, color=['gray', 'blue', 'green'])
plt.yscale('log')

plt.title('25-Year Strategy Comparison (Logarithmic Scale)', fontsize=16)
plt.ylabel('Final Balance (Rs.) - Log Scale', fontsize=12)
plt.xlabel('Trading Strategy', fontsize=12)

# Adding value labels on top of bars
for bar, profit in zip(bars, profits):
    yval = bar.get_height()
    if profit > 1e9:
        label = f"Rs. {profit/1e9:.2f} Billion"
    else:
        label = f"Rs. {profit:,.0f}"
    plt.text(bar.get_x() + bar.get_width()/2, yval, label, 
             ha='center', va='bottom', fontsize=11, fontweight='bold', color='black', 
             bbox=dict(facecolor='white', alpha=0.7, edgecolor='none'))

plt.grid(axis='y', linestyle='--', alpha=0.7)
plt.tight_layout()

# Save image
output_path = r"C:\Users\ASUS\.gemini\antigravity-ide\brain\2717296a-880c-4e6c-9248-19a00ce0dc81\comparison_chart.png"
plt.savefig(output_path)
print(f"Chart saved to {output_path}")
