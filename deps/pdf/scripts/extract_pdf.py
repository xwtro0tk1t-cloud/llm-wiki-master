#!/usr/bin/env python3
import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def extract_with_pymupdf(path: Path) -> str:
    import fitz

    doc = fitz.open(path)
    chunks = []
    for idx, page in enumerate(doc, start=1):
        text = page.get_text("text") or ""
        chunks.append(f"\n\n<!-- page:{idx} -->\n{text.strip()}")
    return "\n".join(chunks).strip()


def extract_with_pdfplumber(path: Path) -> str:
    import pdfplumber

    chunks = []
    with pdfplumber.open(path) as pdf:
        for idx, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            chunks.append(f"\n\n<!-- page:{idx} -->\n{text.strip()}")
    return "\n".join(chunks).strip()


def extract_with_pdftotext(path: Path) -> str:
    if not shutil.which("pdftotext"):
        raise RuntimeError("pdftotext not found")
    result = subprocess.run(
        ["pdftotext", "-layout", str(path), "-"],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    return result.stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract text from a PDF for llm-wiki-master.")
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument(
        "--method",
        choices=["auto", "pymupdf", "pdfplumber", "pdftotext"],
        default="auto",
    )
    args = parser.parse_args()

    if not args.pdf.exists():
        print(f"PDF not found: {args.pdf}", file=sys.stderr)
        return 2

    methods = {
        "pymupdf": extract_with_pymupdf,
        "pdfplumber": extract_with_pdfplumber,
        "pdftotext": extract_with_pdftotext,
    }
    order = ["pymupdf", "pdfplumber", "pdftotext"] if args.method == "auto" else [args.method]
    errors = []

    for method in order:
        try:
            text = methods[method](args.pdf)
            if not text.strip():
                raise RuntimeError("empty extraction result")
            header = f"---\nsource_pdf: {args.pdf}\nextraction_method: {method}\n---\n\n"
            output = header + text + "\n"
            if args.out:
                args.out.parent.mkdir(parents=True, exist_ok=True)
                args.out.write_text(output, encoding="utf-8")
                print(str(args.out))
            else:
                print(output, end="")
            return 0
        except Exception as exc:
            errors.append(f"{method}: {exc}")

    print("PDF extraction failed:", file=sys.stderr)
    for error in errors:
        print(f"- {error}", file=sys.stderr)
    print("Fallback: render or inspect important pages visually, or request OCR/text export.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
