# mark-it-down-mcp — plan

(Living plan. Canonical copy: `C:\work\tools\mark-it-down-mcp\PLAN.md`. Update it as work proceeds.)

## Context
`C:\work\tools\mark-it-down` (Flask UI, `app.py`) already converts PDF/DOCX/PPTX to Markdown, with MHTML-disguised `.doc` handling, DOCX/PDF image extraction and a `post_process` clean-up. We want the same capability as a **local MCP server** so Claude Code and Claude chat (Claude Desktop) can call it: give a file or folder path, get `.md` file(s) back. Nothing leaves the machine.

Constraint: claude.ai in a browser cannot reach a local stdio server. "Claude chat" = **Claude Desktop** (local MCP via `claude_desktop_config.json`). Claude Code = `claude mcp add`. Files attached via the chat Add button are not visible to MCP tools; users give a path or a folder instead.

## Decisions
- **Transport: stdio only.** Works for both clients, no port/auth/CORS.
- **SDK: official `mcp` Python package, `FastMCP`** (`mcp.server.fastmcp`).
- **Reuse the base code, don't copy it.** Extract the conversion core out of `mark-it-down/app.py` into a new Flask-free module `mark-it-down/converter.py`; `app.py` imports it and the MCP server imports it too. One implementation, identical output in UI and MCP.
  - Moves into `converter.py`: `is_mhtml_doc`, `convert_mhtml_doc`, `extract_docx_images`, `extract_pdf_images`, `replace_image_uris`, `post_process`, plus a new `convert_file(path, image_dir, image_url_prefix, extract_images)` that holds the branch logic now inline in `convert_stream` (app.py:482-545: MHTML vs docx vs default, PDF images appended, missing-dependency hints).
  - The extractors currently write to the global `IMAGE_FOLDER` and emit `./images/<name>` URLs; they become parameters (`image_dir`, `image_url_prefix`). The Flask app passes its current values, so UI behavior is unchanged; MCP passes `<out>/<name>_images` and a relative prefix.
  - Stays in `app.py`: Flask routes, SSE streaming (`sse_event`, `STEPS`), upload/temp folders.
  - Packaging: add `[tool.setuptools] py-modules = ["converter"]` to `mark-it-down/pyproject.toml` (flat layout with `app.py`, `test/`, `dist/` breaks auto-discovery). MCP project depends on it via editable install (`pip install -e C:\work\tools\mark-it-down`).
- **Input is a local path: a file OR a folder** (base64 through the model is wasteful). Missing path / unsupported file → clear error.
  - File path → convert that one file.
  - Folder path ("convert everything in this folder") → convert every supported file directly in it. Not recursive unless `recursive=true`.
- **Output naming: keep the base name, swap the extension for `.md`.** `report.pdf` → `report.md`, `deck.pptx` → `deck.md`. Written next to the source unless `output_dir` is given.
  - Collision (e.g. `a.pdf` and `a.docx` in one folder both → `a.md`): the first keeps `a.md`; later ones fall back to `a.docx.md` and the result says so.
  - Existing `.md` is not overwritten unless `overwrite=true`; it is reported as skipped.
- **Result stays small:** per file `{source, output_path, chars, status}`, plus a short preview for single-file calls (`return_content` optional). Images go to `<name>_images/` beside the `.md`, linked relatively.

## Tools
1. `convert_to_markdown(path, recursive=false, output_dir?, overwrite=false, extract_images=true, return_content=false)` — one tool; dispatches on file vs folder. Folder runs continue past per-file failures and return a status list.

Supported: `.pdf .docx .doc .pptx .ppt` (legacy .doc/.ppt: attempt, clear error if MarkItDown can't) plus whatever MarkItDown handles (xlsx, html, csv). Folder mode converts only these and ignores existing `.md` files.

Errors: actionable messages (missing-dependency hints already in `convert_stream`, move with the logic). Conversion runs in a worker thread so the event loop isn't blocked.

## Layout
```
C:\work\tools\mark-it-down\          (existing project, refactored)
  converter.py                       NEW: shared conversion core
  app.py                             slimmed: Flask + SSE, imports converter
  pyproject.toml                     + py-modules = ["converter"]
  test/                              existing tests must still pass

C:\work\tools\mark-it-down-mcp\      (new)
  PLAN.md, README.md
  pyproject.toml                     deps: mcp<2, markitdown-app (editable path dep)
  setup.ps1                          creates .venv, installs, prints registration commands
  src/mark_it_down_mcp/
    __init__.py, __main__.py
    server.py                        FastMCP tool wrapper, main()
    service.py                       convert_path(): the workflow (testable, no MCP types)
    paths.py                         file/folder dispatch, naming, collisions
  tests/test_service.py, test_stdio.py
```
MCP project has its own `.venv` (independent of the UI's dev venv). `.gitignore`: `.venv`, `__pycache__`.

## Client setup and sharing
Step-by-step instructions live in [README.md](README.md): install (`setup.ps1`), registration
(Claude Code: `claude mcp add ... --scope user`; desktop app: Settings → Developer → Edit Config, JSON snippet,
restart), a troubleshooting table, and sharing (git with both folders side by side, zip, or project-scoped `.mcp.json`).
Registration rules: register only `mark-it-down-mcp` (the `mark-it-down` folder is a library it imports);
use the full path of the `.venv` python where `setup.ps1` was run; Claude Code and the desktop app are
registered separately; start a new session / restart the app afterwards.
**Never copy or move a `.venv`** (absolute paths baked in). A copied venv gives `CONNECTION_CLOSED`
(`No module named mark_it_down_mcp`); fix = delete `.venv`, rerun `setup.ps1`, re-register.
Summary: the server runs on each user's machine, so "sharing" = share the code + each person runs `setup.ps1`
and registers it. claude.ai in the browser cannot use it. Logging goes to stderr only.

## Status (2026-12-03)
1. DONE Refactor: `converter.py` extracted; `app.py` imports it. Output verified byte-identical to the old
   code for the sample PDF and MHTML `.doc`; `test/test_doc_mhtml_conversion.py` passes (test adjusted for the
   new `image_dir` parameter; `app.py` re-exports `is_mhtml_doc`, `convert_mhtml_doc`, `post_process`).
2. DONE Scaffold MCP project + own `.venv`; editable install of the base project.
3. DONE `paths.py` (dispatch, naming, collisions) and `service.py` (overwrite rules, per-file errors).
4. DONE `server.py` (`convert_to_markdown`).
5. DONE Tests: 10 pass (formats, folder/recursive, collisions, overwrite, partial failure, real stdio round trip).
6. DONE README with Claude Code / desktop app / sharing instructions; `setup.ps1`.
7. DONE Registered in Claude Code (user scope) on the dev machine and converted the 12 PDFs in
   `asa-release\milestones\ja` to `.md` (via the service function; the MCP tool itself had not loaded yet).
   TODO (user): register in Claude desktop app; confirm the tool works from a fresh Claude Code session.
7a. DONE README rewritten with registration steps for both apps, rebuild-venv guidance and troubleshooting
   (after a copied venv at `c:	oolsepo` failed with CONNECTION_CLOSED).
8. NOT RUN: `test/test_pdf_table_rendering.py` (needs running app + Playwright); UI not re-checked by hand
   after the refactor.

Findings: `mcp` 2.x renamed `FastMCP` to `MCPServer`, so the SDK is pinned `<2`. The MCP venv resolved
`markitdown` 0.1.10 while the UI venv has 0.1.7 (base `pyproject.toml` leaves it unpinned); output may differ
slightly between them. MarkItDown treats a non-PDF file named `.pdf` as plain text rather than failing.

## Verification
- `pytest` in `mark-it-down/test` (MHTML doc, PDF table rendering) unchanged-green after the refactor; spot-check UI on `test/KANO-based Scoring Source.pdf`.
- MCP tests: each format, MHTML `.doc`, missing path, unsupported extension, folder mode, name collision, overwrite refusal.
- `npx @modelcontextprotocol/inspector`: list tool, convert a real PDF/DOCX/PPTX and a folder; check `.md` + `_images/` on disk.
- Claude Code: `claude mcp list` shows connected; "convert everything in C:\docs" produces `.md` files with the same base names.
- Claude Desktop: restart, tool appears, same prompt works.

## Open / later
- `post_process` includes UI/locale-specific rules (e.g. keeps `![電球]` images, strips `©`/confidential lines). Shared for consistency now; add `post_process=false` option if it proves too opinionated for general use.
- HTTP transport for remote use; OCR for scanned PDFs.
- Security: paths unrestricted by default; consider an `allowed_roots` env var.
