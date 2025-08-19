import os
import igraph as ig
import pandas as pd
import numpy as np
import networkx as nx
import matplotlib.pyplot as plt


def remove_duplicate_edges(g):
   """
   Remove duplicate edges in igraph graph g.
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
   g.delete_edges(list(edges_to_remove))


def create_supply_subgraph(g, company_name, depth=3, max_suppliers=50):
   """
   Create supply chain network subgraph for target listed company:
     - No distinction between main company or non-main company, take upstream(in) and downstream(out) for any node
     - This ensures 'supplier->customer' rather than 'customer->supplier' relationships.

   Parameters:
     g: igraph.Graph
     company_name: Main company name
     depth: Supply chain depth (-1 means trace all the way up)
     max_suppliers: Maximum number of supplier nodes limit
   Returns:
     supply_subgraph (igraph.Graph): Subgraph containing only target company and its supply chain related nodes
   """
   supplier_nodes = set([company_name])

   if depth == -1:
       # Keep expanding until no new nodes are found or max_suppliers is reached
       while True:
           if len(supplier_nodes) >= max_suppliers:
               break
               
           current_suppliers = set()
           # At this layer, iterate through existing supplier_nodes
           for sup in supplier_nodes:
               # Upstream of sup
               in_neighbors = g.neighbors(sup, mode='in')
               # Downstream (customers) of sup
               out_neighbors = g.neighbors(sup, mode='out')
               
               # Merge
               combined = set(in_neighbors) | set(out_neighbors)
               current_suppliers.update(combined)
           
           # Check if we found any new nodes
           if current_suppliers.issubset(supplier_nodes):
               break
               
           supplier_nodes.update(current_suppliers)
           if len(supplier_nodes) >= max_suppliers:
               break
   else:
       # Fixed depth traversal
       for _ in range(depth):
           if len(supplier_nodes) >= max_suppliers:
               break

           current_suppliers = set()
           # At this layer, iterate through existing supplier_nodes
           for sup in supplier_nodes:
               # Upstream of sup
               in_neighbors = g.neighbors(sup, mode='in')
               # Downstream (customers) of sup
               out_neighbors = g.neighbors(sup, mode='out')
               
               # Merge
               combined = set(in_neighbors) | set(out_neighbors)
               current_suppliers.update(combined)

           supplier_nodes.update(current_suppliers)
           if len(supplier_nodes) >= max_suppliers:
               break

   supply_subgraph = g.subgraph(list(supplier_nodes))
   return supply_subgraph


def plot_supply_network(g, company_name, stkcd, year,
                       depth=5, out_folder='plots', max_suppliers=50):
   """
   Plot network containing only "target company + supply chain (suppliers and their upstream/downstream)":
     - Main company node: dark color + large circle
     - Other nodes: light color + small circle
     - No text labels displayed
     - Limit supplier nodes to not exceed max_suppliers
   """
   try:
       supply_sub = create_supply_subgraph(
           g, company_name, depth=depth, max_suppliers=max_suppliers
       )
   except ValueError as e:
       print(f"[Error] create_supply_subgraph failed: {e}")
       return

   if supply_sub.vcount() < 2:
       print(f"[Info] {company_name} subgraph has < 2 nodes, skipping.")
       return

   # Convert igraph subgraph to NetworkX
   sub_nodes = supply_sub.vs['name']
   W = np.array(supply_sub.get_adjacency().data)  # 0/1 adjacency matrix
   adj_df = pd.DataFrame(W, index=sub_nodes, columns=sub_nodes)
   G_directed = nx.from_pandas_adjacency(adj_df, create_using=nx.DiGraph())

   # Fixed edge width
   edge_width_fixed = 0.8

   # Node colors & sizes
   node_colors = []
   node_sizes = []
   for n in G_directed.nodes():
       if n == company_name:
           node_colors.append('darkblue')
           node_sizes.append(1000)
       else:
           node_colors.append('lightgray')
           node_sizes.append(300)

   # Fix main company at (0,0) to see effect
   if company_name in G_directed.nodes():
       initial_pos = {company_name: (0, 0)}
       pos = nx.spring_layout(
           G_directed,
           k=60,
           iterations=300,
           seed=42,
           pos=initial_pos,
           fixed=[company_name],
           center=(0, 0),
           scale=1.0
       )
   else:
       pos = nx.spring_layout(
           G_directed,
           k=60,
           iterations=300,
           seed=42,
           scale=1.0
       )

   plt.figure(figsize=(12, 12))
   nx.draw_networkx_nodes(
       G_directed, pos,
       node_color=node_colors,
       node_size=node_sizes,
       alpha=0.9
   )
   nx.draw_networkx_edges(
       G_directed, pos,
       edge_color='gray',
       width=edge_width_fixed,
       alpha=0.7,
       arrows=False,
       connectionstyle='arc3,rad=0.1'
   )
   plt.axis('off')
   plt.tight_layout()

   # Save results
   os.makedirs(out_folder, exist_ok=True)
   fname = f"{year}_供应网络_depth{depth}_{stkcd}_{company_name}.png"
   out_path = os.path.join(out_folder, fname)
   plt.savefig(out_path, dpi=300, bbox_inches='tight')
   plt.close()
   print(f"[OK] Saved: {out_path}")


if __name__ == "__main__":
   year = 2022
   tier_level = '1'
   depth = -1  # Set to -1 to trace all the way up
   max_suppliers = 30

   # 1) Read graph file
   graph_pkl_path = f"../graph/supply_chain_graph_tier{tier_level}_{year}_筛除同一日期又多个供应商或客户的信息.pkl"
   if not os.path.exists(graph_pkl_path):
       print(f"[Error] Graph file not found: {graph_pkl_path}")
       exit(1)
   g = ig.Graph.Read_Pickle(graph_pkl_path)
   
   # Remove duplicate edges
   remove_duplicate_edges(g)

   # 2) Read all_companies
   all_companies = pd.read_pickle('../tables/All_Companies_and_Listed_Firms_in_天眼查.pkl')

   # 3) Specify some companies for demonstration
   min_nestedness_stkcd = ["SZ002111", "SZ300284"]
   max_nestedness_stkcd = ["SH600126", "SH601008"]

   output_folder = 'compare_supply_network'
   
   # 4) Plot graphs
   for stkcd in min_nestedness_stkcd:
       df_temp = all_companies[all_companies['股票代码'] == stkcd]
       if df_temp.empty:
           print(f"[Info] {stkcd} not found in all_companies, skipping.")
           continue
       company_name = df_temp.iloc[0]['天眼查名称']
       plot_supply_network(
           g,
           company_name,
           stkcd,
           year,
           depth=depth,
           out_folder=output_folder,
           max_suppliers=max_suppliers
       )

   for stkcd in max_nestedness_stkcd:
       df_temp = all_companies[all_companies['股票代码'] == stkcd]
       if df_temp.empty:
           print(f"[Info] {stkcd} not found in all_companies, skipping.")
           continue
       company_name = df_temp.iloc[0]['天眼查名称']
       plot_supply_network(
           g,
           company_name,
           stkcd,
           year,
           depth=depth,
           out_folder=output_folder,
           max_suppliers=max_suppliers
       )

   print("[Done]")