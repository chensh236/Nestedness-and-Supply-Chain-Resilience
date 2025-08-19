# %%
import pandas as pd
import numpy as np
from linearmodels.panel import PanelOLS
import statsmodels.api as sm
from scipy import stats

# %%
# Load the preprocessed data for regression analysis
data_clean = pd.read_pickle('2.0 + resilience + industry + detrended + winsorize_准备回归的数据.pkl')

# Define variable groups for analysis
core_var = 'S-NODF_残差'  # Core independent variable: S-NODF residuals
control_vars = ["Size", "Lev", "Tangibleness", "SOE", "BoardSize", "HHI_A", "MIndex"]  # Control variables
depend_var = ["Resis1", "Resis2", "Recov1", "Recov2"]  # Dependent variables for resilience measures

# %%
# Sort data by firm and year for panel structure
data_clean = data_clean.sort_values(['Stkcd', 'Year'])

# Create grouping variables for subgroup analysis
# 1. SOE grouping (already exists in the data)
# 2. Size grouping based on annual median firm size
data_clean['Size_median'] = data_clean.groupby('Year')['Size'].transform('median')
data_clean['HighSize'] = (data_clean['Size'] >= data_clean['Size_median']).astype(int)

# %%
# ===================================================
# Subgroup Analysis Function
# ===================================================

def run_subgroup_analysis(data, group_var, group_name):
    """
    Run panel regression analysis for different subgroups
    
    Parameters:
    -----------
    data : DataFrame
        The dataset containing all variables
    group_var : str
        The variable name used for grouping ('SOE' or 'HighSize')
    group_name : str
        The name of the grouping analysis ('SOE' or 'Size')
    
    Returns:
    --------
    results : dict
        Dictionary containing regression results for each subgroup and dependent variable
    """
    
    results = {}
    
    # Define group values and labels based on grouping variable
    if group_var == 'SOE':
        groups = [(1, 'SOE'), (0, 'Non-SOE')]
        # Remove SOE from control variables for SOE subgroup analysis to avoid collinearity
        controls_to_use = [var for var in control_vars if var != 'SOE']
    else:  # HighSize grouping
        groups = [(1, 'High Size'), (0, 'Low Size')]
        controls_to_use = control_vars.copy()
    
    # Analyze each subgroup separately
    for group_val, group_label in groups:
        # Filter data for the specific subgroup
        subgroup_data = data[data[group_var] == group_val].copy()
        
        # Check if there are sufficient observations
        if len(subgroup_data) < 100:  # Skip if too few observations
            print(f"Warning: Too few observations for {group_label} (n={len(subgroup_data)})")
            continue
            
        print(f"\nAnalyzing {group_label} subgroup (n={len(subgroup_data):,})...")
        
        # Set panel structure with firm and year as indices
        subgroup_panel = subgroup_data.set_index(['Stkcd', 'Year'])
        
        results[group_label] = {}
        
        # Run regression for each dependent variable
        for dv in depend_var:
            try:
                # Check if dependent variable has sufficient variation
                if subgroup_panel[dv].std() == 0:
                    print(f"No variation in {dv} for {group_label}")
                    results[group_label][dv] = None
                    continue
                
                # Prepare independent variables with constant term
                exog = sm.add_constant(subgroup_panel[[core_var] + controls_to_use])
                
                # Run panel regression with entity and time fixed effects
                model = PanelOLS(
                    subgroup_panel[dv],
                    exog,
                    entity_effects=True,  # Firm fixed effects
                    time_effects=True,    # Year fixed effects
                    drop_absorbed=True    # Drop absorbed variables
                )
                
                # Fit model with clustered standard errors at entity level
                res = model.fit(cov_type='clustered', cluster_entity=True)
                results[group_label][dv] = res
                print(f"  - {dv}: Successfully estimated")
                
            except Exception as e:
                print(f"  - Error in {dv}: {str(e)}")
                results[group_label][dv] = None
    
    return results

# %%
# Run subgroup analyses for both SOE and Size groupings
print("="*80)
print("Running SOE/Non-SOE Subgroup Analysis")
print("="*80)
soe_results = run_subgroup_analysis(data_clean, 'SOE', 'SOE')

print("\n" + "="*80)
print("Running High/Low Size Subgroup Analysis")
print("="*80)
size_results = run_subgroup_analysis(data_clean, 'HighSize', 'Size')

# %%
# Helper function to add significance stars based on p-values
def get_stars(p):
    """
    Add significance stars based on p-value thresholds
    *** p < 0.01, ** p < 0.05, * p < 0.1
    """
    if p < 0.01:
        return '***'
    elif p < 0.05:
        return '**'
    elif p < 0.1:
        return '*'
    else:
        return ''

# %%
# Create comparison table function
def create_comparison_table(results, group_name):
    """
    Create formatted comparison tables for subgroup analysis results
    
    Parameters:
    -----------
    results : dict
        Dictionary containing regression results for each subgroup
    group_name : str
        Name of the grouping variable ('SOE' or 'Size')
    
    Returns:
    --------
    tables : dict
        Dictionary of formatted tables for each dependent variable
    """
    
    # Define variables to display based on group type
    if group_name == 'SOE':
        # Exclude SOE from variables list for SOE subgroup analysis
        variables = [core_var, 'Size', 'Lev', 'Tangibleness', 'BoardSize', 'HHI_A', 'MIndex', 'const']
    else:
        variables = [core_var] + control_vars + ['const']
    
    # Get group labels from results
    group_labels = list(results.keys())
    
    # Create separate table for each dependent variable
    tables = {}
    
    for dv in depend_var:
        table = pd.DataFrame(index=variables)
        
        # Add columns for each subgroup
        for group_label in group_labels:
            if dv in results[group_label] and results[group_label][dv] is not None:
                res = results[group_label][dv]
                
                col_coef = []  # Coefficient column
                col_se = []    # Standard error column
                
                # Extract coefficient and standard error for each variable
                for var in variables:
                    if var in res.params.index:
                        coef = res.params[var]
                        se = res.std_errors[var]
                        pval = res.pvalues[var]
                        stars = get_stars(pval)
                        col_coef.append(f"{coef:.4f}{stars}")
                        col_se.append(f"({se:.4f})")
                    else:
                        col_coef.append('')
                        col_se.append('')
                
                table[f'{group_label}'] = pd.Series(col_coef, index=variables)
                table[f'{group_label}_SE'] = pd.Series(col_se, index=variables)
            else:
                # Fill with empty values if no results
                table[f'{group_label}'] = ''
                table[f'{group_label}_SE'] = ''
        
        # Add model statistics rows
        stats_rows = pd.DataFrame(index=['Firm FE', 'Year FE', 'Observations', 'F-statistic', 'Adj. R²'])
        
        for group_label in group_labels:
            if dv in results[group_label] and results[group_label][dv] is not None:
                res = results[group_label][dv]
                stats_rows[f'{group_label}'] = [
                    'Yes', 'Yes',  # Fixed effects
                    f"{int(res.nobs):,}",  # Number of observations
                    f"{res.f_statistic.stat:.2f}" if hasattr(res, 'f_statistic') and res.f_statistic is not None else 'N/A',
                    f"{res.rsquared:.4f}"  # Adjusted R-squared
                ]
                stats_rows[f'{group_label}_SE'] = ['', '', '', '', '']
            else:
                stats_rows[f'{group_label}'] = ['N/A', 'N/A', 'N/A', 'N/A', 'N/A']
                stats_rows[f'{group_label}_SE'] = ['', '', '', '', '']
        
        # Combine coefficient table with statistics
        tables[dv] = pd.concat([table, stats_rows])
    
    return tables

# %%
# Create comparison tables for both analyses
soe_tables = create_comparison_table(soe_results, 'SOE')
size_tables = create_comparison_table(size_results, 'Size')

# %%

for dv in depend_var:
    print(f"\nDependent Variable: {dv}")
    print("-"*60)
    display_cols = [col for col in soe_tables[dv].columns if '_SE' not in col]
    print(soe_tables[dv][display_cols])


for dv in depend_var:
    print(f"\nDependent Variable: {dv}")
    print("-"*60)
    display_cols = [col for col in size_tables[dv].columns if '_SE' not in col]
    print(size_tables[dv][display_cols])

# %%
# Export all results to Excel file
with pd.ExcelWriter('output_dir/Subgroup_Analysis_Results.xlsx', engine='openpyxl') as writer:
    # Export SOE analysis results
    for dv in depend_var:
        soe_tables[dv].to_excel(writer, sheet_name=f'SOE_{dv}')
    
    # Export Size analysis results
    for dv in depend_var:
        size_tables[dv].to_excel(writer, sheet_name=f'Size_{dv}')
    
    # Create and export summary statistics by group
    summary_stats = pd.DataFrame()
    
    # SOE group summary statistics
    soe_counts = data_clean['SOE'].value_counts()
    summary_stats.loc['N_obs', 'SOE_SOE'] = soe_counts.get(1, 0)
    summary_stats.loc['N_obs', 'SOE_Non-SOE'] = soe_counts.get(0, 0)
    summary_stats.loc['Percentage', 'SOE_SOE'] = f"{soe_counts.get(1, 0)/len(data_clean)*100:.1f}%"
    summary_stats.loc['Percentage', 'SOE_Non-SOE'] = f"{soe_counts.get(0, 0)/len(data_clean)*100:.1f}%"
    
    # Size group summary statistics
    size_counts = data_clean['HighSize'].value_counts()
    summary_stats.loc['N_obs', 'Size_High Size'] = size_counts.get(1, 0)
    summary_stats.loc['N_obs', 'Size_Low Size'] = size_counts.get(0, 0)
    summary_stats.loc['Percentage', 'Size_High Size'] = f"{size_counts.get(1, 0)/len(data_clean)*100:.1f}%"
    summary_stats.loc['Percentage', 'Size_Low Size'] = f"{size_counts.get(0, 0)/len(data_clean)*100:.1f}%"
    
    summary_stats.to_excel(writer, sheet_name='Summary_Statistics')

print(f"\nResults saved to: output_dir/Subgroup_Analysis_Results.xlsx")

# %%
# Create and display summary of main findings
print("\n" + "="*80)
print("Summary of Key Findings")
print("="*80)

# Display S-NODF coefficients for SOE analysis
print("\nSOE Analysis - SNODF Coefficients:")
for dv in depend_var:
    print(f"\n{dv}:")
    for group in ['SOE', 'Non-SOE']:
        if group in soe_results and dv in soe_results[group] and soe_results[group][dv] is not None:
            res = soe_results[group][dv]
            if core_var in res.params.index:
                coef = res.params[core_var]
                pval = res.pvalues[core_var]
                stars = get_stars(pval)
                print(f"  {group}: {coef:.4f}{stars}")

# Display S-NODF coefficients for Size analysis
print("\nSize Analysis - SNODF Coefficients:")
for dv in depend_var:
    print(f"\n{dv}:")
    for group in ['High Size', 'Low Size']:
        if group in size_results and dv in size_results[group] and size_results[group][dv] is not None:
            res = size_results[group][dv]
            if core_var in res.params.index:
                coef = res.params[core_var]
                pval = res.pvalues[core_var]
                stars = get_stars(pval)
                print(f"  {group}: {coef:.4f}{stars}")