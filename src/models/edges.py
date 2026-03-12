"""Pydantic schemas for knowledge graph edges."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel


class EdgeType(str, Enum):
    """Types of edges in the knowledge graph."""
    IMPORTS = "IMPORTS"
    PRODUCES = "PRODUCES"
    CONSUMES = "CONSUMES"
    CALLS = "CALLS"
    CONFIGURES = "CONFIGURES"


class GraphEdge(BaseModel):
    """Represents an edge in the knowledge graph."""
    source: str
    target: str
    edge_type: EdgeType
    weight: Optional[float] = 1.0
    metadata: Optional[dict] = None
