"""Label isolation checker (plan rule 11), used by tests/test_isolation.py.

Model-visible modules (anything that builds prompts, hosts tools, adapts models, records or replays
vendors and web snapshots, or runs trials) must not reach substitute.truth or substitute.grading
through any chain of imports, must not import dynamically, and must not mention the truth/ directory
or the label file in code. Docstrings are ignored; every other string constant and identifier is scanned.
"""
from __future__ import annotations

import ast
import fnmatch
import re
from pathlib import Path

FORBIDDEN_MODULES = {"substitute.truth", "substitute.grading"}
MODEL_VISIBLE_GLOBS = (
    "vendors/*.py", "vendors/**/*.py", "websnap.py", "roster.py", "netsafe.py", "budget.py",
    "tools.py", "policies.py", "prompts.py", "runner.py", "ledger.py", "adapters/*.py", "adapters/**/*.py",
    "protocol.py", "listings.py", "suites.py", "plan.py", "evidence.py", "audit.py", "hashes.py", "reverify.py",
)
FORBIDDEN_TEXT = re.compile(r"(^|[/\\])truth([/\\]|$)|labels\.csv|labels_template|substitute\.truth|"
                            r"substitute\.grading|hq_aliases")
FORBIDDEN_NAMES = {"TRUTH_DIR", "LABELS_PATH", "grade_answer", "validate_labels", "load_labels"}


def module_name(pkg_root: Path, pkg: str, path: Path) -> str:
    rel = path.relative_to(pkg_root).with_suffix("")
    parts = [pkg, *rel.parts]
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def _docstring_nodes(tree: ast.AST) -> set[int]:
    ids = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
                    and isinstance(body[0].value.value, str):
                ids.add(id(body[0].value))
    return ids


def imports_of(path: Path, modname: str, is_pkg: bool, known: set[str]) -> tuple[set[str], list[str]]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found, problems = set(), []
    base_parts = modname.split(".") if is_pkg else modname.split(".")[:-1]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                found.add(a.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                parent = base_parts[:len(base_parts) - (node.level - 1)]
                target = ".".join(parent + ([node.module] if node.module else []))
            else:
                target = node.module or ""
            found.add(target)
            for a in node.names:                      # `from . import grading` imports a submodule
                if f"{target}.{a.name}" in known:
                    found.add(f"{target}.{a.name}")
        elif isinstance(node, ast.Call):
            fn = node.func
            name = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, "id", "")
            if name in ("__import__", "import_module"):
                problems.append(f"{modname}: dynamic import is not allowed in model-visible code")
    return found, problems


def scan_text(path: Path, modname: str) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docs = _docstring_nodes(tree)
    problems = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
            if FORBIDDEN_TEXT.search(node.value):
                problems.append(f"{modname}: string {node.value[:60]!r} refers to labels or truth/")
        elif isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            problems.append(f"{modname}: uses {node.id}")
        elif isinstance(node, ast.Attribute) and node.attr in FORBIDDEN_NAMES:
            problems.append(f"{modname}: uses .{node.attr}")
    return problems


def check(pkg_root: Path, pkg: str = "substitute") -> tuple[list[str], list[str]]:
    """Return (violations, model_visible_modules_checked)."""
    files = {module_name(pkg_root, pkg, p): p for p in pkg_root.rglob("*.py")}
    known = set(files)
    graph, problems = {}, []
    for mod, p in files.items():
        deps, dyn = imports_of(p, mod, p.name == "__init__.py", known)
        graph[mod] = {d for d in deps if d in known}
        if dyn:
            problems.append((mod, dyn))
    visible = sorted(m for m, p in files.items()
                     if any(fnmatch.fnmatch(p.relative_to(pkg_root).as_posix(), g) for g in MODEL_VISIBLE_GLOBS))
    violations: list[str] = []
    for start in visible:
        seen, stack, parent = {start}, [start], {start: None}
        while stack:
            cur = stack.pop()
            for nxt in sorted(graph.get(cur, ())):
                if nxt not in seen:
                    seen.add(nxt)
                    parent[nxt] = cur
                    stack.append(nxt)
        for bad in sorted(seen & FORBIDDEN_MODULES):
            chain, node = [], bad
            while node:
                chain.append(node)
                node = parent[node]
            violations.append(f"{start} reaches {bad}: {' -> '.join(reversed(chain))}")
        for mod in sorted(seen - FORBIDDEN_MODULES):
            violations += scan_text(files[mod], mod)
            violations += [msg for m, msgs in problems if m == mod for msg in msgs]
    return sorted(set(violations)), visible
