import numpy as np
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
from sklearn.manifold import TSNE
# Example usage:
features = np.load("features.npy")
#plot_knn_search(features, query_idx=5, k=10)

from sklearn.metrics import silhouette_score
from sklearn.neighbors import NearestNeighbors


def evaluate_k(features, k_range=range(2, 20)):
    mean_distances = []
    silhouette_scores = []

    for k in k_range:
        knn = NearestNeighbors(n_neighbors=k, metric="manhattan")
        knn.fit(features)
        distances, _ = knn.kneighbors(features)
        mean_distances.append(np.mean(distances[:, 1:]))  # skip distance to self

        # Approximate clustering quality: treat neighbors as local cluster
        # Use silhouette score (needs labels, so we cluster first)
        from sklearn.cluster import KMeans
        labels = KMeans(n_clusters=k, random_state=42).fit_predict(features)
        silhouette_scores.append(silhouette_score(features, labels))

    plt.figure(figsize=(8, 5))
    plt.plot(list(k_range), silhouette_scores, marker='D',          # 'D' = diamond marker
        markersize=12,       # bigger marker size
        color='#F5D187',
        markerfacecolor='#F5D187',
        markeredgecolor='black',
        linestyle='-',       # keep connecting line
        linewidth=5, label="Silhouette Score")
    plt.xlabel("k (Number of Neighbors)")
    plt.ylabel("Silhouette Score")
    plt.savefig('silhoutte_plot.png', dpi=300, bbox_inches="tight")
    plt.legend()
    plt.show()

# Example usage:
evaluate_k(features, k_range=range(2, 20))

def plot_query_neighbors_tsne(features, query_idx=0, k=10, max_points=100, random_state=42):
    np.random.seed(random_state)

    # Compute top-k neighbors in original feature space
    query_point = features[query_idx].reshape(1, -1)
    distances = np.linalg.norm(features - query_point, axis=1)
    top_k_idx = np.argsort(distances)[:k]

    # Randomly sample other points to avoid overcrowding
    remaining_idx = np.setdiff1d(np.arange(len(features)), top_k_idx)
    sample_size = min(max_points - k, len(remaining_idx))
    sampled_idx = np.random.choice(remaining_idx, size=sample_size, replace=False)

    # Combine query neighbors + sampled points
    plot_idx = np.concatenate([top_k_idx, sampled_idx])
    plot_features = features[plot_idx]

    # Reduce to 2D for plotting using t-SNE
    tsne_features = TSNE(n_components=2, random_state=random_state, perplexity=30).fit_transform(plot_features)

    # Separate top-k neighbors in t-SNE coordinates
    top_k_mask = np.isin(plot_idx, top_k_idx)

    plt.figure(figsize=(8, 6))
    # Background plans as small black dots
    plt.scatter(tsne_features[~top_k_mask, 0], tsne_features[~top_k_mask, 1],
                color="black", alpha=0.5, s=20, label="Plans")

    # Top-k neighbors as shiny red beads
    plt.scatter(tsne_features[top_k_mask, 0], tsne_features[top_k_mask, 1],
                color="#F5D187", s=120, edgecolor='#F5D187', alpha=0.9, label=f"Top {k} Neighbors", linewidth=1.5)

    # Query point as shiny blue bead (first of top-k)
    query_tsne = tsne_features[top_k_mask][0]
    plt.scatter(query_tsne[0], query_tsne[1], color="blue", s=150, edgecolor='navy', alpha=1.0, label="Query Plan",
                linewidth=2, zorder=5)

    plt.xlabel("t-SNE Component 1")
    plt.ylabel("t-SNE Component 2")
    plt.legend()
    plt.tight_layout()
    plt.show()


# Example usage
#plot_query_neighbors_tsne(features, query_idx=5, k=10, max_points=100)
import numpy as np
import matplotlib.pyplot as plt
from sklearn.neighbors import NearestNeighbors

def plot_knn_demo(n_points=50, k=10, seed=42):
    np.random.seed(seed)
    points = np.random.rand(n_points, 2)  # random points in 2D
    query_point = np.array([[0.5, 0.5]])  # query point near center

    # Fit Nearest Neighbors
    knn = NearestNeighbors(n_neighbors=k)
    knn.fit(points)
    distances, indices = knn.kneighbors(query_point)

    nearest_points = points[indices[0]]
    nearest_distances = distances[0]

    # Common style settings
    tick_fontsize = 14

    # --- Plot 1: Random points + query point ---
    plt.figure(figsize=(6, 6))
    plt.scatter(points[:, 0], points[:, 1], marker='o', color='black', s=60, label="Unit Plans")
    plt.scatter(query_point[:, 0], query_point[:, 1], marker='o', color='#F5D187', s=200, edgecolor='#F5D187', label="Query Plan")
    plt.xlabel("X", fontsize=14)
    plt.ylabel("Y", fontsize=14)
    plt.xticks(fontsize=tick_fontsize)
    plt.yticks(fontsize=tick_fontsize)
    plt.legend(fontsize=12)
    plt.savefig("knn_demo_step1.png", dpi=300, bbox_inches="tight")
    plt.show()

    # --- Plot 2: Connect dashed lines to k nearest neighbors ---
    plt.figure(figsize=(6, 6))
    plt.scatter(points[:, 0], points[:, 1], marker='o', color='black', s=60, label="Unit Plans")
    plt.scatter(query_point[:, 0], query_point[:, 1], marker='o', color='#F5D187', s=200, edgecolor='#F5D187', label="Query Plan")
    for i, p in enumerate(nearest_points):
        plt.plot([query_point[0, 0], p[0]], [query_point[0, 1], p[1]], 'k--', alpha=0.6)
        mid_x = (query_point[0, 0] + p[0]) / 2
        mid_y = (query_point[0, 1] + p[1]) / 2
        plt.text(mid_x, mid_y, f"{nearest_distances[i]:.2f}", fontsize=9, color="blue")
    plt.xlabel("X", fontsize=14)
    plt.ylabel("Y", fontsize=14)
    plt.xticks(fontsize=tick_fontsize)
    plt.yticks(fontsize=tick_fontsize)
    plt.legend(fontsize=12)
    plt.savefig("knn_demo_step2.png", dpi=300, bbox_inches="tight")
    plt.show()

    # --- Plot 3: Highlight top k neighbors in different color (but keep others same color) ---
    plt.figure(figsize=(6, 6))
    plt.scatter(points[:, 0], points[:, 1], marker='o', color='black', s=60, label="Unit Plans")
    plt.scatter(nearest_points[:, 0], nearest_points[:, 1], marker='o', color='blue', s=120, label=f"Top {k} Neighbors")
    plt.scatter(query_point[:, 0], query_point[:, 1], marker='o', color='#F5D187', s=200, edgecolor='#F5D187', label="Query Plan")
    plt.xlabel("X", fontsize=14)
    plt.ylabel("Y", fontsize=14)
    plt.xticks(fontsize=tick_fontsize)
    plt.yticks(fontsize=tick_fontsize)
    plt.legend(fontsize=12)
    plt.savefig("knn_demo_step3.png", dpi=300, bbox_inches="tight")
    plt.show()

# Example usage
plot_knn_demo(n_points=50, k=10)
