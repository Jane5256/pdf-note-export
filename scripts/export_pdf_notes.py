#!/usr/bin/env python3
"""Export PDF annotations to a clean Markdown note."""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def find_pdfannots(explicit: str | None = None) -> str:
    if explicit:
        return explicit
    found = shutil.which("pdfannots")
    if found:
        return found
    home = Path.home()
    candidates = []
    for version in ("3.13", "3.12", "3.11", "3.10", "3.9", "3.8"):
        candidates.append(home / "Library" / "Python" / version / "bin" / "pdfannots")
        candidates.append(home / ".local" / "bin" / "pdfannots")
    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return str(candidate)
    raise SystemExit(
        "pdfannots was not found. Install it with: python3 -m pip install --user pdfannots"
    )


def raw_annotations(pdfannots: str, pdf: Path) -> str:
    with tempfile.NamedTemporaryFile("w+", encoding="utf-8", suffix=".md") as temp:
        subprocess.run([pdfannots, str(pdf)], stdout=temp, check=True)
        temp.seek(0)
        return temp.read()


def parse_items(raw: str) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    current: dict[str, str] | None = None
    for line in raw.splitlines():
        match = re.match(r"^ \* Page #\d+ \((.*?)\): ?(.*)$", line)
        if match:
            if current:
                items.append(current)
            current = {"section": match.group(1).strip(), "text": match.group(2).strip()}
            continue
        if current and line.startswith("   >"):
            current["text"] += " " + line[4:].strip()
    if current:
        items.append(current)
    return items


def outline_hierarchy(pdf: Path) -> dict[str, list[str]]:
    try:
        from pypdf import PdfReader  # type: ignore
    except Exception:
        return {}

    try:
        reader = PdfReader(str(pdf))
        outline = getattr(reader, "outline", [])
    except Exception:
        return {}

    hierarchy: dict[str, list[str]] = {}

    def walk(items: list[object], parents: list[str]) -> None:
        last_title: str | None = None
        for item in items:
            if isinstance(item, list):
                if last_title:
                    walk(item, parents + [last_title])
                else:
                    walk(item, parents)
                continue
            title = ""
            try:
                title = str(item.get("/Title", "")).strip()  # type: ignore[attr-defined]
            except Exception:
                title = str(item).strip()
            if title:
                hierarchy.setdefault(title, parents.copy())
                last_title = title

    try:
        walk(outline, [])
    except Exception:
        return {}
    return hierarchy


def clean_text(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^[>\s]+", "", text)
    text = text.strip(" \t\r\n\"“”")
    text = text.replace('"', "").replace("“", "").replace("”", "")
    text = re.sub(
        r"(?<=[\u4e00-\u9fff，。！？；：、（）《》])\s+(?=[\u4e00-\u9fff，。！？；：、（）《》])",
        "",
        text,
    )
    text = re.sub(r"\s+([，。！？；：、）])", r"\1", text)
    text = re.sub(r"([（《])\s+", r"\1", text)
    text = re.sub(r"\s{2,}", " ", text)
    text = re.sub(r"[，。；：、]?\s+\d+$", "", text)
    return text.strip()


def render_markdown(items: list[dict[str, str]], hierarchy: dict[str, list[str]]) -> str:
    parts: list[str] = []
    shown: list[str] = []

    def add_heading(title: str, level: int) -> None:
        if shown and shown[-1] == title:
            return
        if title in shown:
            return
        if parts and parts[-1] != "":
            parts.append("")
        parts.append("#" * level + " " + title)
        parts.append("")
        shown.append(title)

    for item in items:
        section = item.get("section") or "未分章节"
        chain = hierarchy.get(section, []) + [section]
        for index, title in enumerate(chain):
            add_heading(title, 2 + index)
        body = clean_text(item.get("text", ""))
        if body:
            parts.append(body)
            parts.append("")

    return "\n".join(parts).rstrip() + "\n"


def output_path(pdf: Path, out_dir: Path | None, output: Path | None) -> Path:
    if output:
        return output
    if not out_dir:
        raise SystemExit("Provide --out-dir or --output.")
    return out_dir / f"{pdf.stem}-批注导出.md"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", required=True, help="Path to annotated PDF")
    parser.add_argument("--out-dir", help="Directory for generated Markdown note")
    parser.add_argument("--output", help="Explicit Markdown output path")
    parser.add_argument("--pdfannots", help="Optional path to pdfannots executable")
    parser.add_argument("--allow-empty", action="store_true", help="Write an empty note if no annotations are found")
    args = parser.parse_args()

    pdf = Path(args.pdf).expanduser()
    if not pdf.exists():
        raise SystemExit(f"PDF not found: {pdf}")
    if not pdf.is_file():
        raise SystemExit(f"PDF path is not a file: {pdf}")

    out_dir = Path(args.out_dir).expanduser() if args.out_dir else None
    output = Path(args.output).expanduser() if args.output else None
    final = output_path(pdf, out_dir, output)
    final.parent.mkdir(parents=True, exist_ok=True)

    pdfannots = find_pdfannots(args.pdfannots)
    raw = raw_annotations(pdfannots, pdf)
    items = parse_items(raw)
    if not items and not args.allow_empty:
        print("No PDF annotations were found; no output file was written.", file=sys.stderr)
        return 2

    markdown = render_markdown(items, outline_hierarchy(pdf))
    final.write_text(markdown, encoding="utf-8")
    print(f"output={final}")
    print(f"notes={len(items)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
