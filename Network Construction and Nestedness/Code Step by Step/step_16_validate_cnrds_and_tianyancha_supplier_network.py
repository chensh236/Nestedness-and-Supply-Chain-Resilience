# %%
"""
Data Preprocessing for CNRDS Supplier and Customer Information

Purpose:
This script is designed to load, clean, and standardize supplier and customer data
obtained from the CNRDS (China National Research Data Service) database.
The primary goal is to process raw financial report data to make it suitable
for supply chain analysis.

Key processing steps include:
1. Loading raw supplier and customer data from Excel files.
2. Defining a series of utility functions to validate and format stock codes from
   various exchanges (Shanghai, Shenzhen, NEEQ, Hong Kong).
3. Applying these functions to standardize stock codes ('Scode' and 'LstScode')
   in both the supplier and customer datasets.
4. Cleaning the datasets by handling missing values and ensuring correct data types.
5. Preparing the data for subsequent merging and network construction.
"""

import pandas as pd
import re
import os

# --- Data Loading ---
# Load supplier and customer data from the CNRDS database.
# The following paths point to the raw data files.

# File path for CNRDS supplier/customer data.
# Note: The commented-out lines are placeholders for loading year-specific, pre-filtered files.
'''
CNRDS Supplier/Customer Data Paths:
data/cnrds_2/客户名称及收入/客户名称及收入.xlsx (Customer Names and Revenue)
data/cnrds_2/供应商名称及采购额/供应商名称及采购额.xlsx (Supplier Names and Purchase Amounts)
'''
# Load supplier data from the primary Excel file.
cnrds_company_names = pd.read_excel('data/cnrds_2/供应商名称及采购额/供应商名称及采购额.xlsx')

# Load customer data from the primary Excel file.
cnrds_customer_df = pd.read_excel('data/cnrds_2/客户名称及收入/客户名称及收入.xlsx')


# --- Utility Functions for Stock Code Standardization ---

def is_valid_symbol(symbol):
    """Checks if a stock symbol consists of exactly 6 digits."""
    return re.match(r'^\d{6}$', str(symbol)) is not None

def is_A_HK_valid_symbol(symbol):
    """Checks if a stock symbol consists of 5 (for HK) or 6 (for A-share) digits."""
    return re.match(r'^\d{5,6}$', str(symbol)) is not None

def add_exchange_prefix(symbol):
    """
    Adds a stock exchange prefix (e.g., 'SH', 'SZ', 'HK') to a given stock code.
    Prefixing rules:
    - 5 digits -> 'HK' (Hong Kong)
    - Starts with '6' or '9' -> 'SH' (Shanghai)
    - Starts with '4' or '8' -> 'NE' (NEEQ)
    - Others -> 'SZ' (Shenzhen)
    """
    symbol = str(symbol)
    if pd.isna(symbol) or not is_A_HK_valid_symbol(symbol):
        return symbol
    if len(symbol) == 5:
        return 'HK' + symbol
    if symbol.startswith('6') or symbol.startswith('9'):
        return 'SH' + symbol
    elif symbol.startswith('4') or symbol.startswith('8'):
        return 'NE' + symbol
    else:
        return 'SZ' + symbol

def reformat_lstscode(code):
    """Removes any suffix (e.g., '.SH') and applies the standard exchange prefix."""
    if pd.isna(code):
        return code
    code_ = str(code).split('.')[0]
    return add_exchange_prefix(code_)

def parse_LstScode(lstscode):
    """
    Parses the 'LstScode' field which may contain multiple stock codes
    separated by Chinese commas or delimiters ('、' or '，').
    """
    if not isinstance(lstscode, str):
        return lstscode
    # Split by Chinese delimiter '、'
    if '、' in lstscode:
        codes = lstscode.split('、')
        parsed_codes = [reformat_lstscode(code) for code in codes]
        return '|'.join(parsed_codes)
    # Split by Chinese comma '，'
    elif '，' in lstscode:
        codes = lstscode.split('，')
        parsed_codes = [reformat_lstscode(code) for code in codes]
        return '|'.join(parsed_codes)
    # Handle single code entry
    else:
        return reformat_lstscode(lstscode)

def extract_a_code(parsed_lstscode):
    """Extracts the A-share stock code (SH, SZ, NE) from a parsed string."""
    if not isinstance(parsed_lstscode, str):
        return parsed_lstscode
    # Find the first A-share code if multiple exist
    if '|' in parsed_lstscode:
        codes = parsed_lstscode.split('|')
        for code in codes:
            if code.startswith('SZ') or code.startswith('SH') or code.startswith('NE'):
                return code
    else:
        if parsed_lstscode.startswith('SZ') or parsed_lstscode.startswith('SH') or parsed_lstscode.startswith('NE'):
            return parsed_lstscode
    return None

def extract_hk_code(parsed_lstscode):
    """Extracts the Hong Kong (HK) stock code from a parsed string."""
    if not isinstance(parsed_lstscode, str):
        return parsed_lstscode
    # Find the first HK code if multiple exist
    if '|' in parsed_lstscode:
        codes = parsed_lstscode.split('|')
        for code in codes:
            if code.startswith('HK'):
                return code
    else:
        if parsed_lstscode.startswith('HK'):
            return parsed_lstscode
    return None

'''
--- Process CNRDS Supplier Data ---
'''
# Create a copy to avoid modifying the original DataFrame, and skip the header row.
cnrds_supplier_name_df = cnrds_company_names.copy().iloc[1:, :]
# Fill missing 'Lstrorn' values with 0 and convert to integer.
cnrds_supplier_name_df['Lstrorn'].fillna(0, inplace=True)
cnrds_supplier_name_df['Lstrorn'] = cnrds_supplier_name_df['Lstrorn'].astype(int)
# Ensure the 'Year' column is of integer type.
cnrds_supplier_name_df['Year'] = cnrds_supplier_name_df['Year'].astype(int)
# Filter out rows with empty company numbers ('Conumb').
cnrds_supplier_name_df = cnrds_supplier_name_df.loc[cnrds_supplier_name_df['Conumb'] != '']

# Standardize the primary stock code ('Scode').
cnrds_supplier_name_df.loc[:, 'Scode'] = cnrds_supplier_name_df['Scode'].apply(add_exchange_prefix)
# Drop rows where 'Conumb' is still null after processing.
cnrds_supplier_name_df.dropna(subset=['Conumb'], inplace=True)

# Apply functions to parse and extract standardized A-share and HK stock codes.
cnrds_supplier_name_df['Parsed_LstScode'] = cnrds_supplier_name_df['LstScode'].apply(parse_LstScode)
cnrds_supplier_name_df['A_LstScode'] = cnrds_supplier_name_df['Parsed_LstScode'].apply(extract_a_code)
cnrds_supplier_name_df['HK_LstScode'] = cnrds_supplier_name_df['Parsed_LstScode'].apply(extract_hk_code)

'''
--- Process CNRDS Customer Data ---
'''
# Create a copy to avoid modifying the original DataFrame, and skip the header row.
cnrds_customer_name_df = cnrds_customer_df.copy().iloc[1:, :]
# Fill missing 'Lstrorn' values with 0 and convert to integer.
cnrds_customer_name_df['Lstrorn'].fillna(0, inplace=True)
cnrds_customer_name_df['Lstrorn'] = cnrds_customer_name_df['Lstrorn'].astype(int)
# Ensure the 'Year' column is of integer type.
cnrds_customer_name_df['Year'] = cnrds_customer_name_df['Year'].astype(int)
# Filter out rows with empty company numbers ('Conumb').
cnrds_customer_name_df = cnrds_customer_name_df.loc[cnrds_customer_name_df['Conumb'] != '']

# Standardize the primary stock code ('Scode').
cnrds_customer_name_df.loc[:, 'Scode'] = cnrds_customer_name_df['Scode'].apply(add_exchange_prefix)
# Drop rows where 'Conumb' is still null after processing.
cnrds_customer_name_df.dropna(subset=['Conumb'], inplace=True)

# Apply functions to parse and extract standardized A-share and HK stock codes.
cnrds_customer_name_df['Parsed_LstScode'] = cnrds_customer_name_df['LstScode'].apply(parse_LstScode)
cnrds_customer_name_df['A_LstScode'] = cnrds_customer_name_df['Parsed_LstScode'].apply(extract_a_code)
cnrds_customer_name_df['HK_LstScode'] = cnrds_customer_name_df['Parsed_LstScode'].apply(extract_hk_code)

# %%
# --- Load Additional Company Data ---
import json

# Load a pre-compiled list of all company names and their associated information.
# This file serves as a master list for matching and enrichment.
all_companies = pd.read_pickle('tables/天眼查所有公司名称_2022_1级所有来源名称.pkl')

# %%
# --- Load and Inspect Processed Supply Chain Data ---

# Example: Read a previously processed JSONL file for a specific year.
# JSONL is a format where each line is a valid JSON object.
with open('tables/一级供应链_2001.jsonl', 'r', encoding='utf-8') as f:
    # Read all lines from the file.
    lines = f.readlines()
    # Parse each line as a separate JSON object.
    data = [json.loads(line) for line in lines]
    # Convert the list of dictionaries into a pandas DataFrame.
    df = pd.DataFrame(data)