---
name: llm-wiki-pdf
description: Extract and ingest local PDF files for llm-wiki-master. Use when a user provides PDF files or asks to build wiki pages from reports, papers, exported docs, scans, or page images. Supports pdftotext, PyMuPDF, pdfplumber, and explicit visual-review fallbacks.
---

# PDF Ingestion

This companion skill turns PDFs into traceable `llm-wiki-master` sources.

## Script Directory

| Script | Purpose |
|---|---|
| `scripts/extract_pdf.py` | Extracts PDF text with PyMuPDF, pdfplumber, or `pdftotext` fallback. |

## Usage

```bash
python3 {baseDir}/scripts/extract_pdf.py path/to/file.pdf --out raw/pdfs/file.txt
```

Without `--out`, extracted text is printed to stdout:

```bash
python3 {baseDir}/scripts/extract_pdf.py path/to/file.pdf
```

## Source IDs

| Source | ID |
|---|---|
| Local PDF | `pdf:<relative-path>` |
| Extracted text | `pdf-text:<relative-path>` |
| Page image or figure | `pdf-page:<relative-path>#page=<n>` |

## Workflow

1. Keep the original PDF immutable.
2. Extract text with the script.
3. Visually inspect important pages when layout, tables, diagrams, screenshots, or signatures matter.
4. Create a source summary with title, path, extraction method, page count when available, key findings, and page references.
5. Update related topic/module/entity pages.
6. Record extraction failures instead of creating empty source pages.

## Quality Rules

- Do not treat OCR/text extraction as complete when the PDF is image-heavy.
- Cite page numbers or section names where possible.
- Preserve uncertainty for tables, diagrams, and scanned pages.
- If extraction fails, ask for OCR, manual text export, or visual page screenshots.
