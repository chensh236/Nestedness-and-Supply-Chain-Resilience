#!/usr/bin/env python3
"""
Supply Chain Data Integration and Analysis Pipeline

This module integrates and processes supply chain relationship data from multiple sources
to create a comprehensive dataset of supplier-customer relationships. It combines data
from web-scraped sources and financial report disclosures to identify and validate
business relationships.

The processing pipeline:
1. Load and validate supply chain data from web-scraped sources
2. Filter and clean company names (remove government units, keep only business entities)
3. Cross-reference with financial report data (CNRDS) to identify gaps
4. Extract non-listed companies from both sources for further enrichment
5. Create consolidated lists for downstream analysis

Key outputs:
- Filtered supplier/customer relationships for the target year
- List of companies not found in financial databases
- Separate lists for web-scraped vs financial report sources
"""

# %% [markdown]
# # Process Supply Chain Relationship Data

# %%
import requests
import pandas as pd
from tqdm import tqdm
import json
import os
import numpy as np
from tqdm import tqdm
import time

# Load company dataset with validated search results
stock_info_filter = pd.read_excel('data/tianyancha/天眼查搜索结果_根据公司名称与股票代码.xlsx')

# %%
# Check downloaded files in the staging directory
father_path = 'data/tianyancha/supply_chain_data/tmp'
files_l = os.listdir(father_path)
files_l.sort()
files_l = [item.split('.')[0] for item in files_l]

# %%
# Mark companies as downloaded or not downloaded
for idx, line in stock_info_filter.iterrows():
	if str(line['天眼查ID']) not in files_l:
		stock_info_filter.loc[idx, '是否已下载'] = 0
	else:
		stock_info_filter.loc[idx, '是否已下载'] = 1


# %%
# Filter to keep only downloaded companies
stock_info_filter = stock_info_filter.loc[stock_info_filter['是否已下载'] == 1]

# %% [markdown]
# # Analyze Supplier and Customer Relationships

# %%
stock_info_filter.shape

# %%
# Aggregate supplier and customer information from individual files
supplier_info = pd.DataFrame()
for idx, line in tqdm(stock_info_filter.iterrows()):
    pkl_file = os.path.join(father_path, str(line['天眼查ID']) + '.pkl')
    if not os.path.exists(pkl_file):
        continue
    df = pd.read_pickle(pkl_file)
    # Keep only records with valid announcement dates
    df = df.loc[df['announcement_date'].notnull()]
    # Exclude annual report data due to quality considerations
    df = df.loc[df['data_source'] != '年报']
    # Add stock information for tracking
    df['股票代码'] = line['股票代码']
    df['股票天眼查ID'] = line['天眼查ID']
    df['股票天眼查名称'] = line['天眼查名称']
    # Filter for specific year (2022)
    df = df.loc[df['announcement_date'].str.contains('2022')]
    supplier_info = pd.concat([supplier_info, df])

# %%
# Example: Check data for specific stock code
supplier_info.loc[supplier_info['股票代码'] == 'SH600011']

# %%
supplier_info.shape

# %%
# Save non-disclosure data for the target year
supplier_info.to_pickle('data/tianyancha/supply_chain_data/天眼查非披露数据_2022.pkl')

# %%
# Load the saved data
supplier_info = pd.read_pickle('data/tianyancha/supply_chain_data/天眼查非披露数据_2022.pkl')

# %%
# Convert traditional Chinese to simplified Chinese for consistency
from zhconv import convert
supplier_info = supplier_info.fillna('')
supplier_info['supplier_name'] = supplier_info['supplier_name'].apply(lambda x: convert(x, 'zh-cn'))
supplier_info['client_name'] = supplier_info['client_name'].apply(lambda x: convert(x, 'zh-cn'))

# %% [markdown]
# ## Filter Valid Business Entities (Exclude Government Units)

# %%
# Define keywords that indicate valid business entities
contained_word_list = ['集团', '公司', '店', '水电', '经营部', '厂', '商行']
pattern = '|'.join(contained_word_list)
# Filter rows containing any of the specified keywords
supplier_info_filtered = supplier_info.loc[
    supplier_info['client_name'].str.contains(pattern) |
    supplier_info['supplier_name'].str.contains(pattern)
]



# %%
# Extract unique company names from filtered data
tianyancha_names = list(set(supplier_info_filtered['client_name'].dropna().unique()) | set(supplier_info_filtered['supplier_name'].dropna().unique()))
tianyancha_names.sort()


# %%
len(tianyancha_names)

# %% [markdown]
# # Cross-reference with Financial Database Records

# %%
# Load companies already identified in financial database
cnrds_company_names = pd.read_excel('data/tianyancha/cnrds_天眼查非上市公司名称_2022_已筛选.xlsx')
cnrds_company_names = set(cnrds_company_names['天眼查名称'].values)

# %%
# Find companies not in the financial database
tianyancha_names = list(set(tianyancha_names) - cnrds_company_names)
tianyancha_names.sort()


# %%
len(tianyancha_names)

# %%
# Export company list for further processing
with open('天眼查供应商客户信息.txt', 'w') as f:
	for item in tianyancha_names:
		f.write(item + '\n')

# %%
# Save as pickle for programmatic access
pd.DataFrame(tianyancha_names, columns=['原始公司名称']).to_pickle('data/天眼查_供应商客户原始公司列表_2022_商行.pkl')

# %% [markdown]
# # Process Financial Report Data

# %%
# Load financial report data for analysis
cnrds_dir = 'data/cnrds/'
target_year = 2022
'''
Financial database supplier/customer relationships
'''
# Load supplier data
cnrds_supplier_df = pd.read_excel(os.path.join(cnrds_dir, 'filtered_供应商名称及采购额', f'供应商名称及采购额_{target_year}.xlsx'))

# Load customer data
cnrds_customer_df = pd.read_excel(os.path.join(cnrds_dir, 'filtered_客户名称及收入', f'客户名称及收入_{target_year}.xlsx'))


# %% [markdown]
# ## Remove Anonymous Company Entries

# %%
# List of anonymous or placeholder company names to exclude
any_list = ['***客户', 'AS公司', 'A能源发展有限公司', 'DQ公司', 'GM公司', 'ON公司', 'HBC公司', 'UT公司', 'VC集团']
cnrds_supplier_df = cnrds_supplier_df.loc[~cnrds_supplier_df['Suplnm'].isin(any_list)]
cnrds_customer_df = cnrds_customer_df.loc[~cnrds_customer_df['Custnm'].isin(any_list)]

# %%
# Verify removal of anonymous entries
cnrds_supplier_df.loc[cnrds_supplier_df['Suplnm'] == '***客户']
cnrds_customer_df.loc[cnrds_customer_df['Custnm'] == '***客户']

# %%
# Count unique customers and suppliers
cc = list(set(cnrds_customer_df['Custnm'].values))
cc.sort()

sc = list(set(cnrds_supplier_df['Suplnm'].values))
sc.sort()
len(cc), len(sc)

# %% [markdown]
# ## Create Non-Listed Company Reference Table

# %%
# Extract non-listed companies from the dataset
company_list = list(set(cnrds_customer_df.loc[cnrds_customer_df['A_LstScode'].isnull(), 'Custnm'].values) | set(cnrds_supplier_df.loc[cnrds_supplier_df['A_LstScode'].isnull(), 'Suplnm'].values))
company_list.sort()
len(company_list)

# %%
# Save non-listed company list for further analysis
pd.DataFrame(company_list, columns=['原始公司名称']).to_pickle('data/cnrds_供应商客户原始公司列表_2022.pkl')

# %%
# Export to text file for manual review
with open('cnrds供应商客户信息.txt', 'w') as f:
	for item in company_list:
		f.write(item + '\n')

# %%
# Display customer dataframe structure
cnrds_customer_df