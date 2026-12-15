# Student Archive Sorter

Local-first AI-assisted organization of scanned school papers. Windows 11 and Linux; designed for an RTX 3070 Ti (8 GB VRAM).

## Setup
1. Install Python 3.11+ and [Ollama](https://ollama.com/).
2. Run `ollama pull qwen3-vl:4b` and ensure Ollama is running.
3. In this repository run `python -m pip install -r requirements.txt`.
4. Run `python app.py`.
5. Choose a locally available source folder (OneDrive: Always keep on this device) and a separate output folder. Analyze, review, then export copies.

No cloud AI is used. Never put personal scans or output files in this repository. Originals are never renamed or deleted. The first release is a prototype: document grouping and searchable PDF generation are not yet implemented. Test on a small sample first. AI metadata can be wrong; review before export.
