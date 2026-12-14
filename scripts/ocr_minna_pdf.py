#!/usr/bin/env python3
"""Resumable local OCR for scanned Minna no Nihongo PDF textbooks.

The source PDF is never modified. Each page is cached independently so an
interrupted run can continue on another Mac without repeating completed pages.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import os
from pathlib import Path
import subprocess
import tempfile

import pymupdf


def parse_pages(spec: str, total: int) -> list[int]:
    if not spec:
        return list(range(1, total + 1))
    pages: set[int] = set()
    for part in spec.split(","):
        bits = part.strip().split("-", 1)
        start = int(bits[0])
        end = int(bits[-1])
        if start < 1 or end < start or end > total:
            raise ValueError(f"Invalid page range: {part}; PDF has {total} pages")
        pages.update(range(start, end + 1))
    return sorted(pages)


def ocr_page(pdf: str, output: str, page_number: int, dpi: int, languages: str, psm: int, force: bool) -> dict:
    destination = Path(output) / f"page_{page_number:04d}.txt"
    if destination.exists() and destination.stat().st_size > 20 and not force:
        return {"page": page_number, "characters": destination.stat().st_size, "cached": True}
    with pymupdf.open(pdf) as doc:
        page = doc[page_number - 1]
        pix = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY, alpha=False)
        png = pix.tobytes("png")
    result = subprocess.run(
        ["tesseract", "stdin", "stdout", "-l", languages, "--psm", str(psm),
         "-c", "preserve_interword_spaces=1"],
        input=png, capture_output=True, check=False, timeout=180,
    )
    if result.returncode:
        raise RuntimeError(f"Page {page_number}: {result.stderr.decode(errors='replace')[-800:]}")
    text = result.stdout.decode("utf-8", errors="replace").replace("\r\n", "\n").strip()
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(".tmp")
    temporary.write_text(f"<!-- source_pdf_page: {page_number} -->\n{text}\n", encoding="utf-8")
    os.replace(temporary, destination)
    return {"page": page_number, "characters": len(text), "cached": False}


def combine_pages(output: Path, total: int, source_pdf: Path) -> None:
    chunks = []
    complete = 0
    for page in range(1, total + 1):
        path = output / f"page_{page:04d}.txt"
        if not path.exists():
            continue
        complete += 1
        chunks.append(f"\n\n## PDF 第 {page} 页\n\n" + path.read_text(encoding="utf-8"))
    header = f"# {source_pdf.stem} · 本地 OCR\n\nsource_pdf: {source_pdf}\npdf_pages: {total}\nocr_pages: {complete}\n"
    temporary = output / "source.tmp"
    temporary.write_text(header + "".join(chunks), encoding="utf-8")
    os.replace(temporary, output / "source.md")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pages", default="", help="Examples: 1-25,40,52-70; default: all")
    parser.add_argument("--dpi", type=int, default=180)
    parser.add_argument("--languages", default="jpn+chi_sim")
    parser.add_argument("--psm", type=int, default=3)
    parser.add_argument("--workers", type=int, default=max(1, min(4, (os.cpu_count() or 4) // 2)))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    pdf = args.pdf.expanduser().resolve()
    output = args.output.expanduser().resolve()
    with pymupdf.open(pdf) as doc:
        total = len(doc)
    pages = parse_pages(args.pages, total)
    output.mkdir(parents=True, exist_ok=True)
    metadata = {"source_pdf": str(pdf), "pdf_pages": total, "dpi": args.dpi,
                "languages": args.languages, "psm": args.psm}
    (output / "ocr.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    failures = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(ocr_page, str(pdf), str(output), p, args.dpi, args.languages,
                               args.psm, args.force): p for p in pages}
        for done, future in enumerate(as_completed(futures), 1):
            page = futures[future]
            try:
                result = future.result()
                if done % 5 == 0 or done == len(pages) or not result["cached"]:
                    print(f"[{done}/{len(pages)}] page {page}: {result['characters']} chars" +
                          (" (cached)" if result["cached"] else ""), flush=True)
            except Exception as exc:
                failures.append({"page": page, "error": str(exc)})
                print(f"[ERROR] {exc}", flush=True)
            combine_pages(output, total, pdf)
    report = {"requested": len(pages), "failures": failures,
              "cached_pages": len(list(output.glob("page_*.txt"))), "pdf_pages": total}
    (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False), flush=True)
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
