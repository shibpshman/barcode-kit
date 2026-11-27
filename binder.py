"""The scan binder: pages of barcodes for the tools a library lends (Part 1) and the supplies it hands out (Part 2), printed one side only and kept in
matte sheet protectors in a 3-ring binder, so a volunteer can scan an item that carries no sticker of its own. Works from a plain CSV
(part,group,code,name,detail) and needs only Pillow; zxing-cpp, when installed, decodes every page.

    python binder.py --csv examples/binder.csv --out binder-pdfs
    python binder.py --csv examples/binder.csv --out binder-pdfs --date 2026-10-28 --preview previews

Writes, into --out: 00-front.pdf (cover, how to use it, contents), one PDF per group (a divider sheet, then that group's pages), 99-back.pdf, and
binder-all.pdf (everything, in order). Pages are numbered per group, so a new item means reprinting that group's file and the contents page, not the whole binder.
Print at 100% (actual size), one side only.
"""
import argparse
import csv
import datetime
from pathlib import Path

from PIL import Image, ImageDraw

import barcodes as bc
import theme
from barcodes import inch, bars, fit_module
from designs import PRIMARY, ACCENT, DARK, garamond, logo, fit, centered, recolor

HERE = Path(__file__).resolve().parent
ICONS = HERE / "assets" / "icons"
PAGE = (8.5, 11)
LEFT = 0.85          # inches; the sheet protector is punched, so the holes sit well left of this
RIGHT = 7.8          # content stops here; the colored band sits just outside it
BAND_X, BAND_W = 8.0, 0.3
ROWS_PER_PAGE = 9
ROW = 0.9
BAR_W, BAR_H = 2.6, 0.5
GRAY = (205, 205, 205)
PART_NAMES = {"tools": ("PART 1", "TOOLS"), "supplies": ("PART 2", "SUPPLIES")}

# The groups an icon exists for, in binder order: (part, group, hue). Tools take the theme's PRIMARY color; each supply group has its own hue.
GROUPS = [
    ("tools", "Cutting and sawing", None),
    ("tools", "Digging and garden", None),
    ("tools", "Striking and demolition", None),
    ("tools", "Painting and finishing", None),
    ("tools", "Sanding, grinding and shaping", None),
    ("tools", "Drilling, driving and fastening", None),
    ("tools", "Gripping and turning", None),
    ("tools", "Equipment and support", None),
    ("tools", "Measuring and layout", None),
    ("tools", "Plumbing", None),
    ("tools", "Electrical", None),
    ("tools", "Concrete and masonry", None),
    ("tools", "Safety and protection", None),
    ("supplies", "Adhesives, sealants and tapes", "#2E8B57"),
    ("supplies", "Blades, bits and abrasives for tools", "#1F8A8A"),
    ("supplies", "Building hardware", "#2F6DB5"),
    ("supplies", "Concrete and masonry", "#C2477F"),
    ("supplies", "Doors, windows and glass", "#C2477F"),
    ("supplies", "Electrical", "#D9691A"),
    ("supplies", "Fasteners", "#2F6DB5"),
    ("supplies", "Finishes", "#2E8B57"),
    ("supplies", "Fuel, oil and chemicals", "#1F8A8A"),
    ("supplies", "Heating, cooling and ventilation", "#D9691A"),
    ("supplies", "Household and craft", "#7A4FB0"),
    ("supplies", "Landscape and garden", "#7A4FB0"),
    ("supplies", "Lumber and sheet goods", "#C2477F"),
    ("supplies", "Plumbing", "#D9691A"),
    ("supplies", "Roofing, insulation and weatherproofing", "#C2477F"),
    ("supplies", "Safety and protection", "#7A4FB0"),
]


def rgb(hexcolor):
    return tuple(int(hexcolor[i:i + 2], 16) for i in (1, 3, 5))


HUES = {(p, n): (rgb(h) if h else PRIMARY) for p, n, h in GROUPS}
ORDER = [(p, n) for p, n, _ in GROUPS]


def slug(name):
    return "".join(c.lower() if c.isalnum() else "-" for c in name).strip("-").replace("--", "-")


def when(d):
    return f"{d:%B} {d.day}, {d.year}"


def icon_png(part, group, px):
    im = recolor(Image.open(ICONS / f"{part}-{slug(group)}.png"), HUES[(part, group)])
    return im.resize((px, px), Image.LANCZOS)


def blank():
    W, H = inch(PAGE[0]), inch(PAGE[1])
    page = Image.new("RGB", (W, H), "white")
    return page, ImageDraw.Draw(page), W, H


def band(d, color, top=0.5, bottom=10.5):
    d.rectangle([inch(BAND_X), inch(top), inch(BAND_X + BAND_W), inch(bottom)], fill=color)


def footer(d, W, H, left_text, as_of):
    label = f"{left_text}  |  {theme.ORG}  |  printed {when(as_of)}"
    d.text((inch(LEFT), H - inch(0.55)), label, font=garamond(inch(0.14), "Italic"), fill=DARK)


def header(page, d, W, part, group, hue):
    ic = icon_png(part, group, inch(0.78))
    page.paste(ic, (inch(LEFT), inch(0.5)), ic)
    x = inch(LEFT) + ic.width + inch(0.2)
    d.text((x, inch(0.5)), "   ".join(PART_NAMES[part]), font=garamond(inch(0.17), "Bold"), fill=hue)
    d.text((x, inch(0.76)), group, font=fit(d, group, "Bold", inch(0.42), inch(RIGHT) - x), fill=DARK)
    d.rectangle([inch(LEFT), inch(1.42), inch(RIGHT), inch(1.42) + 6], fill=ACCENT)


def entry_pages(part, group, rows, as_of):
    """rows: [(code, name, detail)] for one group. Returns [(image, [codes])], one page per ROWS_PER_PAGE."""
    hue = HUES[(part, group)]
    chunks = [rows[i:i + ROWS_PER_PAGE] for i in range(0, len(rows), ROWS_PER_PAGE)]
    out = []
    for n, chunk in enumerate(chunks, 1):
        page, d, W, H = blank()
        band(d, hue)
        header(page, d, W, part, group, hue)
        y = inch(1.62)
        left_w = inch(RIGHT - LEFT) - inch(BAR_W) - inch(0.3)
        for code, name, detail in chunk:
            d.text((inch(LEFT), y + inch(0.17)), name, font=fit(d, name, "Bold", inch(0.27), left_w), fill=DARK)
            if detail:
                d.text((inch(LEFT), y + inch(0.52)), detail, font=fit(d, detail, "Italic", inch(0.17), left_w), fill=DARK)
            bx0 = inch(RIGHT) - inch(BAR_W)
            m = fit_module(code, inch(BAR_W), max_px=12)
            b = bars(code, m, inch(BAR_H)).convert("RGB")
            bx = bx0 + (inch(BAR_W) - b.width) // 2
            page.paste(b, (bx, y + inch(0.1)))
            centered(d, code, bc._font(inch(0.13), bold=True), bx + b.width / 2, y + inch(0.1) + inch(BAR_H) + 3, DARK)
            d.line([inch(LEFT), y + inch(ROW) - 3, inch(RIGHT), y + inch(ROW) - 3], fill=GRAY, width=2)
            y += inch(ROW)
        footer(d, W, H, f"{group}, page {n} of {len(chunks)}", as_of)
        out.append((page, [c for c, _, _ in chunk]))
    return out


def divider(part, group, nitems, npages, as_of):
    hue = HUES[(part, group)]
    page, d, W, H = blank()
    d.rectangle([0, 0, W, inch(3.4)], fill=hue)
    band(d, hue, top=3.4)
    ring, big = inch(2.9), inch(2.6)
    cx, cy = W // 2, inch(3.4)
    d.ellipse([cx - ring // 2, cy - ring // 2, cx + ring // 2, cy + ring // 2], fill="white")
    ic = icon_png(part, group, big)
    page.paste(ic, (cx - big // 2, cy - big // 2), ic)
    centered(d, "   ".join(PART_NAMES[part]), garamond(inch(0.24), "Bold"), W / 2, inch(5.35), hue)
    centered(d, group, fit(d, group, "Bold", inch(0.8), inch(RIGHT - LEFT)), W / 2, inch(5.8), DARK)
    centered(d, f"{nitems} item{'s' if nitems != 1 else ''}, {npages} page{'s' if npages != 1 else ''}", garamond(inch(0.3), "Italic"), W / 2, inch(7.0), DARK)
    footer(d, W, H, f"{group}, divider", as_of)
    return (page, [bc.BACK])


def cover(as_of):
    page, d, W, H = blank()
    d.rectangle([0, 0, W, inch(0.35)], fill=PRIMARY)
    seal = logo(inch(3.3))
    page.paste(seal, ((W - seal.width) // 2, inch(1.6)), seal)
    centered(d, "Scan Binder", garamond(inch(0.85), "Bold"), W / 2, inch(5.4), PRIMARY)
    centered(d, theme.ORG, fit(d, theme.ORG, "Regular", inch(0.38), inch(6.6)), W / 2, inch(6.5), DARK)
    d.rectangle([inch(2.0), inch(7.3), W - inch(2.0), inch(7.3) + 8], fill=ACCENT)
    centered(d, "Tools to lend and supplies to hand out, one barcode each.", garamond(inch(0.26), "Italic"), W / 2, inch(7.6), DARK)
    centered(d, f"Printed {when(as_of)}", garamond(inch(0.26), "Regular"), W / 2, inch(9.7), DARK)
    return (page, [bc.BACK])


def _wrap(d, text, x, y, maxw, font, gap=1.3):
    line, ly = "", y
    for w in text.split():
        t = (line + " " + w).strip()
        if d.textlength(t, font=font) <= maxw:
            line = t
        else:
            d.text((x, ly), line, font=font, fill=DARK)
            ly += int(font.size * gap)
            line = w
    if line:
        d.text((x, ly), line, font=font, fill=DARK)
    return ly


def howto(as_of):
    page, d, W, H = blank()
    band(d, ACCENT)
    d.text((inch(LEFT), inch(0.6)), "How to use this binder", font=garamond(inch(0.6), "Bold"), fill=PRIMARY)
    d.rectangle([inch(LEFT), inch(1.5), inch(RIGHT), inch(1.5) + 6], fill=ACCENT)
    steps = [("Scan the member card.", "The borrower's card, in your checkout or hand-out form."),
             ("Find the item here and scan its barcode.", "Part 1 holds tools to lend. Part 2 holds supplies. Each group has its own colored tab, icon and band down the edge of its pages."),
             ("Enter how many.", "One box, bag, roll or set is 1, never the pieces inside it.")]
    y = inch(2.0)
    for i, (head, sub) in enumerate(steps, 1):
        r = inch(0.32)
        d.ellipse([inch(LEFT), y, inch(LEFT) + 2 * r, y + 2 * r], fill=PRIMARY)
        centered(d, str(i), garamond(inch(0.4), "Bold"), inch(LEFT) + r, y + inch(0.07), "white")
        x = inch(LEFT) + 2 * r + inch(0.3)
        d.text((x, y - inch(0.02)), head, font=fit(d, head, "Bold", inch(0.36), inch(RIGHT) - x), fill=DARK)
        _wrap(d, sub, x, y + inch(0.46), inch(RIGHT) - x, garamond(inch(0.22), "Regular"))
        y += inch(1.55)
    d.rectangle([inch(LEFT), y, inch(RIGHT), y + inch(1.7)], outline=GRAY, width=3)
    d.text((inch(LEFT) + inch(0.25), y + inch(0.18)), "If a barcode will not scan", font=garamond(inch(0.3), "Bold"), fill=DARK)
    _wrap(d, "Type the small code under the barcode into the scan box; it is the same code the scanner reads. If the item is not in the binder at all, turn to the last page.",
          inch(LEFT) + inch(0.25), y + inch(0.62), inch(RIGHT - LEFT) - inch(0.5), garamond(inch(0.21), "Regular"))
    footer(d, W, H, "How to use this binder", as_of)
    return (page, [bc.BACK])


def contents(groups, as_of):
    """groups: [(part, group, nitems, npages)] in binder order. One column; all 29 groups and both part bars fit above the footer."""
    page, d, W, H = blank()
    band(d, ACCENT)
    d.text((inch(LEFT), inch(0.5)), "Contents", font=garamond(inch(0.5), "Bold"), fill=PRIMARY)
    d.rectangle([inch(LEFT), inch(1.2), inch(RIGHT), inch(1.2) + 6], fill=ACCENT)
    y = inch(1.4)
    last = None
    for part, group, nitems, npages in groups:
        if part != last:
            if last is not None:
                y += inch(0.1)
            d.rectangle([inch(LEFT), y, inch(RIGHT), y + inch(0.34)], fill=PRIMARY if part == "tools" else DARK)
            d.text((inch(LEFT) + inch(0.15), y + inch(0.03)), "   ".join(PART_NAMES[part]), font=garamond(inch(0.22), "Bold"), fill="white")
            y += inch(0.42)
            last = part
        ic = icon_png(part, group, inch(0.25))
        page.paste(ic, (inch(LEFT), y), ic)
        d.text((inch(LEFT) + inch(0.4), y), group, font=garamond(inch(0.19), "Regular"), fill=DARK)
        tail = f"{npages} page{'s' if npages != 1 else ''}"
        f = garamond(inch(0.17), "Italic")
        d.text((inch(RIGHT) - d.textlength(tail, font=f), y + inch(0.02)), tail, font=f, fill=DARK)
        y += inch(0.275)
    footer(d, W, H, "Contents", as_of)
    return (page, [bc.BACK])


def back(as_of):
    page, d, W, H = blank()
    band(d, ACCENT)
    d.text((inch(LEFT), inch(0.6)), "Not here?", font=garamond(inch(0.6), "Bold"), fill=PRIMARY)
    d.rectangle([inch(LEFT), inch(1.5), inch(RIGHT), inch(1.5) + 6], fill=ACCENT)
    items = ["Pick the item from the list in your form instead of scanning it.",
             "If it is not on the list either, add it there and note what it is.",
             "Tell whoever keeps this binder, so its pages can be printed and filed in the right tab.",
             "Until then, record the loan or the count with a note saying what the item was."]
    y = inch(2.0)
    for i, t in enumerate(items, 1):
        r = inch(0.22)
        d.ellipse([inch(LEFT), y, inch(LEFT) + 2 * r, y + 2 * r], fill=DARK)
        centered(d, str(i), garamond(inch(0.28), "Bold"), inch(LEFT) + r, y + inch(0.04), "white")
        x = inch(LEFT) + 2 * r + inch(0.25)
        _wrap(d, t, x, y + inch(0.02), inch(RIGHT) - x, garamond(inch(0.26), "Regular"))
        y += inch(1.0)
    footer(d, W, H, "Not here?", as_of)
    return (page, [bc.BACK])


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return [(r["part"].strip(), r["group"].strip(), r["code"].strip(), r["name"].strip(), (r.get("detail") or "").strip()) for r in csv.DictReader(fh)]


def build(rows, as_of):
    """Returns (front, groups, back): groups is [(part, group, file_slug, pages)] in binder order."""
    by = {}
    for part, group, code, name, detail in rows:
        if (part, group) not in HUES:
            raise SystemExit(f"unknown group: {part} / {group} (groups are listed in GROUPS in binder.py)")
        by.setdefault((part, group), []).append((code, name, detail))
    order = [k for k in ORDER if k in by]
    info, groups = [], []
    for i, (part, group) in enumerate(order, 1):
        items = sorted(by[(part, group)], key=lambda r: r[1].lower())
        pgs = entry_pages(part, group, items, as_of)
        info.append((part, group, len(items), len(pgs)))
        groups.append((part, group, f"{i:02d}-{part}-{slug(group)}", [divider(part, group, len(items), len(pgs), as_of)] + pgs))
    return [cover(as_of), howto(as_of), contents(info, as_of)], groups, [back(as_of)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--date", help="as-of date, YYYY-MM-DD (default today)")
    ap.add_argument("--preview", help="also save a small PNG of each page here")
    ap.add_argument("--no-check", action="store_true")
    a = ap.parse_args(argv)
    as_of = datetime.date.fromisoformat(a.date) if a.date else datetime.date.today()
    front, groups, back_ = build(read_csv(a.csv), as_of)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    everything = list(front)
    bc.save_pdf(front, str(out / "00-front.pdf"))
    for part, group, slug_, pgs in groups:
        bc.save_pdf(pgs, str(out / f"{slug_}.pdf"))
        everything += pgs
    bc.save_pdf(back_, str(out / "99-back.pdf"))
    everything += back_
    bc.save_pdf(everything, str(out / "binder-all.pdf"))
    if a.preview:
        pv = Path(a.preview)
        pv.mkdir(parents=True, exist_ok=True)
        for n, (page, _) in enumerate(everything, 1):
            page.resize((page.width // 4, page.height // 4), Image.LANCZOS).save(pv / f"page-{n:03d}.png")
    ncodes = sum(len(c) for _, c in everything if c and c[0] != bc.BACK)
    print(f"{ncodes} barcodes, {len(everything)} pages, {len(groups)} groups -> {out}")
    problems = None if a.no_check else bc.verify(everything)
    if problems is None:
        print("not decoded (install zxing-cpp to check every page)")
    elif problems:
        print("DECODE CHECK FAILED")
        for p in problems:
            print("  " + p)
        return 1
    else:
        print("decode check passed: every code reads back as printed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
