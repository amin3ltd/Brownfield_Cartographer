"""Hydrologist Agent - Data flow and lineage analysis."""

import os
import re
from pathlib import Path
from typing import Optional

import networkx as nx

from src.analyzers.sql_lineage import SQLLineageAnalyzer
from src.analyzers.dag_config_parser import DAGConfigParser


class HydrologistAgent:
    """Constructs data lineage DAG by analyzing data sources, transformations, and sinks."""

    def __init__(self, repo_path: str):
        self.repo_path = Path(repo_path)
        self.lineage_graph = nx.DiGraph()
        self.sql_analyzer = SQLLineageAnalyzer()
        self.dag_parser = DAGConfigParser()

    def analyze(self) -> nx.DiGraph:
        """Run the full Hydrologist analysis."""
        print(f"Analyzing data lineage in: {self.repo_path}")

        # Analyze SQL files
        self._analyze_sql_files()

        # Analyze DAG config files
        self._analyze_dag_configs()

        # Analyze Python data operations
        self._analyze_python_data_ops()

        print(f"Lineage graph: {len(self.lineage_graph.nodes)} nodes, {len(self.lineage_graph.edges)} edges")

        return self.lineage_graph

    def _analyze_sql_files(self) -> None:
        """Analyze SQL files for data lineage."""
        sql_files = list(self.repo_path.rglob("*.sql"))

        # Also find dbt model files
        dbt_models = list(self.repo_path.rglob("models/**/*.sql"))
        sql_files.extend(dbt_models)

        for sql_file in sql_files:
            try:
                result = self.sql_analyzer.analyze_file(str(sql_file))

                relative_path = str(sql_file.relative_to(self.repo_path))

                # Add transformation node
                self.lineage_graph.add_node(
                    relative_path,
                    type="transformation",
                    transformation_type="sql",
                    tables=result.get("tables", []),
                )

                # Add edges to source tables
                for table in result.get("tables", []):
                    self.lineage_graph.add_edge(
                        table, relative_path,
                        edge_type="CONSUMES"
                    )

            except Exception as e:
                print(f"Error analyzing SQL file {sql_file}: {e}")

    def _analyze_dag_configs(self) -> None:
        """Analyze Airflow DAG and dbt config files."""
        results = self.dag_parser.analyze_directory(str(self.repo_path))

        for relative_path, dag_info in results.items():
            if "error" in dag_info:
                continue

            dag_type = dag_info.get("type")

            if dag_type == "airflow_dag":
                self._process_airflow_dag(relative_path, dag_info)
            elif dag_type == "dbt_schema":
                self._process_dbt_schema(relative_path, dag_info)

    def _process_airflow_dag(self, file_path: str, dag_info: dict) -> None:
        """Process an Airflow DAG file."""
        dag_id = dag_info.get("dag_id", file_path)

        # Add DAG node
        self.lineage_graph.add_node(
            dag_id,
            type="dag",
            file_path=file_path,
            tasks=dag_info.get("tasks", []),
        )

        # Process dependencies
        for dep in dag_info.get("dependencies", []):
            source = dep["source"]
            target = dep["target"]

            # Ensure nodes exist
            if not self.lineage_graph.has_node(source):
                self.lineage_graph.add_node(source, type="task")
            if not self.lineage_graph.has_node(target):
                self.lineage_graph.add_node(target, type="task")

            # Add dependency edge
            self.lineage_graph.add_edge(
                source, target,
                edge_type="DEPENDS_ON"
            )

    def _process_dbt_schema(self, file_path: str, schema_info: dict) -> None:
        """Process a dbt schema.yml file."""
        # Add source tables
        for source in schema_info.get("sources", []):
            source_name = source.get("name")
            tables = source.get("tables", [])

            for table in tables:
                table_name = table.get("name")
                full_name = f"{source_name}.{table_name}"

                self.lineage_graph.add_node(
                    full_name,
                    type="source_table",
                    schema_file=file_path,
                )

        # Add models
        for model in schema_info.get("models", []):
            model_name = model.get("name")

            self.lineage_graph.add_node(
                model_name,
                type="model",
                description=model.get("description", ""),
                schema_file=file_path,
            )

    def _analyze_python_data_ops(self) -> None:
        """Analyze Python files for data operations (pandas, SQLAlchemy, PySpark)."""
        py_files = list(self.repo_path.rglob("*.py"))

        for py_file in py_files:
            try:
                with open(py_file, "r", encoding="utf-8") as f:
                    content = f.read()

                # Extract data read/write operations
                data_ops = self._extract_data_operations(content)

                if data_ops:
                    relative_path = str(py_file.relative_to(self.repo_path))

                    # Add transformation node
                    self.lineage_graph.add_node(
                        relative_path,
                        type="transformation",
                        transformation_type="python",
                        data_ops=data_ops,
                    )

                    # Add edges to source datasets
                    for op in data_ops.get("reads", []):
                        if not self.lineage_graph.has_node(op):
                            self.lineage_graph.add_node(op, type="dataset")
                        self.lineage_graph.add_edge(
                            op, relative_path, edge_type="CONSUMES"
                        )

                    # Add edges to target datasets
                    for op in data_ops.get("writes", []):
                        if not self.lineage_graph.has_node(op):
                            self.lineage_graph.add_node(op, type="dataset")
                        self.lineage_graph.add_edge(
                            relative_path, op, edge_type="PRODUCES"
                        )

            except Exception as e:
                print(f"Error analyzing Python file {py_file}: {e}")

    def _extract_data_operations(self, content: str) -> dict:
        """Extract data read/write operations from Python code."""
        ops = {"reads": [], "writes": []}

        # pandas read operations
        read_patterns = [
            r'read_csv\([\'"]([^\'"]+)[\'"]',
            r'read_sql\([\'"]([^\'"]+)[\'"]',
            r'read_parquet\([\'"]([^\'"]+)[\'"]',
            r'read_json\([\'"]([^\'"]+)[\'"]',
        ]

        for pattern in read_patterns:
            matches = re.findall(pattern, content)
            ops["reads"].extend(matches)

        # pandas write operations
        write_patterns = [
            r'to_csv\([\'"]([^\'"]+)[\'"]',
            r'to_sql\([\'"]([^\'"]+)[\'"]',
            r'to_parquet\([\'"]([^\'"]+)[\'"]',
            r'to_json\([\'"]([^\'"]+)[\'"]',
        ]

        for pattern in write_patterns:
            matches = re.findall(pattern, content)
            ops["writes"].extend(matches)

        return ops

    def blast_radius(self, node: str) -> list[str]:
        """Find all downstream dependents of a node."""
        if not self.lineage_graph.has_node(node):
            return []

        # Use BFS to find all downstream nodes
        descendants = nx.descendants(self.lineage_graph, node)
        return list(descendants)

    def find_sources(self) -> list[str]:
        """Find data sources (nodes with in-degree 0)."""
        return [n for n in self.lineage_graph.nodes() if self.lineage_graph.in_degree(n) == 0]

    def find_sinks(self) -> list[str]:
        """Find data sinks (nodes with out-degree 0)."""
        return [n for n in self.lineage_graph.nodes() if self.lineage_graph.out_degree(n) == 0]

    def get_upstream_dependencies(self, node: str) -> list[str]:
        """Get all upstream dependencies of a node."""
        if not self.lineage_graph.has_node(node):
            return []

        ancestors = nx.ancestors(self.lineage_graph, node)
        return list(ancestors)
