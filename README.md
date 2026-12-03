# mark-it-down-mcp

A local MCP server that turns PDF, Word (`.docx`/`.doc`) and PowerPoint (`.pptx`) files into Markdown.
Nothing leaves your machine. It uses the same conversion code as the mark-it-down web UI
(`..\mark-it-down\converter.py`), so output is identical.

How it works end to end (diagrams): [docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md)

## What it does

One tool: **`convert_to_markdown(path, ...)`**

| You say | Result |
|---|---|
| "Convert `C:\docs\spec.pdf` to markdown" | `C:\docs\spec.md` |
| "Convert everything in `C:\docs`" | one `.md` per supported file in that folder |

- File names are kept; only the extension becomes `.md` (`report.pdf` → `report.md`).
- Folder mode: PDF, Word, PowerPoint, Excel, HTML, CSV. Not recursive unless you ask ("including subfolders").
- Output goes next to each source file unless you give an output folder.
- Existing `.md` files are skipped unless you say "overwrite".
- Two sources with the same base name (`a.pdf`, `a.docx`): first gets `a.md`, the next `a.docx.md`.
- Embedded images are saved to `<name>_images\` beside the `.md` and linked from it.
- One bad file never stops a folder run; failures are listed per file.

**Files attached with the chat "+" button are not visible to the tool.** Give a path on disk instead
(or drop files in a folder and say "convert everything in that folder").

## Install

Requires Python 3.10+ and the `mark-it-down` project in the sibling folder.

```
C:\work\tools\mark-it-down        (shared converter)
C:\work\tools\mark-it-down-mcp    (this project)
```

```powershell
cd C:\work\tools\mark-it-down-mcp
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

The script creates `.venv` and prints the exact registration commands for your paths.

## Set up in Claude Code

```powershell
claude mcp add mark-it-down --scope user -- "C:\work\tools\mark-it-down-mcp\.venv\Scripts\python.exe" -m mark_it_down_mcp
claude mcp list
```

`--scope user` makes it available in every project. Inside Claude Code, `/mcp` shows its status.
Then just ask: *"convert every file in C:\docs to markdown"*.

## Set up in the Claude desktop app (chat)

1. Open **Settings → Developer → Edit Config**. This opens `claude_desktop_config.json`
   (normally `%APPDATA%\Claude\claude_desktop_config.json`).
2. Add the server (keep any servers already there; use doubled backslashes):

```json
{
  "mcpServers": {
    "mark-it-down": {
      "command": "C:\\work\\tools\\mark-it-down-mcp\\.venv\\Scripts\\python.exe",
      "args": ["-m", "mark_it_down_mcp"]
    }
  }
}
```

3. Fully quit and restart the app (tray icon → Quit). The tool appears under the tools/connectors menu.
4. Ask in chat: *"Convert C:\docs\spec.pdf to markdown."* Approve the tool call when asked.

The browser version of claude.ai cannot reach local servers; use the desktop app.

## Share with others

The server runs on each person's own machine, so sharing means sharing the code and having them run setup.

**Option A: git (recommended).**
1. Push both folders to a repo (or one repo with both as subfolders): `mark-it-down` and `mark-it-down-mcp`.
   Keep `.venv`, `dist`, `node_modules` out (already in `.gitignore`).
2. A teammate clones them side by side, runs `setup.ps1`, then the registration command it prints
   (Claude Code) or the JSON above with their own path (Claude desktop).

**Option B: zip.** Zip both folders without `.venv`, `node_modules` and `dist`. Same steps after unzipping.

**Option C: project-scoped config for a team repo (Claude Code).** From the project that should have the tool:
```powershell
claude mcp add mark-it-down --scope project -- "<their python path>" -m mark_it_down_mcp
```
This writes `.mcp.json`, which can be committed. Each teammate must have the venv at that path
(Claude Code asks them to approve project servers on first use), so prefer Option A with `--scope user`
unless everyone uses the same folder layout.

Notes for recipients: Windows, Python 3.10+, no API keys, no network access needed.

## Develop / test

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Tests cover PDF, DOCX, PPTX, MHTML-style `.doc`, folder and recursive mode, name collisions, overwrite
rules, partial failures, and a real stdio round trip through an MCP client.

Logs go to stderr only (stdout is the MCP channel). MCP SDK is pinned `<2` (v2 renamed `FastMCP`).
