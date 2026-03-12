"""Pydantic schemas for knowledge graph nodes."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class StorageType(str, Enum):
    """Storage type for dataset nodes."""
    TABLE = "table"
    FILE = "file"
    STREAM = "stream"
    API = "api"


class ModuleNode(BaseModel):
    """Represents a code module in the knowledge graph."""
    path: str
    language: str
    purpose_statement: Optional[str] = None
    domain_cluster: Optional[str] = None
    complexity_score: Optional[float] = None
    change_velocity_30d: Optional[int] = None
    is_dead_code_candidate: bool = False
    last_modified: Optional[datetime] = None


class DatasetNode(BaseModel):
    """Represents a dataset/table in the knowledge graph."""
    name: str
    storage_type: StorageType
    schema_snapshot: Optional[dict] = None
    freshness_sla: Optional[str] = None
    owner: Optional[str] = None
    is_source_of_truth: bool = False


class FunctionNode(BaseModel):
    """Represents a function/method in the knowledge graph."""
    qualified_name: str
    parent_module: str
    signature: str
    purpose_statement: Optional[str] = None
    call_count_within_repo: int = 0
    is_public_api: bool = False


class TransformationNode(BaseModel):
    """Represents a data transformation in the lineage graph."""
    source_datasets: list[str]
    target_datasets: list[str]
    transformation_type: str
    source_file: str
    line_range: tuple[int, int]
    sql_query_if_applicable: Optional[str] = None
