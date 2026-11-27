# barcode-kit

Print-ready Code 128 barcode sheets for a tool lending library or any small inventory: tool stickers,
member cards, and a scan binder that catalogs every item by group. Offline, Pillow only, and every page
can be decoded back after it is drawn, so a misprinted code fails the run instead of failing at the desk.

![Tool stickers](docs/stickers.png)

## What it makes

- **Tool stickers** (`tools`): 30 per Letter page on the common 2.625 x 1 in address label layout
  (Avery 5160 style). Logo, a line of text, the barcode and its code.
- **Member cards** (`cards`): 8 per page at credit card size, with faint cut lines.
- **Card backs** (`cards-back`): one sheet that matches the card grid, columns mirrored so it lines up when
  the sheet is turned over on the long edge. A name line, what the card is for, what to do if found.
- **Reprints**: one code or a few, starting at the next free label on a partly used sheet (`--skip`).
- **Calibration page** (`--calibrate`): draws every label outline, to hold a test print against the stock.
- **Scan binder** (`binder.py`): from a CSV of items, a cover, a how-to page, a contents page, then a
  divider and barcode pages for each group, and a "Not here?" page. Part 1 is tools to lend, Part 2 is
  supplies to hand out; 29 groups, each with its own icon and color band. One PDF per group, so adding an
  item means reprinting one group, not the binder.

![Member cards](docs/cards.png)

## How it works

- `barcodes.py` encodes Code 128 (subset B) itself, from the symbol table, with no barcode library.
  Bars are drawn at whole-pixel module widths at 600 dpi so every edge is crisp.
- Pages are written by a small PDF writer of its own: Pillow's PDF output stores pages uncompressed
  (about 68 MB a page at 600 dpi); Flate-compressed palette images bring that down to well under 1 MB.
- With `zxing-cpp` installed, every page is decoded after drawing and compared with the codes meant to be
  on it; any missing or extra code fails the run.
- `theme.py` holds the organization name, wording and colors. The group icons are white glyphs on a
  colored disc and are recolored to the theme at load time.

<img src="docs/binder-page.png" alt="A scan binder page" width="420">

## Use it

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt

.venv/bin/python barcodes.py tools --prefix T- --first 1 --last 30 --pad 4 --out tools.pdf
.venv/bin/python barcodes.py cards --prefix M- --first 1 --last 8 --pad 4 --out cards.pdf
.venv/bin/python barcodes.py cards-back --out card-backs.pdf
.venv/bin/python barcodes.py tools --codes-file reprint.txt --skip 17 --out reprint.pdf
.venv/bin/python binder.py --csv examples/binder.csv --out binder-pdfs --preview previews
```

Or double-click `labels.pyw` for a small window (pick a sheet, set the range or paste codes, Make PDF).

Print at 100% (actual size), never "fit to page". For other label stock, change its entry in `SHEETS`
in `barcodes.py` and print a calibration page first.

The binder CSV is `part,group,code,name,detail`: `part` is `tools` or `supplies`, and `group` must be one
of the groups in `GROUPS` in `binder.py`. `examples/binder.csv` is a made-up sample. A full binder takes a
minute or two, since every page is written at 600 dpi.

## Make it yours

Edit `theme.py`: organization name, tagline, card wording, three colors, and an optional logo PNG.

## Tests

```bash
.venv/bin/python -m unittest discover -s tests -t .
```

## License

Copyright (C) 2026 Stephen Hibpshman. This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by the Free Software Foundation, either
version 3 of the License, or (at your option) any later version (GPL-3.0-or-later). See `LICENSE`.

The bundled EB Garamond fonts are under the SIL Open Font License 1.1 (`assets/fonts/OFL.txt`).
