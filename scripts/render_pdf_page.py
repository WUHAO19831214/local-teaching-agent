#!/usr/bin/env python3
"""Render one source PDF page as a PNG for local OCR review; never modify the PDF."""
from __future__ import annotations

import argparse
from pathlib import Path
import pymupdf


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("page", type=int, help="One-based PDF page number")
    parser.add_argument("output", type=Path)
    parser.add_argument("--dpi", type=int, default=180)
    args = parser.parse_args()
    with pymupdf.open(args.pdf.expanduser().resolve()) as doc:
        if not 1 <= args.page <= len(doc):
            parser.error(f"Page must be between 1 and {len(doc)}")
        pix = doc[args.page - 1].get_pixmap(dpi=args.dpi, alpha=False)
    output = args.output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    pix.save(output)
    print(output)


if __name__ == "__main__":
    main()
