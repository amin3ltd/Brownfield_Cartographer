"""NetworkX wrapper for knowledge graph with serialization."""

import json
from pathlib import Path
from typing import Any, Optional

import networkx as nx


class KnowledgeGraph:
    """Central data store for code and data relationships using NetworkX."""

    def __init__(self):
        self.module_graph = nx.DiGraph()
        self.lineage_graph = nx.DiGraph()

    def merge_module_graph(self, graph: nx.DiGraph) -> None:
        """Merge a module graph into the knowledge graph."""
        # Merge nodes
        for node, attrs in graph.nodes(data=True):
            if not self.module_graph.has_node(node):
                self.module_graph.add_node(node, **attrs)
            else:
                # Update existing node attributes
                self.module_graph.nodes[node].update(attrs)

        # Merge edges
        for source, target, attrs in graph.edges(data=True):
            if not self.module_graph.has_edge(source, target):
                self.module_graph.add_edge(source, target, **attrs)

    def merge_lineage_graph(self, graph: nx.DiGraph) -> None:
        """Merge a lineage graph into the knowledge graph."""
        # Merge nodes
        for node, attrs in graph.nodes(data=True):
            if not self.lineage_graph.has_node(node):
                self.lineage_graph.add_node(node, **attrs)
            else:
                self.lineage_graph.nodes[node].update(attrs)

        # Merge edges
        for source, target, attrs in graph.edges(data=True):
            if not self.lineage_graph.has_edge(source, target):
                self.lineage_graph.add_edge(source, target, **attrs)

    def export_module_graph(self) -> dict:
        """Export module graph as JSON-serializable dict."""
        return {
            "nodes": [
                {"id": node, **attrs}
                for node, attrs in self.module_graph.nodes(data=True)
            ],
            "edges": [
                {"source": source, "target": target, **attrs}
                for source, target, attrs in self.module_graph.edges(data=True)
            ],
        }

    def export_lineage_graph(self) -> dict:
        """Export lineage graph as JSON-serializable dict."""
        return {
            "nodes": [
                {"id": node, **attrs}
                for node, attrs in self.lineage_graph.nodes(data=True)
            ],
            "edges": [
                {"source": source, "target": target, **attrs}
                for source, target, attrs in self.lineage_graph.edges(data=True)
            ],
        }

    def find_path(self, source: str, target: str) -> Optional[list]:
        """Find a path between two nodes in either graph."""
        # Try module graph
        try:
            path = nx.shortest_path(self.module_graph, source, target)
            return path
        except nx.NetworkXNoPath:
            pass

        # Try lineage graph
        try:
            path = nx.shortest_path(self.lineage_graph, source, target)
            return path
        except nx.NetworkXNoPath:
            pass

        return None

    def get_node_info(self, node_id: str) -> Optional[dict]:
        """Get node information from both graphs."""
        if self.module_graph.has_node(node_id):
            return {"graph": "module", "id": node_id, **self.module_graph.nodes[node_id]}

        if self.lineage_graph.has_node(node_id):
            return {"graph": "lineage", "id": node_id, **self.lineage_graph.nodes[node_id]}

        return None

    def get_neighbors(self, node_id: str, graph_type: str = "both") -> list[dict]:
        """Get neighboring nodes."""
        neighbors = []

        if graph_type in ("module", "both"):
            if self.module_graph.has_node(node_id):
                for neighbor in self.module_graph.neighbors(node_id):
                    neighbors.append({
                        "node": neighbor,
                        "graph": "module",
                        **self.module_graph.nodes[neighbor]
                    })

        if graph_type in ("lineage", "both"):
            if self.lineage_graph.has_node(node_id):
                for neighbor in self.lineage_graph.neighbors(node_id):
                    neighbors.append({
                        "node": neighbor,
                        "graph": "lineage",
                        **self.lineage_graph.nodes[neighbor]
                    })

        return neighbors

    def get_topological_sort(self, graph_type: str = "lineage") -> Optional[list]:
        """Get topological sort of the graph."""
        if graph_type == "module":
            try:
                return list(nx.topological_sort(self.module_graph))
            except nx.NetworkXError:
                return None
        elif graph_type == "lineage":
            try:
                return list(nx.topological_sort(self.lineage_graph))
            except nx.NetworkXError:
                return None

        return None

    def find_strongly_connected_components(self, graph_type: str = "module") -> list[set]:
        """Find strongly connected components."""
        if graph_type == "module":
            return list(nx.strongly_connected_components(self.module_graph))
        elif graph_type == "lineage":
            return list(nx.strongly_connected_components(self.lineage_graph))

        return []

    def get_subgraph(self, nodes: list[str], graph_type: str = "module") -> nx.DiGraph:
        """Get a subgraph containing only the specified nodes."""
        if graph_type == "module":
            return self.module_graph.subgraph(nodes).copy()
        elif graph_type == "lineage":
            return self.lineage_graph.subgraph(nodes).copy()

        return nx.DiGraph()

    def save_to_file(self, directory: Path) -> None:
        """Save both graphs to JSON files."""
        directory.mkdir(parents=True, exist_ok=True)

        # Save module graph
        module_path = directory / "module_graph.json"
        with open(module_path, "w") as f:
            json.dump(self.export_module_graph(), f, indent=2)

        # Save lineage graph
        lineage_path = directory / "lineage_graph.json"
        with open(lineage_path, "w") as f:
            json.dump(self.export_lineage_graph(), f, indent=2)

    def load_from_file(self, directory: Path) -> None:
        """Load graphs from JSON files."""
        # Load module graph
        module_path = directory / "module_graph.json"
        if module_path.exists():
            with open(module_path, "r") as f:
                data = json.load(f)
                for node in data.get("nodes", []):
                    node_id = node.pop("id")
                    self.module_graph.add_node(node_id, **node)
                for edge in data.get("edges", []):
                    self.module_graph.add_edge(
                        edge["source"], edge["target"],
                        **{k: v for k, v in edge.items() if k not in ("source", "target")}
                    )

        # Load lineage graph
        lineage_path = directory / "lineage_graph.json"
        if lineage_path.exists():
            with open(lineage_path, "r") as f:
                data = json.load(f)
                for node in data.get("nodes", []):
                    node_id = node.pop("id")
                    self.lineage_graph.add_node(node_id, **node)
                for edge in data.get("edges", []):
                    self.lineage_graph.add_edge(
                        edge["source"], edge["target"],
                        **{k: v for k, v in edge.items() if k not in ("source", "target")}
                    )
