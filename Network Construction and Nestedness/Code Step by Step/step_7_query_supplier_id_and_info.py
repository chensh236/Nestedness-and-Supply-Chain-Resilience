#!/usr/bin/env python3
"""
Tier 1 Supplier and Customer Company ID Enrichment

This module enriches supplier and customer company information by querying external
business information APIs. It processes companies from two different data sources
to ensure comprehensive coverage of the supply chain network.

The two-part process:
PART I: Query IDs for suppliers identified through one data source (e.g., Tianyancha data)
PART II: Query IDs for suppliers identified through financial reports (CNRDS database)

Both parts use the same API and processing logic but operate on different company lists
to maximize the coverage of tier 1 supply chain relationships. The results are saved
separately to maintain data provenance and enable cross-validation.
"""

'''
PART I: QUERY ID FOR SUPPLIERS IN TIER 1 (Tianyancha Source)
This section processes companies identified through Tianyancha data
'''
import pandas as pd
import requests
import json
import os
import numpy as np
from tqdm import tqdm
from multiprocessing import Pool, Lock

# Load company list for enrichment
company_list = pd.read_pickle('data/cnrds_供应商客户公司列表_2022.pkl')


def search_company(company_name):
    """
    Search for company information using external API
    
    Args:
        company_name: Name of the company to search
        
    Returns:
        DataFrame with company information or None if not found
    """
    # API configuration
    access_key = "[REDACTED_API_KEY]"  # Replace with actual key from environment
    word = company_name
    page_size = 1
    page_num = 1

    # Construct API endpoint URL
    url = f"[REDACTED_TIANYANCHA_API]?word={word}&pageSize={page_size}&pageNum={page_num}"

    # Set request headers with authentication
    headers = {
        "Authorization": access_key
    }

    # Execute API request
    response = requests.get(url, headers=headers)

    # Parse JSON response
    data = response.json()
    if data is None:
        return None
    
    # Extract search results and convert to DataFrame
    if "result" in data:
        if data['result'] is not None and "items" in data["result"]:
            df = pd.DataFrame(data["result"]["items"])
            return df
    else:
        print(f"No search results found for: {company_name}")
        return None


def process_company(idx_line, processed_codes):
    """
    Process individual company to retrieve and format its information
    
    Args:
        idx_line: Tuple of (index, company_data_row)
        processed_codes: Set of already processed company names
    """
    idx, line = idx_line
    company_name = line['原始公司名称']
    
    # Skip if already processed
    if company_name in processed_codes:
        return
    
    # Search for company information
    # Note: Can be configured to use full name or code
    company_name_info = search_company(company_name)
    
    if company_name_info is None:
        # Create empty result if no data found
        result = {
            '原始公司名称': company_name,
            '天眼查注册资本': None,
            '天眼查公司类型': None, 
            '天眼查匹配类型': None, 
            '天眼查类型': None, 
            '天眼查法人': None, 
            '天眼查注册号': None, 
            '天眼查信用代码': None, 
            '天眼查名称': None, 
            '天眼查ID': None, 
            '天眼查组织号': None, 
            '天眼查省份': None, 
        }
    else:
        # Extract and format company information from API response
        result = {
            '原始公司名称': company_name,
            '天眼查注册资本': str(company_name_info.loc[0, 'regCapital']) if isinstance(company_name_info.loc[0, 'regCapital'], np.int64) else company_name_info.loc[0, 'regCapital'],
            '天眼查公司类型': str(company_name_info.loc[0, 'companyType']) if isinstance(company_name_info.loc[0, 'companyType'], np.int64) else company_name_info.loc[0, 'companyType'],
            '天眼查匹配类型': int(company_name_info.loc[0, 'matchType']) if isinstance(company_name_info.loc[0, 'matchType'], np.int64) else company_name_info.loc[0, 'matchType'],
            '天眼查类型': int(company_name_info.loc[0, 'type']) if isinstance(company_name_info.loc[0, 'type'], np.int64) else company_name_info.loc[0, 'type'],
            '天眼查法人': str(company_name_info.loc[0, 'legalPersonName']) if isinstance(company_name_info.loc[0, 'legalPersonName'], np.int64) else company_name_info.loc[0, 'legalPersonName'],
            '天眼查注册号': str(company_name_info.loc[0, 'regNumber']) if isinstance(company_name_info.loc[0, 'regNumber'], np.int64) else company_name_info.loc[0, 'regNumber'],
            '天眼查信用代码': str(company_name_info.loc[0, 'creditCode']) if isinstance(company_name_info.loc[0, 'creditCode'], np.int64) else company_name_info.loc[0, 'creditCode'],
            '天眼查名称': str(company_name_info.loc[0, 'name']) if isinstance(company_name_info.loc[0, 'name'], np.int64) else company_name_info.loc[0, 'name'],
            '天眼查ID': int(company_name_info.loc[0, 'id']) if isinstance(company_name_info.loc[0, 'id'], np.int64) else company_name_info.loc[0, 'id'],
            '天眼查组织号': str(company_name_info.loc[0, 'orgNumber']) if isinstance(company_name_info.loc[0, 'orgNumber'], np.int64) else company_name_info.loc[0, 'orgNumber'],
            '天眼查省份': str(company_name_info.loc[0, 'base']) if isinstance(company_name_info.loc[0, 'base'], np.int64) else company_name_info.loc[0, 'base']
        }
    
    # Use file lock for thread-safe writing
    file_lock = Lock()
    print(result)
    with file_lock:
        with open('names_search_result.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps(result, ensure_ascii=False) + '\n')


def process_company_wrapper(args):
    """
    Wrapper function for multiprocessing pool
    """
    return process_company(*args)


def main():
    """
    Main execution function for parallel company information enrichment
    """
    
    # Load previously processed companies to avoid duplicates
    processed_codes = set()
    if os.path.exists('names_search_result.jsonl'):
        with open('names_search_result.jsonl', 'r', encoding='utf-8') as f:
            for line in f:
                data = json.loads(line)
                processed_codes.add(data['原始公司名称'])
    
    # Initialize multiprocessing pool with 2 workers
    # Note: Adjust worker count based on API rate limits
    pool = Pool(processes=2)
    
    # Process companies in parallel with progress bar
    with tqdm(total=len(company_list)) as pbar:
        for _ in pool.imap_unordered(process_company_wrapper, 
                                     [(idx_line, processed_codes) for idx_line in company_list.iterrows()]):
            pbar.update()
    
    # Clean up multiprocessing resources
    pool.close()
    pool.join()
    
    # Read JSONL results and convert to DataFrame
    with open('names_search_result.jsonl', 'r', encoding='utf-8') as f:
        results = [json.loads(line) for line in f]
    
    df = pd.DataFrame(results)
    
    # Merge enriched data with original company list
    merged_df = pd.merge(company_list, df, on='原始公司名称', how='left')
    
    # Save final enriched dataset
    # Option 1: For companies not in specific year
    # merged_df.to_excel('data/tianyancha/天眼查搜索结果_不在2022_根据公司名称.xlsx', index=False)
    
    # Option 2: For non-listed companies from financial database
    merged_df.to_excel('data/tianyancha/cnrds_天眼查非上市公司名称_2022.xlsx', index=False)


if __name__ == '__main__':
    main()


'''
PART II: QUERY ID FOR SUPPLIERS IN TIER 1 (CNRDS)
'''

import pandas as pd
import requests
import json
import os
import numpy as np
from tqdm import tqdm
from multiprocessing import Pool, Lock

# Load company list for enrichment
company_list = pd.read_pickle('data/cnrds_供应商客户公司列表_2022.pkl')


def search_company(company_name):
    """
    Search for company information using external API
    
    Args:
        company_name: Name of the company to search
        
    Returns:
        DataFrame with company information or None if not found
    """
    # API configuration
    access_key = "[REDACTED_API_KEY]"  # Replace with actual key from environment
    word = company_name
    page_size = 1
    page_num = 1

    # Construct API endpoint URL
    url = f"[REDACTED_TIANYANCHA_API]?word={word}&pageSize={page_size}&pageNum={page_num}"

    # Set request headers with authentication
    headers = {
        "Authorization": access_key
    }

    # Execute API request
    response = requests.get(url, headers=headers)

    # Parse JSON response
    data = response.json()
    if data is None:
        return None
    
    # Extract search results and convert to DataFrame
    if "result" in data:
        if data['result'] is not None and "items" in data["result"]:
            df = pd.DataFrame(data["result"]["items"])
            return df
    else:
        print(f"No search results found for: {company_name}")
        return None


def process_company(idx_line, processed_codes):
    """
    Process individual company to retrieve and format its information
    
    Args:
        idx_line: Tuple of (index, company_data_row)
        processed_codes: Set of already processed company names
    """
    idx, line = idx_line
    company_name = line['原始公司名称']
    
    # Skip if already processed
    if company_name in processed_codes:
        return
    
    # Search for company information
    # Note: Can be configured to use full name or code
    company_name_info = search_company(company_name)
    
    if company_name_info is None:
        # Create empty result if no data found
        result = {
            '原始公司名称': company_name,
            '天眼查注册资本': None,
            '天眼查公司类型': None, 
            '天眼查匹配类型': None, 
            '天眼查类型': None, 
            '天眼查法人': None, 
            '天眼查注册号': None, 
            '天眼查信用代码': None, 
            '天眼查名称': None, 
            '天眼查ID': None, 
            '天眼查组织号': None, 
            '天眼查省份': None, 
        }
    else:
        # Extract and format company information from API response
        result = {
            '原始公司名称': company_name,
            '天眼查注册资本': str(company_name_info.loc[0, 'regCapital']) if isinstance(company_name_info.loc[0, 'regCapital'], np.int64) else company_name_info.loc[0, 'regCapital'],
            '天眼查公司类型': str(company_name_info.loc[0, 'companyType']) if isinstance(company_name_info.loc[0, 'companyType'], np.int64) else company_name_info.loc[0, 'companyType'],
            '天眼查匹配类型': int(company_name_info.loc[0, 'matchType']) if isinstance(company_name_info.loc[0, 'matchType'], np.int64) else company_name_info.loc[0, 'matchType'],
            '天眼查类型': int(company_name_info.loc[0, 'type']) if isinstance(company_name_info.loc[0, 'type'], np.int64) else company_name_info.loc[0, 'type'],
            '天眼查法人': str(company_name_info.loc[0, 'legalPersonName']) if isinstance(company_name_info.loc[0, 'legalPersonName'], np.int64) else company_name_info.loc[0, 'legalPersonName'],
            '天眼查注册号': str(company_name_info.loc[0, 'regNumber']) if isinstance(company_name_info.loc[0, 'regNumber'], np.int64) else company_name_info.loc[0, 'regNumber'],
            '天眼查信用代码': str(company_name_info.loc[0, 'creditCode']) if isinstance(company_name_info.loc[0, 'creditCode'], np.int64) else company_name_info.loc[0, 'creditCode'],
            '天眼查名称': str(company_name_info.loc[0, 'name']) if isinstance(company_name_info.loc[0, 'name'], np.int64) else company_name_info.loc[0, 'name'],
            '天眼查ID': int(company_name_info.loc[0, 'id']) if isinstance(company_name_info.loc[0, 'id'], np.int64) else company_name_info.loc[0, 'id'],
            '天眼查组织号': str(company_name_info.loc[0, 'orgNumber']) if isinstance(company_name_info.loc[0, 'orgNumber'], np.int64) else company_name_info.loc[0, 'orgNumber'],
            '天眼查省份': str(company_name_info.loc[0, 'base']) if isinstance(company_name_info.loc[0, 'base'], np.int64) else company_name_info.loc[0, 'base']
        }
    
    # Use file lock for thread-safe writing
    file_lock = Lock()
    print(result)
    with file_lock:
        with open('names_search_result.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps(result, ensure_ascii=False) + '\n')


def process_company_wrapper(args):
    """
    Wrapper function for multiprocessing pool
    """
    return process_company(*args)


def main():
    """
    Main execution function for parallel company information enrichment
    """
    
    # Load previously processed companies to avoid duplicates
    processed_codes = set()
    if os.path.exists('names_search_result.jsonl'):
        with open('names_search_result.jsonl', 'r', encoding='utf-8') as f:
            for line in f:
                data = json.loads(line)
                processed_codes.add(data['原始公司名称'])
    
    # Initialize multiprocessing pool with 2 workers
    # Note: Adjust worker count based on API rate limits
    pool = Pool(processes=2)
    
    # Process companies in parallel with progress bar
    with tqdm(total=len(company_list)) as pbar:
        for _ in pool.imap_unordered(process_company_wrapper, 
                                     [(idx_line, processed_codes) for idx_line in company_list.iterrows()]):
            pbar.update()
    
    # Clean up multiprocessing resources
    pool.close()
    pool.join()
    
    # Read JSONL results and convert to DataFrame
    with open('names_search_result.jsonl', 'r', encoding='utf-8') as f:
        results = [json.loads(line) for line in f]
    
    df = pd.DataFrame(results)
    
    # Merge enriched data with original company list
    merged_df = pd.merge(company_list, df, on='原始公司名称', how='left')
    
    # Save final enriched dataset
    # Option 1: For companies not in specific year
    # merged_df.to_excel('data/tianyancha/天眼查搜索结果_不在2022_根据公司名称.xlsx', index=False)
    
    # Option 2: For non-listed companies from financial database
    merged_df.to_excel('data/tianyancha/cnrds_天眼查非上市公司名称_2022.xlsx', index=False)


if __name__ == '__main__':
    main()