# %%
# Import necessary libraries
import igraph as ig                 # For graph theory and network analysis
import pandas as pd                 # For data manipulation and analysis
import numpy as np                  # For numerical operations
from tqdm import tqdm               # For displaying progress bars
import matplotlib.pyplot as plt     # For plotting and visualization
import seaborn as sns               # For advanced statistical visualizations
from scipy import stats             # For statistical tests
import os                           # For interacting with the operating system (e.g., creating directories)

# %%
def load_and_prepare_data(year, tier_level):
    """
    Loads graph data and company information for a specific year.
    It identifies listed firms based on a predefined list and filters them.

    Args:
        year (int): The year for which to load the data.
        tier_level (str): The supply chain tier level (e.g., '1').

    Returns:
        tuple: A tuple containing the igraph Graph object, a DataFrame of listed firms,
               and a DataFrame of all company information.
    """
    # Load the supply chain network graph for the given year and tier
    g = ig.Graph.Read_Pickle(f'../graph/supply_chain_graph_tier{tier_level}_{year}_筛除同一日期又多个供应商或客户的信息.pkl')
    
    # Load the list of publicly traded (listed) companies for the year
    all_stkcd = pd.read_pickle(f'../会计-垂直和水平复杂度/data/上市公司信息/{year}年所有上市公司名单.pkl')
    # Extract the 6-digit stock code
    all_stkcd['Stkcd_code'] = all_stkcd['Stkcd'].apply(lambda x: x[-6:])
    # Filter for stocks on major Chinese boards (starting with 60, 30, or 00)
    all_stkcd = all_stkcd[all_stkcd['Stkcd_code'].str.startswith(('60', '30', '00'))]
    
    # Filter the list of firms to only include those in our main sample,
    # defined in '被解释变量-2024.xlsx'. This ensures consistency.
    try:
        # Read the file containing the master list of firms for our study
        valid_companies = pd.read_excel('被解释变量-2024.xlsx')
        
        # Identify the column containing the stock codes
        code_column = None
        possible_columns = ['证券代码', 'Stkcd', '股票代码', 'Code', 'code']
        for col in possible_columns:
            if col in valid_companies.columns:
                code_column = col
                break
        if code_column is None:
            # Default to the first column if no standard name is found
            code_column = valid_companies.columns[0]
        
        # Standardize stock codes to a 6-digit string format
        valid_codes = valid_companies[code_column].astype(str).str.strip().str.zfill(6)
        valid_codes_set = set(valid_codes.unique())
        
        # Apply the filter to keep only firms present in our main sample
        all_stkcd = all_stkcd[all_stkcd['Stkcd_code'].isin(valid_codes_set)]
        
    except Exception as e:
        print(f"Error loading the master firm list '被解释变量-2024.xlsx': {e}")
        raise # Stop execution if the file is missing, as it's critical

    # Load a master table containing all company names and their corresponding stock codes
    all_companies = pd.read_pickle('../tables/天眼查所有公司名称_所有年份的1级2级供应商公司数据确认20240707.pkl')
    
    return g, all_stkcd, all_companies

# %%
def remove_duplicate_edges(g):
    """
    Removes duplicate edges from the graph to ensure each supplier-customer
    relationship is represented only once.

    Args:
        g (ig.Graph): The input graph object.
    """
    edges_to_remove = set()
    seen_edges = set()
    
    # Iterate through all edges to find duplicates
    for edge in g.es:
        source, target = edge.source, edge.target
        # A duplicate is an edge between two nodes that has already been seen
        if (source, target) in seen_edges:
            edges_to_remove.add(edge.index)
        else:
            seen_edges.add((source, target))
            
    # Delete all identified duplicate edges in one operation
    if edges_to_remove:
        g.delete_edges(list(edges_to_remove))

# %%
def compute_centrality_metrics(g):
    """
    Calculates various centrality metrics for each node in the graph.

    Args:
        g (ig.Graph): The input graph object.

    Returns:
        pd.DataFrame: A DataFrame containing centrality scores for each company.
    """
    print("Calculating centrality metrics...")
    metrics_df = pd.DataFrame({
        'company_name': g.vs['name'],
        'degree': g.degree(),                      # Total number of connections (in + out)
        'in_degree': g.degree(mode='in'),          # Number of suppliers (incoming links)
        'out_degree': g.degree(mode='out'),        # Number of customers (outgoing links)
        'betweenness': g.betweenness(directed=True), # Role as a bridge in the network
        'closeness_in': g.closeness(mode='in'),      # How close a firm is to its suppliers
        'closeness_out': g.closeness(mode='out'),    # How close a firm is to its customers
    })
    return metrics_df

# %%
def identify_listed_companies(metrics_df, all_stkcd, all_companies):
    """
    Identifies which companies in the network are publicly listed firms.

    Args:
        metrics_df (pd.DataFrame): DataFrame with centrality scores.
        all_stkcd (pd.DataFrame): DataFrame of listed firms in our sample.
        all_companies (pd.DataFrame): Master table linking company names to stock codes.

    Returns:
        pd.DataFrame: The metrics_df with an added 'is_listed' boolean column.
    """
    # Find all company names that correspond to the listed firms in our sample
    listed_company_records = all_companies[all_companies['股票代码'].isin(all_stkcd['Stkcd'])]
    listed_companies_set = set(listed_company_records['天眼查名称'].unique())
    
    # Add a boolean flag to the main DataFrame to mark listed companies
    metrics_df['is_listed'] = metrics_df['company_name'].isin(listed_companies_set)
    return metrics_df

# %%
def compute_yearly_statistics(metrics_df, year):
    """
    Computes summary statistics (mean values) for listed vs. non-listed firms for a single year.

    Args:
        metrics_df (pd.DataFrame): DataFrame containing centrality metrics and 'is_listed' flag.
        year (int): The year being analyzed.

    Returns:
        dict: A dictionary containing the summary statistics for the year.
    """
    # Split the data into two groups: listed and non-listed firms
    listed_df = metrics_df[metrics_df['is_listed']]
    non_listed_df = metrics_df[~metrics_df['is_listed']]
    
    # Define the list of metrics to analyze
    metrics = ['degree', 'in_degree', 'out_degree', 'betweenness', 
               'closeness_in', 'closeness_out']
    
    # Initialize a dictionary to store the results
    results = {
        'year': year,
        'listed_count': len(listed_df),
        'non_listed_count': len(non_listed_df),
        'total_count': len(metrics_df)
    }
    
    # Calculate the mean for each metric for both groups
    for metric in metrics:
        results[f'{metric}_listed_mean'] = listed_df[metric].mean()
        results[f'{metric}_non_listed_mean'] = non_listed_df[metric].mean()
    
    return results

# %%
def generate_final_summary_table(all_results):
    """
    Aggregates yearly results into a final summary table that compares the average
    centrality of listed vs. non-listed firms across the entire sample period.

    Args:
        all_results (list): A list of dictionaries, where each dictionary
                            contains the statistics for one year.
    """
    # Convert the list of yearly results into a DataFrame
    df = pd.DataFrame(all_results)
    
    # Define the list of metrics to summarize
    metrics = ['degree', 'in_degree', 'out_degree', 'betweenness', 
               'closeness_in', 'closeness_out']
    
    summary_data = []

    for metric in metrics:
        # Calculate the average of the yearly means across the entire period
        avg_listed = df[f'{metric}_listed_mean'].mean()
        avg_non_listed = df[f'{metric}_non_listed_mean'].mean()
        
        # Calculate the average percentage difference to highlight the magnitude of the gap
        if avg_non_listed > 0:
            avg_diff_pct = (avg_listed - avg_non_listed) / avg_non_listed * 100
        else:
            # Handle cases where the non-listed average is zero to avoid division errors
            avg_diff_pct = np.inf 

        summary_data.append({
            'Centrality Metric': metric.replace('_', ' ').title(),
            'Avg. Listed Firm': f"{avg_listed:.4f}",
            'Avg. Non-Listed Firm': f"{avg_non_listed:.4f}",
            'Comparison (Listed vs Non-Listed)': f"{avg_diff_pct:+.1f}%"
        })
        
    summary_df = pd.DataFrame(summary_data)
    
    # --- Prepare for saving the output ---
    output_dir = 'result/yearly_comparison'
    output_path = os.path.join(output_dir, 'Network Importance Comparison.xlsx')
    
    # Ensure the output directory exists before saving
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"Created directory: {output_dir}")
        
    # Print the final summary table to the console and save it to an Excel file
    print("\n" + "="*80)
    print("Final Summary: Average Centrality Comparison (2002-2022)")
    print("="*80)
    print("This table highlights the structural importance of listed firms in the network.\n")
    print(summary_df.to_markdown(index=False)) # Use markdown for clean console output
    summary_df.to_excel(output_path, index=False)
    print(f"\nSummary table successfully saved to {output_path}")

# %%
def main():
    """
    Main function to execute the entire analysis workflow.
    It iterates through the specified years, processes the data for each year,
    and generates a final summary report.
    """
    # Define the time period for the analysis
    years = list(range(2002, 2023))
    tier_level = '1'  # Focus on Tier 1 supplier-customer relationships
    
    all_results = []
    
    # Loop through each year to perform the analysis
    for year in years:
        try:
            print(f"\nProcessing {year} data...")
            # Step 1: Load and prepare data
            g, all_stkcd, all_companies = load_and_prepare_data(year, tier_level)
            
            # Step 2: Clean the graph data
            remove_duplicate_edges(g)
            
            # Step 3: Calculate centrality metrics
            metrics_df = compute_centrality_metrics(g)
            
            # Step 4: Identify which firms are listed
            metrics_df = identify_listed_companies(metrics_df, all_stkcd, all_companies)
            
            # Step 5: Compute this year's summary statistics
            yearly_stats = compute_yearly_statistics(metrics_df, year)
            all_results.append(yearly_stats)
            
            print(f"{year}: Found {yearly_stats['listed_count']} listed and {yearly_stats['non_listed_count']} non-listed firms.")
            
        except Exception as e:
            # Skip any year that fails to process (e.g., due to missing data files)
            print(f"Could not process year {year}. Skipping. Reason: {e}")
            continue
    
    # After processing all years, generate the final summary table
    if all_results:
        generate_final_summary_table(all_results)
    else:
        print("No data was processed, could not generate summary table.")

# %%
if __name__ == '__main__':
    # This block ensures that the main function runs only when the script is executed directly
    main()