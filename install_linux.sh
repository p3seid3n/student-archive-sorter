#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if ! command -v tesseract >/dev/null || ! python3 -c 'import tkinter' 2>/dev/null; then
  echo "On Debian/Ubuntu install: sudo apt install python3-venv python3-tk tesseract-ocr tesseract-ocr-deu tesseract-ocr-eng tesseract-ocr-fra"
  exit 1
fi
command -v ollama >/dev/null || { echo "Install Ollama from ollama.com first"; exit 1; }
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
ollama pull qwen3-vl:4b
tesseract --list-langs
echo "Launch: .venv/bin/python app.py"
