<!-- CONFLUENCE_TITLE: [File Parser]: Upstream Requirements -->

# UPSTREAM_REQS — File Parser

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `ai-app-builder` (requested `p1`)

> The gear **MUST** parse each of: (a) CSV; (b) JSON; (c) legacy `.doc`; (d) legacy `.ppt`; (e) image-only PDFs through OCR. If the gear cannot parse a format in that list, it **MUST** report the unsupported reason it defines for that format.

- Source: `ai-app-builder/docs/ADR/0012-cpt-app-ai-app-builder-adr-limited-ingestion-formats.md`

### From `b2b-commerce` (requested `p2`)

> The gear **MUST** register a CSV plugin that detects delimiter and encoding and returns the content as a table block.

- Source: `b2b-commerce/docs/ADR/0006-cpt-app-b2b-commerce-adr-csv-and-pdf-table-import.md`

> The gear **MUST** reconstruct ruled and aligned tables in text-layer PDFs as table blocks with rows and cells.

- Source: `b2b-commerce/docs/ADR/0006-cpt-app-b2b-commerce-adr-csv-and-pdf-table-import.md`

### From `e-signature` (requested `p2`)

> The gear **MUST** report, for a PDF, the page count and each page's media box and rotation, and the document properties encrypted, digitally signed and has form fields, alongside the extracted structure.

- Source: `e-signature/docs/ADR/0011-cpt-app-e-signature-adr-app-pdf-component.md`

### From `helpdesk` (requested `p2`)

> The gear **MUST** extract the body parts and attachments of a MIME message into text and files.

- Source: `helpdesk/docs/ADR/0001-cpt-app-helpdesk-adr-app-mail-channel.md`

> The gear **MUST** decide whether OCR of scanned and image-only documents is in scope. If it is, it **MUST** extract text from them with reading order. If it is not, it **MUST** report such input with a distinct error.

- Source: `helpdesk/docs/ADR/0012-cpt-app-helpdesk-adr-no-ocr.md`

### From `itsm-assets` (requested `p2`)

> The gear **MUST** parse CSV files into rows with their row numbers.

- Source: `itsm-assets/docs/ADR/0010-cpt-app-itsm-assets-adr-xlsx-only-imports.md`

### From `itsm-assets` (requested `p3`)

> The gear **MUST** extract text from image-only PDFs through OCR, marking the result as OCR-derived.

- Source: `itsm-assets/docs/ADR/0010-cpt-app-itsm-assets-adr-xlsx-only-imports.md`
