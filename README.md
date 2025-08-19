# Supply Chain Network Construction and Digitalization Study

## Overview

This repository presents a comprehensive pipeline for constructing and analyzing supply chain networks from Chinese A-share listed companies. The repository integrates financial report data with business information APIs to build directed network graphs, representing supplier-customer relationships from 2002 to 2022. Additionally, it explores the role of digitalization and supplier concentration in shaping supply chain resilience.

## Repository Structure

```
📂 Project/
│
├── Dependence and Control Variable Construction/
│   ├── ControlVariables/
│   ├── Recov1/
│   ├── Recov2/
│   ├── Resis1/
│   └── Resis2/
│
├── Moderator/
│   ├── Digitalization/
│   └── Supplier Concentration/
│
├── Network Construction and Nestedness/
│   ├── Code Step by Step/
│   ├── Data/
│   ├── Nestedness Calculation/
│   ├── Statistical Descriptions of Supplier-Buyer Relationship/
│   └── .DS_Store
│
├── Sample Figure/
│
├── Tests/
│   ├── Codes/
│   └── Tables/
│
└── README.md
```

## Key Features

* **Data Processing**: From raw data extraction to final network metrics and supply chain relationships.
* **Network Construction**: Builds supply chain networks by linking suppliers and customers from multiple data sources.
* **Digitalization Impact**: Evaluates the role of digitalization in moderating supply chain resilience.
* **Supplier Concentration**: Assesses how supplier concentration influences firm performance and resilience.
* **Verification**: All scripts and data are provided to allow independent verification of results.

## Core Logic Flow

1. **Start with Financial Reports**: We extract supplier/customer relationship data from CNRDS financial reports, mandatory for listed companies.
2. **Identify All Companies**: We identify and enrich information for all companies, including non-listed firms.
3. **Enrich Company Data**: Use the TianYanCha API to obtain detailed company profiles.
4. **Validate and Merge**: Validate and merge data from various sources to ensure consistency and completeness.
5. **Construct Network**: Build directed supply chain networks where nodes represent companies and edges represent relationships.

## Data Sources Overview

* **CNRDS (China National Research Data Service)**: Provides financial disclosures of listed companies, including supplier and customer relationships.
* **TinySoft**: Provides company basic information such as stock codes and company profiles.
* **TianYanCha (TYC)**: Enriches data with additional company details and supply chain relationships, especially those not disclosed in financial reports.

## Methodology and Data Flow

The data processing pipeline is organized in several phases, each focusing on a specific task:

* **Phase 1: Data Preprocessing**: Standardizes stock codes and filters out invalid companies.
* **Phase 2: Company Identification**: Transforms company names into unique profiles using the TianYanCha API.
* **Phase 3: Relationship Discovery**: Extracts supplier-customer relationships from financial data and enriches them with external information.
* **Phase 4: Data Quality Assurance**: Ensures that the data collected is accurate and valid for network construction.
* **Phase 5: Network Assembly**: Consolidates all company and relationship data to build annual supply chain networks.
* **Phase 6: Network Analysis**: Uses nestedness and other metrics to analyze network structures and their impact on supply chain resilience.

## Digitalization Proxy

We use a text-based digitalization proxy derived from the annual reports of firms. This proxy captures the emphasis on digital technologies like AI, blockchain, and big data, based on the frequency of related terms in the Management Discussion and Analysis (MD\&A) sections of the reports.

**Limitations**:

* The proxy is based on disclosed managerial emphasis and may undercount quiet adopters or overcount rhetorical claims.
* This method is widely used in the literature, as there are no standardized financial metrics for digital assets.

## Key Metrics for Network Analysis

### **Nestedness**:

We compute several nestedness metrics to examine the hierarchical nature of supply chain networks, including NODF, S-NODF, and JNODF. High nestedness indicates a hierarchical supply chain with specialized suppliers serving a subset of generalist suppliers' customers.

### **Supplier Concentration**:

This metric quantifies the extent to which a firm relies on a small number of suppliers. High concentration indicates greater dependence on a few key suppliers, which can affect resilience.

## Output Files

* **Annual Supply Chain Relationships**: Files in JSONL format for each year (e.g., `一级供应链_YYYY.jsonl`).
* **Network Graphs**: Network visualizations in `.png` format, saved using the igraph library.

