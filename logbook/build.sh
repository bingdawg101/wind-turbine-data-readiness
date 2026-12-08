#!/usr/bin/env bash
# Build every logbook entry to PDF and merge them (chronologically, by filename) into build/Logbook_Master.pdf
# Usage:  ./build.sh
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build

for dir in "Meeting Notes" "Work Sessions"; do
  for f in "$dir"/*.tex; do
    [ -e "$f" ] || continue
    echo "Building $f"
    ( cd "$dir" && latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=../build "$(basename "$f")" >/dev/null )
  done
done

# Registers (decision log, data-source register) are built too and appended at the end
for f in Registers/*.tex; do
  [ -e "$f" ] || continue
  echo "Building $f"
  ( cd Registers && latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=../build "$(basename "$f")" >/dev/null )
done

# Entries are named YYYY-MM-DD_..., so sorting by name sorts by date
cd build
{
  echo '\documentclass[a4paper]{article}'
  echo '\usepackage{pdfpages}'
  echo '\begin{document}'
  for pdf in $(ls [0-9]*.pdf 2>/dev/null | sort); do
    echo "\\includepdf[pages=-]{$pdf}"
  done
  for pdf in decision_log.pdf data_source_register.pdf; do
    [ -e "$pdf" ] && echo "\\includepdf[pages=-]{$pdf}"
  done
  echo '\end{document}'
} > Logbook_Master.tex
latexmk -pdf -interaction=nonstopmode -halt-on-error Logbook_Master.tex >/dev/null
echo "Done: Logbook/build/Logbook_Master.pdf"
