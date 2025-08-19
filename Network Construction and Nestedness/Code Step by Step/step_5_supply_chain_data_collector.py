#!/usr/bin/env python3
"""
Supply Chain Data Collector with Retry Logic

This module collects supply chain relationship data (suppliers and clients) for companies
from an internal API. It includes robust error handling, retry logic, and incremental
processing to handle large datasets efficiently.

Features:
- Automatic retry on failed requests
- Incremental processing (skip already processed companies)
- Structured logging with loguru
- Progress tracking with tqdm
- Rate limiting to avoid overwhelming the API
"""

import requests
import pandas as pd
from tqdm import tqdm
import json
import os
import numpy as np
import time
from loguru import logger
from typing import Dict, Optional, Any

# Configure logging with file rotation
logger.add(
    "supply_chain_data.log", 
    rotation="10 MB",  # Rotate when file reaches 10MB
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} - {level} - {message}"
)


def get_company_info(gid: str, timeout: int = 10) -> Optional[Dict[str, Any]]:
    """
    Retrieve supply chain information for a specific company
    
    Args:
        gid: TianYanCha company ID
        timeout: Request timeout in seconds (default: 10)
        
    Returns:
        Dictionary containing supplier and client data, or None if request fails
        
    Note:
        The actual API endpoint should be stored in environment variables
        or secure configuration, not hardcoded in the script
    """
    # Internal data provider API endpoint
    # This is a private network address from our supply chain data vendor
    # The actual endpoint should be stored in environment variables or secure configuration
    url = f"[REDACTED_INTERNAL_API]"
    try:
        # Make HTTP request with timeout
        response = requests.get(url, timeout=timeout)
        
        # Raise exception for bad status codes
        response.raise_for_status()
        
        # Parse JSON response
        data = response.json()
        return data
        
    except requests.exceptions.Timeout:
        logger.info(f"Request timeout for company ID: {gid}")
        return None
    except requests.exceptions.RequestException as e:
        logger.info(f"Request error for company ID {gid}: {e}")
        return None
    except json.JSONDecodeError as e:
        logger.info(f"JSON parsing error for company ID {gid}: {e}")
        return None


def main():
    """
    Main execution function for supply chain data collection
    
    Process:
    1. Load company list from Excel file
    2. Check for already processed companies
    3. Retrieve supply chain data for each company
    4. Save data as pickle files for efficient storage
    """
    
    # Load company information from consolidated search results    
    # Option 2: Process all companies from validated results
    stock_info_filter = pd.read_excel('data/tianyancha/天眼查搜索结果_根据公司名称与股票代码.xlsx')
    
    logger.info(f"Loaded {len(stock_info_filter)} companies for processing")
    
    # Create output directory if it doesn't exist
    supply_chain_data_dir = 'data/tianyancha/supply_chain_data/tmp'
    if not os.path.exists(supply_chain_data_dir):
        os.makedirs(supply_chain_data_dir)
        logger.info(f"Created output directory: {supply_chain_data_dir}")
    
    # Process each company with progress bar
    with tqdm(total=len(stock_info_filter), desc="Collecting supply chain data") as pbar:
        for idx, company in stock_info_filter.iterrows():
            # Get company ID
            company_id = str(company['天眼查ID'])
            output_file = os.path.join(supply_chain_data_dir, f'{company_id}.pkl')
            
            # Skip if already processed (incremental processing)
            if os.path.exists(output_file):
                pbar.update()
                continue
            
            logger.info(f"Processing company ID: {company_id}")
            
            # Retrieve company supply chain data with retry logic
            spider_result = None
            max_retries = 3  # Configurable retry attempts
            
            for attempt in range(max_retries):
                spider_result = get_company_info(company_id)
                
                if spider_result is not None:
                    break
                    
                # Wait before retry (exponential backoff could be implemented here)
                if attempt < max_retries - 1:
                    time.sleep(1)
                    logger.info(f"Retrying company ID {company_id} (attempt {attempt + 2}/{max_retries})")
            
            # Handle failed requests
            if spider_result is None:
                logger.info(f"Failed to retrieve data for company ID: {company_id}")
                pbar.update()
                continue
            
            # Process and structure the supply chain data
            total_result = pd.DataFrame()
            
            # Process both supplier and client relationships
            for source_type in ['supplier', 'client']:
                relationship_data = pd.DataFrame()
                
                if source_type in spider_result:
                    # Combine all pages of data for this relationship type
                    for page in spider_result[source_type]:
                        if 'info' not in page:
                            continue
                        
                        # Extract information from page
                        page_data = pd.DataFrame(page['info'])
                        relationship_data = pd.concat([relationship_data, page_data], axis=0)
                    
                    # Add relationship type indicator
                    if not relationship_data.empty:
                        relationship_data['供应商类别'] = source_type
                        total_result = pd.concat([total_result, relationship_data], axis=0)
            
            # Reset index for clean dataframe
            total_result = total_result.reset_index(drop=True)
            
            # Check if we retrieved any data
            if len(total_result) == 0:
                logger.info(f'No supply chain data found for company ID: {company_id}')
            else:
                # Save to pickle file for efficient storage
                total_result.to_pickle(output_file)
                logger.info(f'Saved {len(total_result)} relationships for company ID: {company_id}')
            
            # Update progress bar
            pbar.update()
            
            # Rate limiting to avoid overwhelming the API
            time.sleep(1)
    
    logger.info("Supply chain data collection completed")


if __name__ == '__main__':
    main()