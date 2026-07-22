# PDF Dependency Contract

`llm-wiki-master` treats local PDFs as core sources, but exact extraction tools vary by environment.

## Expected Capability

At least one of these should be available:

| Tool | Purpose |
|---|---|
| `pdftotext` | Fast text extraction from local PDFs. |
| Python + PyMuPDF | Text extraction plus page-level metadata and images. |
| Python + pdfplumber | Text/table extraction for structured reports. |
| Visual PDF viewer/rendering | Required when layout, diagrams, screenshots, or tables matter. |

## Source IDs

| Source | ID |
|---|---|
| Local PDF | `pdf:<relative-path>` |
| Extracted transcript/text | `pdf-text:<relative-path>` |
| Page image or figure | `pdf-page:<relative-path>#page=<n>` |

## Quality Rules

- Do not rely only on extracted text when figures, tables, or page layout are material.
- Keep the original PDF immutable.
- Store extraction output under raw/cache/state according to the project schema.
- Source summaries should include page ranges or section names where possible.
- If extraction fails, record failure status and fallback options instead of creating an empty source page.

## Suggested Fallbacks

1. Try `pdftotext`.
2. Try PyMuPDF or pdfplumber.
3. Render important pages visually and summarize with page references.
4. Ask for a text export when the PDF is scanned and OCR is unavailable.
