# %%
import pandas as pd
import warnings
import numpy as np

# Suppress potential warnings from reading Excel files as CSV
warnings.simplefilter(action='ignore', category=UserWarning)

"""
Loads inventory turnover and PPI data, filters it, merges them,
and calculates the PPI-adjusted inventory turnover ratios.
"""

# --- 1. Load Data ---
# Load the inventory turnover data, skipping the descriptive Chinese header rows.
# The first row contains the correct column names.
df_turnover = pd.read_excel('FI_T4.xlsx', skiprows=[1, 2])

# Load the PPI data, also skipping descriptive headers.
df_ppi = pd.read_excel('CME_Pindex1.xlsx', skiprows=[1, 2])

print("Data loaded successfully.")


# %%

# --- 2. Filter Inventory Turnover Data ---
print("Filtering inventory turnover data based on user criteria...")

# Condition 1: Keep only annual reports (Accper ends with '-12-31')
df_turnover = df_turnover[df_turnover['Accper'].str.endswith('-12-31', na=False)]

# Condition 2: Keep only consolidated financial statements (Typrep is 'A')
df_turnover = df_turnover[df_turnover['Typrep'] == 'A']

# Condition 3: Keep only data from periodic reports (Source is 0)
# Note: The column might be read as a number, so we check for integer 0.
df_turnover = df_turnover[df_turnover['Source'] == 0]



print(f"Filtering complete. {len(df_turnover)} rows remaining.")

# --- 3. Prepare Data for Merging ---
# Extract the year from the 'Accper' column in the turnover data
df_turnover['Year'] = pd.to_datetime(df_turnover['Accper']).dt.year

# Clean up the PPI dataframe
df_ppi.rename(columns={'Sgnyea': 'Year', 'Pi0107': 'PPI'}, inplace=True)
# Drop rows where PPI is not available
df_ppi.dropna(subset=['PPI'], inplace=True)
df_ppi['Year'] = df_ppi['Year'].astype(int)

# Convert turnover ratio columns to numeric, coercing errors to NaN
turnover_cols = ['F040501B', 'F040502B', 'F040503B', 'F040504B']
for col in turnover_cols:
    df_turnover[col] = pd.to_numeric(df_turnover[col], errors='coerce')

# --- 4. Merge DataFrames ---
print("Merging turnover data with PPI data...")
df_merged = pd.merge(df_turnover, df_ppi, on='Year', how='left')

# Drop rows where the merge resulted in no PPI data
df_merged.dropna(subset=['PPI'], inplace=True)

# --- 5. Calculate Adjusted Ratios ---
print("Calculating adjusted turnover ratios with base year 2018...")

# Define the base year and get the base PPI
BASE_YEAR = 2002

base_ppi = df_ppi[df_ppi['Year'] == BASE_YEAR]['PPI'].iloc[0]
print(f"Base PPI for {BASE_YEAR} is: {base_ppi}")

# Calculate the adjustment factor
df_merged['PPI_Adjustment_Factor'] = base_ppi / df_merged['PPI']

# Apply the adjustment to each turnover ratio column
df_merged['Adjusted_Turnover_A'] = df_merged['F040501B'] * df_merged['PPI_Adjustment_Factor']
df_merged['Adjusted_Turnover_B'] = df_merged['F040502B'] * df_merged['PPI_Adjustment_Factor']
df_merged['Adjusted_Turnover_C'] = df_merged['F040503B'] * df_merged['PPI_Adjustment_Factor']
df_merged['Adjusted_Turnover_D'] = df_merged['F040504B'] * df_merged['PPI_Adjustment_Factor']

print("Calculation complete.")

# --- 6. Display Results ---
# Select and reorder columns for a clean output
output_columns = [
    'Stkcd', 'ShortName', 'Accper', 'Year',
    'F040501B', 'Adjusted_Turnover_A',
    'F040502B', 'Adjusted_Turnover_B',
    'F040503B', 'Adjusted_Turnover_C',
    'F040504B', 'Adjusted_Turnover_D',
    'PPI'
]
final_df = df_merged[output_columns].copy()

# Rename original columns for clarity
final_df.rename(columns={
    'F040501B': 'Original_Turnover_A',
    'F040502B': 'Original_Turnover_B',
    'F040503B': 'Original_Turnover_C',
    'F040504B': 'Original_Turnover_D'
}, inplace=True)

print("\n--- Final Adjusted Inventory Turnover Ratios (First 20 rows) ---")
print(final_df.head(20).to_string())


# %%
cols = ['Original_Turnover_A', 'Adjusted_Turnover_A',
        'Original_Turnover_B', 'Adjusted_Turnover_B',
        'Original_Turnover_C', 'Adjusted_Turnover_C',
        'Original_Turnover_D', 'Adjusted_Turnover_D']
for col in cols:
    final_df[col] = np.log(final_df[col].replace(0, np.nan))


# %%
final_df.to_excel('Recov1.xlsx', index=False)


