# %%
# =============================================================================

# This script assesses the stability of various nestedness metrics (NODF, S-NODF,
# JDM-NODF) by comparing their values between two datasets: one with
# potentially incomplete network information and another with more complete data.
# Stability is measured by calculating the Pearson and Spearman correlations
# for each metric across the two datasets. The script also visualizes the
# distributions of these metrics.
# =============================================================================

# %%
# --- 1. Import Required Libraries ---
import pandas as pd
import numpy as np
import os
from linearmodels.panel import PanelOLS
import statsmodels.api as sm
import matplotlib.pyplot as plt
import seaborn as sns

# %%
# --- 2. Load and Define Datasets ---

# Load the two datasets for comparison.
# 'data_x_y' represents the dataset from a more complete network.
'''
==================================================================
[ATTENTION]: The 'data_x_y' dataset is derived from the supply chain relationships from annual reports of corporates and Tianyancha dataset.
It is the primary dataset used for analysis.
==================================================================
'''
data_x_y = pd.read_pickle('1.0 + resilience + industry + detrended.pkl')

# 'data_x_y_main_data' represents the dataset derived from a potentially incomplete network.
'''
==================================================================
[ATTENTION:] 'Main' Represnts that the data is derived from the supply chain relationships from corporates annual reports.
The 'main' does not mean that the data is more complete, and it is not the primary dataset.
==================================================================
'''
data_x_y_main_data = pd.read_pickle('1.0 + resilience + industry + detrended_20250807_只针对主干.pkl')

# Define key variable lists for the analysis.
# The independent variables are the nestedness metrics to be compared.
independ_var = ['S-NODF_残差', 'NODF_残差', 'JDM-NODF_残差']

# %%
# --- 3. Data Cleaning and Filtering ---

# Ensure that observations are present for all nestedness metrics in both datasets.
data_x_y = data_x_y.dropna(subset=independ_var)
data_x_y_main_data = data_x_y_main_data.dropna(subset=independ_var)

# Filter the data to a consistent time period (2002-2022).
data_x_y['Year'] = data_x_y['Year'].astype(int)
data_x_y_main_data['Year'] = data_x_y_main_data['Year'].astype(int)
data_x_y = data_x_y[(data_x_y['Year'] >= 2002) & (data_x_y['Year'] <= 2022)]
data_x_y_main_data = data_x_y_main_data[(data_x_y_main_data['Year'] >= 2002) & (data_x_y_main_data['Year'] <= 2022)]

# %%
# --- 4. Stability Analysis: Correlation Comparison ---

# Merge the two datasets on firm (Stkcd) and year to align observations for direct comparison.
# An 'inner' merge ensures we only compare firm-year observations present in both datasets.
comparison_df = pd.merge(
    data_x_y[['Stkcd', 'Year'] + independ_var],
    data_x_y_main_data[['Stkcd', 'Year'] + independ_var],
    on=['Stkcd', 'Year'],
    suffixes=('_complete', '_incomplete')
)

# Calculate stability statistics for each nestedness metric.
results = []
for metric in independ_var:
    col_incomplete = f"{metric}_incomplete"
    col_complete = f"{metric}_complete"
    
    # Calculate Pearson correlation to measure linear relationship stability.
    pearson_corr = comparison_df[col_incomplete].corr(comparison_df[col_complete], method='pearson')
    
    # Calculate Spearman correlation to measure rank-order (monotonic) stability.
    spearman_corr = comparison_df[col_incomplete].corr(comparison_df[col_complete], method='spearman')
    
    results.append({
        "Metric": metric,
        "Pearson Correlation": pearson_corr,
        "Spearman Correlation": spearman_corr
    })

# Create a summary DataFrame to display the results.
stability_summary = pd.DataFrame(results)

# Ensure the output directory exists to prevent file-saving errors.
output_dir = 'output_dir'
if not os.path.exists(output_dir):
    os.makedirs(output_dir)

# Save the summary table to an Excel file and display it.
stability_summary.to_excel(os.path.join(output_dir, 'Nestedness Comparison between Complete and Incomplete Networks.xlsx'), index=False)
print("--- Stability Analysis Summary ---")
print(stability_summary)

# %%
# --- 5. Visualization of Metric Distributions ---

print("\nGenerating distribution plots for visual comparison...")

# Reshape the DataFrame from wide to long format, which is suitable for seaborn plotting.
plot_df = comparison_df.melt(
    id_vars=['Stkcd', 'Year'],
    value_vars=[f"{m}_incomplete" for m in independ_var] + [f"{m}_complete" for m in independ_var],
    var_name='Metric_Type',
    value_name='Value'
)
# Split the 'Metric_Type' column to isolate the metric name and the data source.
plot_df[['Metric', 'Data Source']] = plot_df['Metric_Type'].str.rsplit('_', n=1, expand=True)

# Create density plots to visually compare the distributions.
plt.figure(figsize=(15, 5))
sns.kdeplot(
    data=plot_df,
    x='Value',
    hue='Data Source',
    common_norm=False, # Allows each density curve to be scaled independently.
    palette={'incomplete': 'skyblue', 'complete': 'blue'},
    linewidth=2.5,
    fill=True,
    alpha=0.2
)
plt.xlabel('Normalized Value')
plt.ylabel('Density')
plt.grid(axis='y', linestyle='--', alpha=0.7)

# Save the figure with high resolution for publication quality.
# Note: plt.savefig() should be called before plt.show().
plt.savefig(os.path.join(output_dir, 'stability_comparison_distribution.png'), dpi=300, bbox_inches='tight')

# Display the plot.
plt.show()