# README

## Supply Network Sampling - Changjiang Securities Case Study

This repository contains data and code for sampling supplier relationships of Changjiang Securities Company Limited (Stock Code: 000783.SZ) from supply network databases.

Case study URL: [Changjiang Securities - Tianyancha](https://www.tianyancha.com/company/251810094)

## Files Description

### 1. Raw Data from Tianyancha
**File:** `【天眼查】供应商-长江证券股份有限公司(0818W99081815261755526628685).xlsx`

This is the original supplier data file downloaded directly from Tianyancha (天眼查), a major Chinese corporate information platform. We retain the Chinese filename to preserve the original format and unique identifier, ensuring reproducibility for readers who wish to download the same dataset independently.

**English Version:** `EN-tianyancha_suppliers_changjiang_securities.xlsx`  
A translated version of the Tianyancha data with company names and key fields in English for non-Chinese readers.

### 2. Cleaned Sample from Database
**File:** `changjiang_2022_suppliers_cleaned.csv`

This file contains supplier data for Changjiang Securities sampled from our comprehensive supply network database for the year 2022. The data has been cleaned to:
- Remove customer relationships (retaining only supplier relationships)
- Exclude self-referential records
- Standardize firm identifiers and relationship types

**English Version:** `EN-changjiang_2022_suppliers_cleaned.csv`  
An English-translated version with supplier names and industry classifications translated for international accessibility.

### 3. Sampling Script
**File:** `sample_suppliers_of_listed_data.py`

Python script used to extract and clean supplier data from the supply network database. The script:
- Loads supply network data from JSONL format
- Filters for specific listed company (Changjiang Securities)
- Removes customer records and circular references
- Exports cleaned supplier sample to CSV

### 4. Data Comparison Analysis
**File:** `compare_suppliers.ipynb`

Jupyter notebook that performs systematic comparison between Tianyancha data and our database sample. The analysis:
- Identifies matching suppliers across both sources
- Calculates coverage rates and data completeness metrics
- Highlights discrepancies (suppliers appearing in only one source)
- Generates detailed comparison report in Excel format

This comparison validates our sampling methodology and reveals potential data quality issues such as incomplete disclosure or time-varying supplier relationships.

## Language Versions

To facilitate international collaboration and review, we provide both Chinese and English versions of the data files:

- **Chinese versions** preserve original company names and maintain data integrity for verification against official sources
- **English versions** (prefixed with "EN-") provide translations of company names and key fields while retaining original identifiers for cross-reference

## Data Comparison

The two data sources (Tianyancha raw file and database sample) enable cross-validation of supplier relationships. Discrepancies between sources help identify:
- Disclosure completeness issues
- Time-varying supplier relationships
- Data source reliability

## Usage

To run the comparison analysis:

```jupyter
jupyter notebook compare_suppliers.ipynb
```

Ensure the input file paths are correctly configured in both scripts.

## Requirements

- Python 3.7+
- pandas
- pathlib (standard library)
- jupyter (for comparison notebook)
- openpyxl (for Excel output)

## Notes

- The Tianyancha file includes the company's unique identifier in the filename for traceability
- Database sampling focuses on 2022 to capture recent supply network structure
- Both datasets are provided for transparency and methodological validation
- English translations are provided for reference but original Chinese names should be used for official verification