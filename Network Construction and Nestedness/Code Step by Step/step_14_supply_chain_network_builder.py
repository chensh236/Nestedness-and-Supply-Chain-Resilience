#!/usr/bin/env python3
"""
Tier 1 Supply Chain Network Builder

This module constructs a comprehensive tier 1 supply chain network by integrating
data from multiple sources including financial reports and tianyancha company data.
It processes supplier-customer relationships across multiple years and creates a
unified dataset for supply chain analysis.

The processing pipeline:
1. Load and standardize listed company data with enriched information
2. Process financial report data (CNRDS) for supplier/customer relationships
3. Integrate tianyancha supply chain data for additional relationships
4. Standardize stock codes across different exchanges (SH, SZ, NE, HK)
5. Build year-by-year supply chain networks with multiprocessing
6. Export structured data in JSONL format for further analysis

Key features:
- Handles multiple stock exchanges (Shanghai, Shenzhen, NEEQ, Hong Kong)
- Removes anonymous and placeholder companies
- Parallel processing for multi-year data
- Maintains data provenance (financial reports vs tianyancha)
"""

import pandas as pd
import numpy as np
import os
from multiprocessing import Pool
import json
import warnings
warnings.filterwarnings("ignore", category=UserWarning)

# Create output directory
target_dir = 'tables'
if not os.path.exists(target_dir):
	os.makedirs(target_dir)

# Initialize company list
total_company_list = pd.DataFrame()

def convert_int64_to_int(data):
    """
    Convert numpy int64 to Python int for JSON serialization
    
    Args:
        data: Input data that may be numpy int64
        
    Returns:
        Python int if input was numpy int64, otherwise original data
    """
    if isinstance(data, np.int64):
        return int(data)
    return data

# Load listed company data with enriched information
listed_company = pd.read_pickle('tables/天眼查所有公司名称_2022_1级所有来源名称.pkl')
listed_company = listed_company.loc[:, ['天眼查名称', '天眼查ID', '天眼查注册资本', '天眼查省份', '股票代码', '原始公司名称']]
listed_company.index = listed_company['股票代码']
listed_company.head()

# Select companies with complete information
selected_listed_companies = listed_company.dropna()

# Prepare company list for processing
tianyancha_tianyancha_df = listed_company.copy()
tianyancha_tianyancha_df

# Filter companies with valid IDs
total_company_list = tianyancha_tianyancha_df.loc[tianyancha_tianyancha_df['天眼查ID'].notnull()]
total_company_list.reset_index(drop=True, inplace=True)
total_company_list

'''
Deduplication logic (commented out):
Keeps rows with stock codes when duplicates exist, otherwise keeps first occurrence
'''
# # Deduplication function
# def remove_duplicates(df):
#     df_no_duplicates = df.drop_duplicates(subset='天眼查ID', keep=False)
#     df_duplicates = df[df.duplicated(subset='天眼查ID', keep=False)]
    
#     def choose_row(group):
#         with_stock_code = group.dropna(subset=['股票代码'])
#         if not with_stock_code.empty:
#             return with_stock_code.iloc[0]
#         else:
#             return group.iloc[0]
    
#     chosen_rows = df_duplicates.groupby('天眼查ID').apply(choose_row)
#     result = pd.concat([df_no_duplicates, chosen_rows]).reset_index(drop=True)
#     return result

# # Apply deduplication
# total_company_list = remove_duplicates(total_company_list)

# Convert IDs to integer type
total_company_list['天眼查ID'] = total_company_list['天眼查ID'].astype(int)

# Create lookup lists for company matching
recorded_companies = total_company_list['原始公司名称'].tolist()
tianyancha_recorded_companies = total_company_list['天眼查名称'].tolist()

# Load financial report data
cnrds_dir = 'data/cnrds/'
'''
Financial database supplier/customer data paths:
data/cnrds_2/客户名称及收入/客户名称及收入.xlsx
data/cnrds_2/供应商名称及采购额/供应商名称及采购额.xlsx
'''
# Load supplier data
cnrds_company_names = pd.read_excel('data/cnrds_2/供应商名称及采购额/供应商名称及采购额.xlsx')

# Load customer data
cnrds_customer_df = pd.read_excel('data/cnrds_2/客户名称及收入/客户名称及收入.xlsx')

import re
# Define exchange prefixes for different stock markets
exchange_prefix = {
    'SH': 'SH',  # Shanghai Stock Exchange
    'NE': 'NE',  # NEEQ (National Equities Exchange and Quotations)
    'SZ': 'SZ'   # Shenzhen Stock Exchange
}

# Validate 6-digit stock codes
def is_valid_symbol(symbol):
    """Check if symbol is exactly 6 digits"""
    return re.match(r'^\d{6}$', str(symbol)) is not None

# Validate 5 or 6-digit stock codes (for A-share and HK stocks)
def is_A_HK_valid_symbol(symbol):
    """Check if symbol is 5 or 6 digits (HK stocks can be 5 digits)"""
    return re.match(r'^\d{5,6}$', str(symbol)) is not None

# Add exchange prefix based on stock code pattern
def add_exchange_prefix(symbol):
    """
    Add exchange prefix to stock code based on leading digit
    
    Rules:
    - 5 digits: Hong Kong (HK)
    - Starting with 6 or 9: Shanghai (SH)
    - Starting with 4 or 8: NEEQ (NE)
    - Others: Shenzhen (SZ)
    """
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

# Reformat listed stock code
def reformat_lstscode(code):
    """Remove suffix from stock code and add exchange prefix"""
    if pd.isna(code):
        return code
    code_ = code.split('.')[0]
    return add_exchange_prefix(code_)

# Parse multiple stock codes
def parse_LstScode(lstscode):
    """Parse stock codes separated by Chinese punctuation"""
    if not isinstance(lstscode, str):
        return lstscode
    if '、' in lstscode:
        codes = lstscode.split('、')
        parsed_codes = []
        for code in codes:
            parsed_codes.append(reformat_lstscode(code))
        return '|'.join(parsed_codes)
    elif '，' in lstscode:
        codes = lstscode.split('，')
        parsed_codes = []
        for code in codes:
            parsed_codes.append(reformat_lstscode(code))
        return '|'.join(parsed_codes)
    else:
        return reformat_lstscode(lstscode)

# Extract A-share stock code
def extract_a_code(parsed_lstscode):
    """Extract A-share code from parsed stock codes"""
    if not isinstance(parsed_lstscode, str):
        return parsed_lstscode
    if '|' in parsed_lstscode:
        codes = parsed_lstscode.split('|')
        for code in codes:
            if code.startswith('SZ') or code.startswith('SH') or code.startswith('NE'):
                return code
    else:
        if parsed_lstscode.startswith('SZ') or parsed_lstscode.startswith('SH') or parsed_lstscode.startswith('NE'):
            return parsed_lstscode
    return None

# Extract Hong Kong stock code
def extract_hk_code(parsed_lstscode):
    """Extract HK stock code from parsed stock codes"""
    if not isinstance(parsed_lstscode, str):
        return parsed_lstscode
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
Process financial report supplier data
'''
cnrds_supplier_name_df = cnrds_company_names.copy().iloc[1:, :]
cnrds_supplier_name_df['Lstrorn'].fillna(0, inplace=True)
cnrds_supplier_name_df['Lstrorn'] = cnrds_supplier_name_df['Lstrorn'].astype(int)
cnrds_supplier_name_df['Year'] = cnrds_supplier_name_df['Year'].astype(int)
cnrds_supplier_name_df = cnrds_supplier_name_df.loc[cnrds_supplier_name_df['Conumb'] != '']

# Add exchange prefixes to stock codes
cnrds_supplier_name_df.loc[:, 'Scode'] = cnrds_supplier_name_df['Scode'].apply(add_exchange_prefix)
cnrds_supplier_name_df.dropna(subset=['Conumb'], inplace=True)

# Parse and extract stock codes
cnrds_supplier_name_df['Parsed_LstScode'] = cnrds_supplier_name_df['LstScode'].apply(parse_LstScode)
cnrds_supplier_name_df['A_LstScode'] = cnrds_supplier_name_df['Parsed_LstScode'].apply(extract_a_code)
cnrds_supplier_name_df['HK_LstScode'] = cnrds_supplier_name_df['Parsed_LstScode'].apply(extract_hk_code)

'''
Process financial report customer data
'''
cnrds_customer_name_df = cnrds_customer_df.copy().iloc[1:]
cnrds_customer_name_df['Lstrorn'].fillna(0, inplace=True)
cnrds_customer_name_df['Lstrorn'] = cnrds_customer_name_df['Lstrorn'].astype(int)
cnrds_customer_name_df['Year'] = cnrds_customer_name_df['Year'].astype(int)
cnrds_customer_name_df = cnrds_customer_name_df.loc[cnrds_customer_name_df['Conumb'] != '']

# Add exchange prefixes to stock codes
cnrds_customer_name_df.loc[:, 'Scode'] = cnrds_customer_name_df['Scode'].apply(add_exchange_prefix)
cnrds_customer_name_df.dropna(subset=['Conumb'], inplace=True)

# Parse and extract stock codes
cnrds_customer_name_df['Parsed_LstScode'] = cnrds_customer_name_df['LstScode'].apply(parse_LstScode)
cnrds_customer_name_df['A_LstScode'] = cnrds_customer_name_df['Parsed_LstScode'].apply(extract_a_code)
cnrds_customer_name_df['HK_LstScode'] = cnrds_customer_name_df['Parsed_LstScode'].apply(extract_hk_code)

# Create copies for processing
cnrds_customer_total = cnrds_customer_name_df.copy()
cnrds_supplier_total = cnrds_supplier_name_df.copy()

total_company_list_include_nan = total_company_list.copy()

# Update lookup lists
recorded_companies = total_company_list['原始公司名称'].tolist()
tianyancha_recorded_companies = total_company_list['天眼查名称'].tolist()

def process_annual_report_data(year):
    """
    Process supply chain data for a specific year
    
    Args:
        year: Target year to process
    """
    with open(os.path.join(target_dir, f'一级供应链_{year}.jsonl'), 'a', encoding='utf-8') as supplier_client_file, \
        open(os.path.join(target_dir, '缓存_天眼查公司名称_20240706.jsonl'), 'a', encoding='utf-8') as total_company_file:
        
        result_line = {}
        line_result = {}
        
        # Filter data for target year
        cnrds_customer_df = cnrds_customer_total.loc[cnrds_customer_total['Year'] == year]
        cnrds_supplier_df = cnrds_supplier_total.loc[cnrds_supplier_total['Year'] == year]
        
        # Remove anonymous companies
        any_list = ['***客户', 'AS公司', 'A能源发展有限公司', 'DQ公司', 'GM公司', 'ON公司', 'HBC公司', 'UT公司', 'VC集团', '**部', '0五单位五五一部', '0五单位五五三部', '1/ARC FRANCE 2/0104 AVENUE DUGENERAL DEGAULLE', \
            '30团', 'AM公司', 'AN公司', 'BN公司', 'DH公司', 'EC公司', '']
        cnrds_supplier_df = cnrds_supplier_df.loc[~cnrds_supplier_df['Suplnm'].isin(any_list)]
        cnrds_customer_df = cnrds_customer_df.loc[~cnrds_customer_df['Custnm'].isin(any_list)]
        
        from tqdm import tqdm
        # Process financial report supplier data
        for idx, line in tqdm(cnrds_supplier_df.iterrows()):
            line_result = {}
            listed_company_info = total_company_list_include_nan.loc[total_company_list_include_nan['股票代码'] == line['Scode']]
            
            # Skip if not listed
            if listed_company_info.shape[0] == 0:
                continue
                
            # Set client information (the listed company)
            line_result['client_id'] = listed_company_info['天眼查ID'].values[0]
            line_result['client_name'] = listed_company_info['天眼查名称'].values[0]
            line_result['client_code'] = listed_company_info['股票代码'].values[0]
            line_result['data_source'] = '年报'
            line_result['amt'] = line['Suplpa']
            line_result['ratio'] = line['Suplpart']
            
            # Check if supplier is in our company list
            if line['Suplnm'] in recorded_companies:
                supplier_company_info = total_company_list.loc[total_company_list['原始公司名称'] == line['Suplnm']]
                line_result['supplier_id'] = supplier_company_info['天眼查ID'].values[0]
                line_result['supplier_name'] = supplier_company_info['天眼查名称'].values[0]
                line_result['supplier_code'] = supplier_company_info['股票代码'].values[0]
            else:
                line_result['supplier_name'] = line['Suplnm']
                # Record new company for future enrichment
                total_company_file.write(json.dumps({'原始公司名称': line['Suplnm']}, ensure_ascii=False) + '\n')
                line_result['supplier_id'] = np.nan
                line_result['supplier_code'] = np.nan
            
            line_result['table'] = 'supplier'
            result_line = {k: convert_int64_to_int(v) for k, v in line_result.items()}
            supplier_client_file.write(json.dumps(result_line, ensure_ascii=False) + '\n')
            
        # Process financial report customer data (reverse direction)
        for idx, line in cnrds_customer_df.iterrows():
            line_result = {}
            listed_company_info = total_company_list_include_nan.loc[total_company_list_include_nan['股票代码'] == line['Scode']]
            
            # Skip if not listed
            if listed_company_info.shape[0] == 0:
                continue
                
            # Set supplier information (the listed company)
            line_result['supplier_id'] = listed_company_info['天眼查ID'].values[0]
            line_result['supplier_name'] = listed_company_info['天眼查名称'].values[0]
            line_result['supplier_code'] = listed_company_info['股票代码'].values[0]
            line_result['data_source'] = '年报'
            line_result['amt'] = line['Custinc']
            line_result['ratio'] = line['Custincrt']
            
            # Check if customer is in our company list
            if line['Custnm'] in recorded_companies:
                client_company_info = total_company_list.loc[total_company_list['原始公司名称'] == line['Custnm']]
                line_result['client_id'] = client_company_info['天眼查ID'].values[0]
                line_result['client_name'] = client_company_info['天眼查名称'].values[0]
                line_result['client_code'] = client_company_info['股票代码'].values[0]
            else:
                line_result['client_name'] = line['Custnm']
                # Record new company for future enrichment
                total_company_file.write(json.dumps({'原始公司名称': line['Custnm']}, ensure_ascii=False) + '\n')
                line_result['client_id'] = np.nan
                line_result['client_code'] = np.nan
                
            line_result['table'] = 'customer'
            result_line = {k: convert_int64_to_int(v) for k, v in line_result.items()}
            supplier_client_file.write(json.dumps(result_line, ensure_ascii=False) + '\n')

# Process multiple years in parallel
with Pool() as pool:
    years = list(range(2001, 2023))
    pool.map(process_annual_report_data, years)

from tqdm import tqdm
# Directory containing tianyancha supply chain data
father_path = 'data/tianyancha/supply_chain_data/tmp'


'''
Process tianyancha supply chain data
'''
def process_tianyancha_data(year):
    """
    Process tianyancha supply chain data for a specific year
    
    Args:
        year: Target year to process
    """
    with open(os.path.join(target_dir, f'一级供应链_{year}.jsonl'), 'a', encoding='utf-8') as supplier_client_file, \
        open(os.path.join(target_dir, '缓存_天眼查公司名称_20240706.jsonl'), 'a', encoding='utf-8') as total_company_file:
        
        result_line = {}
        for idx, line in tqdm(selected_listed_companies.iterrows()):
            pkl_file = os.path.join(father_path, str(int(line['天眼查ID'])) + '.pkl')
            if not os.path.exists(pkl_file):
                continue
            
            # Load company relationship data
            df = pd.read_pickle(pkl_file)
            df = df.loc[df['announcement_date'].notnull()]
            # Exclude annual report data (use tianyancha data only)
            df = df.loc[df['data_source'] != '年报']
            df['股票代码'] = line['股票代码']
            df['股票天眼查ID'] = line['天眼查ID']
            df['股票天眼查名称'] = line['天眼查名称']
            df = df.loc[df['announcement_date'].str.contains(f'{year}')]

            # Separate supplier and client tables
            supplier_table = None
            client_table = None
            if 'client_name' in df.columns and 'supplier_name' in df.columns:
                client_table = df.loc[df['supplier_name'].isnull()]
                supplier_table = df.loc[df['client_name'].isnull()]
            else:
                client_table = supplier_table = df
                
            # Process supplier relationships
            if 'supplier_name' in df.columns:
                for idx_supplier, supplier_line in supplier_table.iterrows():
                    result_line = {}
                    # Check if supplier is in our records
                    if supplier_line['supplier_name'] in recorded_companies:
                        supplier_company_info = total_company_list.loc[total_company_list['原始公司名称'] == supplier_line['supplier_name']]
                        result_line['supplier_id'] = supplier_company_info['天眼查ID'].values[0]
                        result_line['supplier_name'] = supplier_company_info['天眼查名称'].values[0]
                        result_line['supplier_code'] = supplier_company_info['股票代码'].values[0]
                    elif supplier_line['supplier_name'] in tianyancha_recorded_companies:
                        supplier_company_info = total_company_list.loc[total_company_list['天眼查名称'] == supplier_line['supplier_name']]
                        result_line['supplier_id'] = supplier_company_info['天眼查ID'].values[0]
                        result_line['supplier_name'] = supplier_company_info['天眼查名称'].values[0]
                        result_line['supplier_code'] = supplier_company_info['股票代码'].values[0]
                    else:
                        result_line['supplier_name'] = supplier_line['supplier_name']
                        total_company_file.write(json.dumps({'原始公司名称': supplier_line['supplier_name']}, ensure_ascii=False) + '\n')
                        result_line['supplier_id'] = np.nan
                        result_line['supplier_code'] = np.nan
                        
                    result_line['client_name'] = supplier_line['股票天眼查名称']
                    result_line['client_id'] = supplier_line['股票天眼查ID']
                    result_line['client_code'] = supplier_line['股票代码']
                    result_line['data_source'] = supplier_line['data_source']
                    result_line['amt'] = supplier_line['amt']
                    result_line['ratio'] = supplier_line['ratio']
                    result_line['announcement_date'] = supplier_line['announcement_date']
                    result_line['table'] = 'supplier'
                    result_line = {k: convert_int64_to_int(v) for k, v in result_line.items()}
                    supplier_client_file.write(json.dumps(result_line, ensure_ascii=False) + '\n')
                    
            # Process client relationships
            if 'client_name' in df.columns:
                for idx_client, client_line in client_table.iterrows():
                    result_line = {}
                    if client_line['client_name'] in recorded_companies:
                        client_company_info = total_company_list.loc[total_company_list['原始公司名称'] == client_line['client_name']]
                        result_line['client_id'] = client_company_info['天眼查ID'].values[0]
                        result_line['client_name'] = client_company_info['天眼查名称'].values[0]
                        result_line['client_code'] = client_company_info['股票代码'].values[0]
                    elif client_line['client_name'] in tianyancha_recorded_companies:
                        client_company_info = total_company_list.loc[total_company_list['天眼查名称'] == client_line['client_name']]
                        result_line['client_id'] = client_company_info['天眼查ID'].values[0]
                        result_line['client_name'] = client_company_info['天眼查名称'].values[0]
                        result_line['client_code'] = client_company_info['股票代码'].values[0]
                    else:
                        result_line['client_name'] = client_line['client_name']
                        total_company_file.write(json.dumps({'原始公司名称': client_line['client_name']}, ensure_ascii=False) + '\n')
                        result_line['client_id'] = np.nan
                        result_line['client_code'] = np.nan
                        
                    result_line['supplier_name'] = client_line['股票天眼查名称']
                    result_line['supplier_id'] = client_line['股票天眼查ID']
                    result_line['supplier_code'] = client_line['股票代码']
                    result_line['data_source'] = client_line['data_source']
                    result_line['amt'] = client_line['amt']
                    result_line['ratio'] = client_line['ratio']
                    result_line['announcement_date'] = client_line['announcement_date']
                    result_line['table'] = 'customer'
                    result_line = {k: convert_int64_to_int(v) for k, v in result_line.items()}
                    supplier_client_file.write(json.dumps(result_line, ensure_ascii=False) + '\n')

# Process historical years and 2023 supplement
with Pool() as pool:
    years = list(range(2001, 2023))
    pool.map(process_tianyancha_data, years)