from pathlib import Path

import pytest

from mark_it_down_mcp.paths import collect_sources, plan_jobs
from mark_it_down_mcp.service import convert_path

# sample documents live in the sibling mark-it-down project
SAMPLES = Path(__file__).resolve().parents[2] / "mark-it-down" / "test"
PDF = SAMPLES / "KANO-based Scoring Source.pdf"
MHTML_DOC = next(SAMPLES.glob("FIAT*KANO-based+Scoring.doc"))


def make_docx(path: Path, text: str):
    import docx
    d = docx.Document()
    d.add_heading("Title", 1)
    d.add_paragraph(text)
    d.save(path)


def make_pptx(path: Path, text: str):
    import pptx
    p = pptx.Presentation()
    s = p.slides.add_slide(p.slide_layouts[1])
    s.shapes.title.text = "Slide"
    s.placeholders[1].text = text
    p.save(path)


def test_single_pdf_keeps_name(tmp_path):
    src = tmp_path / "My Report.pdf"
    src.write_bytes(PDF.read_bytes())
    r = convert_path(str(src))
    assert r["converted"] == 1
    out = tmp_path / "My Report.md"
    assert out.exists() and out.read_text(encoding="utf-8").strip()
    assert r["results"][0]["preview"]


def test_docx_and_pptx(tmp_path):
    make_docx(tmp_path / "a.docx", "hello docx")
    make_pptx(tmp_path / "b.pptx", "hello pptx")
    r = convert_path(str(tmp_path))
    assert r["converted"] == 2
    assert "hello docx" in (tmp_path / "a.md").read_text(encoding="utf-8")
    assert "hello pptx" in (tmp_path / "b.md").read_text(encoding="utf-8")


def test_mhtml_doc(tmp_path):
    src = tmp_path / "x.doc"
    src.write_bytes(MHTML_DOC.read_bytes())
    r = convert_path(str(src))
    assert r["converted"] == 1
    assert "MIME-Version" not in (tmp_path / "x.md").read_text(encoding="utf-8")


def test_folder_collision_and_skip_existing(tmp_path):
    make_docx(tmp_path / "a.docx", "one")
    make_pptx(tmp_path / "a.pptx", "two")
    r = convert_path(str(tmp_path))
    names = sorted(p.name for p in tmp_path.glob("*.md"))
    assert names == ["a.md", "a.pptx.md"]
    assert any("note" in x for x in r["results"])
    # second run: nothing overwritten
    r2 = convert_path(str(tmp_path))
    assert r2["skipped"] == 2 and r2["converted"] == 0
    r3 = convert_path(str(tmp_path), overwrite=True)
    assert r3["converted"] == 2


def test_folder_ignores_md_and_other_files(tmp_path):
    (tmp_path / "notes.md").write_text("x")
    (tmp_path / "pic.png").write_bytes(b"\x89PNG")
    r = convert_path(str(tmp_path))
    assert r["results"] == []


def test_recursive(tmp_path):
    sub = tmp_path / "sub"
    sub.mkdir()
    make_docx(sub / "deep.docx", "deep")
    assert convert_path(str(tmp_path))["results"] == []
    r = convert_path(str(tmp_path), recursive=True)
    assert r["converted"] == 1 and (sub / "deep.md").exists()


def test_output_dir(tmp_path):
    make_docx(tmp_path / "a.docx", "x")
    out = tmp_path / "out"
    convert_path(str(tmp_path / "a.docx"), output_dir=str(out))
    assert (out / "a.md").exists() and not (tmp_path / "a.md").exists()


def test_errors(tmp_path, monkeypatch):
    with pytest.raises(FileNotFoundError):
        convert_path(str(tmp_path / "nope.pdf"))
    make_docx(tmp_path / "bad.docx", "x")
    make_docx(tmp_path / "ok.docx", "fine")

    import mark_it_down_mcp.service as svc
    real = svc.convert_file

    def flaky(path, *a, **kw):
        if path.endswith("bad.docx"):
            raise RuntimeError("boom")
        return real(path, *a, **kw)

    monkeypatch.setattr(svc, "convert_file", flaky)
    r = convert_path(str(tmp_path))  # one bad file must not stop the rest
    assert r["failed"] == 1 and r["converted"] == 1
    assert (tmp_path / "ok.md").exists() and not (tmp_path / "bad.md").exists()


def test_paths_plan_jobs(tmp_path):
    jobs = plan_jobs([tmp_path / "a.pdf", tmp_path / "a.docx"], None)
    assert [j.target.name for j in jobs] == ["a.md", "a.docx.md"]
