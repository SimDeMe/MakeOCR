#!/usr/bin/env python3
"""
Make a searchable (selectable text) PDF in Danish using OCR (Tesseract via OCRmyPDF).
- If the PDF already contains text, we default to keeping it and skipping OCR.
- If it has no text, we OCR it and add a text layer ("sandwich PDF").
- You can force OCR with --force-ocr.

Examples:
  python ocr_searchable_da.py input.pdf out.pdf
  python ocr_searchable_da.py input.pdf out.pdf --force-ocr --deskew --clean
  python ocr_searchable_da.py input.pdf out.pdf --lang dan --opt 3

System deps you MUST install first:
  macOS (Homebrew):
    brew install tesseract ocrmypdf qpdf ghostscript
    # Danish language data is included in most Tesseract installs. If not:
    # brew install tesseract-lang
  Ubuntu/Debian:
    sudo apt-get update
    sudo apt-get install -y ocrmypdf tesseract-ocr tesseract-ocr-dan qpdf ghostscript

  Windows:
    # Option 1: Use WSL (Ubuntu) and follow Linux steps.
    # Option 2: Native Windows install is possible but trickier; WSL is strongly recommended.

Python deps (see requirements.txt):
  ocrmypdf, pdfminer.six
"""

import argparse
from pathlib import Path
import sys

import ocrmypdf
from pdfminer.high_level import extract_text
from pdfminer.pdfparser import PDFSyntaxError


def pdf_has_text(pdf_path: Path, max_pages: int = 3) -> bool:
    """
    Heuristic: try to extract text from first up to `max_pages`.
    If any non-whitespace text appears, we assume the PDF has a text layer.
    """
    try:
        text = extract_text(str(pdf_path), maxpages=max_pages)
    except (PDFSyntaxError, Exception):
        return False
    if text and text.strip():
        return True
    return False


def run_ocr(
    src: Path,
    dst: Path,
    lang: str = "dan",
    optimize: int = 2,
    deskew: bool = False,
    clean: bool = False,
    force_ocr: bool = False,
    jobs: int = 1,
):
    """
    Run OCRmyPDF with sensible defaults for Danish text.
    """
    kwargs = dict(
        language=lang,
        optimize=optimize,
        progress_bar=False,
        jobs=jobs,
        # "skip-text" keeps existing text; "force-ocr" rasterizes and replaces
        # We'll choose mode dynamically below.
    )
    if deskew:
        kwargs["deskew"] = True
    if clean:
        kwargs["clean"] = True

    if force_ocr:
        ocrmypdf.ocr(
            src,
            dst,
            **kwargs,
            force_ocr=True,
        )
    else:
        # Default: skip OCR on pages with text, OCR pages without
        ocrmypdf.ocr(
            src,
            dst,
            **kwargs,
            skip_text=True,
        )


def main():
    ap = argparse.ArgumentParser(description="Create a selectable-text (searchable) PDF using OCR (Danish).")
    ap.add_argument("input", type=Path, help="Input PDF")
    ap.add_argument("output", type=Path, help="Output searchable PDF")
    ap.add_argument("--lang", default="dan", help='Tesseract language code (default "dan")')
    ap.add_argument("--opt", type=int, default=2, choices=[0,1,2,3], help="OCRmyPDF optimize level (0-3), default 2")
    ap.add_argument("--deskew", action="store_true", help="Deskew pages before OCR")
    ap.add_argument("--clean", action="store_true", help="Clean background (unpaper-like)")
    ap.add_argument("--force-ocr", action="store_true", help="Force rasterize + OCR even if text exists")
    ap.add_argument("--jobs", type=int, default=1, help="Parallel workers (CPU cores), default 1")
    args = ap.parse_args()

    if not args.input.exists():
        sys.exit(f"Input not found: {args.input}")

    # Quick message about current state
    has_text = pdf_has_text(args.input)
    if has_text and not args.force_ocr:
        print("Detected existing text layer. Will keep text and OCR only empty pages (skip-text mode).")
    elif has_text and args.force_ocr:
        print("Detected existing text layer, but --force-ocr requested. Will rasterize + OCR everything.")
    else:
        print("No text layer detected. Will OCR to create a searchable text layer.")

    run_ocr(
        src=args.input,
        dst=args.output,
        lang=args.lang,
        optimize=args.opt,
        deskew=args.deskew,
        clean=args.clean,
        force_ocr=args.force_ocr,
        jobs=args.jobs,
    )

    print(f"Written searchable PDF: {args.output}")


if __name__ == "__main__":
    main()
