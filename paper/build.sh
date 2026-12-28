#!/usr/bin/env bash
# Build the paper and supplement. Needs a LaTeX distribution with latexmk.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p figures
cp ../figures/*.pdf figures/
[ -d ../results/figures ] && cp ../results/figures/*.pdf figures/ 2>/dev/null || true
for e in pdf png; do [ -f "../assets/brand/logo.$e" ] && cp "../assets/brand/logo.$e" figures/ || true; done
for f in research_paper supplementary_material; do latexmk -pdf -interaction=nonstopmode -halt-on-error "$f.tex"; done
latexmk -c >/dev/null 2>&1 || true
rm -f ./*.bbl
