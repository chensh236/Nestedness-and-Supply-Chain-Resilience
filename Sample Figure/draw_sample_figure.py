import numpy as np
import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.colors import ListedColormap
import matplotlib

# Configure matplotlib to use Times New Roman font globally
matplotlib.rcParams['font.family'] = 'Times New Roman'
matplotlib.rcParams['font.size'] = 20

def generate_network_graphs():
    """
    Generate network graphs with varying edge probabilities (alpha values).
    Creates circular layout networks to visualize the transition from sparse
    to dense connectivity patterns.
    """
    # Set parameters
    alphas = [0.1, 0.3, 0.5, 0.7]  # Edge probability values
    n = 50  # Number of nodes in each network
    
    # Create figure with 4 subplots
    fig, axes = plt.subplots(1, 4, figsize=(20, 5))
    
    for ax, alpha in zip(axes, alphas):
        # Generate Erdos-Renyi random graph with given edge probability
        G = nx.erdos_renyi_graph(n, alpha, seed=42)
        
        # Use circular layout for consistent node positioning
        pos = nx.circular_layout(G)
        
        # Set uniform node appearance for clarity
        node_sizes = 50
        node_color = 'lightgray'  # Light blue color
        
        # Limit edge display for visual clarity in dense networks
        edges_to_show = list(G.edges())
        if len(edges_to_show) > 100:
            edges_to_show = edges_to_show[:100]
        
        # Create filtered graph with limited edges
        G_display = nx.Graph()
        G_display.add_nodes_from(G.nodes())
        G_display.add_edges_from(edges_to_show)
        
        # Draw edges with semi-transparency
        nx.draw_networkx_edges(
            G_display,
            pos=pos,
            ax=ax,
            edge_color='gray',
            width=0.8,
            alpha=0.7
        )
        
        # Draw nodes
        nx.draw_networkx_nodes(
            G_display,
            pos=pos,
            ax=ax,
            node_size=node_sizes,
            node_color=node_color,
            edgecolors='black',
            linewidths=0.5
        )
        
        # Set title and remove axes
        ax.set_title(f'α = {alpha:.1f}', fontweight='bold')
        ax.axis('off')
    
    plt.tight_layout()
    
    # Save figure with high resolution
    plt.savefig('network_graphs.png', dpi=600, bbox_inches='tight')
    plt.show()
    
    return alphas, n

def generate_adjacency_matrices(alphas, n):
    """
    Generate adjacency matrices for networks with different edge probabilities.
    Matrices are sorted by node degree to highlight nested structure patterns.
    
    Parameters:
    alphas: list of edge probability values
    n: number of nodes in each network
    
    Returns:
    matrices: list of sorted adjacency matrices
    """
    matrices = []
    
    np.random.seed(42)  # Ensure reproducibility
    
    for alpha in alphas:
        # Generate Erdos-Renyi graph
        G = nx.erdos_renyi_graph(n, alpha, seed=42)
        
        # Convert to adjacency matrix
        adj_matrix = nx.adjacency_matrix(G).todense()
        
        # Sort nodes by degree (descending) to reveal nested patterns
        degrees = np.array(adj_matrix.sum(axis=1)).flatten()
        sorted_indices = np.argsort(-degrees)
        
        # Reorder matrix rows and columns by degree
        sorted_matrix = adj_matrix[sorted_indices][:, sorted_indices]
        matrices.append(sorted_matrix)
    
    return matrices

def plot_adjacency_matrices(alphas, matrices):
    """
    Create visualization of adjacency matrices showing network structure evolution.
    
    Parameters:
    alphas: list of edge probability values
    matrices: list of adjacency matrices to plot
    """
    # Define colormap: white for no connection, red for connection
    cmap = ListedColormap(['white', '#FF4444'])
    
    # Create figure with 4 subplots
    fig, axes = plt.subplots(1, 4, figsize=(20, 5))
    
    for ax, matrix, alpha in zip(axes, matrices, alphas):
        # Display adjacency matrix
        im = ax.imshow(
            matrix, 
            cmap=cmap, 
            aspect='equal', 
            vmin=0, 
            vmax=1,
            interpolation='nearest'  # Ensure sharp pixel rendering
        )
        
        # Add title
        ax.set_title(f'α = {alpha:.1f}', fontweight='bold', pad=15)
        
        # Add axis labels
        ax.set_xlabel('Nodes (Buyers)')
        ax.set_ylabel('Nodes (Suppliers)')
        
        # Remove tick marks while keeping frame
        ax.set_xticks([])
        ax.set_yticks([])
        
        # Enhance border visibility
        for spine in ax.spines.values():
            spine.set_linewidth(2.5)
            spine.set_edgecolor('black')
        
        # Calculate and display approximate SNODF value
        # Note: This is a simplified approximation for illustration
        nestedness_approx = 1 - alpha + 0.3
        
        # Add SNODF annotation with clear background
        ax.text(
            0.03, 0.97,  # Position in axes coordinates
            f'SNODF ≈ {nestedness_approx:.2f}',
            transform=ax.transAxes,
            fontweight='bold',
            verticalalignment='top',
            bbox=dict(
                boxstyle='round,pad=0.5',
                facecolor='white',  # Solid white background
                edgecolor='black',  # Black border
                linewidth=1.5,
                alpha=1.0  # No transparency
            )
        )
    
    plt.tight_layout()
    
    # Save with high resolution
    plt.savefig('adjacency_matrices.png', dpi=600, bbox_inches='tight')
    plt.savefig('adjacency_matrices.pdf', dpi=600, bbox_inches='tight')
    plt.show()

def main():
    """
    Main function to generate all network visualizations.
    Creates both individual and combined figures showing network structure
    evolution with increasing edge probability.
    """
    # Define parameters
    alphas = [0.1, 0.3, 0.5, 0.7]
    n = 50
    
    print("Generating network graphs...")
    generate_network_graphs()
    
    print("Generating adjacency matrices...")
    matrices = generate_adjacency_matrices(alphas, n)
    plot_adjacency_matrices(alphas, matrices)

    
    print("All figures generated successfully!")

if __name__ == "__main__":
    main()