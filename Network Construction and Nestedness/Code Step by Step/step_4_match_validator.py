#!/usr/bin/env python3
"""
TianYanCha Search Results Validator

This module validates and consolidates TianYanCha search results from different
search methods (by stock code vs by company name). It identifies mismatches
and creates a unified dataset with validation flags.

The validation process:
1. Load search results from both methods (name-based and code-based)
2. Identify companies successfully matched by stock code
3. Use name-based results for companies not matched by code
4. Add consistency flags to identify potential issues

Author: Data Validation Team
Date: 2024
Module: tianyancha_match_validator.py
"""

# %% [markdown]
# # Validate TianYanCha Search Results
# 
# Check consistency between stock code and company name search results.
# If match type is not "stock code match", output the result and consolidate
# the matching results.

# %%
import pandas as pd
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load search results from company name searches
# These files contain results where we searched by company full name
companies_2022_names = pd.read_excel('data/tianyancha/天眼查搜索结果_2022_根据公司名称.xlsx')
companies_not_2022_names = pd.read_excel('data/tianyancha/天眼查搜索结果_不在2022_根据公司名称.xlsx')

# Combine all name-based search results
companies_names = pd.concat([companies_2022_names, companies_not_2022_names], axis=0)
companies_names = companies_names.reset_index(drop=True)

logger.info(f"Loaded {len(companies_names)} name-based search results")

# Load search results from stock code searches
# These files contain results where we searched by stock code
companies_id = pd.read_excel('data/tianyancha/天眼查搜索结果_根据id.xlsx')

logger.info(f"Loaded {len(companies_id)} code-based search results")

# %%
# Display code-based search results
print("Code-based search results summary:")
print(companies_id.head())
print(f"\nTotal companies: {len(companies_id)}")

# %%
# Filter companies that were successfully matched by stock code
# These are considered the most accurate matches
stock_code_matches = companies_id.loc[companies_id['天眼查匹配类型'] == '股票代码匹配']

print(f"Companies matched by stock code: {len(stock_code_matches)}")
print(f"Match rate by stock code: {len(stock_code_matches)/len(companies_id)*100:.1f}%")

# %%
# Identify companies that were NOT matched by stock code
# For these companies, we'll use the name-based search results instead
companies_names_not_with_code = companies_names.loc[
    ~companies_names['股票代码'].isin(
        companies_id.loc[companies_id['天眼查匹配类型'] == '股票代码匹配', '股票代码'].values
    )
]

print(f"Companies requiring name-based match: {len(companies_names_not_with_code)}")

# Consolidate results: combine stock code matches with name-based fallbacks
# Priority: 1) Stock code match (most accurate), 2) Name match (fallback)
companies_ = pd.concat([
    companies_id.loc[companies_id['天眼查匹配类型'] == '股票代码匹配'],  # Stock code matches
    companies_names_not_with_code  # Name-based matches for remaining companies
], axis=0)

# Sort by stock code for consistent ordering
companies_.sort_values(by='股票代码', inplace=True)
companies_ = companies_.reset_index(drop=True)

# Add validation flag: check if official name matches TianYanCha name
# This helps identify potential matching issues
companies_['名称一致性'] = companies_['公司中文全称'] == companies_['天眼查名称']

# Calculate consistency statistics
consistency_rate = companies_['名称一致性'].sum() / len(companies_) * 100
logger.info(f"Name consistency rate: {consistency_rate:.1f}%")

# Save consolidated and validated results
output_path = 'data/tianyancha/天眼查搜索结果_根据公司名称与股票代码.xlsx'
companies_.to_excel(output_path, index=False)

logger.info(f"Saved consolidated results to: {output_path}")

# Display summary statistics
print("\n" + "="*10)
print("VALIDATION SUMMARY")
print("="*10)
print(f"Total companies processed: {len(companies_)}")
print(f"Matched by stock code: {len(stock_code_matches)}")
print(f"Matched by company name: {len(companies_names_not_with_code)}")
print(f"Name consistency rate: {consistency_rate:.1f}%")
print(f"Inconsistent names: {(~companies_['名称一致性']).sum()}")
print("="*10)