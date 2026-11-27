"""Label and card designs. Each takes the page image, its drawing context, the cell's position and size in pixels, and the code."""
import os

from PIL import Image, ImageChops, ImageFont

import barcodes as bc
import theme
from barcodes import inch, bars, fit_module

HERE = os.path.dirname(os.path.abspath(__file__))
PRIMARY, ACCENT, DARK = theme.PRIMARY, theme.ACCENT, theme.DARK
DEFAULT_LOGO = os.path.join(HERE, "assets", "icons", "tools-gripping-and-turning.png")


def garamond(px, style="Regular"):
    return ImageFont.truetype(os.path.join(HERE, "assets", "fonts", f"EBGaramond-{style}.ttf"), px)


def recolor(im, rgb):
    """Repaint an icon (white glyph on a solid disc) so the disc is rgb; keeps the glyph's anti-aliasing and the alpha."""
    im = im.convert("RGBA")
    r, g, b, a = im.split()
    low = ImageChops.darker(ImageChops.darker(r, g), b)          # min channel: the disc color's floor, 255 on the white glyph
    m0 = low.getpixel((im.width // 2, max(1, im.height // 24)))   # a disc pixel near the top edge, outside the glyph
    span = max(1, 255 - m0)
    white = low.point(lambda v: max(0, min(255, (v - m0) * 255 // span)))
    out = Image.composite(Image.new("RGB", im.size, "white"), Image.new("RGB", im.size, rgb), white)
    out.putalpha(a)
    return out


def logo(px):
    if theme.LOGO:
        im = Image.open(theme.LOGO).convert("RGBA")
    else:
        im = recolor(Image.open(DEFAULT_LOGO), PRIMARY)
    im.thumbnail((px, px), Image.LANCZOS)
    return im


def fit(d, text, style, px, maxw):
    """The largest Garamond size up to px at which text fits in maxw pixels."""
    while px > 6:
        f = garamond(px, style)
        if d.textlength(text, font=f) <= maxw:
            return f
        px -= 1
    return garamond(6, style)


def centered(d, text, font, cx, y, fill):
    d.text((cx - d.textlength(text, font=font) / 2, y), text, font=font, fill=fill)


def code_text(d, code, bx, bw, y, px):
    centered(d, code, bc._font(px, bold=True), bx + bw / 2, y, DARK)


def barcode_in(page, code, x, y, avail, bh, max_px=9):
    m = fit_module(code, avail, max_px=max_px)
    b = bars(code, m, bh).convert("RGB")
    bx = x + (avail - b.width) // 2
    page.paste(b, (bx, y))
    return bx, b.width


# ---------------- tool sticker, 2.625 x 1.0 in ----------------
def tool_sticker(page, d, x, y, w, h, code):
    """Logo left, one line of text over the barcode, the code under it."""
    pad = inch(0.07)
    ic = logo(inch(0.62))
    page.paste(ic, (x + pad, y + (h - ic.height) // 2), ic)
    lx = x + pad + ic.width + inch(0.1)
    avail = x + w - pad - lx
    line = theme.STICKER_LINE
    centered(d, line, fit(d, line, "Italic", inch(0.12), avail), lx + avail / 2, y + pad, DARK)
    ty, bh = y + pad + inch(0.2), inch(0.42)
    bx, bw = barcode_in(page, code, lx, ty, avail, bh)
    code_text(d, code, bx, bw, ty + bh + inch(0.01), inch(0.15))


# ---------------- member card, 3.375 x 2.125 in ----------------
def card_front(page, d, x, y, w, h, code):
    """Logo and title on top, barcode across the bottom."""
    pad = inch(0.16)
    seal = logo(inch(0.95))
    page.paste(seal, (x + pad, y + pad), seal)
    tx = x + pad + seal.width + inch(0.15)
    maxw = x + w - pad - tx
    d.text((tx, y + pad + inch(0.14)), theme.CARD_TITLE, font=fit(d, theme.CARD_TITLE, "Bold", inch(0.27), maxw), fill=PRIMARY)
    d.text((tx, y + pad + inch(0.5)), theme.TAGLINE, font=fit(d, theme.TAGLINE, "Italic", inch(0.15), maxw), fill=DARK)
    bh = inch(0.5)
    by = y + h - pad - inch(0.2) - bh - inch(0.02)
    bx, bw = barcode_in(page, code, x + pad, by, w - 2 * pad, bh, max_px=8)
    code_text(d, code, bx, bw, by + bh + inch(0.01), inch(0.17))


def card_back(page, d, x, y, w, h, code=None):
    """Logo and organization at the top, a name line, what the card is for, what to do if found."""
    pad = inch(0.18)
    ic = logo(inch(0.4))
    page.paste(ic, (x + pad, y + pad), ic)
    tx = x + pad + ic.width + inch(0.1)
    d.text((tx, y + pad + inch(0.02)), theme.ORG, font=fit(d, theme.ORG, "Bold", inch(0.19), x + w - pad - tx), fill=PRIMARY)
    d.text((tx, y + pad + inch(0.25)), theme.CARD_SUBTITLE, font=garamond(inch(0.14), "Italic"), fill=DARK)
    ny = inch(0.82)
    d.text((x + pad, y + ny), "Name", font=garamond(inch(0.15), "Bold"), fill=PRIMARY)
    d.line([x + pad + inch(0.5), y + ny + inch(0.22), x + w - pad, y + ny + inch(0.22)], fill=DARK, width=3)
    f, fi = garamond(inch(0.145)), garamond(inch(0.145), "Italic")
    for i, line in enumerate(theme.CARD_BACK_USE):
        d.text((x + pad, y + inch(1.17) + i * inch(0.19)), line, font=f, fill=DARK)
    for i, line in enumerate(theme.CARD_BACK_FOUND):
        d.text((x + pad, y + inch(1.6) + i * inch(0.19)), line, font=fi, fill=DARK)
