"""SQL lineage analyzer using sqlglot."""

import re
from pathlib import Path
from typing import Optional

try:
    import sqlglot
except ImportError:
    sqlglot = None


class SQLLineageAnalyzer:
    """SQL dependency extraction using sqlglot."""

    def __init__(self, dialect: str = "postgres"):
        if sqlglot is None:
            raise ImportError("sqlglot not installed")
        self.dialect = dialect

    def extract_tables(self, sql_content: str) -> list[str]:
        """Extract table names from SQL content."""
        tables = set()

        try:
            # Parse the SQL
            statements = sqlglot.parse(sql_content, dialect=self.dialect)

            for statement in statements:
                if statement is None:
                    continue

                # Extract tables from SELECT, FROM, JOIN clauses
                for table in statement.find_all(sqlglot.exp.Table):
                    table_name = table.name
                    if table_name and not table_name.startswith("_"):
                        tables.add(table_name)

        except Exception as e:
            # Fallback to regex extraction if parsing fails
            tables.update(self._regex_extract_tables(sql_content))

        return sorted(tables)

    def _regex_extract_tables(self, sql_content: str) -> list[str]:
        """Fallback regex-based table extraction."""
        tables = set()

        # Match table names in FROM and JOIN clauses
        patterns = [
            r"(?:FROM|JOIN|INTO)\s+([a-zA-Z_][a-zA-Z0-9_]*)",
            r"ref\(['\"]([^'\"]+)['\"]\)",  # dbt ref()
            r"source\(['\"]([^'\"]+)['\"]\)",  # dbt source()
        ]

        for pattern in patterns:
            matches = re.findall(pattern, sql_content, re.IGNORECASE)
            tables.update(matches)

        return list(tables)

    def analyze_file(self, file_path: str) -> dict:
        """Analyze a SQL file and extract dependencies."""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
        except Exception as e:
            return {"error": str(e)}

        tables = self.extract_tables(content)

        # Determine file type
        filename = Path(file_path).name
        is_dbt_model = filename.startswith("model_") or "models" in file_path
        is_dbt_source = "sources" in file_path

        return {
            "path": file_path,
            "tables": tables,
            "is_dbt_model": is_dbt_model,
            "is_dbt_source": is_dbt_source,
        }

    def analyze_directory(self, dir_path: str, extensions: list[str] = None) -> dict[str, dict]:
        """Analyze all SQL files in a directory."""
        if extensions is None:
            extensions = [".sql"]

        path = Path(dir_path)
        if not path.exists():
            return {}

        results = {}
        for ext in extensions:
            for file_path in path.rglob(f"*{ext}"):
                # Skip common non-source directories
                if any(skip in str(file_path) for skip in ["node_modules", ".git", "__pycache__"]):
                    continue

                relative_path = str(file_path.relative_to(path))
                results[relative_path] = self.analyze_file(str(file_path))

        return results

    def build_dependency_graph(self, files_analysis: dict) -> dict:
        """Build a table dependency graph from file analysis."""
        graph = {"nodes": [], "edges": []}

        # Add all tables as nodes
        all_tables = set()
        for file_info in files_analysis.values():
            if "tables" in file_info:
                all_tables.update(file_info["tables"])

        graph["nodes"] = [{"id": t, "type": "table"} for t in all_tables]

        # Create edges based on dependencies
        # In a real implementation, this would track which files depend on which tables
        for file_path, file_info in files_analysis.items():
            if "tables" in file_info and file_info["tables"]:
                for table in file_info["tables"]:
                    graph["edges"].append({
                        "source": file_path,
                        "target": table,
                        "type": "reads_from",
                    })

        return graph
