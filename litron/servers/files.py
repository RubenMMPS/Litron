import argparse
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

BLOCKED_NAMES = {".git", ".venv", "node_modules", "__pycache__"}
BLOCKED_PREFIXES = (".env",)
MAX_READ_CHARS = 20000


def is_blocked(name):
    return name in BLOCKED_NAMES or name.startswith(BLOCKED_PREFIXES)


def build_server(root):
    base = Path(root).resolve()
    server = MCPServer("litron-files", log_level="WARNING")

    def resolve(relative):
        path = (base / relative).resolve()
        if path != base and base not in path.parents:
            raise ToolError("la ruta queda fuera de la carpeta permitida")
        if any(is_blocked(part) for part in path.relative_to(base).parts):
            raise ToolError("la ruta está bloqueada")
        return path

        @server.tool(description="Lista el contenido de una carpeta. La raíz del servidor es la carpeta compartida 'shared' y las rutas son relativas a ella. Usa '.' para la raíz.")
    def list_directory(path: str = ".") -> str:
        target = resolve(path)
        if not target.is_dir():
            raise ToolError("no es una carpeta o no existe")
        entries = sorted(target.iterdir(), key=lambda entry: (entry.is_file(), entry.name.lower()))
        lines = [
            ("[dir] " if entry.is_dir() else "[file] ") + entry.name
            for entry in entries
            if not is_blocked(entry.name)
        ]
        return "\n".join(lines) or "(carpeta vacía)"

    @server.tool(description="Lee un archivo de texto de la carpeta compartida (ruta relativa a ella). Devuelve como máximo max_chars caracteres.")
    def read_text_file(path: str, max_chars: int = 8000) -> str:
        target = resolve(path)
        if not target.is_file():
            raise ToolError("no es un archivo o no existe")
        limit = max(1, min(max_chars, MAX_READ_CHARS))
        with target.open("r", encoding="utf-8", errors="replace") as handle:
            text = handle.read(limit + 1)
        if "\x00" in text:
            raise ToolError("el archivo parece binario")
        if len(text) > limit:
            return text[:limit] + "\n[...truncado]"
        return text

    return server


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    arguments = parser.parse_args()
    if not Path(arguments.root).is_dir():
        raise SystemExit(f"la carpeta raíz no existe: {arguments.root}")
    build_server(arguments.root).run()


if __name__ == "__main__":
    main()
