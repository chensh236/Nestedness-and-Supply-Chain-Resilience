# %%
import pandas as pd
import numpy as np
import os
from datetime import datetime
from linearmodels.panel import PanelOLS
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor
from scipy import stats


# %% [markdown]
# # Data Loading

# %%
# Load the main dataset with resilience measures and industry information
data_x_y = pd.read_pickle('1.0 + resilience + industry + detrended.pkl')

# Define variable lists
basic_info = ['Stkcd', 'Year']  # Stock code and year

independ_var = ["S-NODF_残差"]  # Independent variable: S-NODF residual
controls = ["Size", "Lev", "Tangibleness", "SOE", "BoardSize", "HHI_A", "MIndex"]  # Control variables

data_x_y['Recov1'] = data_x_y['Recov1_A']

depend_var = ["Resis1", "Resis2", "Recov1", "Recov2"]  # Dependent variables
moderate_var = ["Digital"]  # Moderating variable: digitalization

# %%
# Load digitalization data
# 数字化指标.xlsx = Digitalization indicators.xlsx
digital_data = pd.read_excel('Digitalization_csmar.xlsx')
digital_data['统计年度'] = digital_data['统计年度'].astype(int)  # Statistical year
digital_data['证券代码'] = digital_data['证券代码'].astype(str).str.zfill(6)  # Security code
digital_data = digital_data.rename(columns={'统计年度': 'Year', '证券代码': 'Stkcd', '提及数字化次数': 'Digital'})  # Digital mentions count
digital_data = digital_data[['Year', 'Stkcd', 'Digital']]
# Log transformation of digital mentions (adding 1 to avoid log(0))
# The mentioning times of the digitalization is bigger than 0, so we only need to add 1
digital_data['Digital'] = np.log(digital_data['Digital'] + 1)


# %%
# Merge digitalization data with main dataset
data_x_y = pd.merge(data_x_y, digital_data, on=['Stkcd', 'Year'], how='left')

# %%
# Drop missing values in independent variable
data_x_y = data_x_y.dropna(subset=independ_var)

# Filter data for years 2002-2022
data_x_y['Year'] = data_x_y['Year'].astype(int)
data_x_y = data_x_y[(data_x_y['Year'] >= 2002) & (data_x_y['Year'] <= 2022)]

# %% [markdown]
# # Data Processing
data_x_y = data_x_y.fillna(0)

# %%
import pandas as pd
import numpy as np
from linearmodels.panel import PanelOLS
import statsmodels.api as sm

# ===================================================
# 1. Data Preparation
# ===================================================
# Create a clean copy of the data
data_clean = data_x_y.copy()

# Define variables
depend_var = ['Resis1', 'Resis2', 'Recov1', 'Recov2']  # Dependent variables
core_var = 'S-NODF_残差'  # Core independent variable
control_vars = controls
moderate_var = 'Digital'  # Moderating variable: digitalization
interaction_var = 'SNODF_x_Digital'  # Interaction term


# Keep necessary columns
keep_cols = depend_var + [core_var, moderate_var] + control_vars + ['Stkcd', 'Year', 'Industry']
data_clean = data_clean[keep_cols].fillna(0)

# %%

# ===================================================
# 2. Winsorization (1% and 99% percentiles)
# ===================================================
def winsorize(s, p_low=1, p_hi=99):
    lo, hi = np.nanpercentile(s, [p_low, p_hi])
    return np.clip(s, lo, hi)

# Apply winsorization to all continuous variables
for col in [core_var, moderate_var] + control_vars + depend_var:
    if col in data_clean.columns:
        data_clean[col] = winsorize(data_clean[col])

# %%
# Create interaction term
# %%
# Normalize independent variable to [0,1] range
data_clean[independ_var] = (data_clean[independ_var] - data_clean[independ_var].min()) / (data_clean[independ_var].max() - data_clean[independ_var].min())
data_clean['SNODF_x_Digital'] = data_clean['S-NODF_残差'] * data_clean['Digital']

# ===================================================
# 3. Set up panel data structure
# ===================================================
data_panel = data_clean.set_index(['Stkcd', 'Year'])

# ===================================================
# 4. Define models and run regressions (only full models with interaction)
# ===================================================
regression_results = {}

# Run regressions for each dependent variable
for dv in depend_var:
    print(f"\nEstimating for dependent variable: {dv}")
    
    # Full model only: Core variable + moderating variable + interaction term + controls
    exog = sm.add_constant(data_panel[[core_var, moderate_var, interaction_var] + control_vars])
    model = PanelOLS(data_panel[dv], exog,
                     entity_effects=True, time_effects=True, drop_absorbed=True)
    res = model.fit(cov_type='clustered', cluster_entity=True)
    regression_results[dv] = res
    print(f"  {dv} full model completed")

# ===================================================
# 5. Construct results table
# ===================================================
def significance_stars(p):
    if p < 0.01:
        return "***"
    elif p < 0.05:
        return "**"
    elif p < 0.1:
        return "*"
    else:
        return ""

# Construct table structure - 4 columns (one per dependent variable)
columns = [f"{dv}" for dv in depend_var]

# Row names (variables + statistics)
all_vars = [core_var, moderate_var, interaction_var] + control_vars + ["const"]
rows = []
for var in all_vars:
    rows.append(var)
    rows.append("")  # For standard errors

# Add rows for model statistics
rows.extend(["", "Firm FE", "Year FE", "Observations", "F-statistic", "Adj. R²"])

# Initialize results table
result_table = pd.DataFrame(index=rows, columns=columns)

# ===================================================
# 6. Fill in results
# ===================================================
for col_idx, dv in enumerate(depend_var):
    if dv in regression_results:
        res = regression_results[dv]
        
        # Fill coefficients and standard errors
        for var in all_vars:
            if var in res.params.index:
                coef = res.params[var]
                se = res.std_errors[var]
                p_val = res.pvalues[var]
                star = significance_stars(p_val)
                
                # Coefficient row
                result_table.loc[var, dv] = f"{coef:.4f}{star}"
                # Standard error row
                result_table.iloc[rows.index(var) + 1, col_idx] = f"({se:.4f})"
        
        # Fill model statistics
        result_table.loc["Firm FE", dv] = "Yes"
        result_table.loc["Year FE", dv] = "Yes"
        result_table.loc["Observations", dv] = f"{int(res.nobs):,}"
        
        if hasattr(res, 'f_statistic') and res.f_statistic is not None:
            result_table.loc["F-statistic", dv] = f"{res.f_statistic.stat:.2f}"
        
        result_table.loc["Adj. R²", dv] = f"{res.rsquared:.4f}"

# ===================================================
# 7. Display results
# ===================================================
# Replace row names for better display
display_names = {
    'S-NODF_残差': 'SNODF',
    'Digital': 'Digital', 
    'SNODF_x_Digital': 'SNODF × Digital',
    'const': 'Constant'
}

# Update index display names
new_index = []
for idx in result_table.index:
    if idx in display_names:
        new_index.append(display_names[idx])
    else:
        new_index.append(idx)
result_table.index = new_index

print("\n=== Panel Regression Results: SNODF on Supply Chain Resilience with Digitalization Moderation ===")
# Save results
result_table.to_excel("output_dir/Moderation-Digitalization.xlsx")
result_table