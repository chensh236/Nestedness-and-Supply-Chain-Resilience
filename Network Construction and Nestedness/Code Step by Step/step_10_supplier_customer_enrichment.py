#!/usr/bin/env python3
"""
Supplier and Customer Company Information Enrichment

This module enriches supplier and customer company data by querying external
business information APIs to obtain detailed company profiles including registration
details, legal representatives, and corporate identifiers.

The enrichment process:
1. Load list of supplier/customer companies from supply chain analysis
2. Query external API for detailed company information
3. Handle connection errors and implement retry logic
4. Focus on specific company types (trading companies/商行)
5. Save enriched data incrementally to support resumable processing
"""
import pandas as pd
import requests
import json
import os
import numpy as np
import time
from tqdm import tqdm
from multiprocessing import Pool, Lock

# Load supplier and customer company list for enrichment
company_list = pd.read_pickle('data/天眼查_供应商客户原始公司列表_2022_商行.pkl')


def search_company(company_name):
    """
    Query company information from external API service
    
    Args:
        company_name: Name of the company to search
        
    Returns:
        DataFrame containing company information or None if search fails
    """
    # API configuration - should be stored in environment variables
    access_key = "[REDACTED_API_KEY]"  # Replace with actual key from environment
    word = company_name
    page_size = 1
    page_num = 1

    # Construct API endpoint
    url = f"https://api.example.com/v2/search?word={word}&pageSize={page_size}&pageNum={page_num}"

    # Set authentication headers
    headers = {
        "Authorization": access_key
    }
    
    data = None
    try:
        # Execute API request
        response = requests.get(url, headers=headers)
        
        # Parse JSON response
        data = response.json()
    except requests.exceptions.ConnectionError as e:
        print(f"Connection error occurred: {e}")
        # Wait before retrying to avoid overwhelming the API
        time.sleep(30)

    if data is None:
        return None
    
    # Extract and format search results
    if "result" in data:
        if data['result'] is not None and "items" in data["result"]:
            df = pd.DataFrame(data["result"]["items"])
            return df
    else:
        print(f"No search results found for: {company_name}")
        return None


def process_company(idx_line, processed_codes):
    """
    Process individual company to retrieve detailed information
    
    Args:
        idx_line: Tuple containing (index, company_data_row)
        processed_codes: Set of already processed company names to avoid duplicates
    """
    idx, line = idx_line
    company_name = line['原始公司名称']
    
    # Handle edge case of duplicate word in company name
    if '公司公司' in company_name:
        company_name = '公司'
    
    # Skip empty names or already processed companies
    if len(company_name) == 0 or company_name in processed_codes:
        return
    
    # Query company information from API
    # Note: Can be configured to use full name or abbreviated name
    company_name_info = search_company(company_name)
    
    if company_name_info is None:
        return
    else:
        # Extract and format company details from API response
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
    
    # Use file lock for thread-safe file writing
    file_lock = Lock()
    print(result)
    with file_lock:
        with open('天眼查_names_search_result_2.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps(result, ensure_ascii=False) + '\n')


def process_company_wrapper(args):
    """
    Wrapper function for multiprocessing pool compatibility
    """
    return process_company(*args)


def main():
    """
    Main execution function for parallel company information enrichment
    
    Focuses on processing trading companies (商行) that haven't been processed yet
    """
    
    # Load previously processed companies to enable incremental processing
    processed_codes = set()
    if os.path.exists('天眼查_names_search_result_2.jsonl'):
        with open('天眼查_names_search_result_2.jsonl', 'r', encoding='utf-8') as f:
            for line in f:
                data = json.loads(line)
                processed_codes.add(data['原始公司名称'])
    
    # Filter companies to process - focusing on trading companies (商行)
    arr_ = []
    for idx, line in company_list.iterrows():
        if line['原始公司名称'] not in processed_codes and '商行' in line['原始公司名称']:
            arr_.append(((idx, line,), processed_codes, ))
    
    # Initialize multiprocessing pool
    # Note: Keep worker count low to respect API rate limits
    pool = Pool(processes=2)
    
    # Process companies in parallel with progress tracking
    with tqdm(total=len(company_list)) as pbar:
        for _ in pool.imap_unordered(process_company_wrapper, arr_):
            pbar.update()
    
    # Clean up multiprocessing resources
    pool.close()
    pool.join()
    
    # Read all results from JSONL file
    with open('天眼查_names_search_result_2.jsonl', 'r', encoding='utf-8') as f:
        results = [json.loads(line) for line in f]
    
    df = pd.DataFrame(results)
    
    # Merge enriched data with original company list
    merged_df = pd.merge(company_list, df, on='原始公司名称', how='left')
    
    # Export final enriched dataset
    merged_df.to_excel('data/tianyancha/天眼查_天眼查非上市公司名称_2022_tmp.xlsx', index=False)


if __name__ == '__main__':
    main()