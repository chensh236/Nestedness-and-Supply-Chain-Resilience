# %%
import pandas as pd
import numpy as np

df_actual = pd.read_excel('AF_Actual.xlsx', skiprows=[1, 2])
df_combas = pd.read_excel('FS_Combas.xlsx', skiprows=[1, 2])

# %%
# --- Preprocess main business revenue data (df_actual) ---
# Rename columns for clarity
df_actual.rename(columns={'Mturnover': 'main_business_revenue'}, inplace=True)

# Convert 'Ddate' to datetime and extract the year
df_actual['Ddate'] = pd.to_datetime(df_actual['Ddate'])
df_actual['Year'] = df_actual['Ddate'].dt.year

# Filter for annual data (end of December)
df_actual = df_actual[df_actual['Ddate'].dt.month == 12]

# Drop rows with missing revenue
df_actual.dropna(subset=['main_business_revenue'], inplace=True)

# Select relevant columns
df_actual = df_actual[['Stkcd', 'Year', 'main_business_revenue']]


# --- Preprocess accounts payable data (df_combas) ---
# Rename columns for clarity
df_combas.rename(columns={'A002108000': 'accounts_payable'}, inplace=True)

# Filter for report type 'A'
df_combas = df_combas[df_combas['Typrep'] == 'A']

# Convert 'Accper' to datetime and extract the year
df_combas['Accper'] = pd.to_datetime(df_combas['Accper'])
df_combas['Year'] = df_combas['Accper'].dt.year

# Filter for annual data (end of December)
df_combas = df_combas[df_combas['Accper'].dt.month == 12]

# Drop rows with missing accounts payable
df_combas.dropna(subset=['accounts_payable'], inplace=True)

# Select relevant columns
df_combas = df_combas[['Stkcd', 'Year', 'accounts_payable']]


# --- Merge the two dataframes ---
df_merged = pd.merge(df_actual, df_combas, on=['Stkcd', 'Year'], how='inner')


# --- Calculate Resis2 ---
# Filter out rows where main_business_revenue is zero or accounts_payable is not positive
# to avoid division by zero and taking logarithms of non-positive numbers.
df_merged = df_merged[df_merged['main_business_revenue'] > 0]
df_merged = df_merged[df_merged['accounts_payable'] > 0]

# Calculate Resis2 as the negative logarithm of the ratio
# Higher values indicate higher supplier resistance (lower accounts_payable relative to revenue)
df_merged['Resis2'] = -np.log(df_merged['accounts_payable'] / df_merged['main_business_revenue'])

# --- Final Result ---
# Select final columns
df_resis2 = df_merged[['Stkcd', 'Year', 'Resis2']]

# Save the result to an Excel file
df_resis2.to_excel('Resis2_only_ratio.xlsx', index=False)