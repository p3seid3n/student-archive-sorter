# Student Archive Sorter v0.2

Local-first desktop prototype for school scans, Windows 11 and Linux. Original files are read only; choose a separate output folder outside this public repository.

## Install
Install Python 3.11+, Ollama (https://ollama.com/) and Tesseract OCR (https://github.com/tesseract-ocr/tesseract), including deu, eng and fra trained data. Start Ollama. Windows: run `powershell -ExecutionPolicy RemoteSigned -File install_windows.ps1` from the checkout (unblock downloaded scripts if necessary). Linux: run `bash install_linux.sh`. The scripts create a virtual environment and download qwen3-vl:4b. Check `tesseract --list-langs`. Launch with `.venv\Scripts\python.exe app.py` on Windows or `.venv/bin/python app.py` on Linux. On Linux, use a locally mounted or downloaded OneDrive folder.

## Workflow
1. Mark the OneDrive source Always keep on this device on Windows. Select source and separate output.
2. Analyze / Resume. SHA-256 based cache in the output folder persists successful analyses. Pause takes effect between pages. Test 20–30 pages before a full run.
3. Double-click a row to correct metadata. Edits currently last for the session only. Review errors and uncertain names. Exact byte-identical duplicates are flagged and excluded from export; visual duplicates are not detected.
4. Export copies to preserve full-resolution images in the original subject structure. Uncertain scans go into Needs review.
5. Review / export PDFs: conservative proposals use explicit consecutive page numbers, matching title and type, same folder and compatible dates. Split by double-click, merge adjacent groups manually, select groups to export. Tesseract generates a searchable text layer in German, English and French; adjust OCR languages if needed. OCR handwriting may be poor. Existing PDFs are not overwritten.
6. Keep the output and SQLite database private; never commit scans or generated metadata.

## Tests
`python -m unittest discover -s tests -v`. GitHub Actions runs unit tests on Windows and Linux. Unit tests mock AI and OCR; actual GPU inference, handwriting accuracy and end-to-end OCR require local testing. Supported inputs are single-page JPEG, PNG, TIFF, WebP and BMP; multipage TIFF and existing PDFs require separate handling. No cloud model is required. The application accepts only the two local model tags qwen3-vl:4b and qwen3-vl:8b.

This is an early version, not a validated production archive tool. Back up your archive and inspect exports before relying on them.
