"""Orchestrator for the Brownfield Cartographer multi-agent system."""

import json
from pathlib import Path
from typing import Optional

from src.agents.surveyor import SurveyorAgent
from src.agents.hydrologist import HydrologistAgent
from src.graph.knowledge_graph import KnowledgeGraph


class Orchestrator:
    """Wires Surveyor + Hydrologist in sequence, serializes outputs to .cartography/."""

    def __init__(self, repo_path: str):
        self.repo_path = Path(repo_path)
        self.cartography_dir = self.repo_path / ".cartography"
        self.knowledge_graph = KnowledgeGraph()
        self.surveyor = SurveyorAgent(self.repo_path)
        self.hydrologist = HydrologistAgent(self.repo_path)

    def run_full_analysis(self) -> dict:
        """Run the full analysis pipeline."""
        print(f"Starting analysis of: {self.repo_path}")

        # Create cartography directory
        self.cartography_dir.mkdir(exist_ok=True)

        # Phase 1: Surveyor - Static Structure Analysis
        print("[1/2] Running Surveyor agent (static structure)...")
        module_graph = self.surveyor.analyze()
        self.knowledge_graph.merge_module_graph(module_graph)

        # Phase 2: Hydrologist - Data Lineage Analysis
        print("[2/2] Running Hydrologist agent (data lineage)...")
        lineage_graph = self.hydrologist.analyze()
        self.knowledge_graph.merge_lineage_graph(lineage_graph)

        # Serialize outputs
        self._serialize_outputs()

        print("Analysis complete!")
        return {
            "module_graph_nodes": len(module_graph.nodes),
            "module_graph_edges": len(module_graph.edges),
            "lineage_graph_nodes": len(lineage_graph.nodes),
            "lineage_graph_edges": len(lineage_graph.edges),
        }

    def _serialize_outputs(self) -> None:
        """Serialize knowledge graph to .cartography/ directory."""
        # Module graph
        module_graph_path = self.cartography_dir / "module_graph.json"
        module_data = self.knowledge_graph.export_module_graph()
        with open(module_graph_path, "w") as f:
            json.dump(module_data, f, indent=2)
        print(f"  Saved: {module_graph_path}")

        # Lineage graph
        lineage_graph_path = self.cartography_dir / "lineage_graph.json"
        lineage_data = self.knowledge_graph.export_lineage_graph()
        with open(lineage_graph_path, "w") as f:
            json.dump(lineage_data, f, indent=2)
        print(f"  Saved: {lineage_graph_path}")


def run_analysis(repo_path: str) -> dict:
    """Convenience function to run the full analysis."""
    orchestrator = Orchestrator(repo_path)
    return orchestrator.run_full_analysis()


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python -m src.orchestrator <repo_path>")
        sys.exit(1)

    run_analysis(sys.argv[1])
