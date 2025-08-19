# Supply Chain Network Construction Pipeline

This repository contains a comprehensive pipeline for constructing supply chain networks from Chinese A-share listed companies by integrating financial report data with business information APIs. The pipeline builds complete directed network graphs representing supplier-customer relationships from 2002 to 2022.

## Overall Architecture

The pipeline follows a systematic approach to construct supply chain networks:

```
Financial Reports → Company Identification → Information Enrichment → Relationship Validation → Network Construction
```

### Core Logic Flow

1. **Start with Financial Reports**: We begin with supplier/customer disclosure data from CNRDS (China National Research Data Service) financial reports, which listed companies are required to disclose.

2. **Identify All Companies**: Financial reports mention both listed and non-listed companies as suppliers/customers. We need to identify and enrich information for ALL companies to build a complete network.

3. **Enrich Company Information**: Use TianYanCha (enterprise information platform) API to obtain detailed company profiles, including unique IDs, registration details, and additional relationships not in financial reports.

4. **Validate and Merge**: Combine data from multiple sources, validate relationships, and resolve conflicts between different data sources.

5. **Construct Network**: Build directed graphs where nodes are companies and edges represent supplier-customer relationships.

## Pipeline Complexity

The complexity arises from several challenges:

- **Incomplete Data**: Financial reports only show relationships where listed companies are involved
- **Name Variations**: Same company may appear with different names across sources
- **Data Quality**: Need to filter out candidate lists vs actual relationships
- **Multiple Sources**: Must integrate CNRDS financial reports with TianYanCha web data
- **Temporal Coverage**: Building networks across 20 years of data (2002-2022)

## Detailed Pipeline Walkthrough

### Phase 1: Foundation - Understanding the Baseline

#### Step 1: `step_1_data_preprocessing_pipeline.py`
**Purpose**: Establish the baseline of companies and relationships from financial reports.

**Process**:
- Loads CNRDS financial report data (suppliers and customers disclosed by listed companies)
- Standardizes stock codes across exchanges (Shanghai, Shenzhen, NEEQ, Hong Kong)
- Filters valid companies (excludes ST stocks - special treatment stocks facing delisting risk - and financial sector)
- Identifies which companies need enrichment (those mentioned but not fully identified)

**Key Insight**: Financial reports give us company names but not always unique identifiers. Many suppliers/customers are non-listed companies without stock codes.

**Output**: 
- Filtered supplier/customer datasets by year
- List of companies missing from financial databases

### Phase 2: Company Identification - Transforming Names to Entities

#### Step 2: `step_2_tianyancha_data_collection.py`
**Purpose**: Transform company names into unique, enriched company profiles for listed companies.

**Process**:
- Filters listed companies from TinySoft data
- Queries TianYanCha API for company registration details
- Establishes a solid foundation with listed company data

**Output**: 
- Company profiles with TianYanCha IDs
- Cache files for incremental processing

#### Step 3: `step_3_parallel_company_search_listed_firm.py`
**Purpose**: Scale up the search process through parallelization.

**Process**:
- Searches companies by stock code (more accurate than name search)
- Processes multiple companies simultaneously using multiprocessing
- Saves results incrementally in JSONL format

**Key Insight**: Stock code searches are more accurate than name searches. We prioritize code-based matches.

**Output**: 
- JSONL file with company search results
- Excel file with enriched company data

#### Step 4: `step_4_match_validator.py`
**Purpose**: Resolve conflicts when same company found through different search methods.

**Process**:
- Compares results from code-based vs name-based searches
- Prioritizes stock code matches (higher accuracy)
- Creates unified dataset with quality indicators

**Key Insight**: A company found by stock code match is more reliable than one found by name match.

**Output**: 
- Consolidated company dataset with match quality indicators

### Phase 3: Relationship Discovery - Mapping Business Connections

#### Step 5: `step_5_supply_chain_data_collector.py`
**Purpose**: Discover supplier-customer relationships for all validated companies.

**Process**:
- Queries internal APIs for each company's supply chain relationships
- Implements retry logic for reliability
- Supports incremental processing

**Output**: 
- Pickle files with supply chain relationships for each company

#### Step 6 and 9: `step_6_and_step_9_supply_chain_preprocessor.py`
**Purpose**: Process and clean the discovered relationships.

**Process**:
- Aggregates relationships from individual company files
- Filters by year (focusing on 2022 for the base year)
- Converts traditional to simplified Chinese characters
- Removes government units and invalid entities

**Key Insight**: TianYanCha provides relationships not disclosed in financial reports, significantly expanding our network.

**Output**: 
- Filtered supplier/customer relationships
- Lists of companies for further enrichment

### Phase 4: Data Quality - Ensuring Accuracy

#### Step 7: `step_7_query_supplier_id_and_info.py`
**Purpose**: Enrich supplier and customer companies discovered in relationships.

**Process**:
- **Part I**: Processes companies from TianYanCha sources
- **Part II**: Processes companies from CNRDS financial reports
- Maintains separate data provenance

**Output**: 
- Enriched company profiles for non-listed suppliers/customers

#### Step 8: `step_8_company_match_filter.py`
**Purpose**: Apply strict quality filters to ensure data accuracy.

**Process**:
- Keeps only high-confidence match types
- Removes placeholder and anonymous companies
- Ensures data quality for network construction

**Key Insight**: Many "suppliers" in raw data are actually candidate lists. We must filter these out.

**Output**: 
- Cleaned dataset with validated company matches

### Phase 5: Iterative Refinement - Handling Edge Cases

#### Step 10: `step_10_supplier_customer_enrichment.py`
**Purpose**: Handle special company types requiring additional processing.

**Process**:
- Focuses on trading companies (商行 - trading firms) which require special handling
- Implements connection error recovery
- Processes companies missed in initial rounds

**Output**: 
- Additional enriched company profiles

#### Step 11: `step_11_supply_chain_correction_collector.py`
**Purpose**: Process manually corrected company data.

**Process**:
- Handles companies with data quality issues
- Processes NaN and invalid IDs gracefully
- Ensures high-quality data for complex cases

**Key Insight**: Some companies require manual intervention due to name variations or data quality issues.

**Output**: 
- Supply chain data for manually verified companies

#### Step 12: `step_12_supply_chain_data_collector.py`
**Purpose**: Final collection pass for remaining non-listed companies.

**Process**:
- Processes filtered and validated company lists
- Completes data collection for all identified companies
- Implements comprehensive error handling

**Output**: 
- Complete supply chain relationships for all companies

### Phase 6: Network Assembly - Building the Big Picture

#### Step 13: `step_13_consolidate_all_companies.py`
**Purpose**: Create the definitive company dataset combining all sources.

**Process**:
- Merges listed and non-listed companies
- Deduplicates based on unique TianYanCha IDs
- Prioritizes records with complete information
- Maintains data provenance

**Key Insight**: This becomes our "node list" for the network - every company is a potential node.

**Output**: 
- Master company file with all enriched profiles

#### Step 14: `step_14_supply_chain_network_builder.py`
**Purpose**: Combine relationships from all sources into annual datasets.

**Process**:
- Integrates CNRDS financial reports (2002-2022)
- Adds TianYanCha discovered relationships
- Standardizes relationship attributes across sources
- Processes multiple years in parallel

**Key Insight**: We now have "edge lists" for each year - who supplies whom, when, and how much.

**Output**: 
- Annual supply chain relationship files (`一级供应链_YYYY.jsonl` - "tier 1 supply chain_YYYY.jsonl")

### Phase 7: Final Network - From Data to Graph

#### Step 15: `step_15_build_annual_supply_network.py`
**Purpose**: Transform tabular data into network graphs for analysis.

**Process**:
- Builds directed graphs using igraph library
- **Critical Filter**: Removes candidate lists where one company lists many potential suppliers
- Enriches nodes with company attributes (location, capital, stock code)
- Enriches edges with relationship attributes (amount, date, source)
- Processes all years (2002-2022) in parallel

**Key Insight**: The filtering step is crucial - it removes noise where companies list "potential suppliers" rather than actual relationships.

**Output**: 
- Annual igraph objects saved as pickle files (`supply_chain_graph_tier1_YYYY_filtered_candidates.pkl`)

#### Step 16: `step_16_validate_cnrds_and_tianyancha_supplier_network.py`
**Purpose**: Final validation and quality assurance.

**Process**:
- Validates all stock codes are standardized
- Ensures data consistency across sources
- Prepares data in analysis-ready format

**Output**: 
- Validated and analysis-ready network data

## The Complete Picture

Starting from fragmented financial reports mentioning company names, we build a comprehensive network by:

1. **Identifying** every company mentioned (listed or not)
2. **Enriching** them with unique IDs and attributes
3. **Discovering** additional relationships from web sources
4. **Validating** data quality through multiple filters
5. **Constructing** annual networks with millions of relationships

The result is a complete supply chain network where:
- **Nodes** = Companies (with attributes like location, capital, stock code)
- **Edges** = Supplier-customer relationships (with attributes like amount, date, source)
- **Time** = Annual snapshots from 2002-2022

## Data Flow Summary

```
Raw Financial Data (CNRDS)
    ↓
Company Identification and Standardization
    ↓
API Enrichment (TianYanCha)
    ↓
Relationship Extraction and Validation
    ↓
Network Construction (2002-2022)
    ↓
Graph Objects (igraph format)
```

## Key Features

1. **Scalability**: Processes millions of relationships using parallel processing
2. **Data Quality**: Multiple validation steps ensure high-quality relationships
3. **Completeness**: Integrates multiple data sources for comprehensive coverage
4. **Temporal Analysis**: 20 years of network evolution (2002-2022)
5. **Robustness**: Comprehensive error handling and retry mechanisms

## Output Files

- `tables/一级供应链_YYYY.jsonl` (tier 1 supply chain_YYYY.jsonl): Annual supply chain relationships
- `graph/supply_chain_graph_tier1_YYYY_filtered_candidates.pkl`: Annual network graphs
- `tables/天眼查所有公司名称_2022_1级所有来源名称.pkl` (TianYanCha all company names_2022_tier1_all_sources.pkl): Master company dataset

## Usage

Run the scripts in sequence from Step 1 to Step 16. Each step builds upon the previous ones, creating a comprehensive supply chain network dataset ready for analysis of China's economic interdependencies over two decades.