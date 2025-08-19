# %%
# Import necessary libraries
import pandas as pd  # For data manipulation and analysis
import numpy as np   # For numerical operations
from linearmodels.iv import IV2SLS  # For Instrumental Variable (2SLS) regression
from linearmodels.panel import PanelOLS  # For panel data regression models
import statsmodels.api as sm  # For statistical models and tests
from scipy import stats  # For statistical functions

# %%
# Load the pre-processed data from a pickle file
data_clean = pd.read_pickle('2.0 + resilience + industry + detrended + winsorize_准备回归的数据.pkl')

# Define the key variables for the regression analysis
core_var = 'S-NODF_残差'  # The main independent variable (endogenous)
control_vars = ["Size", "Lev", "Tangibleness", "SOE", "BoardSize", "HHI_A", "MIndex"]  # List of control variables
depend_var = ["Resis1", "Resis2", "Recov1", "Recov2"]  # List of dependent variables

# %%
# Sort data by firm ID ('Stkcd') and year ('Year') to ensure correct panel structure
data_clean = data_clean.sort_values(['Stkcd', 'Year'])

# Generate the instrumental variable (IV): PeerSNODF
# This is the leave-one-out average of the core variable for each firm's industry-year group.
# Calculate the number of firms in each industry-year group
cnt = data_clean.groupby(['Year', 'Industry'])[core_var].transform('count')
# Calculate the standard mean of the core variable for each industry-year group
ind_mean = data_clean.groupby(['Year', 'Industry'])[core_var].transform('mean')
# Calculate the leave-one-out mean. If a group has only one firm, the result is NaN.
data_clean['PeerSNODF'] = np.where(
    cnt > 1,
    (ind_mean * cnt - data_clean[core_var]) / (cnt - 1),
    np.nan
)

# Set the DataFrame index to 'Stkcd' and 'Year' to create a panel data structure
# This format is required by the 'linearmodels' library.
data_panel = data_clean.set_index(['Stkcd', 'Year'])


# %%
# ===================================================
# Panel A: Two-Stage Least Squares (2SLS) Results
# ===================================================

def run_2sls_analysis():
    """
    Run a full Two-Stage Least Squares (2SLS) analysis.
    The first stage regresses the endogenous variable on the instrument and controls.
    The second stage regresses the dependent variable on the fitted values from the first stage and controls.
    """
    
    # Initialize a dictionary to store all regression results
    panel_a_results = {}
    
    # --- First Stage Regression ---
    # Goal: Predict the endogenous variable (SNODF) using the instrument (PeerSNODF) and controls.
    print("Running First Stage Regression...")
    
    # Prepare the exogenous variables for the first stage regression, including a constant
    exog_first = sm.add_constant(data_panel[['PeerSNODF'] + control_vars])
    
    # Define the first stage model using PanelOLS with firm and year fixed effects
    first_stage = PanelOLS(
        data_panel[core_var], 
        exog_first,
        entity_effects=True,  # Firm fixed effects
        time_effects=True,    # Year fixed effects
        drop_absorbed=True    # Drop variables collinear with fixed effects
    )
    # Fit the model using clustered standard errors at the firm level
    first_stage_res = first_stage.fit(cov_type='clustered', cluster_entity=True)
    
    # Store the first stage regression results
    panel_a_results['first_stage'] = first_stage_res
    
    # Get the predicted (fitted) values of the endogenous variable from the first stage
    fitted_snodf = first_stage_res.fitted_values
    # Add these fitted values as a new column to the panel data
    data_panel['fitted_SNODF'] = fitted_snodf
    
    # --- Second Stage Regressions ---
    # Goal: Use the predicted endogenous variable to estimate its effect on each dependent variable.
    for i, dv in enumerate(depend_var, 2):
        print(f"Running Second Stage for {dv}...")
        
        # Prepare exogenous variables for the second stage, using the *fitted* endogenous variable
        exog_second = sm.add_constant(data_panel[['fitted_SNODF'] + control_vars])
        
        second_stage = PanelOLS(
            data_panel[dv],
            exog_second,
            entity_effects=True,
            time_effects=True,
            drop_absorbed=True
        )
        # Fit the second stage model with clustered standard errors
        second_stage_res = second_stage.fit(cov_type='clustered', cluster_entity=True)
        
        # Store the results for the current dependent variable
        panel_a_results[dv] = second_stage_res
    
    # Return the dictionary containing all results
    return panel_a_results

# %%
# Execute the 2SLS analysis function and store the results
panel_a_results = run_2sls_analysis()

# %%
# Create Panel A result table
def create_panel_a_table(results):
    """
    Format the 2SLS regression results into a presentation-ready DataFrame.
    """
    
    # Define the order of variables in the output table
    variables = ['PeerSNODF', 'SNODF', 'Size', 'Lev', 'Tangibleness', 'SOE', 'BoardSize', 'HHI_A', 'MIndex', 'const']

    # Initialize an empty DataFrame with variables as the index
    panel_a = pd.DataFrame(index=variables)
    
    # --- Column (1): First Stage Results ---
    first_stage = results['first_stage']
    col1_coef = []  # To store coefficient strings
    col1_se = []    # To store standard error strings
    
    # Loop through each variable to populate the first stage column
    for var in variables:
        if var == 'SNODF':
            # This variable is the dependent variable in the first stage, so it has no coefficient here
            col1_coef.append('')
            col1_se.append('')
        elif var == 'PeerSNODF' and var in first_stage.params.index:
            # Format coefficient, standard error, and significance stars for the instrument
            coef = first_stage.params[var]
            se = first_stage.std_errors[var]
            pval = first_stage.pvalues[var]
            stars = get_stars(pval)
            col1_coef.append(f"{coef:.4f}{stars}")
            col1_se.append(f"({se:.4f})")
        elif var in first_stage.params.index:
            # Format for control variables
            coef = first_stage.params[var]
            se = first_stage.std_errors[var]
            pval = first_stage.pvalues[var]
            stars = get_stars(pval)
            col1_coef.append(f"{coef:.4f}{stars}")
            col1_se.append(f"({se:.4f})")
        else:
            # Append empty strings for variables not in the model
            col1_coef.append('')
            col1_se.append('')
    
    # Add the formatted coefficients and standard errors to the DataFrame
    panel_a['(1) SNODF'] = pd.Series(col1_coef, index=variables)
    panel_a['(1) SNODF SE'] = pd.Series(col1_se, index=variables)
    
    # --- Columns (2)-(5): Second Stage Results ---
    # Loop through each dependent variable to create a column for each
    for i, dv in enumerate(depend_var, 2):
        col_coef = []
        col_se = []
        
        second_stage = results[dv]
        
        # Loop through each variable to populate the second stage columns
        for var in variables:
            if var == 'PeerSNODF':
                # The instrument does not appear in the second stage
                col_coef.append('')
                col_se.append('')
            elif var == 'SNODF':
                # This is the key coefficient for the instrumented variable 'fitted_SNODF'
                if 'fitted_SNODF' in second_stage.params.index:
                    coef = second_stage.params['fitted_SNODF']
                    se = second_stage.std_errors['fitted_SNODF']
                    pval = second_stage.pvalues['fitted_SNODF']
                    stars = get_stars(pval)
                    col_coef.append(f"{coef:.4f}{stars}")
                    col_se.append(f"({se:.4f})")
                else:
                    col_coef.append('')
                    col_se.append('')
            elif var in second_stage.params.index:
                # Format for control variables
                coef = second_stage.params[var]
                se = second_stage.std_errors[var]
                pval = second_stage.pvalues[var]
                stars = get_stars(pval)
                col_coef.append(f"{coef:.4f}{stars}")
                col_se.append(f"({se:.4f})")
            else:
                col_coef.append('')
                col_se.append('')
        
        # Add the formatted columns for the current dependent variable
        panel_a[f'({i}) {dv}'] = pd.Series(col_coef, index=variables)
        panel_a[f'({i}) {dv} SE'] = pd.Series(col_se, index=variables)
    
    # --- Add summary statistics rows ---
    # Create a DataFrame for statistics like N, R-squared, etc.
    stats_rows = pd.DataFrame({
        '(1) SNODF': ['Yes', 'Yes', f"{int(first_stage.nobs):,}", 
                      f"{first_stage.f_statistic.stat:.2f}", f"{first_stage.rsquared:.4f}"],
        '(1) SNODF SE': ['', '', '', '', '']
    }, index=['Firm FE', 'Year FE', 'Observations', 'F-statistic', 'Adj. R²'])
    
    # Add statistics for each of the second stage regressions
    for i, dv in enumerate(depend_var, 2):
        res = results[dv]
        stats_rows[f'({i}) {dv}'] = ['Yes', 'Yes', f"{int(res.nobs):,}", 
                                      f"{res.f_statistic.stat:.2f}", f"{res.rsquared:.4f}"]
        stats_rows[f'({i}) {dv} SE'] = ['', '', '', '', '']
    
    # Concatenate the main results with the statistics rows
    panel_a = pd.concat([panel_a, stats_rows])
    
    return panel_a


# %%
# ===================================================
# Panel B: Exogeneity Check
# ===================================================

def run_exogeneity_check():
    """
    Run an exogeneity check for the instrumental variable.
    This test checks if the instrument (PeerSNODF) directly correlates with the 
    dependent variables, which it should not for the exclusion restriction to hold.
    """
    
    # Initialize a dictionary to store the results of the check
    panel_b_results = {}
    
    # Loop through each dependent variable
    for i, dv in enumerate(depend_var, 1):
        print(f"Running exogeneity check for {dv}...")
        
        # Regress the dependent variable on the instrument and control variables
        exog = sm.add_constant(data_panel[['PeerSNODF'] + control_vars])
        
        # Define the panel model with firm and year fixed effects
        model = PanelOLS(
            data_panel[dv],
            exog,
            entity_effects=True,
            time_effects=True,
            drop_absorbed=True
        )
        
        # Fit the model and store the results
        res = model.fit(cov_type='clustered', cluster_entity=True)
        panel_b_results[dv] = res
    
    # Return the dictionary of results
    return panel_b_results

# %%
# Run the exogeneity check function and store the results
panel_b_results = run_exogeneity_check()

# %%
# Create Panel B result table
def create_panel_b_table(results):
    """
    Format the exogeneity check regression results into a presentation-ready DataFrame.
    """
    
    # Define the order of variables in the output table
    variables = ['PeerSNODF', 'Size', 'Lev', 'Tangibleness', 'SOE', 'BoardSize', 'HHI_A', 'MIndex', 'const']
    
    # Initialize an empty DataFrame
    panel_b = pd.DataFrame(index=variables)
    
    # Loop through each dependent variable to create a column for each regression
    for i, dv in enumerate(depend_var, 1):
        col_coef = []
        col_se = []
        
        res = results[dv]
        
        # Loop through each variable to format its coefficient and standard error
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
        
        # Add the formatted columns to the DataFrame
        panel_b[f'({i}) {dv}'] = pd.Series(col_coef, index=variables)
        panel_b[f'({i}) {dv} SE'] = pd.Series(col_se, index=variables)
    
    # --- Add summary statistics rows ---
    stats_rows = pd.DataFrame(index=['Firm FE', 'Year FE', 'Observations', 'F-statistic', 'Adj. R²'])
    
    # Add statistics for each regression
    for i, dv in enumerate(depend_var, 1):
        res = results[dv]
        stats_rows[f'({i}) {dv}'] = ['Yes', 'Yes', f"{int(res.nobs):,}", 
                                      f"{res.f_statistic.stat:.2f}", f"{res.rsquared:.4f}"]
        stats_rows[f'({i}) {dv} SE'] = ['', '', '', '', '']
    
    # Concatenate the main results with the statistics rows
    panel_b = pd.concat([panel_b, stats_rows])
    
    return panel_b

# %%
# Helper function to assign significance stars based on p-value
def get_stars(p):
    """Returns significance stars for a given p-value."""
    if p < 0.01:
        return '***'
    elif p < 0.05:
        return '**'
    elif p < 0.1:
        return '*'
    else:
        return ''

# %%
# Calculate the Cragg-Donald Wald F-statistic for the weak instrument test
def calculate_cdw_f_statistic():
    """
    Calculate and interpret the Cragg-Donald Wald F-statistic from the first stage
    to test for weak instruments. A low F-statistic (e.g., < 10) suggests the
    instrument is not strongly correlated with the endogenous variable.
    """
    
    # Get the first stage regression results from the global results dictionary
    first_stage_res = panel_a_results['first_stage']
    
    # The F-statistic on the excluded instrument (PeerSNODF) is the weak instrument test stat.
    
    # Check if the instrument is in the model results
    if 'PeerSNODF' in first_stage_res.params.index:
        # For a single instrument, the F-statistic is the square of the t-statistic.
        coef = first_stage_res.params['PeerSNODF']
        se = first_stage_res.std_errors['PeerSNODF']
        t_stat = coef / se
        cdw_f = t_stat ** 2
        
        # A more direct way is to check for the 'f_statistic_excluded' attribute, if available.
        if hasattr(first_stage_res, 'f_statistic_excluded'):
            cdw_f = first_stage_res.f_statistic_excluded.stat
        
        # Print the results and compare to the critical value
        print(f"\nCragg-Donald Wald F statistic: {cdw_f:.3f}")
        print(f"10% critical value: 16.38")
        
        if cdw_f > 16.38:
            print("Strong instrument (F > 16.38)")
        elif cdw_f > 10:
            print("Moderately strong instrument (10 < F < 16.38)")
        else:
            print("Weak instrument warning (F < 10)")
        
        return cdw_f
    else:
        print("Error: PeerSNODF not found in first stage results")
        return None

# %%
# Generate the final DataFrame tables from the regression results
panel_a_table = create_panel_a_table(panel_a_results)
panel_b_table = create_panel_b_table(panel_b_results)

# %%
# Helper function to format and print tables to the console
def format_table_for_display(table, title):
    """Formats a results table for clean console display."""
    # Select only coefficient columns (omitting SE columns) for a cleaner look
    coef_cols = [col for col in table.columns if 'SE' not in col]
    display_table = table[coef_cols].copy()
    
    # Print a formatted title and the table
    print(f"\n{'='*80}")
    print(f"{title}")
    print(f"{'='*80}")
    print(display_table)
    
    return display_table

# %%
# Display the formatted results in the console
panel_a_display = format_table_for_display(panel_a_table, 
    "Panel A: Two-Stage Least Squares (2SLS) results for network nestedness and resilience")

panel_b_display = format_table_for_display(panel_b_table, 
    "Panel B: Exogeneity check: Regressions of PeerSNODF on resilience measures")

# Calculate and display the weak instrument test statistic
cdw_f = calculate_cdw_f_statistic()

# %%
# Export the final, detailed tables to an Excel file
with pd.ExcelWriter('output_dir/Endogenity_2SLS_Results.xlsx') as writer:
    # Write Panel A results to the first sheet
    panel_a_table.to_excel(writer, sheet_name='Panel A - 2SLS')
    # Write Panel B results to the second sheet
    panel_b_table.to_excel(writer, sheet_name='Panel B - Exogeneity')
    
    # Create and write a summary sheet with the weak instrument test results
    summary = pd.DataFrame({
        'Statistic': ['Cragg-Donald Wald F', '10% CV', 'Strong Instrument?'],
        'Value': [f"{cdw_f:.3f}" if cdw_f else 'N/A', '16.38', 
                  'Yes' if cdw_f and cdw_f > 16.38 else 'No']
    })
    summary.to_excel(writer, sheet_name='Summary', index=False)

# Print a confirmation message indicating the file has been saved
print(f"\nResults saved to: output_dir/Endogenity_2SLS_Results.xlsx")