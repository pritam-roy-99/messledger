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

Visit https://pritam-roy-99.github.io/messledger/ for the live workspace. The browser-only workspace uses fictional example records by default, supports manual purchase entry, local photograph preview, exact decimal reconciliation, review statuses, confirmed no-purchase days, and generic monthly Excel exports. The page runs OCR on-device and contains no remote OCR, server-side storage, or template import. Browser data lives only in memory and is cleared on refresh. **Use the local Python application for private persistent records, local vision and original-template compatibility.** Generic worksheets are not yet verified against SNB format. GitHub Actions deploys only the `site/` directory after a browser/export test; set Pages source to GitHub Actions.

### Automatic browser bill extraction

Open the [public workspace](https://pritam-roy-99.github.io/messledger/), choose English, Bengali or both, select up to 31 bill photos and click **Extract & fill tables**. The browser downloads the pinned Tesseract.js runtime and language assets from the same site and runs recognition locally. Images and rows are not sent to a server. OCR proposals use a raw and pink-paper contrast/line-removal pass. Dates are classified when unambiguous; unknown dates and duplicate-day bills enter a temporary assignment queue. All recognized rows remain drafts. Compare every line and printed total against the image (including omitted lines), then approve. The generic workbook contains the original reported amount, calculated amount and unit. The alias hints are a small generic dictionary, not the SNB item database; use the Python app and its workbook catalog for actual database matching. Use the persistent Python app for multiple bills on the same day, exact L/D templates or local vision recognition with Ollama. Confirm the vision model is installed locally; never use cloud-tagged vision models for private bills.

For a reproducible browser build from source, run `bash scripts/build_browser_ocr.sh` (Node/npm and curl required; builds self-hosted assets under `site/ocr-assets/`), then serve `site/` using a local HTTP server. CI exercises both automatic OCR and financial review. The GitHub page never calls the Python or Ollama server. On the local app, install both Tesseract language packs (`eng` and `ben`); the default is `eng+ben`. Set `MESSLEDGER_OCR_LANG=eng` if only the English model is installed. Selected local Ollama vision remains an optional separate engine. Tesseract handwriting accuracy is limited; missing or incorrect entries must not be auto-approved. To benchmark authorized photos privately, run `python tests/ocr_demo_audit.py /path/to/bills` from the installed project.


### Download Excel at any stage

The **Download Excel (draft)** button is always available, including an empty month, an OCR batch in progress, or unreconciled entries. A snapshot includes processed and manually entered rows, incomplete or invalid values as text, per-date status, reported totals, unverified calculated amounts kept separate from reviewed totals, and an extra worksheet for unassigned bills. An in-progress batch snapshot contains only already processed bills. It does not embed photos or replace the persistent local database. The complete-month export remains gated on reconciliation, no-purchase confirmations, and resolution of outstanding imports. All workbooks are generated in the browser.
