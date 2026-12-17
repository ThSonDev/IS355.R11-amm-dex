#!/usr/bin/env bash
# slides.md -> deck.pptx -> deck.pdf -> PNG previews (tmp/slides-preview/).
# Needs: python3, soffice (LibreOffice), pdftoppm (poppler), font Inter.
set -euo pipefail
cd "$(dirname "$0")"
ROOT=$(cd ../../.. && pwd)
VENV="${SLIDES_VENV:-$ROOT/tmp/slides-venv}"
PREVIEW="${SLIDES_PREVIEW:-$ROOT/tmp/slides-preview}"
DPI="${SLIDES_DPI:-50}"

[ -x "$VENV/bin/python" ] || python3 -m venv "$VENV"
"$VENV/bin/python" -c "import pptx, cairosvg, matplotlib" 2>/dev/null || "$VENV/bin/pip" -q install python-pptx cairosvg matplotlib

"$VENV/bin/python" make_chart.py
"$VENV/bin/python" build_slides.py
soffice --headless --convert-to pdf --outdir . deck.pptx >/dev/null
mkdir -p "$PREVIEW"
rm -f "$PREVIEW"/s-*.png
pdftoppm -r "$DPI" -png deck.pdf "$PREVIEW/s" 2>/dev/null  # poppler warns about symbol-font ligatures
echo "preview: $PREVIEW ($(ls "$PREVIEW" | wc -l) files)"
