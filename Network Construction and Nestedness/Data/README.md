## Data Sources Overview

This project integrates data from three major Chinese financial data platforms:

### CNRDS (China Research Data Services)
- **Type**: Public financial database
- **Content**: 
  - Listed companies' financial reports
  - Supplier names and procurement amounts (`供应商名称及采购额`)
  - Customer names and revenue data (`客户名称及收入`)
  - Corporate governance data
- **Coverage**: Comprehensive financial disclosures from Chinese A-share listed companies
- **Use Case**: Analyzing supply chain relationships from official annual reports

### TinySoft
- **Type**: Public financial data terminal
- **Content**:
  - Stock basic information (`股票基本信息`)
  - Company profiles and listing dates
  - Stock codes and company names mapping
  - Historical market data
- **Coverage**: All Chinese listed companies including Shanghai, Shenzhen, and Beijing exchanges
- **Use Case**: Providing comprehensive stock market reference data

### TYC (TianYanCha)
- **Type**: Business information platform
- **Content**:
  - Company registration details (ID, capital, legal person)
  - Supply chain relationships from public sources
  - Business connections and procurement announcements
  - Non-disclosed supplier/customer data from bidding information
- **Use Case**: Enriching supply chain data beyond official disclosures through public bidding announcements and business records
-  Tianyancha data are accessed under a commercial license. To ensure transparency within this constraint, we have provided a 1% sample of buyer-supplier relationships and validation documentation showing that our extracted links match those displayed on the Tianyancha platform.

The integration of these three sources provides a comprehensive view of Chinese corporate supply chain networks, combining official financial disclosures (CNRDS), market reference data (TinySoft), and extended business intelligence (TianYanCha).