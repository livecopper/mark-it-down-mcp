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

Requires Windows, Python 3.10+ and the `mark-it-down` project in the sibling folder:

```
<any folder>\mark-it-down        (shared converter)
<any folder>\mark-it-down-mcp    (this project)
```

Examples below use `C:\tools\repo`; substitute your own folder.

```powershell
cd C:\tools\repo\mark-it-down-mcp
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

The script creates `.venv`, installs both projects and prints the registration commands for your paths.

**Never copy or move a `.venv`.** A venv stores absolute paths, so a copied one fails to start
("Connection closed" in Claude). After moving or cloning the folders, delete `.venv` and run `setup.ps1` again.

## Register the server

Registering tells Claude which command starts the server. Do it once per machine, per app.
Use the full path of the `.venv` python in the folder where you ran `setup.ps1`.

### Claude Code

```powershell
claude mcp add mark-it-down --scope user -- "C:\tools\repo\mark-it-down-mcp\.venv\Scripts\python.exe" -m mark_it_down_mcp
claude mcp list
```

- `--scope user` makes it available in every project.
- `claude mcp list` should show `mark-it-down ... ✔ Connected`. Inside Claude Code, `/mcp` shows the same.
- Start a new Claude Code session after adding it, then ask: *"convert every file in C:\docs to markdown"*.
- Already registered with a wrong path? Run `claude mcp remove mark-it-down` and add it again.

### Claude desktop app (chat)

1. Open **Settings → Developer → Edit Config**. This opens `claude_desktop_config.json`
   (normally `%APPDATA%\Claude\claude_desktop_config.json`).
2. Add the server, keeping any servers already there. Use doubled backslashes:

```json
{
  "mcpServers": {
    "mark-it-down": {
      "command": "C:\tools\repo\mark-it-down-mcp\.venv\Scripts\python.exe",
      "args": ["-m", "mark_it_down_mcp"]
    }
  }
}
```

3. Fully quit and restart the app (tray icon → Quit). The tool appears under the tools/connectors menu.
4. Ask in chat: *"Convert C:\docs\spec.pdf to markdown."* Approve the tool call when asked.

The browser version of claude.ai cannot reach local servers; use the desktop app.

### Check it works without Claude

```powershell
cd C:\tools\repo\mark-it-down-mcp
.\.venv\Scripts\python.exe -m pytest -q
```

### Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `Failed to connect — CONNECTION_CLOSED` | Server crashed at startup. Usually a copied/moved `.venv`, or the sibling `mark-it-down` folder is missing. | Run `.\.venv\Scripts\python.exe -m mark_it_down_mcp` in a terminal to see the error. `No module named mark_it_down_mcp` means rebuild: delete `.venv`, run `setup.ps1`. |
| `setup.ps1` says it cannot find `converter.py` | `mark-it-down` is not next to `mark-it-down-mcp`, or is an old version without `converter.py`. | Put the current `mark-it-down` beside it and rerun. |
| Registered, but tool missing in the session | Session started before registration. | Start a new Claude Code session / restart the desktop app. |
| Works in Claude Code, not in the desktop app | They are registered separately. | Add the JSON config above. |
| Tool can't see an attached file | Chat attachments are not on disk for the server. | Give a path or folder. |
| `claude` command not found | Claude Code CLI not on PATH. | Use the desktop app config, or install the CLI. |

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
