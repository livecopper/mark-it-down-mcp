"""File/folder dispatch, output naming and collision rules (no MCP, no conversion)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

# Extensions folder mode converts. A single explicit file may be anything
# MarkItDown understands; folder mode sticks to document formats.
FOLDER_EXTENSIONS = {".pdf", ".docx", ".doc", ".pptx", ".ppt", ".xlsx", ".xls", ".html", ".htm", ".csv"}


@dataclass
class Job:
    source: Path
    target: Path          # the .md file to write
    note: str = ""        # e.g. "renamed: name collision"


def collect_sources(path: Path, recursive: bool) -> list[Path]:
    """Return the files to convert for a file or folder path."""
    if not path.exists():
        raise FileNotFoundError(f"Path does not exist: {path}")
    if path.is_file():
        return [path]
    if not path.is_dir():
        raise ValueError(f"Not a file or folder: {path}")
    it = path.rglob("*") if recursive else path.glob("*")
    return sorted(
        p for p in it
        if p.is_file() and p.suffix.lower() in FOLDER_EXTENSIONS and not p.name.startswith("~$")
    )


def plan_jobs(sources: list[Path], output_dir: Path | None) -> list[Job]:
    """Map sources to target .md paths: keep the base name, swap the extension.

    If two sources would land on the same target (a.pdf + a.docx), the first
    keeps ``a.md`` and later ones become ``a.docx.md``.
    """
    taken: set[Path] = set()
    jobs: list[Job] = []
    for src in sources:
        folder = output_dir if output_dir else src.parent
        target = folder / (src.stem + ".md")
        note = ""
        if target in taken:
            target = folder / (src.name + ".md")
            note = "renamed: another file in this run maps to the same .md name"
        taken.add(target)
        jobs.append(Job(src, target, note))
    return jobs
