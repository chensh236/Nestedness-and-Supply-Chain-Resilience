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
# Load the preprocessed panel data with resilience measures, industry information, and detrended variables
data_x_y = pd.read_pickle('1.0 + resilience + industry + detrended.pkl')

# Define variable lists
basic_info = ['Stkcd', 'Year']  # Basic identifiers: stock code and year

# Independent variable: detrended SNODF (network nestedness measure)
independ_var = ["S-NODF_残差"]

# Control variables including firm characteristics and market structure measures
controls = ["Size", "Lev", "Tangibleness", "SOE", "BoardSize", "HHI_A", "MIndex"]

# Use adjusted inventory turnover ratio as recovery measure
data_x_y['Recov1'] = data_x_y['Recov1_A']

# Dependent variables: resistance and recovery dimensions of supply chain resilience
depend_var = ["Resis1", "Resis2", "Recov1", "Recov2"]

# %%
# Remove observations with missing values in the independent variable
data_x_y = data_x_y.dropna(subset=independ_var)

# Filter data for the period 2002-2022
data_x_y['Year'] = data_x_y['Year'].astype(int)
data_x_y = data_x_y[(data_x_y['Year'] >= 2002) & (data_x_y['Year'] <= 2022)]

# %%
# ===================================================
# Winsorization (1st and 99th percentiles)
# ===================================================
def winsorize(s, p_low=1, p_hi=99):
    """
    Winsorize a series at specified percentiles to handle outliers
    """
    lo, hi = np.nanpercentile(s, [p_low, p_hi])
    return np.clip(s, lo, hi)

# Apply winsorization to all continuous variables
for col in independ_var + controls + depend_var:
    if col in data_x_y.columns:
        data_x_y[col] = winsorize(data_x_y[col])

# %%
# Normalize the independent variable to [0, 1] range using min-max normalization
data_x_y[independ_var] = (data_x_y[independ_var] - data_x_y[independ_var].min()) / (data_x_y[independ_var].max() - data_x_y[independ_var].min())
data_x_y = data_x_y.fillna(0)      # Fill remaining NaN with 0

# %% [markdown]
# # Descriptive Statistics

# %%
# Display the main variables for descriptive analysis
data_x_y[independ_var + depend_var + controls]

# %%
# **************************Three: Descriptive Statistics**************************

# Generate descriptive statistics for all key variables
desc_stats = data_x_y[independ_var + depend_var + controls].describe().T

# %%
# Export descriptive statistics to Excel with formatting
from sum2excel import to_excel_with_format
to_excel_with_format(desc_stats, f'output_dir/Statistical Description.xlsx', title="表：描述性统计")

# %%

# %% [markdown]
# ## Correlation Analysis

# %%
# Calculate correlation matrix for all variables
corr_matrix = data_x_y[independ_var + depend_var + controls].corr()
corr_matrix

# %%
import pandas as pd
import numpy as np
from scipy.stats import pearsonr

def correlation_with_significance(df):
    """
    Calculate Pearson correlation coefficients and p-values for all variable pairs in the DataFrame,
    and add significance stars to the correlation coefficients.
    
    Returns:
        corr_with_stars: Correlation matrix with significance stars
        pvals: Matrix of p-values
    """
    var_names = df.columns
    n = len(var_names)
    
    # Initialize matrices to store p-values and correlation coefficients
    pvals = pd.DataFrame(np.zeros((n, n)), columns=var_names, index=var_names)
    corr_matrix = df.corr()
    
    # Calculate Pearson correlation and p-values for each variable pair
    for i in range(n):
        for j in range(n):
            # Calculate correlation coefficient and p-value
            r, p = pearsonr(df[var_names[i]], df[var_names[j]])
            pvals.iloc[i, j] = p
    
    # Function to determine significance level and return appropriate stars
    def significance_star(p):
        if p < 0.01:
            return '***'
        elif p < 0.05:
            return '**'
        elif p < 0.1:
            return '*'
        else:
            return ''
    
    # Create correlation matrix with significance stars
    corr_with_stars = corr_matrix.copy()
    for i in range(n):
        for j in range(n):
            star = significance_star(pvals.iloc[i, j])
            corr_val = corr_matrix.iloc[i, j]
            corr_with_stars.iloc[i, j] = f"{corr_val:.4f}{star}"
            
    return corr_with_stars, pvals

# =======================
# Usage Example
# =======================

# 1. Calculate correlation matrix with significance stars
corr_stars_df, pvals_df = correlation_with_significance(data_x_y[independ_var + depend_var + controls].dropna())

# 2. Display results
print("=== Correlation Matrix (with significance stars) ===")
print(corr_stars_df)
print("\n=== P-value Matrix ===")
print(pvals_df)

# 3. Export correlation matrix with stars to Excel
to_excel_with_format(
    corr_stars_df, 
    f"output_dir/Correlations.xlsx", 
    title="表：相关系数矩阵（含显著性）"
)

# %%
# Display all columns without truncation
pd.set_option('display.max_columns', None)
data_x_y

# %%
import pandas as pd
import numpy as np
from linearmodels.panel import PanelOLS
import statsmodels.api as sm

# ===================================================
# 1. Data Preparation
# ===================================================
# Create a clean copy of the data for regression analysis
data_clean = data_x_y.copy()

# Define variables for regression
depend_var = ['Resis1', 'Resis2', 'Recov1', 'Recov2']  # Dependent variables
core_var = 'S-NODF_残差'  # Core independent variable (detrended SNODF)
control_vars = controls  # Control variables defined earlier

# Keep only necessary columns and handle missing values
keep_cols = depend_var + [core_var] + control_vars + ['Stkcd', 'Year', 'Industry']
data_clean = data_clean[keep_cols].fillna(0)
data_clean


# %%
# Save the cleaned data for future use
data_clean.to_pickle('2.0 + resilience + industry + detrended + winsorize_准备回归的数据.pkl', protocol=4)

# %%
# Load the cleaned data
data_clean = pd.read_pickle('2.0 + resilience + industry + detrended + winsorize_准备回归的数据.pkl')

# ===================================================
# 2. Set Up Panel Data Structure
# ===================================================
# Set multi-index for panel data (firm-year structure)
data_panel = data_clean.set_index(['Stkcd', 'Year'])

# ===================================================
# 3. Run Panel Regressions
# ===================================================
regression_results = {}

# Loop through each dependent variable
for dv in depend_var:
    print(f"\nEstimating models for dependent variable: {dv}")
    
    # Model 1: Core variable only + two-way fixed effects
    exog1 = sm.add_constant(data_panel[core_var])
    model1 = PanelOLS(data_panel[dv], exog1, 
                      entity_effects=True,    # Firm fixed effects
                      time_effects=True,      # Year fixed effects
                      drop_absorbed=True)     # Drop absorbed variables
    res1 = model1.fit(cov_type='clustered', cluster_entity=True)  # Cluster standard errors by firm
    regression_results[f'{dv}_m1'] = res1
    print(f"  Model 1 completed")
    
    # Model 2: Core variable + controls + two-way fixed effects
    exog2 = sm.add_constant(data_panel[[core_var] + control_vars])
    model2 = PanelOLS(data_panel[dv], exog2, 
                      entity_effects=True, 
                      time_effects=True, 
                      drop_absorbed=True)
    res2 = model2.fit(cov_type='clustered', cluster_entity=True)
    regression_results[f'{dv}_m2'] = res2
    print(f"  Model 2 completed")

# ===================================================
# 4. Construct Results Table
# ===================================================
def significance_stars(p):
    """
    Return significance stars based on p-value
    """
    if p < 0.01:
        return "***"
    elif p < 0.05:
        return "**"
    elif p < 0.1:
        return "*"
    else:
        return ""

# Set up table structure
columns = []
for dv in depend_var:
    columns.extend([f"{dv} (1)", f"{dv} (2)"])  # (1) for Model 1, (2) for Model 2

# Row names (variables + statistics)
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
# 5. Fill in Results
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
                    
                    # Coefficient row
                    result_table.loc[var, col_name] = f"{coef:.4f}{star}"
                    # Standard error row (next row)
                    result_table.iloc[rows.index(var) + 1, col_idx] = f"({se:.4f})"
            
            # Fill statistics
            result_table.loc["Firm FE", col_name] = "Yes"
            result_table.loc["Year FE", col_name] = "Yes"
            result_table.loc["Observations", col_name] = f"{int(res.nobs):,}"
            
            if hasattr(res, 'f_statistic') and res.f_statistic is not None:
                result_table.loc["F-statistic", col_name] = f"{res.f_statistic.stat:.2f}"
            
            result_table.loc["Adj. R²", col_name] = f"{res.rsquared:.4f}"
        
        col_idx += 1

# ===================================================
# 6. Display Results
# ===================================================
# Replace variable names for better display
display_names = {
    'S-NODF': 'SNODF',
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

print("\n=== Panel Regression Results: SNODF on Supply Chain Resilience ===")
result_table

# Export results to Excel
result_table.to_excel("output_dir/Main Tests.xlsx")

# %%
# Display the final results table
result_table