#!/usr/bin/env sh
# Build paper/main.pdf (needs pdflatex + bibtex; Vietnamese examples need vntex = texlive-lang-other).
# Builds in a temp copy so no aux files land in the repo, then copies main.pdf back (main.pdf is gitignored).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
TMP=$(mktemp -d)
cp -r "$HERE"/. "$TMP"/
cd "$TMP"
pdflatex -interaction=nonstopmode -halt-on-error main.tex >/dev/null
bibtex main >/dev/null
pdflatex -interaction=nonstopmode -halt-on-error main.tex >/dev/null
pdflatex -interaction=nonstopmode -halt-on-error main.tex >/dev/null
if grep -q "undefined" main.log; then grep "undefined" main.log; echo "Undefined refs/citations" >&2; exit 1; fi
cp main.pdf "$HERE"/main.pdf
echo "OK: $HERE/main.pdf ($(cat main.tex sections/*.tex | grep -c "todo{") lines with todo markers left)"
rm -rf "$TMP"
