#!/usr/bin/env python3
"""
Parallel Company Search Tool for TianYanCha API

This module provides parallel processing capabilities for searching company information
using TianYanCha API. It processes multiple companies simultaneously using multiprocessing
to improve efficiency while respecting API rate limits.

Features:
- Parallel API queries with configurable worker pool
- Incremental result saving to JSONL format
- Automatic resume from interruptions
- Type-safe data conversions for numpy types

Usage:
    python parallel_company_search.py
"""

import requests
import pandas as pd
from tqdm import tqdm
from multiprocessing import Pool, Lock
import json
import os
import numpy as np

def search_company(company_name):
    """
    Search for company information using TianYanCha API
    
    Args:
        company_name: Company name or stock code to search
        
    Returns:
        DataFrame containing search results, or None if no results found
    """
    # API configuration - API key should be stored in environment variables
    access_key = "[REDACTED_API_KEY]"  # Replace with os.getenv('TIANYANCHA_API_KEY')
    word = company_name
    page_size = 1
    page_num = 1

    # Construct API request URL
    url = f"[REDACTED_TIANYANCHA_API]?word={word}&pageSize={page_size}&pageNum={page_num}"

    # Set authorization header
    headers = {
        "Authorization": access_key
    }

    # Send GET request to API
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
    Process a single company by searching TianYanCha and extracting information
    
    Args:
        idx_line: Tuple containing (index, company_row) from DataFrame iteration
        processed_codes: Set of already processed stock codes to skip
        
    Returns:
        None (results are written to file)
    """
    idx, line = idx_line
    company_code = line['股票代码']
    
    # Skip if already processed
    if company_code in processed_codes:
        return
    
    """
    Search configuration:
    Option 1: Search by company full name
    Option 2: Search by stock code (remove exchange prefix)
    """
    company_name = line['股票代码'][2:]  # Option 2: Search by stock code without prefix
    company_name_info = search_company(company_name)
    if company_name_info is None:
        return
    
    # Extract and format company information with type conversions
    result = {
        '股票代码': int(company_code) if isinstance(company_code, np.int64) else company_code,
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
    
    # Thread-safe file writing using lock
    file_lock = Lock()
    print(result)
    with file_lock:
        with open('search_results.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps(result, ensure_ascii=False) + '\n')

def process_company_wrapper(args):
    """
    Wrapper function for multiprocessing pool
    
    Args:
        args: Arguments to pass to process_company function
        
    Returns:
        Result from process_company function
    """
    return process_company(*args)

def main():
    """
    Main execution function
    
    Coordinates the parallel processing of company searches:
    1. Loads company data from Excel files
    2. Checks for already processed companies
    3. Processes remaining companies in parallel
    4. Merges results and saves to Excel
    """
    # Load company data from both 2022 and non-2022 lists
    stock_info_filter_no = pd.read_excel('data/tinysoft/股票基本信息_不在2022_沪深.xlsx')
    stock_info_filter_yes = pd.read_excel('data/tinysoft/股票基本信息_2022_沪深.xlsx')
    stock_info_filter = pd.concat([stock_info_filter_no, stock_info_filter_yes], axis=0)
    
    # Load already processed stock codes to avoid duplicates
    processed_codes = set()
    if os.path.exists('search_results.jsonl'):
        with open('search_results.jsonl', 'r', encoding='utf-8') as f:
            for line in f:
                data = json.loads(line)
                processed_codes.add(data['股票代码'])
    
    # Create multiprocessing pool with 2 workers
    pool = Pool(processes=2)
    
    # Process companies in parallel with progress bar
    with tqdm(total=len(stock_info_filter)) as pbar:
        for _ in pool.imap_unordered(process_company_wrapper, [(idx_line, processed_codes) for idx_line in stock_info_filter.iterrows()]):
            pbar.update()
    
    # Clean up pool
    pool.close()
    pool.join()
    
    # Read JSONL results and convert to DataFrame
    with open('search_results.jsonl', 'r', encoding='utf-8') as f:
        results = [json.loads(line) for line in f]
    
    df = pd.DataFrame(results)
    
    # Merge results with original company data
    merged_df = pd.merge(stock_info_filter, df, on='股票代码', how='left')
    
    # Save final results to Excel
    merged_df.to_excel('data/tianyancha/天眼查搜索结果_根据id.xlsx', index=False)

if __name__ == '__main__':
    main()