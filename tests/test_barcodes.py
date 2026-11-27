import unittest

from PIL import Image

import barcodes as bc
from designs import recolor


class TestCode128(unittest.TestCase):
    def test_modules_shape(self):
        m = bc.modules("T-0001")
        # start + 6 data + check: 8 symbols of 6 widths and 11 modules each, then the stop (7 widths, 13 modules)
        self.assertEqual(len(m), 8 * 6 + 7)
        self.assertEqual(sum(int(w) for w in m), 8 * 11 + 13)

    def test_rejects_unencodable(self):
        with self.assertRaises(ValueError):
            bc.modules("café")
        with self.assertRaises(ValueError):
            bc.modules("")

    def test_round_trip(self):
        try:
            import zxingcpp
        except ImportError:
            self.skipTest("zxing-cpp not installed")
        for code in ("T-0001", "M-0042", "abc XYZ 123"):
            img = bc.bars(code, 4, 200).convert("L")
            got = [r.text for r in zxingcpp.read_barcodes(img, formats=zxingcpp.BarcodeFormat.Code128)]
            self.assertEqual(got, [code])


class TestSheets(unittest.TestCase):
    def test_skip_and_pages(self):
        codes = bc.make_codes("T-", 1, 31, 4)
        pages = bc.sheet_pages(codes, "tools", skip=3)
        self.assertEqual([len(c) for _, c in pages], [27, 4])   # 30 cells, 3 already used
        self.assertEqual(pages[0][1][0], "T-0001")


class TestRecolor(unittest.TestCase):
    def test_disc_takes_new_color_glyph_stays_white(self):
        im = Image.new("RGBA", (48, 48), (215, 40, 40, 255))
        im.paste((255, 255, 255, 255), (20, 20, 28, 28))
        out = recolor(im, (31, 78, 121))
        self.assertEqual(out.getpixel((24, 2))[:3], (31, 78, 121))
        self.assertEqual(out.getpixel((24, 24))[:3], (255, 255, 255))


if __name__ == "__main__":
    unittest.main()
