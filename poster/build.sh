#!/usr/bin/env bash
# Build the posters and README banner. Needs Chrome or Chromium, poppler, Inter and `pip install segno`.
set -euo pipefail
cd "$(dirname "$0")"
CHROME=${CHROME:-$(command -v google-chrome || command -v chromium || command -v chromium-browser)}
python3 make_poster_figures.py
mkdir -p build && cp -r assets identity.css build/
logo=""; for e in svg png; do if [ -f "../assets/brand/logo.$e" ]; then cp "../assets/brand/logo.$e" build/; logo="<img src=\"logo.$e\" alt=\"Cohere Labs Community\">"; fi; done
for f in poster_A0_landscape poster_linkedin banner; do L="$logo" python3 - "$f" <<'P'
import os, sys
f = sys.argv[1]; open(f"build/{f}.html", "w").write(open(f"{f}.html").read().replace("<!--LOGO-->", os.environ["L"]))
P
done
run() { "$CHROME" --headless=new --no-sandbox --disable-gpu --hide-scrollbars --virtual-time-budget=4000 "$@" >/dev/null 2>&1; }
for f in poster_A0_landscape poster_linkedin; do run --no-pdf-header-footer --print-to-pdf="$f.pdf" "file://$PWD/build/$f.html"; done
pdftoppm -r 150 -png -singlefile poster_A0_landscape.pdf poster_A0_landscape 2>/dev/null
run --force-device-scale-factor=2 --window-size=1080,1350 --screenshot="$PWD/poster_linkedin.png" "file://$PWD/build/poster_linkedin.html"
run --force-device-scale-factor=2 --window-size=1600,460 --screenshot="$PWD/../assets/banner.png" "file://$PWD/build/banner.html"
rm -rf build
