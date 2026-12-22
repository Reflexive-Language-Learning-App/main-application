"""Domain-to-domain imports use the target package's explicit public exports."""
import ast
from importlib.util import resolve_name
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2] / "Backend" / "app" / "modules"


def exports(folder):
    tree = ast.parse((folder / "__init__.py").read_text(encoding="utf8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets
        ):
            return set(ast.literal_eval(node.value))
    return set()


PUBLIC = {p.name: exports(p) for p in ROOT.iterdir() if (p / "__init__.py").exists()}


def violations(source, package):
    owner = package.split(".")[2]
    tree = ast.parse(source)
    roots = {}

    def check(name, line):
        parts = name.split(".")
        if parts[:2] != ["app", "modules"] or len(parts) < 3 or parts[2] == owner:
            return
        if len(parts) > 4 or (len(parts) == 4 and parts[3] not in PUBLIC.get(parts[2], set())):
            yield f"{line}: {name}"

    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            base = resolve_name("." * node.level + (node.module or ""), package)
        elif isinstance(node, ast.Import):
            base = ""
        else:
            continue
        for alias in node.names:
            name = f"{base}.{alias.name}" if base else alias.name
            yield from check(name, node.lineno)
            if name.startswith("app.modules.") and name.count(".") == 2:
                roots[alias.asname or name] = name

    # Also reject content.models after an otherwise valid package import.
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            root = ast.unparse(node.value)
            if root in roots:
                yield from check(f"{roots[root]}.{node.attr}", node.lineno)


@pytest.mark.parametrize("domain", sorted(PUBLIC))
def test_module_interfaces(domain):
    errors = []
    for path in (ROOT / domain).rglob("*.py"):
        package = ".".join(("app", "modules", *path.parent.relative_to(ROOT).parts))
        errors.extend(f"{path.relative_to(ROOT)}:{error}"
                      for error in violations(path.read_text(encoding="utf8"), package))
    assert not errors, errors


@pytest.mark.parametrize("source,invalid", [
    ("from app.modules.content.models import Vocabulary", True),
    ("from app.modules.content import models as hidden", True),
    ("from ..content.models import Vocabulary", True),
    ("from ..identity import profiles", True),
    ("import app.modules.identity.models as models", True),
    ("from app.modules import content as c\nc.models.Vocabulary", True),
    ("import app.modules.content\napp.modules.content.models", True),
    ("from app.modules.content import ensure_words", False),
    ("from ..identity import active_account", False),
    ("from .models import ArenaPool", False),
    ("from app.modules import content\ncontent.get_words", False),
])
def test_import_examples(source, invalid):
    assert bool(list(violations(source, "app.modules.reflex_arena"))) == invalid
