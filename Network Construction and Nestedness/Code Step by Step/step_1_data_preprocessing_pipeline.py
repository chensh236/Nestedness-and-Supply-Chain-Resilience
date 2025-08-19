#!/usr/bin/env python3
"""
Supply Chain Data Preprocessor and Integration Pipeline

This module prepares and integrates supply chain data from multiple financial databases
(CNRDS and CSMAR) for knowledge graph construction. It handles data standardization,
stock code formatting, and relationship extraction.

Main objectives:
1. Identify and standardize company nodes from CNRDS financial data
2. Process stock codes across different exchanges (Shanghai, Shenzhen, NEEQ, Hong Kong)
3. Extract supplier-customer relationships from financial reports
4. Identify companies requiring supplementary data collection
5. Create structured datasets for knowledge graph construction

Data flow:
- Input: Raw financial data from CNRDS and CSMAR databases
- Process: Standardize stock codes, extract relationships, filter by year
- Output: Cleaned datasets ready for supply chain network analysis
"""

import pandas as pd
import re
import os
from typing import Optional, List, Dict, Any
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Set target year for analysis
TARGET_YEAR = 2022

class StockCodeProcessor:
    """
    Handles standardization of stock codes across different exchanges
    """
    
    @staticmethod
    def is_valid_symbol(symbol: str) -> bool:
        """Check if symbol is exactly 6 digits"""
        return re.match(r'^\d{6}$', str(symbol)) is not None
    
    @staticmethod
    def is_a_hk_valid_symbol(symbol: str) -> bool:
        """Check if symbol is 5 or 6 digits (HK stocks can be 5 digits)"""
        return re.match(r'^\d{5,6}$', str(symbol)) is not None
    
    @staticmethod
    def add_exchange_prefix(symbol: str) -> str:
        """
        Add exchange prefix to stock code based on leading digit pattern
        
        Rules:
        - 5 digits: Hong Kong Stock Exchange (HK)
        - Starting with 6 or 9: Shanghai Stock Exchange (SH)
        - Starting with 4 or 8: National Equities Exchange and Quotations (NE)
        - Others: Shenzhen Stock Exchange (SZ)
        """
        if pd.isna(symbol) or not StockCodeProcessor.is_a_hk_valid_symbol(symbol):
            return symbol
            
        if len(symbol) == 5:
            return 'HK' + symbol
        elif symbol.startswith('6') or symbol.startswith('9'):
            return 'SH' + symbol
        elif symbol.startswith('4') or symbol.startswith('8'):
            return 'NE' + symbol
        else:
            return 'SZ' + symbol
    
    @staticmethod
    def reformat_lstscode(code: str) -> str:
        """Remove suffix from stock code and add exchange prefix"""
        if pd.isna(code):
            return code
        code_clean = code.split('.')[0]
        return StockCodeProcessor.add_exchange_prefix(code_clean)
    
    @staticmethod
    def parse_lst_scode(lstscode: str) -> str:
        """Parse multiple stock codes separated by Chinese punctuation"""
        if not isinstance(lstscode, str):
            return lstscode
            
        # Handle different Chinese separators
        if '、' in lstscode:
            codes = lstscode.split('、')
        elif '，' in lstscode:
            codes = lstscode.split('，')
        else:
            return StockCodeProcessor.reformat_lstscode(lstscode)
        
        # Process and join codes
        parsed_codes = [StockCodeProcessor.reformat_lstscode(code) for code in codes]
        return '|'.join(parsed_codes)
    
    @staticmethod
    def extract_a_share_code(parsed_lstscode: str) -> Optional[str]:
        """Extract A-share stock code from parsed codes"""
        if not isinstance(parsed_lstscode, str):
            return parsed_lstscode
            
        codes = parsed_lstscode.split('|') if '|' in parsed_lstscode else [parsed_lstscode]
        
        for code in codes:
            if code.startswith(('SZ', 'SH', 'NE')):
                return code
        return None
    
    @staticmethod
    def extract_hk_code(parsed_lstscode: str) -> Optional[str]:
        """Extract Hong Kong stock code from parsed codes"""
        if not isinstance(parsed_lstscode, str):
            return parsed_lstscode
            
        codes = parsed_lstscode.split('|') if '|' in parsed_lstscode else [parsed_lstscode]
        
        for code in codes:
            if code.startswith('HK'):
                return code
        return None


class SupplyChainDataProcessor:
    """
    Main processor for supply chain data integration
    """
    
    def __init__(self, data_path: str = 'data', target_year: int = TARGET_YEAR):
        self.data_path = data_path
        self.target_year = target_year
        self.stock_processor = StockCodeProcessor()
        self.cnrds_data = {}
        self.csmar_data = {}
        
    def load_data(self):
        """Load data from CNRDS and CSMAR databases"""
        logger.info("Loading financial database files...")
        
        # Load CNRDS data
        cnrds_dir = os.path.join(self.data_path, 'cnrds_2')
        self._load_cnrds_data(cnrds_dir)
        
        # Load CSMAR data (optional, for supplementary use)
        csmar_dir = os.path.join(self.data_path, 'csmar')
        self._load_csmar_data(csmar_dir)
        
    def _load_cnrds_data(self, cnrds_dir: str):
        """Load CNRDS financial data files"""
        if not os.path.exists(cnrds_dir):
            logger.warning(f"CNRDS directory not found: {cnrds_dir}")
            return
            
        for item in os.listdir(cnrds_dir):
            if 'filtered' in item:
                continue
                
            file_path = os.path.join(cnrds_dir, item, f'{item}.xlsx')
            if os.path.exists(file_path):
                self.cnrds_data[item] = pd.read_excel(file_path)
                logger.info(f"Loaded CNRDS: {item}")
    
    def _load_csmar_data(self, csmar_dir: str):
        """Load CSMAR financial data files"""
        if not os.path.exists(csmar_dir):
            logger.warning(f"CSMAR directory not found: {csmar_dir}")
            return
            
        for file in os.listdir(csmar_dir):
            if file.endswith('.xlsx'):
                self.csmar_data[file.split('.')[0]] = pd.read_excel(
                    os.path.join(csmar_dir, file)
                )
                logger.info(f"Loaded CSMAR: {file}")
    
    def load_stock_filter(self) -> pd.DataFrame:
        """Load and filter valid stock list"""
        logger.info(f"Loading stock filter for year {self.target_year}")
        
        # Load ST and industry data
        st_industry_df = pd.read_excel(
            f'{self.data_path}/tinysoft/st_industry_{self.target_year}.xls'
        )
        
        # Filter out ST stocks and financial sector
        filtered_df = st_industry_df[
            (st_industry_df['是否ST'] != 1) & 
            (~st_industry_df['一级行业'].isin(['金融', '银行']))
        ]
        
        logger.info(f"Filtered to {len(filtered_df)} valid stocks")
        return filtered_df['股票代码'].values
    
    def process_company_info(self) -> pd.DataFrame:
        """Process CNRDS company basic information"""
        logger.info("Processing company basic information...")
        
        if '公司基本信息' not in self.cnrds_data:
            logger.error("Company basic info not found in CNRDS data")
            return pd.DataFrame()
        
        # Get company info (skip header row)
        company_info = self.cnrds_data['公司基本信息'].iloc[1:, :].copy()
        
        # Parse stock codes
        company_info['Parsed_LstScode'] = company_info['LstScode'].apply(
            self.stock_processor.parse_lst_scode
        )
        
        # Extract A-share and HK codes
        company_info['A_LstScode'] = company_info['Parsed_LstScode'].apply(
            self.stock_processor.extract_a_share_code
        )
        company_info['HK_LstScode'] = company_info['Parsed_LstScode'].apply(
            self.stock_processor.extract_hk_code
        )
        
        return company_info
    
    def process_supplier_data(self, available_stocks: Optional[List] = None) -> pd.DataFrame:
        """Process supplier relationship data"""
        logger.info("Processing supplier data...")
        
        if '供应商名称及采购额' not in self.cnrds_data:
            logger.error("Supplier data not found")
            return pd.DataFrame()
        
        # Process supplier data
        supplier_df = self.cnrds_data['供应商名称及采购额'].iloc[1:, :].copy()
        
        # Data type conversions
        supplier_df['Lstrorn'].fillna(0, inplace=True)
        supplier_df['Lstrorn'] = supplier_df['Lstrorn'].astype(int)
        supplier_df['Year'] = supplier_df['Year'].astype(int)
        
        # Filter empty records
        supplier_df = supplier_df[supplier_df['Conumb'] != '']
        
        # Add exchange prefixes
        supplier_df['Scode'] = supplier_df['Scode'].apply(
            self.stock_processor.add_exchange_prefix
        )
        supplier_df.dropna(subset=['Conumb'], inplace=True)
        
        # Filter by target year
        filtered_df = supplier_df[supplier_df['Year'] == self.target_year]
        
        # Parse stock codes
        filtered_df['Parsed_LstScode'] = filtered_df['LstScode'].apply(
            self.stock_processor.parse_lst_scode
        )
        filtered_df['A_LstScode'] = filtered_df['Parsed_LstScode'].apply(
            self.stock_processor.extract_a_share_code
        )
        filtered_df['HK_LstScode'] = filtered_df['Parsed_LstScode'].apply(
            self.stock_processor.extract_hk_code
        )
        
        # Save processed data
        self._save_filtered_data(filtered_df, '供应商名称及采购额')
        
        return filtered_df
    
    def process_customer_data(self, available_stocks: Optional[List] = None) -> pd.DataFrame:
        """Process customer relationship data"""
        logger.info("Processing customer data...")
        
        if '客户名称及收入' not in self.cnrds_data:
            logger.error("Customer data not found")
            return pd.DataFrame()
        
        # Process customer data
        customer_df = self.cnrds_data['客户名称及收入'].iloc[1:, :].copy()
        
        # Data type conversions
        customer_df['Lstrorn'].fillna(0, inplace=True)
        customer_df['Lstrorn'] = customer_df['Lstrorn'].astype(int)
        customer_df['Year'] = customer_df['Year'].astype(int)
        
        # Filter empty records
        customer_df = customer_df[customer_df['Conumb'] != '']
        
        # Add exchange prefixes
        customer_df['Scode'] = customer_df['Scode'].apply(
            self.stock_processor.add_exchange_prefix
        )
        customer_df.dropna(subset=['Conumb'], inplace=True)
        
        # Filter by target year
        filtered_df = customer_df[customer_df['Year'] == self.target_year]
        
        # Parse stock codes
        filtered_df['Parsed_LstScode'] = filtered_df['LstScode'].apply(
            self.stock_processor.parse_lst_scode
        )
        filtered_df['A_LstScode'] = filtered_df['Parsed_LstScode'].apply(
            self.stock_processor.extract_a_share_code
        )
        filtered_df['HK_LstScode'] = filtered_df['Parsed_LstScode'].apply(
            self.stock_processor.extract_hk_code
        )
        
        # Save processed data
        self._save_filtered_data(filtered_df, '客户名称及收入')
        
        return filtered_df
    
    def _save_filtered_data(self, df: pd.DataFrame, data_type: str):
        """Save filtered data to Excel"""
        output_dir = os.path.join(self.data_path, 'cnrds', f'filtered_{data_type}')
        os.makedirs(output_dir, exist_ok=True)
        
        output_file = os.path.join(output_dir, f'{data_type}_{self.target_year}.xlsx')
        df.to_excel(output_file, index=False)
        logger.info(f"Saved filtered {data_type} to {output_file}")
    
    def analyze_supply_chain_coverage(self, supplier_df: pd.DataFrame, 
                                    customer_df: pd.DataFrame,
                                    available_stocks: List) -> Dict[str, Any]:
        """Analyze supply chain data coverage and statistics"""
        logger.info("Analyzing supply chain coverage...")
        
        # Count relationships per company
        supplier_counts = supplier_df.groupby('Scode').size()
        customer_counts = customer_df.groupby('Scode').size()
        
        # Statistics
        stats = {
            'total_stocks': len(available_stocks),
            'stocks_with_suppliers': len(supplier_counts),
            'stocks_with_customers': len(customer_counts),
            'suppliers_less_than_5': len(supplier_counts[supplier_counts < 5]),
            'customers_less_than_5': len(customer_counts[customer_counts < 5])
        }
        
        # Save detailed statistics
        supplier_counts[supplier_counts < 5].to_excel(
            f'{self.data_path}/cnrds/supplier_len_mi_5_{self.target_year}.xlsx'
        )
        customer_counts[customer_counts < 5].to_excel(
            f'{self.data_path}/cnrds/customer_len_mi_5_{self.target_year}.xlsx'
        )
        
        return stats
    
    def identify_missing_companies(self, supplier_df: pd.DataFrame, 
                                 customer_df: pd.DataFrame) -> pd.DataFrame:
        """Identify companies not present in CNRDS data"""
        logger.info("Identifying companies missing from CNRDS...")
        
        # Load stock basic info
        stock_info = pd.read_excel(f'{self.data_path}/股票基本信息.xlsx')
        
        # Get all stock codes from CNRDS
        cnrds_stocks = set(supplier_df['A_LstScode'].values) | set(customer_df['A_LstScode'].values)
        
        # Find stocks not in CNRDS
        all_stocks = set(stock_info['股票代码'].values)
        missing_stocks = all_stocks - cnrds_stocks
        
        # Filter stock info for missing companies
        missing_companies = stock_info[
            stock_info['股票代码'].isin(missing_stocks) | 
            stock_info['H股代码'].isin(missing_stocks)
        ]
        
        # Save missing companies
        missing_companies.to_excel(f'{self.data_path}/不在cnrds的股票节点数据.xlsx', index=False)
        logger.info(f"Found {len(missing_companies)} companies not in CNRDS")
        

def main():
    """Main execution function"""
    # Initialize processor
    processor = SupplyChainDataProcessor()
    
    # Load all data
    processor.load_data()
    
    # Get valid stock list
    available_stocks = processor.load_stock_filter()
    
    # Process company information
    company_info = processor.process_company_info()
    
    # Process supplier and customer data
    supplier_data = processor.process_supplier_data(available_stocks)
    customer_data = processor.process_customer_data(available_stocks)
    
    # Analyze coverage
    stats = processor.analyze_supply_chain_coverage(
        supplier_data, customer_data, available_stocks
    )
    
    # Print statistics
    print("\n=== Supply Chain Data Statistics ===")
    for key, value in stats.items():
        print(f"{key}: {value}")
    
    # Identify missing companies
    processor.identify_missing_companies(supplier_data, customer_data)
    logger.info("Supply chain data preprocessing completed successfully")


if __name__ == '__main__':
    main()