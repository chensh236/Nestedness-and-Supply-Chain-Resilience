# Import necessary libraries
import pandas as pd
import statsmodels.api as sm

# --- 1. Data Loading and Initial Preparation ---

# Load the primary nestedness data from the supplier dataset
rs_data = pd.read_excel('nestedness_supplier.xlsx')
# Ensure 'year' column is integer type and rename to 'Year' for consistency
rs_data['Year'] = rs_data['year'].astype(int)
# Extract the 6-digit numeric stock code and name it 'Stkcd'
rs_data['Stkcd'] = rs_data['stock_code'].str[2:]
# Drop rows where the key variable 'S-NODF' is missing
rs_data.dropna(subset=['S-NODF'], inplace=True)

# Load pre-compiled control variables from a pickle file
control_variables = pd.read_pickle('All_Control_Variables_Remove_Finance_No_STPT.pkl')

# Load aggregation dependence data
dependence_data = pd.read_excel('aggregation_dependence.xlsx')
# Standardize 'Stkcd' to a 6-digit string and 'Year' to integer for merging
dependence_data['Stkcd'] = dependence_data['Stkcd'].astype(str).str.zfill(6)
dependence_data['Year'] = dependence_data['Year'].astype(int)

# Load an additional recovery variable ('Recov21') from a separate file
original_data = pd.read_excel('1.0 + resilience.xlsx')
# Standardize key columns for merging
original_data['Stkcd'] = original_data['Stkcd'].astype(str).str.zfill(6)
original_data['Year'] = original_data['year'].astype(int)
# Select only the required columns and drop any rows with missing values
original_data = original_data[['Stkcd', 'Year', 'Recov21']].dropna()


# --- 2. Merging Datasets ---

# Merge the datasets, using the dependence data as the base table.
# A left merge keeps all rows from the `dependence_data`.
merged_data = pd.merge(dependence_data, rs_data, on=['Stkcd', 'Year'], how='left')

# Merge the result with the control variables
merged_data = pd.merge(merged_data, control_variables, on=['Stkcd', 'Year'], how='left')

# Drop any rows where 'S-NODF' is still missing after the merges
merged_data.dropna(subset=['S-NODF'], inplace=True)

# Finally, merge the 'Recov21' variable into the main dataset
merged_data = pd.merge(merged_data, original_data, on=['Stkcd', 'Year'], how='left')

# Save the fully merged dataset to a pickle file for efficient future loading
merged_data.to_pickle('1.0 + resilience + industry_20250801.pkl', protocol=4)


# --- 3. Detrending Analysis ---

# Load the merged data for the detrending process
resilience_data = pd.read_pickle('1.0 + resilience + industry_20250801.pkl')

# Define the list of nestedness metrics to be detrended
metrics = ['NODF', 'row-NODF', 'column-NODF', 'S-NODF', 'row-S-NODF', 'column-S-NODF', 'JDM-NODF', 'row-JDM-NODF', 'column-JDM-NODF']

def detrend(data, metrics_to_detrend):
    """
    Detrends specified time-series variables by regressing them on a time trend (Year).
    The residuals of the regression are used as the new, detrended variables.

    Args:
        data (pd.DataFrame): The input DataFrame containing the variables and a 'Year' column.
        metrics_to_detrend (list): A list of column names to be detrended.

    Returns:
        pd.DataFrame: The DataFrame with new columns containing the detrended residuals.
    """
    detrended_df = data.copy()
    for metric in metrics_to_detrend:
        # Prepare the regression variables: y is the metric, X is the time trend ('Year')
        y = detrended_df[metric]
        X = sm.add_constant(detrended_df['Year'])  # Add a constant for the intercept
        
        # Fit an Ordinary Least Squares (OLS) model
        model = sm.OLS(y, X).fit()
        
        # The residuals of the model are the detrended values
        detrended_df[f'{metric}_残差'] = model.resid
        
    return detrended_df

# Apply the detrending function to the dataset
detrended_data = detrend(resilience_data, metrics)

# Save the final, detrended dataset to a pickle file
detrended_data.to_pickle('1.0 + resilience + industry + detrended.pkl', protocol=4)

# Optionally, load the final data back for inspection
detrended_data = pd.read_pickle('1.0 + resilience + industry + detrended.pkl')