"""Airflow/dbt YAML configuration parser."""

import re
from pathlib import Path
from typing import Any, Optional

try:
    import yaml
except ImportError:
    yaml = None


class DAGConfigParser:
    """Parse Airflow DAG and dbt YAML configuration files."""

    def __init__(self):
        if yaml is None:
            raise ImportError("pyyaml not installed")

    def parse_airflow_dag(self, file_path: str) -> Optional[dict]:
        """Parse an Airflow DAG Python file."""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            # Extract DAG configuration using regex
            dag_id = self._extract_dag_id(content)
            tasks = self._extract_tasks(content)
            dependencies = self._extract_dependencies(content)

            return {
                "path": file_path,
                "dag_id": dag_id,
                "tasks": tasks,
                "dependencies": dependencies,
                "type": "airflow_dag",
            }

        except Exception as e:
            return {"error": str(e), "path": file_path}

    def _extract_dag_id(self, content: str) -> Optional[str]:
        """Extract DAG ID from Python code."""
        match = re.search(r'DAG\(\s*[\'"]dag_id[\'"]\s*=\s*[\'"]([^\'"]+)[\'"]', content)
        if match:
            return match.group(1)

        # Try finding default arg
        match = re.search(r'DAG\([^)]*default_args\s*=\s*[^)]*\)', content)
        if match:
            # Look for dag_id in the DAG call
            dag_match = re.search(r'[\'"]dag_id[\'"]\s*:\s*[\'"]([^\'"]+)[\'"]', content)
            if dag_match:
                return dag_match.group(1)

        return None

    def _extract_tasks(self, content: str) -> list[dict]:
        """Extract tasks from Airflow DAG."""
        tasks = []

        # Find task definitions (BashOperator, PythonOperator, etc.)
        task_patterns = [
            r'(\w+)\s*=\s*(\w+Operator)\(',
            r'(\w+)\s*=\s*(\w+)\(',
        ]

        for pattern in task_patterns:
            matches = re.finditer(pattern, content)
            for match in matches:
                task_id = match.group(1)
                operator_type = match.group(2) if match.lastindex >= 2 else "Task"
                tasks.append({
                    "task_id": task_id,
                    "operator": operator_type,
                })

        return tasks

    def _extract_dependencies(self, content: str) -> list[dict]:
        """Extract task dependencies (upstream/downstream)."""
        dependencies = []

        # Find set_upstream / down_stream calls
        upstream_pattern = r'(\w+)\.set_upstream\s*\(\s*(\w+)\s*\)'
        downstream_pattern = r'(\w+)\.set_downstream\s*\(\s*(\w+)\s*\)'

        for match in re.finditer(upstream_pattern, content):
            dependencies.append({
                "source": match.group(2),
                "target": match.group(1),
                "type": "upstream",
            })

        for match in re.finditer(downstream_pattern, content):
            dependencies.append({
                "source": match.group(1),
                "target": match.group(2),
                "type": "downstream",
            })

        # Also find bitShift operators: task1 >> task2
        bitshift_pattern = r'(\w+)\s*>>\s*(\w+)'
        for match in re.finditer(bitshift_pattern, content):
            dependencies.append({
                "source": match.group(1),
                "target": match.group(2),
                "type": "bitshift",
            })

        return dependencies

    def parse_dbt_schema(self, file_path: str) -> Optional[dict]:
        """Parse a dbt schema.yml file."""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            data = yaml.safe_load(content)
            if not data:
                return {"path": file_path, "models": []}

            models = []
            sources = []

            # Extract models
            if "models" in data:
                for model_group in data["models"]:
                    if isinstance(model_group, dict) and "name" in model_group:
                        model_name = model_group.get("name")
                        description = model_group.get("description", "")
                        columns = model_group.get("columns", [])
                        models.append({
                            "name": model_name,
                            "description": description,
                            "columns": columns,
                        })

            # Extract sources
            if "sources" in data:
                for source_group in data["sources"]:
                    if isinstance(source_group, dict):
                        source_name = source_group.get("name")
                        tables = source_group.get("tables", [])
                        sources.append({
                            "name": source_name,
                            "tables": tables,
                        })

            return {
                "path": file_path,
                "type": "dbt_schema",
                "models": models,
                "sources": sources,
            }

        except Exception as e:
            return {"error": str(e), "path": file_path}

    def parse_dbt_project(self, file_path: str) -> Optional[dict]:
        """Parse a dbt_project.yml file."""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            data = yaml.safe_load(content)
            if not data:
                return {"path": file_path}

            return {
                "path": file_path,
                "type": "dbt_project",
                "name": data.get("name"),
                "version": data.get("version"),
                "config": data.get("config", {}),
            }

        except Exception as e:
            return {"error": str(e), "path": file_path}

    def analyze_directory(self, dir_path: str) -> dict[str, dict]:
        """Analyze all DAG and dbt config files in a directory."""
        path = Path(dir_path)
        if not path.exists():
            return {}

        results = {}

        # Find Airflow DAG files
        for file_path in path.rglob("*.py"):
            if "dags" in str(file_path) or "dag" in str(file_path).lower():
                if not any(skip in str(file_path) for skip in ["node_modules", ".git"]):
                    relative_path = str(file_path.relative_to(path))
                    results[relative_path] = self.parse_airflow_dag(str(file_path))

        # Find dbt schema files
        for file_path in path.rglob("schema.yml"):
            relative_path = str(file_path.relative_to(path))
            results[relative_path] = self.parse_dbt_schema(str(file_path))

        # Find dbt project file
        dbt_project = path / "dbt_project.yml"
        if dbt_project.exists():
            results["dbt_project.yml"] = self.parse_dbt_project(str(dbt_project))

        return results
