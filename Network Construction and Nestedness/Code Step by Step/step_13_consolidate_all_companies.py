#!/usr/bin/env python3
"""
Consolidate All Company Information (Listed and Non-Listed)

This module consolidates company information from multiple sources to create
a comprehensive master file containing both listed and non-listed companies.
This consolidated dataset is essential for building the supply chain network
as it provides a complete lookup table for all companies in the ecosystem.

Data sources integrated:
1. Listed companies from TianYanCha searches (by stock code and company name)
2. Non-listed companies from CNRDS financial reports
3. Non-listed companies from TianYanCha web-scraped data
4. Manually corrected company data

The consolidation process:
1. Load all company datasets from different sources
2. Standardize column names and data types
3. Deduplicate based on TianYanCha ID
4. Merge with stock information for listed companies
5. Create a unified dataset with complete company profiles
"""

import pandas as pd
import numpy as np
import os
import logging
from typing import Optional, Dict, List

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def load_listed_companies() -> pd.DataFrame:
    """
    Load and consolidate listed company information
    
    Returns:
        DataFrame containing all listed companies with TianYanCha info
    """
    logger.info("Loading listed company data...")
    
    # Load validated listed company search results
    listed_companies = pd.read_excel('data/tianyancha/天眼查搜索结果_根据公司名称与股票代码.xlsx')
    
    # Add stock information columns
    stock_info_file = 'data/tinysoft/股票基本信息_2022_沪深.xlsx'
    if os.path.exists(stock_info_file):
        stock_info = pd.read_excel(stock_info_file)
        # Merge to get additional stock details
        listed_companies = pd.merge(
            listed_companies,
            stock_info[['股票代码', '股票简称']],
            on='股票代码',
            how='left'
        )
    
    logger.info(f"Loaded {len(listed_companies)} listed companies")
    return listed_companies


def load_non_listed_companies_cnrds() -> pd.DataFrame:
    """
    Load non-listed companies from CNRDS financial reports
    
    Returns:
        DataFrame containing non-listed companies from CNRDS
    """
    logger.info("Loading non-listed companies from CNRDS...")
    
    # Load filtered CNRDS non-listed companies
    cnrds_file = 'data/tianyancha/cnrds_天眼查非上市公司名称_2022_已筛选.xlsx'
    if os.path.exists(cnrds_file):
        cnrds_companies = pd.read_excel(cnrds_file)
        logger.info(f"Loaded {len(cnrds_companies)} non-listed companies from CNRDS")
        return cnrds_companies
    else:
        logger.warning(f"CNRDS file not found: {cnrds_file}")
        return pd.DataFrame()


def load_non_listed_companies_tianyancha() -> pd.DataFrame:
    """
    Load non-listed companies from TianYanCha web-scraped data
    
    Returns:
        DataFrame containing non-listed companies from TianYanCha
    """
    logger.info("Loading non-listed companies from TianYanCha...")
    
    tianyancha_files = [
        'data/tianyancha/天眼查_天眼查非上市公司名称_2022.xlsx'
    ]
    
    tianyancha_companies = pd.DataFrame()
    
    for file in tianyancha_files:
        if os.path.exists(file):
            df = pd.read_excel(file)
            tianyancha_companies = pd.concat([tianyancha_companies, df], 
                                           ignore_index=True)
            logger.info(f"Loaded {len(df)} companies from {file}")
    
    # Remove duplicates based on TianYanCha ID
    if not tianyancha_companies.empty and '天眼查ID' in tianyancha_companies.columns:
        tianyancha_companies = tianyancha_companies.drop_duplicates(
            subset=['天眼查ID'], 
            keep='last'  # Keep manually corrected version if exists
        )
    
    logger.info(f"Total {len(tianyancha_companies)} unique non-listed companies from TianYanCha")
    return tianyancha_companies


def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Standardize column names and ensure all required columns exist
    
    Args:
        df: Input DataFrame
        
    Returns:
        DataFrame with standardized columns
    """
    # Define standard columns
    standard_columns = [
        '原始公司名称',
        '天眼查名称',
        '天眼查ID',
        '天眼查注册资本',
        '天眼查省份',
        '天眼查公司类型',
        '天眼查法人',
        '天眼查信用代码',
        '股票代码',
        '股票简称'
    ]
    
    # Add missing columns with NaN values
    for col in standard_columns:
        if col not in df.columns:
            df[col] = np.nan
    
    # Select only standard columns
    df = df[standard_columns]
    
    return df


def deduplicate_companies(df: pd.DataFrame) -> pd.DataFrame:
    """
    Remove duplicate companies based on TianYanCha ID
    Priority: Companies with stock codes > Companies without stock codes
    
    Args:
        df: Input DataFrame with potential duplicates
        
    Returns:
        DataFrame without duplicates
    """
    logger.info("Deduplicating companies...")
    
    # Separate companies with and without TianYanCha IDs
    df_with_id = df[df['天眼查ID'].notna()].copy()
    df_without_id = df[df['天眼查ID'].isna()].copy()
    
    if len(df_with_id) == 0:
        return df
    
    # For companies with IDs, prioritize those with stock codes
    def choose_best_record(group):
        """Choose the best record from a group of duplicates"""
        # First priority: has stock code
        with_stock_code = group[group['股票代码'].notna()]
        if len(with_stock_code) > 0:
            # Among those with stock codes, choose the one with most complete info
            completeness = with_stock_code.notna().sum(axis=1)
            return with_stock_code.loc[completeness.idxmax()]
        else:
            # If no stock code, choose the record with most complete info
            completeness = group.notna().sum(axis=1)
            return group.loc[completeness.idxmax()]
    
    # Apply deduplication
    df_deduplicated = df_with_id.groupby('天眼查ID').apply(choose_best_record)
    df_deduplicated = df_deduplicated.reset_index(drop=True)
    
    # Combine deduplicated records with those without IDs
    result = pd.concat([df_deduplicated, df_without_id], ignore_index=True)
    
    logger.info(f"Reduced from {len(df)} to {len(result)} companies after deduplication")
    return result


def add_data_source(df: pd.DataFrame, source: str) -> pd.DataFrame:
    """
    Add data source column to track origin of each record
    
    Args:
        df: Input DataFrame
        source: Source identifier
        
    Returns:
        DataFrame with source column
    """
    df['数据来源'] = source
    return df


def main():
    """
    Main execution function to consolidate all company information
    """
    logger.info("Starting company consolidation process...")
    
    # Load all data sources
    all_companies = pd.DataFrame()
    
    # 1. Load listed companies
    listed = load_listed_companies()
    if not listed.empty:
        listed = add_data_source(listed, '上市公司')
        all_companies = pd.concat([all_companies, listed], ignore_index=True)
    
    # 2. Load non-listed companies from CNRDS
    cnrds = load_non_listed_companies_cnrds()
    if not cnrds.empty:
        cnrds = add_data_source(cnrds, 'CNRDS非上市')
        all_companies = pd.concat([all_companies, cnrds], ignore_index=True)
    
    # 3. Load non-listed companies from TianYanCha
    tianyancha = load_non_listed_companies_tianyancha()
    if not tianyancha.empty:
        tianyancha = add_data_source(tianyancha, '天眼查非上市')
        all_companies = pd.concat([all_companies, tianyancha], ignore_index=True)
    
    # Standardize columns
    all_companies = standardize_columns(all_companies)
    
    # Deduplicate based on TianYanCha ID
    all_companies = deduplicate_companies(all_companies)
    
    # Convert TianYanCha ID to integer where possible
    all_companies['天眼查ID'] = pd.to_numeric(all_companies['天眼查ID'], errors='coerce')
    
    # Sort by whether it's a listed company (has stock code) and then by name
    all_companies['is_listed'] = all_companies['股票代码'].notna()
    all_companies = all_companies.sort_values(
        by=['is_listed', '天眼查名称'], 
        ascending=[False, True]
    )
    all_companies = all_companies.drop(columns=['is_listed'])
    
    # Reset index
    all_companies = all_companies.reset_index(drop=True)
    
    # Create output directory if it doesn't exist
    output_dir = 'tables'
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    # Save consolidated data
    output_file = os.path.join(output_dir, '天眼查所有公司名称_2022_1级所有来源名称.pkl')
    all_companies.to_pickle(output_file)
    logger.info(f"Saved consolidated data to {output_file}")
    
    # Also save as Excel for manual inspection
    excel_file = output_file.replace('.pkl', '.xlsx')
    all_companies.to_excel(excel_file, index=False)
    logger.info(f"Saved Excel version to {excel_file}")
    
    # Print summary statistics
    logger.info("="*10)
    logger.info("CONSOLIDATION SUMMARY")
    logger.info("="*10)
    logger.info(f"Total companies: {len(all_companies)}")
    logger.info(f"Listed companies: {all_companies['股票代码'].notna().sum()}")
    logger.info(f"Non-listed companies: {all_companies['股票代码'].isna().sum()}")
    logger.info(f"Companies with TianYanCha ID: {all_companies['天眼查ID'].notna().sum()}")
    logger.info(f"Companies without TianYanCha ID: {all_companies['天眼查ID'].isna().sum()}")
    
    # Data source breakdown
    logger.info("\nData source breakdown:")
    source_counts = all_companies['数据来源'].value_counts()
    for source, count in source_counts.items():
        logger.info(f"  {source}: {count}")
    
    logger.info("="*10)
    
    return all_companies


if __name__ == '__main__':
    all_companies = main()