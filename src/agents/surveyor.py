"""Surveyor Agent - Static structure analysis."""

import os
from datetime import datetime
from pathlib import Path
from typing import Optional

import networkx as nx

from src.analyzers.tree_sitter_analyzer import TreeSitterAnalyzer

# Supported file extensions
SUPPORTED_EXTENSIONS = {
    ".py", ".sql", ".yaml", ".yml", ".js", ".ts", 
    ".java", ".rb", ".go", ".rs", ".md"
}


class SurveyorAgent:
    """Performs deep static analysis of the codebase using tree-sitter."""

    def __init__(self, repo_path: str):
        self.repo_path = Path(repo_path)
        self.analyzer = TreeSitterAnalyzer()
        self.module_graph = nx.DiGraph()

    def analyze(self) -> nx.DiGraph:
        """Run the full Surveyor analysis."""
        print(f"Analyzing repository: {self.repo_path}")

        # Find all source files
        source_files = self._find_source_files()
        print(f"Found {len(source_files)} source files")

        # Analyze each module
        for file_path in source_files:
            self._analyze_module(file_path)

        # Calculate PageRank
        self._calculate_pagerank()

        # Find dead code candidates
        self._find_dead_code()

        print(f"Module graph: {len(self.module_graph.nodes)} nodes, {len(self.module_graph.edges)} edges")

        return self.module_graph

    def _find_source_files(self) -> list[str]:
        """Find all source files in the repository."""
        source_files = []

        for root, dirs, files in os.walk(self.repo_path):
            # Skip hidden and non-code directories
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "__pycache__", "venv", "env")]

            for file in files:
                ext = Path(file).suffix.lower()
                if ext in SUPPORTED_EXTENSIONS:
                    full_path = os.path.join(root, file)
                    source_files.append(full_path)

        return source_files

    def _analyze_module(self, file_path: str) -> None:
        """Analyze a single module and add to the graph."""
        try:
            module_info = self.analyzer.analyze_module(file_path)

            if not module_info:
                return

            # Get relative path
            try:
                relative_path = str(Path(file_path).relative_to(self.repo_path))
            except ValueError:
                relative_path = file_path

            # Add node to graph
            self.module_graph.add_node(
                relative_path,
                language=module_info.get("language"),
                functions=module_info.get("functions", []),
                classes=module_info.get("classes", []),
                imports=module_info.get("imports", []),
            )

            # Process imports and add edges
            self._process_imports(relative_path, module_info.get("imports", []))

        except Exception as e:
            print(f"Error analyzing {file_path}: {e}")

    def _process_imports(self, module_path: str, imports: list[str]) -> None:
        """Process import statements and add edges to the graph."""
        for import_stmt in imports:
            # Extract imported module names
            import_modules = self._extract_import_modules(import_stmt)
            for imported in import_modules:
                # Add edge from this module to the imported module
                if imported != module_path:
                    self.module_graph.add_edge(
                        module_path, imported, 
                        edge_type="IMPORTS"
                    )

    def _extract_import_modules(self, import_stmt: str) -> list[str]:
        """Extract module names from an import statement."""
        import re

        modules = []

        # Handle: import module
        match = re.search(r'import\s+([a-zA-Z_][a-zA-Z0-9_.]*)', import_stmt)
        if match:
            modules.append(match.group(1))

        # Handle: from module import name
        match = re.search(r'from\s+([a-zA-Z_][a-zA-Z0-9_.]*)', import_stmt)
        if match:
            modules.append(match.group(1))

        return modules

    def _calculate_pagerank(self) -> None:
        """Calculate PageRank to identify architectural hubs."""
        try:
            # Convert to undirected for PageRank calculation
            undirected = self.module_graph.to_undirected()
            if len(undirected.nodes) > 0:
                pagerank = nx.pagerank(undirected)

                # Store PageRank scores as node attributes
                for node in self.module_graph.nodes():
                    self.module_graph.nodes[node]["pagerank"] = pagerank.get(node, 0)

                # Print top 10 hubs
                top_hubs = sorted(pagerank.items(), key=lambda x: x[1], reverse=True)[:10]
                print("\nTop 10 Architectural Hubs:")
                for node, score in top_hubs:
                    print(f"  {score:.4f} - {node}")

        except Exception as e:
            print(f"Error calculating PageRank: {e}")

    def _find_dead_code(self) -> None:
        """Find exported symbols with no references."""
        for node in self.module_graph.nodes():
            in_degree = self.module_graph.in_degree(node)
            out_degree = self.module_graph.out_degree(node)

            # Dead code candidate: no imports and no internal references
            if in_degree == 0 and out_degree == 0:
                self.module_graph.nodes[node]["is_dead_code_candidate"] = True

    def get_change_velocity(self, file_path: str, days: int = 30) -> int:
        """Get change frequency for a file using git log."""
        try:
            import subprocess

            result = subprocess.run(
                ["git", "log", f"--since={days}.days", "--oneline", "--", file_path],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
            )

            if result.returncode == 0:
                return len(result.stdout.strip().split("\n")) if result.stdout.strip() else 0

        except Exception:
            pass

        return 0
