# Build tools

You only need these if you want to change the **map artwork itself** (coastlines, province colours,
printed labels, trees, ships) or the **symbols**. Pins and district colours are edited on the website.

- `src/drawing2.svg` – the original map drawing (same file as on the old site)
- `build.py` – turns it into the worn-paper map (`edo-provinces-map.svg`), the same without names
  (`map-nolabels.svg`, used for the tiles), the names layer (`labels.svg`) and `districts.json`
  - province colours: `COL = {...}`
  - printed labels: `cartouche(...)`, `vsea(...)`, `lake_lbl`
  - label boxes positions: `CART = {...}`
- `assets.py` – every symbol (castles, temples, rebels, ...) and the `worn` paper filter
- `make_tiles.py` – cuts the 4× render into zoom tiles
- `build.sh` – runs everything and copies the results into the website folders

Run `./build.sh`, then upload the changed `map/` and `assets/` folders.

⚠ District ids (`hitachi-01`, ...) come from the order of shapes in `src/drawing2.svg`.
If you change the drawing, saved district colours may land on different districts.
