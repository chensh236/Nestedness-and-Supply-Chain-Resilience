# Supplier Concentration Data Documentation

## Overview
This pickle file contains supplier concentration indices calculated for Chinese A-share listed companies. The concentration measure quantifies the degree to which a firm depends on a small number of dominant upstream partners.

## Data Fields

| Field Name | Type | Description |
|------------|------|-------------|
| **股票代码** (Stock Code) | String | 6-digit stock code of the A-share listed company |
| **会计年度** (Fiscal Year) | Integer | Accounting year (format: YYYY) |
| **供应商集中度** (Supplier Concentration) | Float | Herfindahl index value ranging from 0 to 1 |

## Interpretation
- **Values close to 1**: Heavy reliance on a single dominant supplier or very few suppliers
- **Values close to 0**: Purchases are evenly distributed among a larger set of suppliers
- **Typical range**: Most firms fall between 0.1 and 0.6