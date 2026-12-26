# MessLedger

Local-first, open-source purchase accounting for student messes and institutional canteens. Version 0.1 focuses on converting daily pink purchase bills into a reviewed monthly lunch/dinner (L/D) Excel workbook.

## Quick start (Windows PowerShell)

Install Python 3.10+ and Git. In PowerShell:

```powershell
git clone https://github.com/pritam-roy-99/messledger.git
cd messledger
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m messledger
```

Open http://127.0.0.1:8765. The server listens only on loopback. No account or cloud key is required. Press Ctrl+C to stop it.

For Linux/WSL: use `python3 -m venv .venv`, then `.venv/bin/python -m pip install -e .` and `.venv/bin/python -m messledger`.

By default the workspace is the `private/` directory in the current working directory. Set `MESSLEDGER_HOME` to an absolute directory outside the repository for real records. The UI and MCP server must use the same directory. Back it up securely when neither process is writing.

## Recognition options

- **Tesseract:** install Tesseract OCR locally and add its executable to PATH, or set `MESSLEDGER_TESSERACT` to the absolute executable path. Install Bengali trained data and set `MESSLEDGER_OCR_LANG=eng+ben` for mixed text. Tesseract can struggle with handwriting; its conservative parser only recognizes rows ending with quantity, rate and amount, with a separate ISO date and total. Unparsed lines are shown to the reviewer.
- **Ollama vision:** optionally install Ollama on the same execution host, download a vision-capable model, and set `MESSLEDGER_OLLAMA_MODEL` to its installed name. The application calls only the fixed loopback endpoint 127.0.0.1:11434. The model must support images and JSON output. Use only a local model, not a cloud model. Output is a draft; model quality and availability vary.
- **Manual:** imports the photograph for human transcription with no inference.

No AI result is approved automatically. Image text is untrusted. OCR errors, missed rows, and rephotographed duplicate bills require human review.

## Monthly workflow

1. Import JPEG, PNG or WebP photographs (multiple files supported). Identical normalized images are deduplicated, not visually similar photos.
2. Upload a trusted .xlsx L/D template and confirm the explicit cell mapping. Preview the item database. The mapping defaults describe the synthetic sample, **not a verified SNB workbook**.
3. Open each bill, compare it with the source image, correct every row and confirm the original date and total. Catalog matches are suggestions only; the transaction rate is never silently changed. Record a note for free items.
4. Approve each reconciled bill. Mark dates with genuinely no purchases; export blocks missing dates, conflicting no-purchase dates and pending bills for the month or unknown dates.
5. Select the month and export. Each export is a new workbook. The generator fills mapped daily cells and recalculable line/total formulas; unmapped cells, sheet names and database are retained. Open in Excel to recalculate formulas. Review results and workbook links before operational use.

Use a clean template copy; previous workbooks may contain stale values outside mapped cells. The mapping must cover **all** prior purchase rows. A 31-sheet template can be used for shorter months; excess mapped rows and dates are cleared, and excess sheets retained to avoid breaking references. Macros, unsupported Excel features, external links and complex workbook round-tripping are not guaranteed. External workbook links are removed by the loader. Original file is never overwritten.

### Synthetic demonstration

```powershell
.\.venv\Scripts\python.exe samples/demo.py
```

This creates a fictional pink bill in the local inbox and a template in the local template store. In the UI, import that image, review the two lines, and mark any remaining no-purchase dates **only for this synthetic demonstration**.

## NOCA integration

See [docs/NOCA.md](docs/NOCA.md). A standard MCP stdio server exposes bill ingestion, listing, validation, catalog suggestions and export of approved records. Approval stays in the human review UI. No arbitrary filesystem operations or shell execution are exposed.

## Verification

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The tests cover decimal arithmetic, Bengali digits, mismatch detection, duplicate image handling, template export, calendar completeness, protected paths, local HTTP access, and a real MCP client/server handshake. See [ROADMAP.md](ROADMAP.md). License: MIT. This project is independent of SNBNCBS, NVIDIA and OpenAI. Do not commit real bills or member data.

## Limits

This release is not a complete accounting system, does not calculate individual member bills, has not been validated against original SNB pink bills or L/D workbooks, and does not certify handwriting accuracy. No actual NOCA runtime or Windows machine is required for the MCP protocol test; an end-to-end NOCA and Windows test remains outstanding.

## Public interactive workspace

Visit https://pritam-roy-99.github.io/messledger/ once GitHub Pages is enabled. The browser-only workspace uses fictional example records by default, supports manual purchase entry, local photograph preview, exact decimal reconciliation, review statuses, confirmed no-purchase days, and generic monthly Excel exports. The page contains no remote OCR, server-side storage, or template import. Browser data lives only in memory and is cleared on refresh. **Use the local Python application for private persistent records, OCR and original-template compatibility.** Generic worksheets are not yet verified against SNB format. GitHub Actions deploys only the `site/` directory after a browser/export test; set Pages source to GitHub Actions.
