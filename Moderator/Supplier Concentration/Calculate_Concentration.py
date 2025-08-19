# %%
"""
Supply Chain Concentration Calculation Logic:

This script calculates supplier concentration for Chinese listed firms based on their procurement data.
The concentration measure follows the Herfindahl index approach, where higher values indicate 
greater dependence on a small number of suppliers.

Calculation formula: CN_i = Σ(PurchasingRatio_ij)²
where PurchasingRatio_ij is the proportion of firm i's total procurement from supplier j

The resulting concentration index ranges from 0 to 1:
- Values close to 1: Heavy reliance on one or very few suppliers
- Values close to 0: Purchases evenly distributed among many suppliers

This measure serves as a moderating variable in the network nestedness-resilience relationship.
"""

import pandas as pd

# Load supplier procurement data from Excel file
df_original = pd.read_excel('供应商名称及采购额.xlsx')
# Use first row as column headers
df_original.columns = df_original.iloc[0]
# Remove the header row from data
df_original = df_original.iloc[1:]

# %%
# Display the loaded dataframe
df_original

# %%
# Remove rows with missing procurement percentage values
# This ensures data quality for concentration calculation
# df_original['第一大供应商采购额占总采购额比率']需要dropna
df_original.dropna(subset=['供应商采购额占比（%）'], inplace=True)
# Convert procurement percentage to float type for calculation
df_original['供应商采购额占比（%）'] = df_original['供应商采购额占比（%）'].astype(float)

# %%
# Calculate supplier concentration using Herfindahl index
# Formula: SupplierConcentration_i = Σ(PurchasingRatio_ij)²
# This creates a new dataframe with stock code, fiscal year, and concentration index
#参照计算供应链的concentration： {\mathrm{SupplierConcentration}}_i\;=\;\sum_{j=1}^{J}\left({\mathrm{PurchasingRatio}}_{ij}\right)^2,
# 最后得到股票代码、会计年度、供应商集中度的新dataframe
df_new = pd.DataFrame()

def calculate_concentration(df):
   """
   Calculate concentration index for a group of suppliers
   Squares each supplier's procurement percentage and sums them
   """
   df['供应商采购额占比（%）'] = df['供应商采购额占比（%）']**2
   return df['供应商采购额占比（%）'].sum()

# Group by firm (stock code) and year, then calculate concentration for each group
df_new['供应商集中度'] = df_original.groupby(['股票代码', '会计年度']).apply(calculate_concentration)

# %%
# Reset index to convert multi-index to regular columns
df_new.reset_index(inplace=True)
df_new

# %%
# Save the calculated concentration data for future use
# Using pickle format with protocol 4 for compatibility
df_new.to_pickle('Supplier_Concentration.pkl', protocol=4)