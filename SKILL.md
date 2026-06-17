---
name: pdf-note-export
description: Export PDF highlights, annotations, and notes into a clean Markdown reading note. Use when the user wants to extract marked passages from a PDF, convert Preview/Books PDF annotations to Obsidian-friendly notes, batch or single-file export PDF highlights, or asks for a reusable workflow requiring PDF path and output note directory.
---

# PDF笔记导出

## Purpose

Extract PDF annotation text into a clean Markdown note:

- Ask for the PDF file path when missing.
- Ask for the export directory or output Markdown path when missing.
- Use `pdfannots` to extract highlights and comments.
- Remove noisy prefixes such as `Page #3 (章节):` and wrapping quote marks.
- Preserve the highlighted text without rewriting it.
- Add a chapter heading only when the chapter changes.

## Required Inputs

If the user has not provided them, ask for:

1. PDF path: absolute path to the annotated PDF.
2. Export note path: either an output directory or a final `.md` file path.

Prefer absolute paths. If the user provides only a directory, generate a filename from the PDF stem:

```text
{pdf-stem}-批注导出.md
```

## Dependencies

Check whether `pdfannots` is available before extracting:

```bash
command -v pdfannots
```

If unavailable, install it:

```bash
python3 -m pip install --user pdfannots
```

If the installed command is not on `PATH`, try common user locations such as:

```text
~/Library/Python/3.9/bin/pdfannots
~/Library/Python/3.10/bin/pdfannots
~/Library/Python/3.11/bin/pdfannots
~/Library/Python/3.12/bin/pdfannots
```

For richer chapter grouping, install `pypdf` if needed:

```bash
python3 -m pip install --user pypdf
```

For PDFs whose highlight objects exist but `pdfannots` cannot map them back to text, install `pdfplumber` for coordinate-based fallback extraction:

```bash
python3 -m pip install --user pdfplumber
```

The helper script works without `pypdf` and `pdfplumber`, but will lose richer chapter grouping or fallback extraction when those packages are unavailable.

## Workflow

1. Confirm the PDF exists and is readable.
2. Confirm the export directory exists, or create it when appropriate.
3. Run the helper script:

```bash
python3 scripts/export_pdf_notes.py --pdf "/path/to/book.pdf" --out-dir "/path/to/notes"
```

Or with an explicit output file:

```bash
python3 scripts/export_pdf_notes.py --pdf "/path/to/book.pdf" --output "/path/to/notes/book-notes.md"
```

4. Inspect the result:

```bash
grep -n 'Page #\|):\|"\|“\|”' "/path/to/output.md"
grep -n '^##' "/path/to/output.md"
```

5. Report the output path, number of extracted notes, and whether chapter grouping was applied.

## Output Rules

Use this structure:

```markdown
## 主章节

### 子章节

摘抄正文

摘抄正文
```

Rules:

- Do not include `Page #...`.
- Do not include `章节):`.
- Do not wrap every note in quotation marks.
- Do not add a chapter label to every note.
- Keep each highlight as its own paragraph.
- Do not summarize, translate, or rewrite the highlighted text.
- Clean common extraction artifacts such as CJK line-break spaces: `一 个` -> `一个`.
- Remove trailing page-number fragments only when they look like extraction noise at the end of a highlight.

## Edge Cases

- If no annotations are found, say so and do not create an empty final note unless the user asks.
- If the PDF is from Apple Books, remind the user that only annotations embedded in the PDF file can be extracted. Books/EPUB app-only highlights may not be present in the PDF.
- If `pdfannots` emits font warnings but the Markdown output is valid, treat them as non-blocking.
- If `pdfannots` reports no notes but the PDF has embedded annotation objects, the helper script automatically tries the `pdfplumber` fallback.
- If chapter headings are too coarse, explain that the PDF outline does not contain finer sections.
- If the target path is outside the current sandbox, request permission before writing there.

## Helper Script

Use `scripts/export_pdf_notes.py` for the standard extraction and cleanup workflow. Read or patch it only when the user needs a different output style.
