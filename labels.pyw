"""A small window for barcodes.py: pick a sheet, give a range or paste codes, press Make PDF. Double-click to open; no terminal needed."""
import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import barcodes

SHEET_NAMES = {"Tool stickers (30 per page)": "tools", "Member card fronts (8 per page)": "cards", "Member card backs (one sheet)": "cards-back"}


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Barcode sheets")
        self.resizable(False, False)
        f = ttk.Frame(self, padding=14)
        f.grid()
        self.sheet = tk.StringVar(value=list(SHEET_NAMES)[0])
        self.prefix, self.first, self.last, self.pad = tk.StringVar(value="T-"), tk.StringVar(value="1"), tk.StringVar(value="30"), tk.StringVar(value="0")
        self.calib = tk.BooleanVar(value=False)
        self.skip = tk.StringVar(value="0")
        self.out = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "Documents", "barcodes.pdf"))
        ttk.Label(f, text="Sheet").grid(row=0, column=0, sticky="w")
        cb = ttk.Combobox(f, textvariable=self.sheet, values=list(SHEET_NAMES), state="readonly", width=30)
        cb.grid(row=0, column=1, columnspan=3, sticky="we", pady=2)
        cb.bind("<<ComboboxSelected>>", self._defaults)
        for r, (lab, var, w) in enumerate((("Code starts with", self.prefix, 8), ("First number", self.first, 8), ("Last number", self.last, 8), ("Digits (zero fill)", self.pad, 4)), 1):
            ttk.Label(f, text=lab).grid(row=r, column=0, sticky="w")
            ttk.Entry(f, textvariable=var, width=w).grid(row=r, column=1, sticky="w", pady=2)
        ttk.Label(f, text="Or paste codes, one per line (replaces the range)").grid(row=5, column=0, columnspan=4, sticky="w", pady=(8, 0))
        self.paste = tk.Text(f, width=44, height=5)
        self.paste.grid(row=6, column=0, columnspan=4, pady=2)
        ttk.Label(f, text="Labels already used on the sheet").grid(row=7, column=0, columnspan=2, sticky="w")
        ttk.Entry(f, textvariable=self.skip, width=4).grid(row=7, column=2, sticky="w")
        ttk.Checkbutton(f, text="Calibration page (draws label outlines to test your paper)", variable=self.calib).grid(row=8, column=0, columnspan=4, sticky="w", pady=4)
        ttk.Label(f, text="Save as").grid(row=9, column=0, sticky="w")
        ttk.Entry(f, textvariable=self.out, width=34).grid(row=9, column=1, columnspan=2, sticky="we")
        ttk.Button(f, text="Browse", command=self._browse).grid(row=9, column=3)
        self.btn = ttk.Button(f, text="Make PDF", command=self._go)
        self.btn.grid(row=10, column=0, columnspan=4, pady=(10, 2), sticky="we")
        self.msg = ttk.Label(f, text="Print at 100% (actual size), not fit to page.", wraplength=380, foreground="#444")
        self.msg.grid(row=11, column=0, columnspan=4, sticky="w")

    def _defaults(self, _=None):
        if SHEET_NAMES[self.sheet.get()] in ("cards", "cards-back"):
            self.prefix.set("M-"); self.first.set("1"); self.last.set("8"); self.pad.set("4")
        else:
            self.prefix.set("T-"); self.first.set("1"); self.last.set("30"); self.pad.set("0")

    def _browse(self):
        p = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF", "*.pdf")], initialfile=os.path.basename(self.out.get()))
        if p:
            self.out.set(p)

    def _codes(self):
        if SHEET_NAMES[self.sheet.get()] == "cards-back":
            return [barcodes.BACK] * 8
        pasted = [l.strip() for l in self.paste.get("1.0", "end").splitlines() if l.strip()]
        if pasted:
            return pasted
        return barcodes.make_codes(self.prefix.get(), int(self.first.get()), int(self.last.get()), int(self.pad.get()))

    def _go(self):
        try:
            codes = self._codes()
            if not codes or len(codes) > 2000:
                raise ValueError("Give between 1 and 2000 codes.")
        except ValueError as e:
            messagebox.showerror("Check the numbers", str(e))
            return
        self.btn.state(["disabled"])
        self.msg.config(text=f"Making {len(codes)} codes...")
        sheet, out, cal = SHEET_NAMES[self.sheet.get()], self.out.get(), self.calib.get()
        try:
            skip = max(0, int(self.skip.get() or 0))
        except ValueError:
            skip = 0

        def work():
            try:
                pages, problems = barcodes.run(sheet, codes, out, cal, True, skip)
                text = f"{len(codes)} codes on {pages} page(s) saved to {out}. " + ("Not decode-checked (zxing-cpp not installed)." if problems is None
                        else ("DECODE CHECK FAILED: " + "; ".join(problems) if problems else "Every code was read back and matches."))
            except Exception as e:
                text = f"Failed: {e}"
            self.result = text
        self.result = None
        threading.Thread(target=work, daemon=True).start()
        self.after(150, self._poll)

    def _poll(self):
        if self.result is None:
            self.after(150, self._poll)
        else:
            self.msg.config(text=self.result)
            self.btn.state(["!disabled"])


if __name__ == "__main__":
    App().mainloop()
