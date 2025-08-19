"""
Company Match Type Filter and Validator

This module filters and validates company matching results from external business
information APIs. It ensures data quality by keeping only high-confidence matches
and removing placeholder or anonymous entries.

The filtering process:
1. Load enriched company data with API matching results
2. Identify and keep only high-confidence match types
3. Remove placeholder and anonymous company entries
4. Export cleaned dataset for downstream analysis
"""
# %%
import pandas as pd

# Load enriched company data with matching results
company_names_cnres = pd.read_excel('data/tianyancha/cnrds_天眼查非上市公司名称_2022.xlsx')

# Inspect unique match types in the dataset
set(company_names_cnres['天眼查匹配类型'].values)

# %%
# Filter for valid matching types
# Keep only high-confidence matches based on matching criteria
company_names_cnres_filtered = company_names_cnres.dropna().loc[
    (company_names_cnres['天眼查匹配类型'] == '英文名匹配') |           # English name match
    (company_names_cnres['天眼查匹配类型'] == '品牌匹配') |             # Brand name match
    (company_names_cnres['天眼查匹配类型'] == '公司信息匹配') |         # Company info match
    (company_names_cnres['天眼查匹配类型'] == '历史名称匹配') |         # Historical name match
    (company_names_cnres['天眼查匹配类型'] == '公司名称匹配') |         # Company name match
    (company_names_cnres['天眼查匹配类型'] == '公司名称拼音匹配')       # Company name pinyin match
]


# %%
# Remove placeholder and anonymous company entries
# These represent incomplete or masked data that should be excluded
drop_list = ['DQ公司', 'GM公司', 'ON公司', 'HBC公司', 'UT公司', 'VC集团']
company_names_cnres_filtered = company_names_cnres_filtered.loc[
    ~company_names_cnres_filtered['原始公司名称'].isin(drop_list)
]

# %%
# Export filtered dataset with validated matches
company_names_cnres_filtered.to_excel('data/tianyancha/cnrds_天眼查非上市公司名称_2022_已筛选.xlsx')