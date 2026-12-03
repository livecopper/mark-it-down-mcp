"""MCP server (stdio). Logging goes to stderr only: stdout is the protocol channel."""
from __future__ import annotations

import asyncio
import logging
import sys

from mcp.server.fastmcp import FastMCP

from .service import convert_path

logging.basicConfig(stream=sys.stderr, level=logging.INFO)

mcp = FastMCP("mark-it-down")


@mcp.tool()
async def convert_to_markdown(
    path: str,
    recursive: bool = False,
    output_dir: str | None = None,
    overwrite: bool = False,
    extract_images: bool = True,
    return_content: bool = False,
) -> dict:
    """Convert PDF, Word (.docx/.doc), PowerPoint (.pptx) and similar files to Markdown .md files.

    path: absolute path of a FILE (converts that file) or a FOLDER (converts every
        supported document directly inside it). Use this for "convert this file"
        and "convert everything in this folder". Files attached in the chat are
        not visible here: give the path on disk.
    recursive: for a folder, also convert files in subfolders.
    output_dir: where to write .md files. Default: next to each source file.
    overwrite: replace .md files that already exist (default: skip them).
    extract_images: save embedded images to "<name>_images/" next to the .md.
    return_content: for a single file, return the whole Markdown instead of a 2000-char preview.

    Output files keep the source base name with a .md extension (report.pdf -> report.md).
    """
    return await asyncio.to_thread(
        convert_path, path, recursive, output_dir, overwrite, extract_images, return_content
    )


def main() -> None:
    mcp.run()  # stdio transport


if __name__ == "__main__":
    main()
