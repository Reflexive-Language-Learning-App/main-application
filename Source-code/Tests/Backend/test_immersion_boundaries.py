"""Immersion reaches other modules only through their package root (public interface)."""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "Backend" / "app"


def _imports(path: Path):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf8"))):
        if isinstance(node, ast.ImportFrom) and node.module:
            names = [node.module] + [f"{node.module}.{a.name}" for a in node.names]
            yield node.lineno, node.module, names
        elif isinstance(node, ast.Import):
            for alias in node.names:
                yield node.lineno, alias.name, [alias.name]


def test_immersion_uses_only_public_interfaces():
    offenders = []
    for path in (ROOT / "modules" / "immersion").rglob("*.py"):
        for line, module, _ in _imports(path):
            parts = module.split(".")
            if parts[:2] == ["app", "modules"] and len(parts) > 2 and parts[2] != "immersion":
                if len(parts) > 3:  # e.g. app.modules.content.models
                    offenders.append(f"{path.name}:{line} imports {module}")
    assert offenders == []
