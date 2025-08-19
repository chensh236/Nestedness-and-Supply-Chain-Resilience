# -*- coding: utf-8 -*-
"""
Purpose: Calculate firm resilience measure (Recov2) following the methodology in the literature.
This script computes firm performance as EBIT/Employees and uses panel regression residuals 
as a proxy for firm resilience to supply chain disruptions.
"""

import pandas as pd
import numpy as np
from linearmodels.panel import PanelOLS
import statsmodels.api as sm
from scipy.stats.mstats import winsorize
from sklearn.preprocessing import StandardScaler, MinMaxScaler
import warnings

# ===================================================
# Step 1: Initial Setup and Data Loading
# ===================================================

# Suppress warnings from Excel file reading
warnings.simplefilter(action='ignore', category=UserWarning)

# Define file paths
controls_file = 'Control_Variables_Remove_Finance_No_STPT.xlsx'
ebit_file = 'FI_T5.xlsx'
employee_file = 'FAR_Finidx.xlsx'

# Load control variables data
df_controls = pd.read_excel(controls_file, skiprows=[1])

# Load EBIT data
df_ebit = pd.read_excel(ebit_file, skiprows=[1, 2])

# Load employee count data
df_employee = pd.read_excel(employee_file, skiprows=[1, 2])

# ===================================================
# Step 2: Data Preprocessing and Merging
# ===================================================

# 2.1 Process control variables
df_controls.rename(columns={'stkcd': 'Stkcd', 'year': 'Year'}, inplace=True)
control_vars_to_keep = ['Stkcd', 'Year', 'Size', 'Lev', 'Growth', 'FirmAge', 'Board']
df_controls = df_controls[control_vars_to_keep]

# 2.2 Process EBIT data
df_ebit.rename(columns={'Accper': 'Date', 'F050601B': 'EBIT'}, inplace=True)
df_ebit = df_ebit[df_ebit['Date'].str.endswith('-12-31', na=False)]
df_ebit = df_ebit[df_ebit['Typrep'] == 'A']
df_ebit['Year'] = pd.to_datetime(df_ebit['Date']).dt.year
df_ebit = df_ebit[['Stkcd', 'Year', 'EBIT']]

# 2.3 Process employee data
df_employee.rename(columns={'Accper': 'Date', 'Nstaff': 'Employ'}, inplace=True)
df_employee = df_employee[df_employee['Date'].str.endswith('-12-31', na=False)]
df_employee['Year'] = pd.to_datetime(df_employee['Date']).dt.year
df_employee = df_employee[['Stkcd', 'Year', 'Employ']]

# 2.4 Merge all data sources
df_merged = pd.merge(df_ebit, df_controls, on=['Stkcd', 'Year'], how='left')
df_final = pd.merge(df_merged, df_employee, on=['Stkcd', 'Year'], how='left')

# ===================================================
# Step 3: Calculate Performance Metric and Clean Data
# ===================================================

# Convert columns to numeric type
cols_to_numeric = ['EBIT', 'Employ', 'Size', 'Lev', 'Growth', 'FirmAge', 'Board']
for col in cols_to_numeric:
   df_final[col] = pd.to_numeric(df_final[col], errors='coerce')

# Calculate performance metric: EBIT per employee
df_final['Perform'] = np.where(df_final['Employ'] > 0, df_final['EBIT'] / df_final['Employ'], np.nan)

# Create clean dataset for regression
model_cols = ['Stkcd', 'Year', 'Perform', 'Size', 'Lev', 'Growth', 'FirmAge', 'Board']
df_clean = df_final[model_cols].dropna()

# Apply winsorization to continuous variables
cols_to_winsorize = ['Perform', 'Size', 'Lev', 'Growth', 'FirmAge', 'Board']
for col in cols_to_winsorize:
   df_clean[col] = winsorize(df_clean[col], limits=[0.01, 0.01])

# ===================================================
# Step 4: Panel Regression with Two-way Fixed Effects
# ===================================================

# Set up panel data structure
df_panel = df_clean.set_index(['Stkcd', 'Year'])

# Define dependent and independent variables
dependent = df_panel['Perform']
exog_vars = ['Size', 'Lev', 'Growth', 'FirmAge', 'Board']
exog = df_panel[exog_vars]  # No constant term needed for fixed effects

# Run two-way fixed effects model
model = PanelOLS(
   dependent, 
   exog,
   entity_effects=True,  # Firm fixed effects
   time_effects=True     # Year fixed effects
)

# Fit model with clustered standard errors
results = model.fit(cov_type='clustered', cluster_entity=True)

# ===================================================
# Step 5: Extract and Transform Residuals
# ===================================================

# Extract residuals as resilience measure
recov2 = results.resids
recov2_transformed = np.log(recov2.replace(0, np.nan))

# ===================================================
# Step 6: Merge Results Back to Original Data
# ===================================================

# Prepare final output
output_df = df_final.copy()

# Create residual DataFrame for merging
recov2_df = recov2_transformed.reset_index()
recov2_df.columns = ['Stkcd', 'Year', 'Recov2']

# Merge transformed residuals back to main dataset
output_df = output_df.merge(
   recov2_df,
   on=['Stkcd', 'Year'],
   how='left'
)

# ===================================================
# Step 7: Save Results
# ===================================================

# Save final results to Excel
output_df.to_excel('Recov2.xlsx', index=False)