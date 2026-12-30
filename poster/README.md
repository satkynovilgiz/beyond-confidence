# Posters

| File | Use |
| --- | --- |
| `poster_A0_landscape.pdf` | Print: 1189 × 841 mm, embedded fonts, vector charts |
| `poster_A0_landscape.png` | The same at 300 DPI |
| `poster_linkedin.png` | Social media, 4:5 |
| `poster_web.webp` | Website preview |

## Edit

Text and layout are in `src/poster_A0_landscape.html` and `src/poster_linkedin.html`, charts in `src/charts.py`. `python poster/src/build.py` rebuilds everything; add `--fast` for a quick preview. It needs Chrome, poppler and the Inter font, and `pip install matplotlib pillow segno fonttools`.

The measured numbers are read from `results/second_run/`, so they cannot differ from the recorded data.

**Logo.** Save the approved file, unchanged, as `assets/brand/logo.svg` or `logo.png` and rebuild. It appears at the top right of both posters. No logo is included until the official file is supplied.

**Style.** White paper, one black, greys, and one green (`#0F6B54`) that marks what to look at. Inter throughout.
