"""init-deep — auto-generate hierarchical AGENTS.md files throughout a project."""
import os
from pathlib import Path
from typing import Optional, List, Dict
from .ai_base import ask

AGENTS_MD_SYSTEM = """You are a senior developer writing AGENTS.md files for an AI coding agent.
AGENTS.md files tell AI agents what lives in a directory and how to work with it effectively.

Write a concise AGENTS.md for this directory. Include:
- Purpose of this directory (1-2 sentences)
- Key files and what they do
- Patterns and conventions used here
- What agents SHOULD do in this directory
- What agents SHOULD NOT do (gotchas, constraints)
- Dependencies on other directories

Keep it under 300 words. Be specific, not generic. Write for an AI agent, not a human."""

SKIP_DIRS = {
    ".git", "__pycache__", "node_modules", ".venv", "venv", "env",
    ".env", "dist", "build", ".next", ".nuxt", "coverage", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", "*.egg-info",
}


def _should_skip(dirname: str) -> bool:
    return dirname in SKIP_DIRS or dirname.startswith(".") or dirname.endswith(".egg-info")


def _get_dir_summary(dir_path: Path, max_files: int = 20) -> str:
    """Build a summary of a directory's contents for the LLM."""
    lines = [f"Directory: {dir_path.name}/\n"]

    # List immediate files
    files = [f for f in dir_path.iterdir() if f.is_file()]
    files.sort()
    if files:
        lines.append("Files:")
        for f in files[:max_files]:
            size = f.stat().st_size
            lines.append(f"  {f.name} ({size} bytes)")
        if len(files) > max_files:
            lines.append(f"  ... and {len(files) - max_files} more files")

    # List subdirs
    subdirs = [d for d in dir_path.iterdir() if d.is_dir() and not _should_skip(d.name)]
    if subdirs:
        lines.append("\nSubdirectories:")
        for d in subdirs[:10]:
            sub_files = list(d.iterdir())
            lines.append(f"  {d.name}/ ({len(sub_files)} items)")

    # Try to read key files (README, __init__, index, main)
    key_names = ["__init__.py", "index.py", "main.py", "index.ts", "index.js",
                 "README.md", "models.py", "routes.py", "config.py"]
    for name in key_names:
        f = dir_path / name
        if f.exists():
            try:
                content = f.read_text(encoding="utf-8", errors="replace")[:800]
                lines.append(f"\n--- {name} (first 800 chars) ---\n{content}")
                break
            except Exception:
                pass

    return "\n".join(lines)


def _generate_agents_md(dir_path: Path, project_root: Path) -> str:
    """Generate AGENTS.md content for a directory."""
    summary = _get_dir_summary(dir_path)
    rel_path = dir_path.relative_to(project_root)

    return ask(AGENTS_MD_SYSTEM, (
        f"Project root: {project_root.name}/\n"
        f"This directory: {rel_path}/\n\n"
        f"{summary}"
    ), max_tokens=1024)


def init_deep(
    project_path: str,
    overwrite: bool = False,
    max_depth: int = 3,
    dry_run: bool = False,
) -> dict:
    """
    Traverse project and generate AGENTS.md files at each directory level.

    Args:
        project_path: Root of the project to document
        overwrite: If False, skip dirs that already have AGENTS.md
        max_depth: Max directory depth to traverse
        dry_run: If True, show what would be created without writing files

    Returns:
        dict with created/skipped/failed file counts and list of paths
    """
    root = Path(project_path).resolve()
    if not root.exists():
        return {"error": f"Path not found: {project_path}"}

    created = []
    skipped = []
    failed = []

    def _traverse(current: Path, depth: int):
        if depth > max_depth:
            return

        agents_md = current / "AGENTS.md"

        if agents_md.exists() and not overwrite:
            skipped.append(str(agents_md.relative_to(root)))
        else:
            try:
                content = _generate_agents_md(current, root)
                if not dry_run:
                    agents_md.write_text(content, encoding="utf-8")
                created.append(str(agents_md.relative_to(root)))
            except Exception as e:
                failed.append({"path": str(current.relative_to(root)), "error": str(e)})

        # Recurse into subdirectories
        for subdir in sorted(current.iterdir()):
            if subdir.is_dir() and not _should_skip(subdir.name):
                _traverse(subdir, depth + 1)

    _traverse(root, depth=0)

    return {
        "project": str(root),
        "dry_run": dry_run,
        "created": created,
        "skipped": skipped,
        "failed": failed,
        "total_created": len(created),
        "total_skipped": len(skipped),
    }
