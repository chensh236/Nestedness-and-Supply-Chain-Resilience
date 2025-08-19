import pandas as pd
from pathlib import Path

# --- 1. Configuration Parameters ---

# Target year for sampling
TARGET_YEAR = 2022
# Target listed company to extract suppliers for
TARGET_COMPANY = "长江证券股份有限公司"

# Input file containing the supply network data
INPUT_JSONL_FILE = Path(f"/Users/Lucasshenjiaxin/Desktop/25夏科研/0812数据采样/tables/一级供应链_2022.jsonl")
# Output file for cleaned supplier sample
OUTPUT_CSV_FILE = Path(f"changjiang_{TARGET_YEAR}_suppliers_cleaned.csv")


# --- 2. Main Program ---
def extract_supplier_data_cleaned():
   """
   Extract supplier data for a specific listed company from the supply network,
   excluding customer records and self-referential records.
   
   This function samples suppliers of a target listed company from the complete
   supply network dataset, filtering out customer relationships and circular
   references where the company appears as its own supplier.
   """
   print(f"开始任务：从 '{INPUT_JSONL_FILE}' 中提取 '{TARGET_COMPANY}' 的（已清洗）供应商数据...")

   if not INPUT_JSONL_FILE.exists():
       print(f"错误：输入文件 '{INPUT_JSONL_FILE}' 未找到！")
       return

   # Load supply network data
   df = pd.read_json(INPUT_JSONL_FILE, lines=True)
   print(f"成功加载文件，共 {len(df)} 条记录。")

   # --- Apply filtering criteria ---
   print(f"正在筛选 client_name 为 '{TARGET_COMPANY}', table 不为 'customer', 且 supplier_name 不为自身的记录...")
   
   try:
       # Filter to extract only supplier relationships for the target listed company
       # Exclude: 1) customer records, 2) self-referential records
       filtered_df = df[
           (df['client_name'] == TARGET_COMPANY) & 
           (df['table'] != 'customer') &
           (df['supplier_name'] != TARGET_COMPANY)
       ]
   except KeyError as e:
       print(f"错误：筛选失败，找不到指定的列名 {e}。")
       print(f"文件中可用的列为: {df.columns.tolist()}")
       return

   # --- Report and save results ---
   if filtered_df.empty:
       print("="*50)
       print(f"完成，但在 {TARGET_YEAR} 年数据中未能找到 '{TARGET_COMPANY}' 的任何有效供应商记录。")
       print("="*50)
   else:
       # Export sampled supplier data
       filtered_df.to_csv(OUTPUT_CSV_FILE, index=False, encoding='utf-8-sig')
       print("="*50)
       print("程序执行成功！")
       print(f"共找到并提取了 {len(filtered_df)} 条 '{TARGET_COMPANY}' 的有效供应商记录。")
       print(f"结果已保存至：'{OUTPUT_CSV_FILE}'")
       print("="*50)

if __name__ == '__main__':
   extract_supplier_data_cleaned()