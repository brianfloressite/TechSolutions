#!/usr/bin/env bash
# Regenera Sustentacion_Tecnica.pdf desde sustentacion_tecnica.md (requiere pandoc y Google Chrome/Chromium)
set -e
cd "$(dirname "$0")"
pandoc sustentacion_tecnica.md -s --toc --toc-depth=2 --css estilo_pdf.css --embed-resources \
  --resource-path=. -o /tmp/sustentacion.html
google-chrome --headless --no-sandbox --no-pdf-header-footer --print-to-pdf=Sustentacion_Tecnica.pdf /tmp/sustentacion.html
pandoc sustentacion_tecnica.md --reference-doc=plantilla_word.docx --toc --toc-depth=2 --resource-path=. -M abstract-title="Datos del proyecto" -M toc-title="Contenido" -o Sustentacion_Tecnica.docx
echo "PDF generado: docs/Sustentacion_Tecnica.pdf"
