# How mark-it-down-mcp works

From a sentence typed in Claude to `.md` files on disk. Everything runs on your machine.

## 1. The big picture

```mermaid
flowchart LR
    U["You, in Claude<br/>'convert everything in C:\docs'"] --> C["Claude (Code or desktop app)"]
    C -- "tool call: convert_to_markdown(path=...)<br/>MCP over stdio" --> S["server.py<br/>(FastMCP)"]
    S --> V["service.py<br/>convert_path()"]
    V --> P["paths.py<br/>pick files, name outputs"]
    V --> K["converter.py<br/>(shared with the web UI)"]
    K --> M["MarkItDown<br/>+ mammoth, PyMuPDF"]
    K --> F[(".md files<br/>+ name_images/")]
    V -- "small JSON result" --> S --> C --> U2["Claude tells you what was written"]
```

Claude never receives the file contents unless you ask for them. It sends a path; the server reads
the file from disk and writes the `.md` next to it. Files attached with the chat "+" button are
not on disk for the server, so give a path or a folder.

## 2. Step by step

```mermaid
sequenceDiagram
    actor You
    participant Claude
    participant Server as MCP server (stdio)
    participant Service as service.convert_path
    participant Conv as converter.convert_file
    participant Disk

    You->>Claude: "Convert everything in C:\docs to md"
    Claude->>Server: call convert_to_markdown(path="C:\docs")
    Server->>Service: run in a worker thread
    Service->>Disk: is it a file or a folder? list supported files
    Service->>Service: plan_jobs: report.pdf -> report.md (resolve name clashes)
    loop each file
        alt target .md exists and overwrite=false
            Service-->>Service: status "skipped"
        else
            Service->>Conv: convert_file(source, image_dir=name_images)
            Conv->>Disk: read PDF / DOCX / PPTX
            Conv-->>Service: Markdown text
            Service->>Disk: write name.md (UTF-8)
        end
        Note over Service: an error on one file is recorded; the loop continues
    end
    Service-->>Server: {converted, failed, skipped, results[]}
    Server-->>Claude: JSON result
    Claude-->>You: "Converted 12 files"
```

## 3. What each piece does

| File | Role |
|---|---|
| `src/mark_it_down_mcp/server.py` | Declares the single MCP tool `convert_to_markdown` and runs it off the event loop. Logs to stderr only (stdout carries the protocol). |
| `src/mark_it_down_mcp/service.py` | The workflow: resolve the path, loop over files, apply overwrite rules, collect per-file results. |
| `src/mark_it_down_mcp/paths.py` | `collect_sources` (file vs folder, recursive or not) and `plan_jobs` (output names, collisions). |
| `mark-it-down/converter.py` | The conversion core, shared with the web UI, so both produce identical Markdown. |

## 4. Input: what Claude can pass

| Parameter | Meaning | Default |
|---|---|---|
| `path` | A file, or a folder | required |
| `recursive` | Include subfolders (folder mode) | false |
| `output_dir` | Write `.md` files here | next to each source |
| `overwrite` | Replace existing `.md` | false (skipped) |
| `extract_images` | Save embedded images | true |
| `return_content` | Single file: return full text, not a 2000-char preview | false |

## 5. Choosing files and names

```mermaid
flowchart TD
    A["path"] --> B{"exists?"}
    B -- no --> E1["error: path does not exist"]
    B -- yes --> C{"file or folder?"}
    C -- file --> D["convert that one file"]
    C -- folder --> F["list files directly inside<br/>(subfolders only if recursive)<br/>pdf docx doc pptx ppt xlsx xls html htm csv<br/>ignores ~$temp files and existing .md"]
    D --> G["name = base name + .md"]
    F --> G
    G --> H{"same .md name already<br/>used in this run?"}
    H -- yes --> I["use full name: a.docx.md<br/>and note it in the result"]
    H -- no --> J["keep: report.pdf -> report.md"]
```

## 6. Converting one file

```mermaid
flowchart TD
    S["source file"] --> T{"Word file (.doc/.docx)<br/>that is really a<br/>'Save as Web Page' (MHTML) export?"}
    T -- yes --> H["parse the MIME parts, save images,<br/>treat the HTML part as HTML"]
    T -- no --> W{"Word file?"}
    W -- yes --> IM["mammoth pre-scan:<br/>save embedded images to name_images/"]
    W -- no --> MD["MarkItDown converts<br/>(PDF, PPTX, XLSX, HTML, CSV...)"]
    IM --> MD
    H --> MD
    MD --> PP["post_process: strip boilerplate (page numbers,<br/>copyright/confidential lines), fix tables,<br/>bullets, image links"]
    PP --> PDF{"PDF?"}
    PDF -- yes --> PI["PyMuPDF extracts embedded images,<br/>appended under '## Extracted Images'"]
    PDF -- no --> OUT
    PI --> OUT["Markdown text -> name.md"]
```

## 7. What you get back

A single file returns its status and a preview. A folder returns one entry per file:

```json
{
  "converted": 2, "failed": 1, "skipped": 0,
  "results": [
    {"source": "C:\\docs\\a.pdf",  "output_path": "C:\\docs\\a.md",  "status": "converted", "chars": 10285},
    {"source": "C:\\docs\\a.docx", "output_path": "C:\\docs\\a.docx.md", "status": "converted",
     "note": "renamed: another file in this run maps to the same .md name"},
    {"source": "C:\\docs\\b.pptx", "output_path": "C:\\docs\\b.md", "status": "error",
     "error": "Missing dependency for .pptx files.\nRun: pip install \"markitdown[pptx]\""}
  ]
}
```

Statuses: `converted`, `skipped (exists; pass overwrite=true to replace)`, `error`.

## 8. Where files end up

```
C:\docs\
  report.pdf
  report.md              <- written by the server
  report_images\         <- only if the PDF/DOCX had images
    3f9a....png
  deck.pptx
  deck.md
```

Image links inside `report.md` are relative (`report_images/3f9a....png`), so the folder can be moved as a unit.

## 9. Setup and limits

- Registration and sharing: see [../README.md](../README.md).
- The tool only sees paths on the machine running the server.
- `post_process` is the same cleanup the web UI applies; it drops lines containing `©` or "confidential"
  and bare page numbers, which may not suit every document.
- Scanned (image-only) PDFs produce little text; there is no OCR.
