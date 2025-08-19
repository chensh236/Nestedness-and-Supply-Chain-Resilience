import igraph as ig
import pandas as pd
from tqdm import tqdm
import numpy as np
import os
import json
import hashlib

def generate_hash(content):
   """Generate SHA-256 hash for string content"""
   sha256 = hashlib.sha256()
   sha256.update(content.encode('utf-8'))
   return sha256.hexdigest()

# Read data
all_companies = pd.read_pickle('../tables/天眼查所有公司名称_所有年份的1级2级供应商公司数据确认20240707.pkl')

# Ensure .tmp folder exists
os.makedirs('.tmp', exist_ok=True)

def compute_overlap(A):
   """Compute overlap matrix O_{ij}"""
   return np.dot(A, A.T)

def compute_row_nodf(O, k_r):
   """Compute row-NODF"""
   N = O.shape[0]
   nodf_r = 0
   for i in range(N):
       for j in range(N):
           if k_r[i] > k_r[j]:
               nodf_r += O[i, j] / (k_r[j] + 1e-12)
   return nodf_r

def compute_col_nodf(O, k_c):
   """Compute column-NODF"""
   M = O.shape[1]
   nodf_c = 0
   for alpha in range(M):
       for beta in range(M):
           if k_c[alpha] > k_c[beta]:
               nodf_c += O[alpha, beta] / (k_c[beta] + 1e-12)
   return nodf_c

def compute_nodf(O, k_r, k_c, A_shape):
   """Compute NODF, row-NODF, column-NODF"""
   nodf_r = compute_row_nodf(O, k_r)
   nodf_c = compute_col_nodf(O, k_c)

   N, M = A_shape
   nodf = (nodf_r + nodf_c) / ((0.5 * (N * (N - 1) + M * (M - 1))) + 1e-12)
   
   return nodf, nodf_r, nodf_c

def compute_s_nodf(O, k_r, k_c, A_shape, NODF, row_NODF, col_NODF):
   """Compute S-NODF, row-S-NODF, column-S-NODF"""
   """Compute row-S-NODF"""
   N = O.shape[0]
   s_nodf_r = row_NODF
   for i in range(N):
       for j in range(N):
           if k_r[i] == k_r[j]:
               s_nodf_r += O[i, j] / (k_r[j] + 1e-12)
   
   """Compute column-S-NODF"""
   M = O.shape[1]
   s_nodf_c = col_NODF
   for alpha in range(M):
       for beta in range(M):
           if k_c[alpha] == k_c[beta]:
               s_nodf_c += O[alpha, beta] / (k_c[beta] + 1e-12)
   s_nodf = (s_nodf_r + s_nodf_c) / ((0.5 * (N * (N - 1) + M * (M - 1))) + 1e-12)
   return s_nodf, s_nodf_r, s_nodf_c

def compute_jdm_nodf(O, k_r, k_c, A_shape):
   """Compute row-JDM-NODF"""
   N = O.shape[0]
   jdm_nodf_r = 0
   for i in range(N):
       for j in range(N):
           jdm_nodf_r += O[i, j] / (k_r[i] * k_r[j] + 1e-12)
   jdm_nodf_r = jdm_nodf_r / ((N * N) + 1e-12)
   
   """Compute column-JDM-NODF"""
   M = O.shape[1]
   jdm_nodf_c = 0
   for alpha in range(M):
       for beta in range(M):
           jdm_nodf_c += O[alpha, beta] / (k_c[alpha] * k_c[beta] + 1e-12)
   jdm_nodf_c = jdm_nodf_c / ((M * M) + 1e-12)
   jdm_nodf = (jdm_nodf_r + jdm_nodf_c) / ((N * M) + 1e-12)
   return jdm_nodf, jdm_nodf_r, jdm_nodf_c

def create_subgraphs_for_company(g, company_name, depth=3):
   """
   Create subgraphs including company, suppliers, customers and their deep relationships.
   depth: Specify supply chain depth, default is 3, including suppliers' suppliers and their customers, and customers' customers and their suppliers.
   """
   # Initialize node sets, including the company itself
   supplier_nodes = set([company_name])
   client_nodes = set([company_name])

   # Recursively find suppliers and their deep relationships, including suppliers' suppliers and suppliers' customers
   for _ in range(depth):
       current_suppliers = set()
       for supplier in supplier_nodes:
           current_suppliers.update(g.neighbors(supplier, mode='in'))  # Suppliers' suppliers
           if supplier != company_name:
               current_suppliers.update(g.neighbors(supplier, mode='out'))  # Suppliers' customers
       supplier_nodes.update(current_suppliers)

   # Recursively find customers and their deep relationships, including customers' customers and customers' suppliers
   for _ in range(depth):
       current_clients = set()
       for client in client_nodes:
           current_clients.update(g.neighbors(client, mode='out'))  # Customers' customers
           if client != company_name:
               current_clients.update(g.neighbors(client, mode='in'))  # Customers' suppliers
       client_nodes.update(current_clients)

   # Create subgraphs
   supplier_subgraph = g.subgraph(list(supplier_nodes))
   client_subgraph = g.subgraph(list(client_nodes))
   combined_nodes = supplier_nodes.union(client_nodes)
   combined_subgraph = g.subgraph(list(combined_nodes))

   return supplier_subgraph, client_subgraph, combined_subgraph

def compute_expected_overlap(k_r, k_c, M, N):
   """Compute expected overlap matrix under null model"""
   expected_overlap_r = np.outer(k_r, k_r) / M
   expected_overlap_c = np.outer(k_c, k_c) / N
   return expected_overlap_r, expected_overlap_c

def compute_normalized_nodf(O, expected_O_r, expected_O_c, k_r, k_c, N, M):
   """Compute normalized NODF"""
   norm_NODF_r = 0
   norm_NODF_c = 0

   # Compute normalized row nestedness part
   for i in range(N):
       for j in range(i + 1, N):
           if k_r[i] > k_r[j]:
               norm_NODF_r += (O[i, j] - expected_O_r[i, j]) / ((N - 1) * k_r[j] + 1e-12)
           elif k_r[i] < k_r[j]:
               norm_NODF_r += (O[j, i] - expected_O_r[j, i]) / ((N - 1) * k_r[i] + 1e-12)

   # Compute normalized column nestedness part
   for alpha in range(M):
       for beta in range(alpha + 1, M):
           if k_c[alpha] > k_c[beta]:
               norm_NODF_c += (O[alpha, beta] - expected_O_c[alpha, beta]) / ((M - 1) * k_c[beta] + 1e-12)
           elif k_c[alpha] < k_c[beta]:
               norm_NODF_c += (O[beta, alpha] - expected_O_c[beta, alpha]) / ((M - 1) * k_c[alpha] + 1e-12)

   # Overall normalized NODF
   norm_NODF = (2 / (N + M)) * (norm_NODF_r + norm_NODF_c)

   return norm_NODF, norm_NODF_r, norm_NODF_c

def save_results_to_jsonl(filename, results):
   with open(filename, 'a') as f:
       json.dump(results, f)
       f.write('\n')

def load_processed_companies(filename):
   if not os.path.exists(filename):
       return set()
   with open(filename, 'r') as f:
       processed = set()
       for line in f:
           result = json.loads(line)
           processed.add(result['hash'])
   return processed

def compute_nestedness_metrics(subgraph):
   """Compute all nestedness metrics for given subgraph"""
   W = np.array(subgraph.get_adjacency().data)
   O = compute_overlap(W)
   
   k_r = W.sum(axis=1)
   k_c = W.sum(axis=0)
   node_count = subgraph.vcount()
   
   # Compute various NODF metrics
   NODF, row_NODF, col_NODF = compute_nodf(O, k_r, k_c, W.shape)
   S_NODF, row_S_NODF, col_S_NODF = compute_s_nodf(O, k_r, k_c, W.shape, NODF, row_NODF, col_NODF)
   JDM_NODF, row_JDM_NODF, col_JDM_NODF = compute_jdm_nodf(O, k_r, k_c, W.shape)
   
   N, M = W.shape
   # Compute expected overlap matrix under null model
   expected_O_r, expected_O_c = compute_expected_overlap(k_r, k_c, M, N)
   # Compute normalized NODF metrics
   norm_NODF, norm_NODF_r, norm_NODF_c = compute_normalized_nodf(O, expected_O_r, expected_O_c, k_r, k_c, N, M)

   nestedness_metrics = {
       'NODF': NODF,
       'row-NODF': row_NODF,
       'column-NODF': col_NODF,
       'S-NODF': S_NODF,
       'row-S-NODF': row_S_NODF,
       'column-S-NODF': col_S_NODF,
       'JDM-NODF': JDM_NODF,
       'row-JDM-NODF': row_JDM_NODF,
       'column-JDM-NODF': col_JDM_NODF,
       'norm-NODF': norm_NODF,
       'norm-row-NODF': norm_NODF_r,
       'norm-column-NODF': norm_NODF_c,
       'N': N,
       'M': M
   }
   return nestedness_metrics

def save_subgraph_visualization(subgraph, file_path):
   """Save subgraph PNG image and node count"""
   layout = subgraph.layout("kk")
   ig.plot(subgraph, layout=layout, target=file_path, bbox=(600, 600), margin=20)
   return subgraph.vcount()

def remove_duplicate_edges(g):
   """
   Remove duplicate edges in graph g. Even if edge information differs, keep only one edge from A to B.
   """
   edges_to_remove = set()
   seen_edges = set()

   for edge in g.es:
       source = edge.source
       target = edge.target
       if (source, target) in seen_edges:
           edges_to_remove.add(edge.index)
       else:
           seen_edges.add((source, target))

   # Delete duplicate edges
   g.delete_edges(list(edges_to_remove))

def compute_company_metrics(stkcd, company_name, g, year, tier_level, depth):
   print(company_name, stkcd, year, tier_level, depth)
   jsonl_id_filename = f'graph_tmp/nestedness_{year}_tier{tier_level}_depth{depth}_id.jsonl'
   jsonl_data_filename = f'graph_tmp/nestedness_{year}_tier{tier_level}_depth{depth}_data.jsonl'
   hash_val = generate_hash(f'{year}{company_name}{stkcd}')
   try:
       supplier_subgraph, client_subgraph, combined_subgraph = create_subgraphs_for_company(g, company_name, depth=depth)
   except ValueError as e:
       print(f'Error: {e}')
       save_results_to_jsonl(jsonl_id_filename, {'hash': hash_val})
       print(hash_val)
       return None, None, None
   supplier_node_count = supplier_subgraph.vcount()
   client_node_count = client_subgraph.vcount()
   combined_node_count = combined_subgraph.vcount()
   
   supplier_metrics = None
   client_metrics = None
   combined_metrics = None
   if supplier_node_count > 1:
       supplier_metrics = compute_nestedness_metrics(supplier_subgraph)
       supplier_metrics.update({
           'year': year,
           'company_name': company_name,
           'stock_code': stkcd,
           'tier_level': tier_level,
           'node_count': supplier_node_count,
           'type': 'supplier',
           'hash': hash_val
       })
   # Clean up memory
   del supplier_subgraph
   if client_node_count > 1:
       client_metrics = compute_nestedness_metrics(client_subgraph)
       client_metrics.update({
           'year': year,
           'company_name': company_name,
           'stock_code': stkcd,
           'tier_level': tier_level,
           'node_count': client_node_count,
           'type': 'client',
           'hash': hash_val
       })
   # Clean up memory
   del client_subgraph

   if combined_node_count > 1:
       combined_metrics = compute_nestedness_metrics(combined_subgraph)
       combined_metrics.update({
           'year': year,
           'company_name': company_name,
           'stock_code': stkcd,
           'tier_level': tier_level,
           'node_count': combined_node_count,
           'type': 'combined',
           'hash': hash_val
       })
   
   # Clean up memory
   del combined_subgraph

   if supplier_metrics is not None:
       save_results_to_jsonl(jsonl_data_filename, supplier_metrics)
   if client_metrics is not None:
       save_results_to_jsonl(jsonl_data_filename, client_metrics)
   if combined_metrics is not None:
       save_results_to_jsonl(jsonl_data_filename, combined_metrics)
   print(hash_val)
   save_results_to_jsonl(jsonl_id_filename, {'hash': hash_val})
   
   return supplier_metrics, client_metrics, combined_metrics

def compute_metrics(year, tier_level, all_companies, depth):
   g = ig.Graph.Read_Pickle(f'../graph/supply_chain_graph_tier{tier_level}_{year}_筛除同一日期又多个供应商或客户的信息.pkl')
   all_stkcd = pd.read_pickle(f'../会计-垂直和水平复杂度/data/上市公司信息/{year}年所有上市公司名单.pkl')
   all_stkcd['Stkcd_code'] = all_stkcd['Stkcd'].apply(lambda x: str(x)[-6:])
   all_stkcd = all_stkcd[all_stkcd['Stkcd_code'].str.startswith(('60', '30', '00'))]
   remove_duplicate_edges(g)
   if not os.path.exists('graph_tmp'):
       os.makedirs('graph_tmp')
   
   jsonl_id_filename = f'graph_tmp/nestedness_{year}_tier{tier_level}_depth{depth}_id.jsonl'
   hash_set = load_processed_companies(jsonl_id_filename)
   
   supplier_metrics_list = []
   client_metrics_list = []
   combined_metrics_list = []
   
   for stkcd in tqdm(all_stkcd['Stkcd']):
       company_info = all_companies[all_companies['股票代码'] == stkcd]
       if not company_info.empty:
           company_name = company_info.iloc[0]['天眼查名称']
           if generate_hash(f'{year}{company_name}{stkcd}') not in hash_set:
               s_metrics, c_metrics, co_metrics = compute_company_metrics(stkcd, company_name, g, year, tier_level, depth)
               if s_metrics:
                   supplier_metrics_list.append(s_metrics)
               if c_metrics:
                   client_metrics_list.append(c_metrics)
               if co_metrics:
                   combined_metrics_list.append(co_metrics)
   
   print(f'Completed calculation for year {year}')
   return supplier_metrics_list, client_metrics_list, combined_metrics_list

if __name__ == '__main__':
   years = range(2002, 2023, 1)
   tier_levels = ['1']
   depths = [-1]
   
   # Create lists to hold results from ALL years
   all_supplier_metrics = []
   all_client_metrics = []
   all_combined_metrics = []

   # Loop through each year, run computations, and collect the results
   for year in years:
       for tier_level in tier_levels:
           for depth in depths:
               year_supplier, year_client, year_combined = compute_metrics(year, tier_level, all_companies, depth)
               all_supplier_metrics.extend(year_supplier)
               all_client_metrics.extend(year_client)
               all_combined_metrics.extend(year_combined)

   # Save the final aggregated results from all years to one Excel file
   print("Aggregating results from all years and saving to Excel...")
   if not os.path.exists('result'):
       os.makedirs('result')
   
   # Generate a unique filename for the final output
   output_filename = f'result/nestedness_ALL_YEARS_tier{tier_levels[0]}_depth{depths[0]}.xlsx'
   
   with pd.ExcelWriter(output_filename) as writer:
       pd.DataFrame(all_supplier_metrics).to_excel(writer, sheet_name='Supplier Metrics', index=False)
       pd.DataFrame(all_client_metrics).to_excel(writer, sheet_name='Client Metrics', index=False)
       pd.DataFrame(all_combined_metrics).to_excel(writer, sheet_name='Combined Metrics', index=False)
       
   print(f"Successfully saved all results to {output_filename}")