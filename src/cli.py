"""Command-line interface for the Brownfield Cartographer."""

import argparse
import sys
from pathlib import Path


def analyze(repo_path: str) -> None:
    """Analyze a repository and generate cartography artifacts."""
    print(f"Analyzing repository: {repo_path}")
    
    path = Path(repo_path)
    if not path.exists():
        print(f"Error: Path '{repo_path}' does not exist")
        sys.exit(1)
    
    print(f"Repository path exists: {path.resolve()}")
    print("Analysis complete.")


def query(repo_path: str, question: str) -> None:
    """Query the knowledge graph."""
    print(f"Querying repository: {repo_path}")
    print(f"Question: {question}")
    print("Query processing not yet implemented.")


def main() -> None:
    """Main entry point for the CLI."""
    parser = argparse.ArgumentParser(
        description="Brownfield Cartographer - Codebase Intelligence System"
    )
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # Analyze subcommand
    analyze_parser = subparsers.add_parser(
        "analyze", help="Analyze a repository"
    )
    analyze_parser.add_argument(
        "repo_path",
        help="Path to the repository (local or GitHub URL)"
    )
    
    # Query subcommand
    query_parser = subparsers.add_parser(
        "query", help="Query the knowledge graph"
    )
    query_parser.add_argument(
        "repo_path",
        help="Path to the repository"
    )
    query_parser.add_argument(
        "question",
        help="Question to ask about the codebase"
    )
    
    args = parser.parse_args()
    
    if args.command == "analyze":
        analyze(args.repo_path)
    elif args.command == "query":
        query(args.repo_path, args.question)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
