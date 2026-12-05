import io

import pytest

from tools import citations, code_analyzer, file_processor, profanity_filter, study_tools


def test_profanity_detects_and_avoids_false_positives():
    assert profanity_filter.check("this is sh1t").flagged
    assert profanity_filter.check("fuuuuck this").flagged
    assert not profanity_filter.check("Scunthorpe computation assessment classic").flagged
    assert not profanity_filter.check("```c\nint shit = 1;\n```").flagged
    assert profanity_filter.censor("what the shit") == "what the s***"


def test_code_analyzer_python_and_verilog():
    report = code_analyzer.analyze_message("```python\nimport os\ndef f(x=[]):\n    if x == None:\n        pass\n```")
    text = report.to_markdown()
    assert "never used" in text and "Mutable default" in text and "None" in text
    bad = code_analyzer.analyze_message("```verilog\nmodule m(input a);\nalways @(*) begin\n```")
    assert "Unbalanced" in bad.to_markdown()
    c = code_analyzer.analyze_message('```c\nint main() {\n char b[8]; gets(b);\n```')
    assert "gets()" in c.to_markdown() and "never closed" in c.to_markdown()


def test_study_task_detection():
    task = study_tools.detect_task("make a 7 question quiz from my notes")
    assert task.kind == "quiz" and task.count == 7
    assert study_tools.detect_task("explain pipelining") is None


def test_file_errors():
    with pytest.raises(file_processor.UnsupportedFileError):
        file_processor.extract_text("a.exe", b"x", 1000)
    with pytest.raises(file_processor.FileTooLargeError):
        file_processor.extract_text("a.pdf", b"%PDF" + b"0" * 2000, 1000)
    with pytest.raises(file_processor.UnsupportedFileError):
        file_processor.extract_text("a.pdf", b"not a pdf", 1000)
    assert file_processor.safe_filename("../../etc/pass wd.PDF") == "pass_wd.pdf"


def test_docx_roundtrip():
    from docx import Document

    doc = Document()
    doc.add_heading("Flip-flops", 1)
    doc.add_paragraph("A D flip-flop stores one bit.")
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "D"
    table.rows[0].cells[1].text = "Q"
    buf = io.BytesIO()
    doc.save(buf)
    out = file_processor.extract_text("notes.docx", buf.getvalue(), 10**6)
    assert "# Flip-flops" in out.text and "D | Q" in out.text


def test_context_truncation():
    docs = [file_processor.DocumentText("a", "x" * 100), file_processor.DocumentText("b", "y" * 10_000)]
    ctx, truncated = file_processor.build_document_context(docs, 1000)
    assert truncated and "x" * 100 in ctx and len(ctx) < 1400


def test_citation_markers():
    class O:  # simple attribute bag
        def __init__(self, **kw):
            self.__dict__.update(kw)

    md = O(
        grounding_chunks=[O(web=O(uri="https://a.example/x", title="a.example"))],
        grounding_supports=[O(segment=O(end_index=5), grounding_chunk_indices=[0])],
    )
    sources, idx = citations.extract_sources(md)
    assert citations.add_inline_markers("Hello world", md, sources, idx).startswith("Hello [\\[1\\]](https://a.example/x)")
    assert citations.needs_verification_notice("See Smith et al. (2019)")
