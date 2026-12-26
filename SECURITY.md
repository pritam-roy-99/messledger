# Security and privacy

Run the application on a trusted computer. It binds to loopback, not a public interface. It is a single-user tool, not a multi-tenant or authenticated server. Local processes and users with access to the private directory may read or alter its contents. Treat template files and photographs as sensitive; use a restricted directory and disk encryption where available.

- Never upload actual institutional bills, member records, workbooks or API credentials to the public repository.
- Tesseract and configured local Ollama models operate on the local host. Do not set Ollama to a cloud model. Review model text as untrusted.
- No shell or remote filesystem tools are exposed by the MCP server. Its workspace access is restricted to named local files; generation never overwrites an existing workbook.
- UI state-changing requests require a local session token; there is no remote authentication or role separation. Do not proxy the UI onto a network.
- Approval is a human UI action. Confirm source bills visually, especially missing rows, ambiguous names, free items and possible duplicate photographs.
- Use trusted, macro-free Excel templates and inspect output before distribution. Formula references outside the mapped purchase range are not rewritten; Excel recalculates on opening.
- Financial records need an independent backup/review process. This tool is not a substitute for accounting oversight.

Report security issues privately to the maintainer via GitHub private vulnerability reporting if enabled. Otherwise request a private contact channel in a public issue without publishing sensitive details.

The public GitHub Pages workspace is static and processes OCR and manual drafts in tab memory only. It does not send photographs or purchase entries to a server, access the local application's database, or use persistent browser storage. Downloaded files are the user's responsibility. The hosted workspace has generic export only; use the local app for operational records.

The public browser OCR build embeds Tesseract.js and English/Bengali language data, all served from the same GitHub Pages origin. CSP permits loading these assets and WebAssembly, not third-party network destinations. Recognition is in a worker; bill photos are never submitted to a cloud OCR endpoint. No OCR text or photographs are persisted by the public workspace. Treat OCR output as untrusted and verify missing rows, date, original amount and total. Private records are still excluded from version control.
