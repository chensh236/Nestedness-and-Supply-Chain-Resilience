# %%
import pandas as pd
import numpy as np
import os
from datetime import datetime
from linearmodels.panel import PanelOLS
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor
from scipy import stats


# %%
# Load the preprocessed panel data that has been detrended and winsorized
data_clean = pd.read_pickle('2.0 + resilience + industry + detrended + winsorize_准备回归的数据.pkl')

# Define variables (need to define these since they're not in the provided code)
# Core independent variable: detrended SNODF (network nestedness measure)
core_var = 'S-NODF_残差'
# Control variables including firm characteristics and market structure measures
control_vars = ["Size", "Lev", "Tangibleness", "SOE", "BoardSize", "HHI_A", "MIndex"]
# Dependent variables: resistance and recovery dimensions of supply chain resilience
depend_var = ["Resis1", "Resis2", "Recov1", "Recov2"]

# %%
# ===================================================
# Set Up Panel Data Structure
# ===================================================
# Create multi-index panel structure with firm (Stkcd) and year as indices
data_panel = data_clean.set_index(['Stkcd', 'Year'])

# ===================================================
# Define Models and Run Regressions
# ===================================================
# Define subperiods for analysis
subperiods = {
   'Full Sample': (2002, 2022),    # Complete sample period
   '2008-2019': (2008, 2019),      # Post-crisis to pre-COVID period
   '2020-2022': (2020, 2022)       # COVID period
}

# Store all regression results across different periods
all_regression_results = {}

# Loop through each subperiod
for period_name, (start_year, end_year) in subperiods.items():
   print(f"\n{'='*60}")
   print(f"Running regressions for period: {period_name} ({start_year}-{end_year})")
   print(f"{'='*60}")
   
   # Filter data for current subperiod
   if period_name == 'Full Sample':
       data_period = data_panel  # Use full sample
   else:
       # Filter by year range for subperiod analysis
       data_period = data_panel[
           (data_panel.index.get_level_values('Year') >= start_year) & 
           (data_panel.index.get_level_values('Year') <= end_year)
       ]
   
   print(f"Sample size for {period_name}: {len(data_period)}")
   
   # Store results for current period
   period_results = {}
   
   # Run regression for each dependent variable
   for dv in depend_var:
       print(f"\n正在估计因变量: {dv}")
       
       # Model 1: Core variable only + two-way fixed effects
       exog1 = sm.add_constant(data_period[core_var])
       model1 = PanelOLS(data_period[dv], exog1, 
                         entity_effects=True, time_effects=True, drop_absorbed=True)
       # Fit model with clustered standard errors at entity level
       res1 = model1.fit(cov_type='clustered', cluster_entity=True)
       period_results[f'{dv}_m1'] = res1
       print(f"  模型1完成")
       
       # Model 2: Core variable + control variables + two-way fixed effects
       exog2 = sm.add_constant(data_period[[core_var] + control_vars])
       model2 = PanelOLS(data_period[dv], exog2, 
                         entity_effects=True, time_effects=True, drop_absorbed=True)
       # Fit model with clustered standard errors at entity level
       res2 = model2.fit(cov_type='clustered', cluster_entity=True)
       period_results[f'{dv}_m2'] = res2
       print(f"  模型2完成")
   
   # Store results for this period
   all_regression_results[period_name] = period_results


# ===================================================
# Construct Results Tables
# ===================================================
# Function to assign significance stars based on p-values
def significance_stars(p):
   if p < 0.01:
       return "***"
   elif p < 0.05:
       return "**"
   elif p < 0.1:
       return "*"
   else:
       return ""

# Create a separate table for each period
all_tables = {}

# Loop through each period's results
for period_name, regression_results in all_regression_results.items():
   print(f"\n\nCreating table for: {period_name}")
   
   # Set up table structure with columns for each DV and model
   columns = []
   for dv in depend_var:
       columns.extend([f"{dv} (1)", f"{dv} (2)"])  # (1) for Model 1, (2) for Model 2

   # Define row names (variables + statistics)
   all_vars = [core_var] + control_vars + ["const"]
   rows = []
   for var in all_vars:
       rows.append(var)
       rows.append("")  # Empty row for standard errors

   # Add statistics rows
   rows.extend(["", "Firm FE", "Year FE", "Observations", "F-statistic", "Adj. R²"])

   # Initialize results table
   result_table = pd.DataFrame(index=rows, columns=columns)

   # ===================================================
   # Fill in Results
   # ===================================================
   col_idx = 0
   for dv in depend_var:
       for model_suffix in ['m1', 'm2']:
           key = f'{dv}_{model_suffix}'
           col_name = columns[col_idx]
           
           if key in regression_results:
               res = regression_results[key]
               
               # Fill coefficients and standard errors
               for i, var in enumerate(all_vars):
                   if var in res.params.index:
                       coef = res.params[var]
                       se = res.std_errors[var]
                       p_val = res.pvalues[var]
                       star = significance_stars(p_val)
                       
                       # Coefficient row with significance stars
                       result_table.loc[var, col_name] = f"{coef:.4f}{star}"
                       # Standard error row (next row) in parentheses
                       result_table.iloc[rows.index(var) + 1, col_idx] = f"({se:.4f})"
               
               # Fill model statistics
               result_table.loc["Firm FE", col_name] = "Yes"
               result_table.loc["Year FE", col_name] = "Yes"
               result_table.loc["Observations", col_name] = f"{int(res.nobs):,}"
               
               # Add F-statistic if available
               if hasattr(res, 'f_statistic') and res.f_statistic is not None:
                   result_table.loc["F-statistic", col_name] = f"{res.f_statistic.stat:.2f}"
               
               # Add adjusted R-squared
               result_table.loc["Adj. R²", col_name] = f"{res.rsquared:.4f}"
           
           col_idx += 1

   # ===================================================
   # Display Results
   # ===================================================
   # Replace variable names for better display
   display_names = {
       'S-NODF_残差': 'SNODF',
       'const': 'Constant'
   }

   # Update index with display names
   new_index = []
   for idx in result_table.index:
       if idx in display_names:
           new_index.append(display_names[idx])
       else:
           new_index.append(idx)
   result_table.index = new_index

   print(f"\n=== Panel Regression Results: SNODF on Supply Chain Resilience - {period_name} ===")
   print(result_table)
   
   # Save to Excel with period name
   filename = f"output_dir/Subperiod_{period_name.replace(' ', '_').replace('-', '_')}.xlsx"
   result_table.to_excel(filename)
   
   # Store table for later use
   all_tables[period_name] = result_table
