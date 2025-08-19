#!/usr/bin/env python3
"""
Annual Supply Chain Network Graph Builder

Purpose:
This script constructs annual supply chain network graphs using the igraph library.
It processes tier 1 and tier 2 supply chain relationship data, cleans it,
and then builds a directed graph for each year, saving the final graph object
as a pickle file for further analysis.

Processing Pipeline:
1.  Load annual tier 1 and tier 2 supply chain data from JSONL files.
2.  Load a master company information lookup table from a pickle file.
3.  Perform a data quality filter: Records where a company is linked to 3 or more
    partners (suppliers/customers) on a single announcement date are removed.
    This is a crucial step to filter out noise from "supplier/customer candidate lists"
    which do not represent actual, confirmed business relationships.
4.  Define helper functions to look up company attributes and construct the graph.
5.  For each year, build a directed igraph.Graph object where nodes are companies
    and edges represent supply chain relationships.
6.  Node attributes (ID, capital, province, etc.) are populated from the master table.
7.  Edge attributes (data source, amount, ratio, date) are populated from the relationship data.
8.  Utilize multiprocessing to process the data for multiple years in parallel,
    significantly speeding up the entire workflow.
"""

import igraph as ig
import pandas as pd
from tqdm import tqdm
import numpy as np
import json
import os
from multiprocessing import Pool

# Create the output directory for graph files if it doesn't exist.
graph_dir = 'graph'
if not os.path.exists(graph_dir):
    os.makedirs(graph_dir)

def process_year(year):
    """
    Processes the supply chain data for a single year and generates a graph.
    
    Args:
        year (int): The year to process.
    """
    # --- 1. Data Loading ---
    # Load Tier 1 supply chain data for the given year from a JSONL file.
    data_t1 = []
    with open(f'tables/一级供应链_{year}.jsonl', 'r', encoding='utf-8') as f:
        for line in f:
            data_t1.append(json.loads(line))
    sc_t1 = pd.DataFrame(data_t1)

    # Load the master company information lookup table.
    all_companies = pd.read_pickle('tables/天眼查所有公司名称_2022_1级所有来源名称.pkl')

    # Load Tier 2 supply chain data for the given year.
    data_t2 = []
    with open(f'tables/二级供应链_{year}.jsonl', 'r', encoding='utf-8') as f:
        for line in f:
            data_t2.append(json.loads(line))
    sc_t2 = pd.DataFrame(data_t2)
    
    print(f'Processing year: {year}')
    
    def filter_candidate_lists(df):
        """
        Filters out records that likely represent candidate lists rather than actual relationships.
        
        This function identifies and removes all records from a specific announcement date
        where any company (either as supplier or client) has 3 or more partners.
        Such cases typically indicate supplier/customer candidate lists rather than
        confirmed business relationships.
        
        Args:
            df: DataFrame with columns 'announcement_date', 'supplier_name', 'client_name'
        
        Returns:
            DataFrame with candidate list records removed
        """
        # Calculate partner counts for suppliers (how many clients each supplier has on each date)
        supplier_counts = df.groupby(['announcement_date', 'supplier_name'])['client_name'].transform('count')
        
        # Calculate partner counts for clients (how many suppliers each client has on each date)
        client_counts = df.groupby(['announcement_date', 'client_name'])['supplier_name'].transform('count')
        
        # Identify announcement dates that contain potential candidate lists
        # A date is flagged if ANY company has 3 or more partners on that date
        dates_with_candidates = df.loc[(supplier_counts >= 3) | (client_counts >= 3), 'announcement_date'].unique()
        
        # Filter out ALL records from flagged announcement dates
        df_filtered = df[~df['announcement_date'].isin(dates_with_candidates)]
        
        # Add diagnostic information
        records_removed = len(df) - len(df_filtered)
        dates_removed = len(dates_with_candidates)
        print(f"Year {year}: Removed {records_removed} records from {dates_removed} announcement dates")
        
        return df_filtered

    # Apply the filtering to both tier 1 and tier 2 data
    sc_t1 = filter_candidate_lists(sc_t1)
    sc_t2 = filter_candidate_lists(sc_t2)

    # --- 3. Helper Functions ---
    def get_company_info(company_name, all_companies_df):
        """Looks up a company's attributes from the master company DataFrame."""
        company_info = all_companies_df[all_companies_df['原始公司名称'] == company_name]
        if not company_info.empty:
            # If found, return a dictionary with its details.
            company_info = company_info.iloc[0]
            return {
                'name': company_info['天眼查名称'] if pd.notna(company_info['天眼查名称']) else company_name,
                'id': company_info['天眼查ID'],
                'capital': company_info['天眼查注册资本'],
                'province': company_info['天眼查省份'],
                'stock_code': company_info['股票代码'],
                'stock_short_name': company_info['股票简称']
            }
        else:
            # If not found, return a dictionary with null values.
            return {'name': company_name, 'id': None, 'capital': None, 'province': None, 'stock_code': None, 'stock_short_name': None}

    def create_graph(sc_data, all_companies_df):
        """Builds an igraph.Graph object from supply chain relationship data."""
        g = ig.Graph(directed=True)
        nodes = set()  # Use a set for efficient lookup of existing nodes.
        
        # Iterate over each supply chain relationship to build the graph.
        for _, row in tqdm(sc_data.iterrows(), total=sc_data.shape[0], desc=f"Building graph for {year}"):
            supplier_name = row['supplier_name']
            client_name = row['client_name']

            # Get detailed info for both supplier and client.
            supplier_info = get_company_info(supplier_name, all_companies_df)
            client_info = get_company_info(client_name, all_companies_df)
            
            # Add supplier node with its attributes if it's not already in the graph.
            if supplier_info['name'] not in nodes:
                g.add_vertex(name=supplier_info['name'], **supplier_info)
                nodes.add(supplier_info['name'])
            
            # Add client node with its attributes if it's not already in the graph.
            if client_info['name'] not in nodes:
                g.add_vertex(name=client_info['name'], **client_info)
                nodes.add(client_info['name'])
            
            # Add a directed edge from supplier to client with relationship attributes.
            # The original edge deduplication logic is commented out to add all relationships.
            g.add_edge(
                supplier_info['name'], 
                client_info['name'], 
                data_source=row['data_source'], 
                amt=row['amt'], 
                ratio=row['ratio'], 
                announcement_date=row['announcement_date']
            )
        return g

    # --- 4. Graph Creation and Saving ---

    # Create the graph using only Tier 1 data.
    g = create_graph(sc_t1, all_companies)
    # Save the resulting graph object to a pickle file.
    output_filename = f'graph/supply_chain_graph_tier1_{year}_filtered_candidates.pkl'
    g.write_pickle(output_filename)
    


# --- 5. Parallel Processing ---
# Use a Pool of worker processes to run the 'process_year' function for all specified
# years in parallel. This dramatically reduces total execution time.
if __name__ == '__main__':
    with Pool() as pool:
        years = list(range(2001, 2023))
        pool.map(process_year, years)