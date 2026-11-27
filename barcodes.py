"""Print-ready Code 128 barcode sheets: tool stickers, member card fronts and card backs.

Works offline from codes alone (a prefix and a number range, or a list). Pillow is the only requirement; zxing-cpp is optional and, when
installed, every page is decoded back after it is drawn and the run fails if any code does not read as printed.

    python barcodes.py tools --prefix T- --first 1 --last 30 --out tools.pdf
    python barcodes.py cards --prefix M- --first 1 --last 40 --pad 4 --out cards.pdf
    python barcodes.py tools --codes-file codes.txt --out tools.pdf
    python barcodes.py tools --prefix T- --first 1 --last 30 --calibrate --out calibration.pdf
    python barcodes.py tools --codes-file one.txt --skip 17 --out reprint.pdf     # one label, starting at the 18th on a used sheet
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont

DPI = 600
HERE = os.path.dirname(os.path.abspath(__file__))

# Code 128 bar and space widths for symbol values 0 to 105, then the stop pattern.
_P = ("212222 222122 222221 121223 121322 131222 122213 122312 132212 221213 221312 231212 112232 122132 122231 113222 "
      "123122 123221 223211 221132 221231 213212 223112 312131 311222 321122 321221 312212 322112 322211 212123 212321 "
      "232121 111323 131123 131321 112313 132113 132311 211313 231113 231311 112133 112331 132131 113123 113321 133121 "
      "313121 211331 231131 213113 213311 213131 311123 311321 331121 312113 312311 332111 314111 221411 431111 111224 "
      "111422 121124 121421 141122 141221 112214 112412 122114 122411 142112 142211 241211 221114 413111 241112 134111 "
      "111242 121142 121241 114212 124112 124211 411212 421112 421211 212141 214121 412121 111143 111341 131141 114113 "
      "114311 411113 411311 113141 114131 311141 411131 211412 211214 211232").split()
PATTERNS = _P + ["2331112"]
START_B = 104
STOP = 106


def modules(text):
    """Bar and space widths, in modules, for text in Code 128 subset B (ASCII 32 to 126)."""
    if not text:
        raise ValueError("empty code")
    for ch in text:
        if not 32 <= ord(ch) <= 126:
            raise ValueError(f"character {ch!r} in {text!r} cannot be encoded")
    vals = [START_B] + [ord(c) - 32 for c in text]
    check = (START_B + sum(v * (i + 1) for i, v in enumerate(vals[1:]))) % 103
    return "".join(PATTERNS[v] for v in vals + [check, STOP])


def bars(text, module_px, height_px, quiet=10):
    """A 1-bit image of the barcode with a quiet zone of `quiet` modules each side."""
    widths = modules(text)
    total = (sum(int(w) for w in widths) + 2 * quiet) * module_px
    img = Image.new("1", (total, height_px), 1)
    d = ImageDraw.Draw(img)
    x = quiet * module_px
    for i, w in enumerate(widths):
        w = int(w) * module_px
        if i % 2 == 0:
            d.rectangle([x, 0, x + w - 1, height_px - 1], fill=0)
        x += w
    return img


def module_count(text, quiet=10):
    return sum(int(w) for w in modules(text)) + 2 * quiet


def fit_module(text, width_px, max_px=9, quiet=10):
    """The widest whole-pixel module that fits width_px; whole pixels keep every bar crisp."""
    return max(1, min(max_px, width_px // module_count(text, quiet)))


def _font(size_px, bold=False):
    names = (["seguisb.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"] if bold else ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"])
    for n in names:
        for d in (r"C:\Windows\Fonts", "/usr/share/fonts/truetype/dejavu", "/Library/Fonts", "/System/Library/Fonts/Supplemental"):
            p = os.path.join(d, n)
            if os.path.exists(p):
                return ImageFont.truetype(p, size_px)
    return ImageFont.load_default(size_px)


def inch(v):
    return int(round(v * DPI))


# name -> sheet geometry in inches. Letter paper; cells are numbered left to right, top to bottom.
SHEETS = {
    # 30 up, 3 x 10 at 2.625 x 1 in: the common Avery 5160-style address label layout
    "tools": dict(page=(8.5, 11), cols=3, rows=10, cell=(2.625, 1.0), left=0.1875, top=0.5, hgap=0.125, vgap=0.0, style="tool_sticker"),
    # member card, 2 x 4 at credit card size
    "cards": dict(page=(8.5, 11), cols=2, rows=4, cell=(3.375, 2.125), left=0.875, top=1.25, hgap=0.0, vgap=0.0, style="card_front"),
    # the back of the card: same grid, columns mirrored so it lines up when the sheet is turned over and fed back through (flip on the long edge)
    "cards-back": dict(page=(8.5, 11), cols=2, rows=4, cell=(3.375, 2.125), left=0.875, top=1.25, hgap=0.0, vgap=0.0, style="card_back", mirror=True),
}
def sheet_pages(codes, sheet, outlines=False, skip=0):
    import designs
    g = SHEETS[sheet]
    draw = getattr(designs, g["style"])
    per = g["cols"] * g["rows"]
    codes = [None] * (skip % per if skip else 0) + list(codes)  # None leaves a cell empty, for a sheet whose first labels are already used
    cw, ch = inch(g["cell"][0]), inch(g["cell"][1])
    pages, cells = [], []
    for start in range(0, len(codes), per):
        chunk = codes[start:start + per]
        page = Image.new("RGB", (inch(g["page"][0]), inch(g["page"][1])), "white")
        d = ImageDraw.Draw(page)
        for i, code in enumerate(chunk):
            if code is None:
                continue
            r, c = divmod(i, g["cols"])
            if g.get("mirror"):
                c = g["cols"] - 1 - c
            x = inch(g["left"]) + c * (cw + inch(g["hgap"]))
            y = inch(g["top"]) + r * (ch + inch(g["vgap"]))
            draw(page, d, x, y, cw, ch, code)
            if outlines or g["style"].startswith("card"):
                d.rectangle([x, y, x + cw, y + ch], outline=(150, 150, 150) if outlines else (205, 205, 205), width=2)
        if outlines:
            f = _font(inch(0.12))
            d.text((inch(0.2), inch(0.12)), f"Calibration: print at 100% (no fit to page). {g['cols']} x {g['rows']}, cell {g['cell'][0]} x {g['cell'][1]} in, "
                   f"left {g['left']} top {g['top']} in.", fill="black", font=f)
        pages.append((page, [c for c in chunk if c is not None]))
    return pages


def render_label(sheet, code):
    """One label or card as a single image (white background, no cut lines), for storing on a record."""
    import designs
    g = SHEETS[sheet]
    w, h = inch(g["cell"][0]), inch(g["cell"][1])
    page = Image.new("RGB", (w, h), "white")
    getattr(designs, g["style"])(page, ImageDraw.Draw(page), 0, 0, w, h, code)
    return page


def save_pdf(pages, path):
    """Write the pages as a PDF with lossless Flate-compressed palette images (Pillow's own writer stores them uncompressed, about 68 MB a page)."""
    import zlib
    objs, kids = [], []

    def add(data):
        objs.append(data)
        return len(objs)

    cat = add(b"")          # 1: catalog, filled in below
    tree = add(b"")         # 2: page tree
    for page, _ in pages:
        im = page.convert("P", palette=Image.ADAPTIVE, colors=48)
        w, h = im.size
        pal = im.getpalette()[:48 * 3]
        pal += [255] * (48 * 3 - len(pal))
        data = zlib.compress(im.tobytes(), 9)
        hexpal = bytes(pal).hex().encode()
        img = add(b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace [/Indexed /DeviceRGB 47 <%s>] /BitsPerComponent 8 "
                  b"/Filter /FlateDecode /Length %d >>\nstream\n" % (w, h, hexpal, len(data)) + data + b"\nendstream")
        pw, ph = w * 72 / DPI, h * 72 / DPI
        content = b"q %.3f 0 0 %.3f 0 0 cm /Im Do Q" % (pw, ph)
        cont = add(b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream")
        kids.append(add(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.3f %.3f] /Contents %d 0 R /Resources << /XObject << /Im %d 0 R >> >> >>"
                        % (pw, ph, cont, img)))
    objs[cat - 1] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objs[tree - 1] = b"<< /Type /Pages /Count %d /Kids [%s] >>" % (len(kids), b" ".join(b"%d 0 R" % k for k in kids))
    out, offs = bytearray(b"%PDF-1.4\n"), []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for o in offs:
        out += b"%010d 00000 n \n" % o
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    open(path, "wb").write(out)


def verify(pages):
    """Decode every page and check that exactly its codes read back. Returns a list of problems."""
    try:
        import zxingcpp
    except ImportError:
        return None
    problems = []
    for n, (page, chunk) in enumerate(pages, 1):
        if chunk and chunk[0] == BACK:
            continue
        got = sorted(r.text for r in zxingcpp.read_barcodes(page.convert("L"), formats=zxingcpp.BarcodeFormat.Code128))
        want = sorted(chunk)
        if got != want:
            problems.append(f"page {n}: expected {len(want)} codes, read {len(got)}; missing {sorted(set(want) - set(got))[:5]}, extra {sorted(set(got) - set(want))[:5]}")
    return problems


BACK = "(back)"


def make_codes(prefix, first, last, pad):
    return [f"{prefix}{str(n).zfill(pad)}" for n in range(first, last + 1)]


def run(sheet, codes, out, calibrate=False, check=True, skip=0):
    pages = sheet_pages(codes, sheet, outlines=calibrate, skip=skip)
    problems = verify(pages) if check else None
    save_pdf(pages, out)
    return len(pages), problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sheet", choices=sorted(SHEETS))
    ap.add_argument("--prefix", default="")
    ap.add_argument("--first", type=int)
    ap.add_argument("--last", type=int)
    ap.add_argument("--pad", type=int, default=0, help="zero-pad the number to this many digits")
    ap.add_argument("--codes-file", help="text file with one code per line, instead of a range")
    ap.add_argument("--calibrate", action="store_true", help="draw cell outlines so a test print can be held against the sheet")
    ap.add_argument("--count", type=int, default=8, help="for cards-back: how many cards the back sheet holds (default a full sheet)")
    ap.add_argument("--skip", type=int, default=0, help="leave this many labels empty at the start, for a sheet that is partly used")
    ap.add_argument("--no-check", action="store_true")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.sheet == "cards-back":
        codes = [BACK] * a.count
    elif a.codes_file:
        codes = [l.strip() for l in open(a.codes_file, encoding="utf-8") if l.strip()]
    elif a.first is not None and a.last is not None:
        codes = make_codes(a.prefix, a.first, a.last, a.pad)
    else:
        ap.error("give --first and --last, or --codes-file")
    pages, problems = run(a.sheet, codes, a.out, a.calibrate, not a.no_check, a.skip)
    print(f"{len(codes)} codes, {pages} page(s) -> {a.out}")
    if problems is None:
        print("not decoded (install zxing-cpp to check every page)")
    elif problems:
        print("DECODE CHECK FAILED"); [print("  " + p) for p in problems]; return 1
    else:
        print("decode check passed: every code reads back as printed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
