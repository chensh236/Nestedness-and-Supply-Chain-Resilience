#!/usr/bin/env python3
"""
TianYanCha Data Collection and Supply Chain Query Tool

This module handles the collection of company information and supply chain data:
1. Filters listed companies from TinySoft data
2. Queries TianYanCha API for company details
3. Retrieves supply chain relationships (suppliers and customers)
4. Stores data for further analysis

Data Flow:
- Input: Stock basic information from TinySoft
- Process: Query TianYanCha for company details and relationships
- Output: Pickle files with complete supply chain data
"""

# %%
# Import required libraries
import pandas as pd
import os
import requests
from tqdm import tqdm
import numpy as np
import re
import time
import logging
from typing import Dict, Optional, List, Any

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Set target year for analysis
target_year = 2022

# Data directories
cnrds_dir = 'data/cnrds/'

# %%
# Load and filter stock information for target year
"""
Load stock data from TinySoft and filter for companies listed in 2022
"""

# Load 2022 stock information
stock_info = pd.read_excel('data/tinysoft/股票基本信息_2022.xls')

logger.info(f"Loaded {len(stock_info)} stocks for year {target_year}")

# %%
# Display loaded stock information
print(f"Stock information shape: {stock_info.shape}")
print(stock_info.head())

# %%
# Filter out NEEQ (New Third Board) stocks
"""
Remove NEEQ stocks as they have different disclosure requirements
and data availability compared to main board stocks
"""

stock_info_filter = stock_info.loc[~stock_info['股票代码'].str.contains('NE')]

logger.info(f"Filtered to {len(stock_info_filter)} stocks after removing NEEQ")

# %%
# Display filtered results
print(f"Filtered stock information shape: {stock_info_filter.shape}")

# %% [markdown]
# # Process Non-2022 Listed Companies
# 
# For companies not listed in 2022, we still need to query their IDs
# to retrieve historical supplier information

# %%
# Identify companies not listed in 2022
"""
Find companies that exist in the full stock list but were not
listed in 2022, as they may still have relevant supply chain data
"""

# Load complete stock list
df_all_stocks = pd.read_excel('data/股票基本信息.XLS')

# Remove NEEQ stocks
df_all_stocks = df_all_stocks.loc[~df_all_stocks['股票代码'].str.contains('NE')]

# Find stocks not in 2022 list
df_not_2022 = df_all_stocks.loc[
    ~df_all_stocks['股票代码'].isin(stock_info_filter['股票代码'].values)
]

logger.info(f"Found {len(df_not_2022)} companies not listed in 2022")

# %%
# Save filtered datasets
"""
Save processed datasets for future reference and analysis
"""

# Save 2022 listed companies (Shanghai and Shenzhen only)
stock_info_filter.to_excel('data/tinysoft/股票基本信息_2022_沪深.xlsx', index=False)

# %%
# Save non-2022 companies
df_not_2022.to_excel('data/tinysoft/股票基本信息_不在2022_沪深.xlsx', index=False)

# %%
# TianYanCha API configuration
"""
Note: API key should be stored in environment variables or config file
Never commit actual API keys to version control
"""

# %%
# Define TianYanCha search function
def search_company(company_name: str, api_key: str = "[REDACTED_API_KEY]") -> Optional[pd.DataFrame]:
    """
    Search for company information using TianYanCha API
    
    Args:
        company_name: Company name or stock code to search
        api_key: TianYanCha API key (should be loaded from environment)
        
    Returns:
        DataFrame with company information or None if not found
        
    Raises:
        requests.RequestException: If API request fails
    """
    # API configuration
    base_url = "[REDACTED_TIANYANCHA_API]"
    headers = {"Authorization": api_key}
    
    params = {
        "word": company_name,
        "pageSize": 1,
        "pageNum": 1
    }
    
    try:
        # Make API request
        response = requests.get(base_url, headers=headers, params=params, timeout=30)
        response.raise_for_status()
        
        # Parse response
        data = response.json()
        
        # Extract results if available
        if "result" in data and "items" in data["result"]:
            return pd.DataFrame(data["result"]["items"])
        else:
            logger.warning(f"No results found for: {company_name}")
            return None
            
    except requests.RequestException as e:
        logger.error(f"API request failed for {company_name}: {e}")
        return None

# %%
# Test API with example query
"""
Test the search function with a sample stock code
"""
test_result = search_company('600462')
if test_result is not None:
    print("API test successful")
    print(test_result.head())

# %%
# Process companies and retrieve TianYanCha information
"""
Iterate through filtered companies and query TianYanCha for each
Save results incrementally to avoid data loss
"""

# Check if we have cached results
cache_file = '搜索结果缓存.xlsx'
if os.path.exists(cache_file):
    stock_info_filter = pd.read_excel(cache_file)
    logger.info("Loaded cached search results")

# Process each company
for idx, company in tqdm(stock_info_filter.iterrows(), total=len(stock_info_filter)):
    # Skip if already processed
    if isinstance(stock_info_filter.loc[idx, '天眼查注册资本'], str):
        continue
    
    # Search by company name
    company_name = company['公司中文全称']
    search_result = search_company(company_name)
    
    if search_result is None or search_result.empty:
        continue
    
    # Extract and store company information
    company_info = search_result.iloc[0]
    
    # Map TianYanCha fields to our schema
    field_mapping = {
        'regCapital': '天眼查注册资本',
        'companyType': '天眼查公司类型',
        'matchType': '天眼查匹配类型',
        'type': '天眼查类型',
        'legalPersonName': '天眼查法人',
        'regNumber': '天眼查注册号',
        'creditCode': '天眼查信用代码',
        'name': '天眼查名称',
        'id': '天眼查ID',
        'orgNumber': '天眼查组织号',
        'base': '天眼查省份'
    }
    
    # Update dataframe with retrieved information
    for api_field, df_field in field_mapping.items():
        stock_info_filter.loc[idx, df_field] = company_info.get(api_field)
    
    # Save progress incrementally
    if idx % 10 == 0:
        stock_info_filter.to_excel(cache_file, index=False)
        
    # Rate limiting
    time.sleep(0.5)

# Save final results
stock_info_filter.to_excel(cache_file, index=False)
logger.info("Company information collection completed")

# %%
# Display updated dataframe
print("Updated stock information with TianYanCha data:")
print(stock_info_filter.head())

# %%
# Test search with specific company name
"""
Example: Search for a bank to test name-based search
"""
test_bank = search_company('上海浦东发展银行股份有限公司')
if test_bank is not None:
    print("Bank search successful")
    print(test_bank[['name', 'companyType', 'regCapital']])

# %% [markdown]
# # Supply Chain Data Collection
# 
# Query and store supply chain relationships for each company

# %%
# Load TianYanCha search results
"""
Load the completed search results with TianYanCha IDs
"""
stock_info_filter = pd.read_excel('data/tianyancha/天眼查搜索结果.xlsx')

# %% [markdown]
# # All data verified - proceed with supply chain queries

# %%
# Display data structure for supply chain collection
print("Ready to collect supply chain data")
print(stock_info_filter.head())

# %%
# Create directory for supply chain data
"""
Set up directory structure for storing supply chain data
Each company's data will be saved as a separate pickle file
"""

supply_chain_data_dir = 'data/tianyancha/supply_chain_data/tmp'
if not os.path.exists(supply_chain_data_dir):
    os.makedirs(supply_chain_data_dir)
    logger.info(f"Created directory: {supply_chain_data_dir}")

# %%
# Define supply chain data retrieval function
def get_company_supply_chain(gid: str, 
                           api_endpoint: str = "[REDACTED_ENDPOINT]") -> Optional[Dict]:
    """
    Retrieve supply chain information for a company
    
    Args:
        gid: TianYanCha company ID
        api_endpoint: Internal API endpoint (should be configured securely)
        
    Returns:
        Dictionary containing supplier and client information
        
    Note:
        The actual endpoint URL should be stored in environment variables
        or secure configuration, not hardcoded in the script
    """
    # Construct request URL (endpoint should be from secure config)
    url = f"{api_endpoint}"
    
    try:
        # Make request with timeout
        response = requests.get(url, timeout=60)
        response.raise_for_status()
        
        # Parse JSON response
        data = response.json()
        return data
        
    except requests.RequestException as e:
        logger.error(f"Request error for company {gid}: {e}")
        return None
    except ValueError as e:
        logger.error(f"JSON parsing error for company {gid}: {e}")
        return None

# %%
# Test supply chain API with example
"""
Test the supply chain API with a sample company ID
"""
test_gid = '600462'
test_supply_chain = get_company_supply_chain(test_gid)

if test_supply_chain:
    print("Supply chain API test successful")
    print(f"Supplier pages: {len(test_supply_chain.get('supplier', []))}")
    print(f"Client pages: {len(test_supply_chain.get('client', []))}")

# %%
# Display sample supplier data structure
if test_supply_chain and test_supply_chain.get('supplier'):
    last_supplier_page = test_supply_chain['supplier'][-1]
    print("Sample supplier data structure:")
    print(last_supplier_page.keys())

# %%
# Process all companies and collect supply chain data
"""
Iterate through all companies and retrieve their supply chain relationships
Data is saved as pickle files for efficient storage and retrieval
"""

# Track progress
processed_count = 0
error_count = 0

for idx, company in tqdm(stock_info_filter.iterrows(), 
                        total=len(stock_info_filter),
                        desc="Collecting supply chain data"):
    
    company_id = str(company['天眼查ID'])
    output_file = os.path.join(supply_chain_data_dir, f'{company_id}.pkl')
    
    # Skip if already processed
    if os.path.exists(output_file):
        logger.debug(f"Skipping {company_id} - already processed")
        continue
    
    # Retrieve supply chain data
    supply_chain_data = get_company_supply_chain(company_id)
    
    if supply_chain_data is None:
        error_count += 1
        continue
    
    # Process and combine supplier and client data
    all_relationships = pd.DataFrame()
    
    for relationship_type in ['supplier', 'client']:
        if relationship_type not in supply_chain_data:
            continue
            
        # Combine all pages of data
        type_data = pd.DataFrame()
        
        for page in supply_chain_data[relationship_type]:
            if 'info' in page and page['info']:
                page_df = pd.DataFrame(page['info'])
                type_data = pd.concat([type_data, page_df], axis=0, ignore_index=True)
        
        # Add relationship type indicator
        if not type_data.empty:
            type_data['供应商类别'] = relationship_type
            all_relationships = pd.concat([all_relationships, type_data], 
                                        axis=0, ignore_index=True)
    
    # Save if we have data
    if not all_relationships.empty:
        all_relationships.to_pickle(output_file)
        processed_count += 1
        logger.debug(f"Saved supply chain data for {company_id}")
    
    # Rate limiting to avoid overwhelming the API
    time.sleep(1)
    
# %%
# Display sample of collected data
if 'all_relationships' in locals() and not all_relationships.empty:
    print("Sample supply chain relationships:")
    print(all_relationships.head())
    print(f"\nTotal relationships: {len(all_relationships)}")
    print(f"Relationship types: {all_relationships['供应商类别'].value_counts().to_dict()}")

# Final statistics
logger.info(f"Supply chain data collection completed")
logger.info(f"Successfully processed: {processed_count} companies")
logger.info(f"Errors encountered: {error_count} companies")