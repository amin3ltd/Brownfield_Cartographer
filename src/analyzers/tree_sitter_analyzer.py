"""Tree-sitter based multi-language AST parsing with LanguageRouter."""

from pathlib import Path
from typing import Optional

try:
    import tree_sitter_languages
    from tree_sitter import Language, Parser
except ImportError:
    tree_sitter_languages = None


# Language file extensions mapping
LANGUAGE_EXTENSIONS = {
    ".py": "python",
    ".sql": "sql",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".js": "javascript",
    ".ts": "typescript",
    ".java": "java",
    ".rb": "ruby",
    ".go": "go",
    ".rs": "rust",
    ".md": "markdown",
}


class LanguageRouter:
    """Selects the correct tree-sitter grammar based on file extension."""

    def __init__(self):
        if tree_sitter_languages is None:
            raise ImportError("tree-sitter-languages not installed")

        self._parsers: dict[str, Parser] = {}

    def get_parser(self, file_path: str) -> Optional[Parser]:
        """Get a tree-sitter parser for the given file."""
        ext = Path(file_path).suffix.lower()
        language_name = LANGUAGE_EXTENSIONS.get(ext)

        if not language_name:
            return None

        if language_name not in self._parsers:
            try:
                language = tree_sitter_languages.get_language(language_name)
                parser = Parser(language)
                self._parsers[language_name] = parser
            except Exception:
                return None

        return self._parsers[language_name]

    def get_language(self, file_path: str) -> Optional[str]:
        """Get the language name for a file."""
        ext = Path(file_path).suffix.lower()
        return LANGUAGE_EXTENSIONS.get(ext)


class TreeSitterAnalyzer:
    """Multi-language AST parsing using tree-sitter."""

    def __init__(self):
        self.router = LanguageRouter()

    def parse_file(self, file_path: str) -> Optional[dict]:
        """Parse a file and return AST information."""
        parser = self.router.get_parser(file_path)
        if parser is None:
            return None

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            tree = parser.parse(bytes(content, "utf8"))
            language = self.router.get_language(file_path)

            return {
                "path": file_path,
                "language": language,
                "content": content,
                "root_node": tree.root_node,
            }
        except Exception as e:
            print(f"Error parsing {file_path}: {e}")
            return None

    def extract_imports(self, file_path: str) -> list[str]:
        """Extract import statements from a Python file."""
        result = self.parse_file(file_path)
        if not result or result.get("language") != "python":
            return []

        imports = []
        root = result["root_node"]

        # Walk the tree to find import statements
        def walk(node):
            if node.type == "import_statement" or node.type == "import_from_statement":
                imports.append(result["content"][node.start_byte : node.end_byte])
            for child in node.children:
                walk(child)

        walk(root)
        return imports

    def extract_functions(self, file_path: str) -> list[dict]:
        """Extract function definitions from a file."""
        result = self.parse_file(file_path)
        if not result:
            return []

        functions = []
        root = result["root_node"]

        def walk(node):
            if node.type == "function_definition":
                name_node = node.child_by_field_name("name")
                if name_node:
                    functions.append({
                        "name": name_node.text.decode("utf8") if isinstance(name_node.text, bytes) else name_node.text,
                        "start_line": node.start_point[0] + 1,
                        "end_line": node.end_point[0] + 1,
                    })
            for child in node.children:
                walk(child)

        walk(root)
        return functions

    def extract_classes(self, file_path: str) -> list[dict]:
        """Extract class definitions from a file."""
        result = self.parse_file(file_path)
        if not result:
            return []

        classes = []
        root = result["root_node"]

        def walk(node):
            if node.type == "class_definition":
                name_node = node.child_by_field_name("name")
                if name_node:
                    classes.append({
                        "name": name_node.text.decode("utf8") if isinstance(name_node.text, bytes) else name_node.text,
                        "start_line": node.start_point[0] + 1,
                        "end_line": node.end_point[0] + 1,
                    })
            for child in node.children:
                walk(child)

        walk(root)
        return classes

    def analyze_module(self, file_path: str) -> dict:
        """Analyze a single module and return all extracted info."""
        return {
            "path": file_path,
            "language": self.router.get_language(file_path),
            "imports": self.extract_imports(file_path),
            "functions": self.extract_functions(file_path),
            "classes": self.extract_classes(file_path),
        }
