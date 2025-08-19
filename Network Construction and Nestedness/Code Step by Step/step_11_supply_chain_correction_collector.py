#!/usr/bin/env python3
"""
Supply Chain Data Collector for Manually Corrected Companies

This module processes manually corrected company data to collect their supply chain
relationships. It handles companies that required manual verification or correction
after initial automated processing, ensuring data quality for complex or ambiguous cases.

The collection process:
1. Load manually corrected company data with verified IDs
2. Skip companies with invalid or missing IDs
3. Query supply chain API for each valid company
4. Handle API failures with retry mechanism
5. Save relationship data incrementally

Key features:
- Handles NaN/invalid company IDs gracefully
- Supports both JSONL and Excel input formats
- Implements retry logic for API reliability
- Incremental processing for large datasets
"""

import requests
import pandas as pd
from tqdm import tqdm
import json
import os
import numpy as np
import time
from loguru import logger

# Configure logging with automatic rotation
logger.add(
    "supply_chain_data.log", 
    rotation="10 MB", 
    level="INFO", 
    format="{time:YYYY-MM-DD HH:mm:ss} - {level} - {message}"
)


def get_company_info(gid, timeout=10):
    """
    Retrieve supply chain information for a specific company ID
    
    Args:
        gid: Company identifier (must be valid integer)
        timeout: Request timeout in seconds (default: 10)
        
    Returns:
        Dictionary containing supplier and client data, or None if request fails
    """
    # API endpoint - should be configured via environment variables
    api_base = os.environ.get('SUPPLY_CHAIN_API_URL', 'http://[REDACTED_INTERNAL_API]')
    url = f"{api_base}"
    
    try:
        # Execute HTTP request with timeout
        response = requests.get(url, timeout=timeout)
        # Raise exception for non-200 status codes
        response.raise_for_status()
        # Parse and return JSON response
        data = response.json()
        return data
    except (requests.exceptions.RequestException, requests.exceptions.Timeout) as e:
        logger.info(f"Request error: {e}")
        return None


def main():
    """
    Main execution function for collecting supply chain data
    
    Processes manually corrected company records to ensure high-quality
    supply chain relationship data for analysis
    """
    # Load company data    
    # Option 2: Load manually corrected data from Excel
    stock_info_filter = pd.read_excel('data/tianyancha/天眼查_天眼查非上市公司名称_2022_手工修正版.xlsx')
   
    # Create output directory if it doesn't exist
    supply_chain_data_dir = 'data/tianyancha/supply_chain_data/tmp'
    if not os.path.exists(supply_chain_data_dir):
        os.makedirs(supply_chain_data_dir)
    
    # Process each company with progress tracking
    with tqdm(total=len(stock_info_filter)) as pbar:
        for idx, line in stock_info_filter.iterrows():
            # Skip companies with invalid IDs (NaN values)
            if np.isnan(line['天眼查ID']):
                pbar.update()
                continue
            
            # Convert ID to integer
            id_ = int(line['天眼查ID'])
            
            # Check if already processed (incremental processing)
            output_file = os.path.join(supply_chain_data_dir, f'{id_}.pkl')
            if os.path.exists(output_file):
                pbar.update()
                continue
            
            logger.info(f"Processing company ID: {id_}")
            
            # Attempt to retrieve data with retry logic
            spider_result = None
            max_retries = 2  # Number of retry attempts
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
            
            # Extract both supplier and client relationships
            for source_type in ['supplier', 'client']:
                sp_info = pd.DataFrame()
                
                if source_type in spider_result:
                    # Aggregate data from all pages
                    for page in spider_result[source_type]:
                        if 'info' not in page:
                            continue
                        else:
                            sp_info = pd.concat([sp_info, pd.DataFrame(page['info'])], axis=0)
                    
                    # Add relationship type classification
                    if not sp_info.empty:
                        sp_info['供应商类别'] = source_type
                        total_result = pd.concat([total_result, sp_info], axis=0)
            
            # Reset index for clean dataframe
            total_result = total_result.reset_index(drop=True)
            
            # Check if any data was retrieved
            if len(total_result) == 0:
                logger.info(f'Empty result for ID: {id_}')
            else:
                # Save to pickle file for efficient storage
                total_result.to_pickle(output_file)
                logger.info(f'Saved {len(total_result)} relationships for ID: {id_}')
            
            # Update progress
            pbar.update()
            


if __name__ == '__main__':
    main()