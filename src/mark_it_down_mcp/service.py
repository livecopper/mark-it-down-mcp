"""The conversion workflow behind the MCP tool (kept free of MCP types so it is easy to test)."""
from __future__ import annotations

from pathlib import Path

from converter import convert_file, friendly_error

from .paths import collect_sources, plan_jobs

PREVIEW_CHARS = 2000


def convert_path(
    path: str,
    recursive: bool = False,
    output_dir: str | None = None,
    overwrite: bool = False,
    extract_images: bool = True,
    return_content: bool = False,
) -> dict:
    """Convert a file, or every supported file in a folder, to .md files."""
    src_path = Path(path).expanduser()
    out_dir = Path(output_dir).expanduser() if output_dir else None
    is_single = src_path.is_file()

    sources = collect_sources(src_path, recursive)
    if not sources:
        return {"converted": 0, "results": [], "message": f"No supported files found in {src_path}"}

    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for job in plan_jobs(sources, out_dir):
        entry = {"source": str(job.source), "output_path": str(job.target)}
        if job.note:
            entry["note"] = job.note
        if job.target.exists() and not overwrite:
            entry["status"] = "skipped (exists; pass overwrite=true to replace)"
            results.append(entry)
            continue
        try:
            md = convert_file(
                str(job.source),
                image_dir=str(job.target.parent / f"{job.target.stem}_images"),
                url_prefix=f"{job.target.stem}_images",
                extract_images=extract_images,
            )
            job.target.parent.mkdir(parents=True, exist_ok=True)
            job.target.write_text(md, encoding="utf-8")
        except Exception as e:  # keep going in folder mode
            entry["status"] = "error"
            entry["error"] = friendly_error(e, job.source.name)
            results.append(entry)
            continue
        entry["status"] = "converted"
        entry["chars"] = len(md)
        if is_single:
            entry["preview"] = md if return_content else md[:PREVIEW_CHARS]
            if not return_content and len(md) > PREVIEW_CHARS:
                entry["preview_truncated"] = True
        results.append(entry)

    return {
        "converted": sum(1 for r in results if r["status"] == "converted"),
        "failed": sum(1 for r in results if r["status"] == "error"),
        "skipped": sum(1 for r in results if r["status"].startswith("skipped")),
        "results": results,
    }
