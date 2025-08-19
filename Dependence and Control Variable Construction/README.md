# Documentation Pertaining to the Construction of Dependent and Control Variables

## Introduction

Contained herein is a formal exposition of the methodologies and computational procedures employed for the construction of the dependent and control variables integral to the present research. The accompanying repository is furnished with the requisite computational scripts and antecedent data to facilitate the replication of said variable construction.

## Directory Schema

```
/
|-- Dependent_Variables/
|   |-- Resis1/
|   |   |-- Calculate Resis1.do
|   |   |-- Basic_data.xlsx
|   |   `-- Resis1.xlsx
|   |-- Resis2/
|   |   |-- Calculate Resis2.py
|   |   |-- AF_Actual.xlsx
|   |   |-- FS_Combas.xlsx
|   |   `-- Resis2_only_ratio.xlsx
|   |-- Recov1/
|   |   |-- Calculate_Recov1.py
|   |   |-- FI_T4.xlsx
|   |   |-- CME_Pindex1.xlsx
|   |   `-- Recov1.xlsx
|   `-- Recov2/
|       |-- Calculate_Recov2.py
|       |-- FI_T5.xlsx
|       |-- FAR_Finidx.xlsx
|       `-- Recov2.xlsx
|
|-- Control_Variables/
|   |-- Aggregate Variables.py
|   |-- Control_Variables_Remove_Finance_No_STPT.xlsx
|   |-- FI_T3.xlsx
|   |-- BDT_ManaGovAbil.xlsx
|   |-- HHI_MIndex.xlsx
|   `-- All_Control_Variables_Remove_Finance_No_STPT.xlsx
|
`-- README.md
```

## Variable Construction Methodology

The ensuing section provides a detailed delineation of the construction process for both the dependent and control variables. Each computational script has been designed for autonomous execution within its designated directory, wherein raw data are processed to yield the final analytical variables.

### A. Dependent Variables

Four principal dependent variables were constructed, with the objective of quantifying the capacities for firm resistance and recovery.

#### 1. **Resis1: Supplier Relationship Stability**

- **Definition**: This metric quantifies the relational stability between a given firm and its five principal suppliers. Its operationalization is achieved by calculating the proportion of antecedent-year suppliers that are retained within the cohort of principal suppliers in the current fiscal year.
- **Computational Script**: `Calculate Resis1.do`
- **Methodology**:
  1. Firm-level data pertaining to principal suppliers are initially loaded via the designated Stata script from the source file (`Basic_data.xlsx`).
  2. The dataset is subsequently filtered to retain only those records corresponding to annual data derived from consolidated financial statements, with a specific focus on supplier-related relationships.
  3. A comparative analysis is executed for each corporate entity, contrasting the composition of the five principal suppliers in year `t` against that of year `t-1`.
  4. The final `Resis1` metric is computed as the quotient of the number of suppliers common to both periods and the total number of principal suppliers, which is five.

#### 2. **Resis2: Supplier Bargaining Power**

- **Definition**: This variable serves as a proxy for the negotiating leverage exerted by the focal firm over its suppliers, as inferred from the magnitude of its accounts payable. A diminished ratio of accounts payable to total revenue is interpreted as indicative of augmented supplier bargaining power, thereby signifying a greater degree of resistance emanating from the supply chain.
- **Computational Script**: `Calculate Resis2.py`
- **Methodology**:
  1. Data concerning annual main business revenue (`AF_Actual.xlsx`) and accounts payable (`FS_Combas.xlsx`) are loaded.
  2. A filtration process is applied to the data to isolate records corresponding to annual, consolidated financial statements.
  3. The two datasets are subsequently merged on the basis of firm and year identifiers.
  4. The `Resis2` variable is calculated as the negative natural logarithm of the ratio of accounts payable to main business revenue, expressed mathematically as `-ln(Accounts Payable / Main Business Revenue)`.

#### 3. **Recov1: Inventory Management Efficiency (PPI-Adjusted)**

- **Definition**: This metric is formulated to assess the capacity of a firm to restore its operational efficiency, with a specific focus on inventory management, subsequent to an adjustment for inflationary pressures.
- **Computational Script**: `Calculate_Recov1.py`
- **Methodology**:
  1. Firm-level inventory turnover ratios (`FI_T4.xlsx`) and the national Producer Price Index (PPI) (`CME_Pindex1.xlsx`) are imported.
  2. The inventory dataset undergoes a filtering procedure to retain exclusively annual, consolidated reports.
  3. The turnover data is merged with the PPI data, using the year as the common key.
  4. The original inventory turnover ratios are subjected to an adjustment utilizing the PPI, with the year 2002 established as the base period, for the purpose of controlling for inflationary effects.
  5. `Recov1` is ultimately defined as the natural logarithm of the resultant PPI-adjusted inventory turnover ratio.

#### 4. **Recov2: Firm Operational Resilience**

- **Definition**: This measure is intended to capture the intrinsic operational resilience of a firm. It is quantified as the component of firm performance that remains unexplained by a standard set of firm-specific characteristics and is consequently derived from the residuals of a panel regression analysis.
- **Computational Script**: `Calculate_Recov2.py`
- **Methodology**:
  1. A firm performance metric, designated as `Perform`, is first constructed, defined as the quotient of Earnings Before Interest and Taxes (EBIT) and the total number of employees.
  2. A comprehensive dataset is then assembled through the amalgamation of the performance data with a set of key control variables.
  3. A two-way fixed-effects panel regression is estimated, wherein `Perform` constitutes the dependent variable and the firm characteristics serve as the independent variables. This model incorporates both firm-level and year-level fixed effects.
  4. The `Recov2` variable is defined as the natural logarithm of the residuals yielded by said regression, which represents the idiosyncratic component of firm resilience.

### B. Control Variables

To account for firm-level heterogeneity, a comprehensive set of control variables has been constructed.

- **Aggregation Script**: `Aggregate Variables.py`
- **Methodology**:
  1. A foundational dataset of control variables (`Control_Variables_Remove_Finance_No_STPT.xlsx`) is utilized as a baseline.
  2. The aggregation script systematically integrates supplementary control variables from disparate data sources. These variables include, but are not limited to:
     - **Tangibleness**: The ratio of net fixed assets to total assets, extracted from `FI_T3.xlsx`.
     - **BoardSize**: The total number of directors constituting the board, extracted from `BDT_ManaGovAbil.xlsx`.
     - **HHI**: The Herfindahl-Hirschman Index, a measure of industry concentration, obtained from `HHI_MIndex.xlsx`.
     - **M_Index**: The regional Marketization Index, also obtained from `HHI_MIndex.xlsx`.
  3. The script executes extensive data cleansing and standardization procedures to ensure the integrity and accuracy of the merge operations.
  4. The final, enriched dataset is exported as `All_Control_Variables_Remove_Finance_No_STPT.xlsx`.

## Replication Procedures

To ensure the replicability of the empirical analysis, the following procedures for variable construction are to be executed:

1. **Dependent Variable Generation**: The calculation script situated within each respective sub-folder (`Resis1`, `Resis2`, `Recov1`, `Recov2`) is to be executed to generate the corresponding dependent variable data file. The execution of the `Calculate Resis1.do` script necessitates a Stata environment, whereas all other scripts are executable within a Python environment possessing standard scientific computing libraries.
2. **Control Variable Aggregation**: The `Aggregate Variables.py` script, situated in the `Control_Variables` directory, is to be executed to produce the final, consolidated control variable dataset.
3. **Final Data Amalgamation**: The resultant dependent and control variable files can subsequently be amalgamated to construct the final dataset for subsequent econometric analysis.