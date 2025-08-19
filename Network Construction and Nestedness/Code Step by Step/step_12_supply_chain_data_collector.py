#!/usr/bin/env python3
"""
Supply Chain Relationship Data Collector

This module collects detailed supply chain relationship data (suppliers and customers)
for non-listed companies by querying internal APIs. It's designed to enrich company
profiles with their business relationships for supply chain network analysis.

The collection process:
1. Load filtered non-listed company data with validated IDs
2. Query internal API for each company's suppliers and customers
3. Handle API failures with retry logic
4. Save relationship data in pickle format for efficient processing
5. Support incremental collection (skip already processed companies)

Features:
- Automatic retry on failed requests
- Incremental processing to resume interrupted collections
- Structured logging with file rotation
- Progress tracking for large datasets
"""

import requests
import pandas as pd
from tqdm import tqdm
import json
import os
import numpy as np
from tqdm import tqdm
import time
from loguru import logger

# Configure logging with automatic file rotation
logger.add(
    "supply_chain_data.log", 
    rotation="10 MB", 
    level="INFO", 
    format="{time:YYYY-MM-DD HH:mm:ss} - {level} - {message}"
)


def get_company_info(gid, timeout=10):
    """
    Retrieve supply chain information for a specific company
    
    Args:
        gid: Unique company identifier
        timeout: Request timeout in seconds (default: 10)
        
    Returns:
        Dictionary containing supplier and customer data, or None if request fails
    """
    # Internal API endpoint - should be stored in environment variables
    url = f"{os.environ.get('SUPPLY_CHAIN_API_URL', 'http://internal-api.company.com')}"
    
    try:
        # Execute HTTP request with timeout
        response = requests.get(url, timeout=timeout)
        # Raise exception for non-200 status codes
        response.raise_for_status()
        # Parse JSON response
        data = response.json()
        return data
    except (requests.exceptions.RequestException, requests.exceptions.Timeout) as e:
        logger.info(f"Request error: {e}")
        return None


def main():
    """
    Main execution function for supply chain data collection
    
    Processes non-listed companies to retrieve their business relationships
    from internal data sources
    """
    # Load validated non-listed company data    
    # Option 2: Process filtered non-listed companies
    stock_info_filter = pd.read_excel('data/tianyancha/cnrds_天眼查非上市公司名称_2022_已筛选.xlsx')
    
    # Create output directory for supply chain data
    supply_chain_data_dir = 'data/tianyancha/supply_chain_data/tmp'
    if not os.path.exists(supply_chain_data_dir):
        os.makedirs(supply_chain_data_dir)
    
    # Process each company with progress tracking
    with tqdm(total=len(stock_info_filter)) as pbar:
        for idx, line in stock_info_filter.iterrows():
            # Check if company already processed (incremental processing)
            id_ = line['天眼查ID']
            output_file = os.path.join(supply_chain_data_dir, f'{id_}.pkl')
            if os.path.exists(output_file):
                pbar.update()
                continue
            
            logger.info(f"Processing company ID: {id_}")
            
            # Attempt to retrieve company data with retry logic
            spider_result = None
            max_retries = 1  # Can be increased for better reliability
            for _ in range(max_retries):
                spider_result = get_company_info(id_)
                if spider_result is not None:
                    break
                time.sleep(1)  # Wait before retry
            
            # Handle failed requests
            if spider_result is None:
                logger.info(f"No search results found for ID: {id_}")
                pbar.update()
                continue
            
            # Process and structure the relationship data
            total_result = pd.DataFrame()
            
            # Extract both supplier and customer relationships
            for source_type in ['supplier', 'client']:
                sp_info = pd.DataFrame()
                
                if source_type in spider_result:
                    # Combine data from all pages
                    for page in spider_result[source_type]:
                        if 'info' not in page:
                            continue
                        else:
                            sp_info = pd.concat([sp_info, pd.DataFrame(page['info'])], axis=0)
                    
                    # Add relationship type indicator
                    if not sp_info.empty:
                        sp_info['供应商类别'] = source_type
                        total_result = pd.concat([total_result, sp_info], axis=0)
            
            # Reset index for clean dataframe
            total_result = total_result.reset_index(drop=True)
            
            # Check if any data was retrieved
            if len(total_result) == 0:
                logger.info(f'Empty result for ID: {id_}')
            else:
                # Save relationship data to pickle file
                total_result.to_pickle(output_file)
                logger.info(f'Saved {len(total_result)} relationships for ID: {id_}')
            
            # Update progress bar
            pbar.update()
            
            # Rate limiting to avoid overwhelming the API
            time.sleep(1)


if __name__ == '__main__':
    main()