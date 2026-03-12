# Brownfield Cartographer

A multi-agent codebase intelligence system for rapid Forward Deployment Engineering (FDE) onboarding in production environments.

## Overview

The Brownfield Cartographer helps FDEs rapidly develop a working mental model of unfamiliar production codebases. It addresses the "Day-One Problem" where engineers have 72 hours to become useful in a new codebase with limited documentation.

## Features

- **System Map**: Visual and queryable architectural overview
- **Data Lineage Graph**: Full DAG of data flow across Python, SQL, and YAML
- **Semantic Index**: LLM-searchable knowledge base with purpose descriptions
- **Onboarding Brief**: Auto-generated Day-One Brief answering critical questions
- **Living Context**: Auto-updating CODEBASE.md for AI coding agents

## Architecture

The system consists of four specialized agents:

1. **Surveyor** - Static structure analysis using tree-sitter
2. **Hydrologist** - Data flow and lineage analysis
3. **Semanticist** - LLM-powered purpose extraction
4. **Archivist** - Living context and artifact generation

## Installation

```bash
# Clone the repository
git clone https://github.com/amin3ltd/Brownfield_Cartographer.git
cd Brownfield_Cartographer

# Install dependencies
pip install -e .
```

## Usage

```bash
# Analyze a repository
python -m src.cli analyze /path/to/repo

# Query the knowledge graph
python -m src.cli query /path/to/repo
```

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest
```

## License

MIT
