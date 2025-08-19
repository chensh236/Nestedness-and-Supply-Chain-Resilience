# Nestedness Analysis for Supply Chain Networks

This module computes nestedness metrics for supply chain networks to measure the hierarchical organization and structural patterns of supplier-customer relationships.

## Overview

Nestedness is a network property originally developed in ecology to describe species-habitat relationships, where it measures how the connections of less-connected nodes are subsets of those of more-connected nodes. In supply chain networks, high nestedness indicates a hierarchical structure where specialized suppliers tend to serve subsets of the customers served by more diversified suppliers.

## Scripts

### 1. `generate_nestedness.py`

**Purpose**: Computes comprehensive nestedness metrics for all companies in the supply chain network across multiple years.

**Key Features**:
- Processes supply chain networks from 2002-2022
- Creates subgraphs for each company including:
  - Supplier subgraph: Company and its upstream suppliers (with depth control)
  - Customer subgraph: Company and its downstream customers (with depth control)
  - Combined subgraph: Both suppliers and customers
- Computes multiple nestedness metrics including NODF, S-NODF, JDM-NODF, and normalized variants
- Implements parallel processing for efficiency
- Handles memory management for large-scale computations

**Process**:
1. Loads annual supply chain network graphs
2. For each listed company, extracts local subgraphs up to specified depth
3. Computes overlap matrices between nodes
4. Calculates various nestedness metrics based on overlap patterns
5. Saves results incrementally to handle large datasets

**Output**: 
- Excel file with nestedness metrics for all companies across all years
- Separate sheets for supplier, customer, and combined network metrics

### 2. `draw_nestedness_fig.py`

**Purpose**: Visualizes supply chain network structures for companies with extreme nestedness values.

**Key Features**:
- Creates network visualizations comparing high vs low nestedness companies
- Implements depth-controlled network traversal
- Distinguishes focal company (dark blue, large) from partners (light gray, small)
- Removes duplicate edges for clarity
- Limits maximum nodes to ensure readable visualizations

**Process**:
1. Identifies companies with minimum and maximum nestedness scores
2. Extracts their supply chain subgraphs
3. Applies spring layout algorithm with focal company fixed at center
4. Generates publication-quality network visualizations

**Output**: 
- PNG images showing network structure differences between high/low nestedness companies

## Nestedness Metrics Explained

The implementation computes several complementary nestedness metrics:

### NODF (Nestedness based on Overlap and Decreasing Fill)
- Measures how much the neighborhoods of lower-degree nodes are contained within those of higher-degree nodes
- Separately computed for rows (suppliers) and columns (customers)
- Values range from 0 (no nestedness) to 1 (perfect nestedness)

### S-NODF (Stable NODF)
- Enhanced version that includes node pairs with equal degrees
- More stable to small network perturbations
- Better suited for dynamic supply chain analysis

### JDM-NODF
- Uses different normalization considering both nodes' degrees
- Allows node-level contribution analysis
- Useful for identifying key players in nested structures

### Normalized NODF
- Compares observed nestedness against null model expectations
- Accounts for degree distribution effects
- Reveals nestedness beyond what's expected from network density

## Key Implementation Details

### Subgraph Extraction
- **Depth parameter**: Controls how many hops from focal company to include
- **Depth = 3** (default): Includes suppliers' suppliers' suppliers
- **Depth = -1**: Traces entire connected component (with node limit)

### Memory Management
- Processes companies incrementally
- Saves results to JSONL during computation
- Implements hash-based duplicate detection
- Cleans up large objects after processing

### Edge Handling
- Removes duplicate edges to avoid inflated overlap calculations
- Maintains directionality for accurate supplier-customer relationships

## Practical Interpretation

**High Nestedness** in supply chain networks indicates:
- Hierarchical organization with generalist-specialist structure
- Core suppliers/customers serving many partners
- Peripheral firms connected mainly to core firms
- Potentially more robust to targeted disruptions

**Low Nestedness** suggests:
- More modular or compartmentalized structure
- Specialized supplier-customer clusters
- Less hierarchical organization
- Different resilience properties

## Usage

1. Ensure supply chain network graphs are available in `../graph/` directory
2. Run `generate_nestedness.py` to compute metrics for all companies
3. Use `draw_nestedness_fig.py` to visualize specific companies of interest
4. Analyze results in the generated Excel file

The nestedness analysis provides insights into the structural organization of supply chains, helping identify hierarchical patterns and potential vulnerabilities in the network.