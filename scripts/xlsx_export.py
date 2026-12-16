"""Narrows-styled Excel export of the public traffic data (no Drewry data: licence)."""
from __future__ import annotations

import datetime as dt
import re
import zipfile
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

INK, STONE, CARD, RULE, RED, BLUE = "16233A", "F1ECE3", "FAF8F4", "DCD5C8", "C62828", "1F4E8C"
COLS = ["suez", "bab_el_mandeb", "hormuz", "cape", "malacca", "gibraltar"]
NAMES = {"en": {"suez": "Suez", "bab_el_mandeb": "Bab el-Mandeb", "hormuz": "Hormuz", "cape": "Cape of Good Hope", "malacca": "Malacca", "gibraltar": "Gibraltar"},
         "fr": {"suez": "Suez", "bab_el_mandeb": "Bab el-Mandeb", "hormuz": "Ormuz", "cape": "Cap de Bonne-Espérance", "malacca": "Malacca", "gibraltar": "Gibraltar"}}


def export(rows: list[dict], path: Path, lang: str) -> tuple[str, str]:
    L = (lambda en, fr: fr if lang == "fr" else en)
    rows = [r for r in rows if any(r.get(c) is not None for c in COLS)]
    first, last = rows[0]["week"], rows[-1]["week"]
    wb = Workbook()
    thin = Side(style="thin", color=RULE)
    head = dict(font=Font(name="Calibri", bold=True, color=STONE, size=11), fill=PatternFill("solid", fgColor=INK),
                alignment=Alignment(horizontal="center", vertical="center", wrap_text=True))
    # read-me sheet
    ws = wb.active
    ws.title = L("Read me", "Lisez-moi")
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 90
    ws["A1"] = "Narrows"
    ws["A1"].font = Font(name="Calibri", bold=True, size=22, color=INK)
    ws["A2"] = L("Ship traffic through six maritime chokepoints", "Trafic de navires dans six passages maritimes")
    ws["A2"].font = Font(name="Calibri", size=13, color="3D5270")
    info = [
        (L("Content", "Contenu"), L("Ships per day through each chokepoint (7-day average) and gap to the same week of 2019, one row per week.",
                                     "Navires par jour dans chaque passage maritime (moyenne sur 7 jours) et écart à la même semaine de 2019, une ligne par semaine.")),
        (L("Period", "Période"), f"{first} → {last} · {len(rows)} " + L("weeks", "semaines")),
        (L("Chokepoints", "Passages maritimes"), ", ".join(NAMES[lang][c] for c in COLS)),
        (L("Week", "Semaine"), L("Each row is dated on the Thursday that ends the week.", "Chaque ligne est datée du jeudi qui termine la semaine.")),
        (L("Source", "Source"), L("IMF PortWatch, from ship AIS data. Processed by Narrows.", "IMF PortWatch, à partir des données AIS des navires. Traitement Narrows.")),
        (L("Not included", "Non inclus"), L("Freight prices: Drewry data may not be redistributed.", "Prix du fret : les données Drewry ne peuvent pas être redistribuées.")),
        (L("Generated", "Généré le"), dt.date.today().isoformat()),
        ("Site", "readingthenarrows.github.io"),
    ]
    for i, (k, v) in enumerate(info, start=4):
        ws.cell(i, 1, k).font = Font(name="Calibri", bold=True, color=INK)
        c = ws.cell(i, 2, v)
        c.font = Font(name="Calibri", color=INK)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        for col in (1, 2):
            ws.cell(i, col).border = Border(bottom=thin)
            ws.cell(i, col).fill = PatternFill("solid", fgColor=CARD)
    # data sheet
    ds = wb.create_sheet(L("Weekly traffic", "Trafic hebdo"))
    ds.sheet_view.showGridLines = False
    hdr = [L("Week ending", "Semaine au")] + [f"{NAMES[lang][c]}\n" + L("ships/day", "navires/j") for c in COLS] + \
          [f"{NAMES[lang][c]}\n" + L("vs 2019", "vs 2019") for c in COLS]
    for j, h in enumerate(hdr, start=1):
        c = ds.cell(1, j, h)
        for k, v in head.items():
            setattr(c, k, v)
        ds.column_dimensions[get_column_letter(j)].width = 13 if j > 1 else 14
    ds.row_dimensions[1].height = 34
    for i, r in enumerate(reversed(rows), start=2):
        ds.cell(i, 1, dt.date.fromisoformat(r["week"])).number_format = "yyyy-mm-dd"
        for j, c in enumerate(COLS, start=2):
            v = r.get(c)
            cell = ds.cell(i, j, None if v is None else round(v, 1))
            cell.number_format = "0.0"
        for j, c in enumerate(COLS, start=2 + len(COLS)):
            v = r.get(c + "_vs19")
            cell = ds.cell(i, j, None if v is None else round(v / 100, 3))
            cell.number_format = "+0%;-0%;0%"
            if v is not None and abs(v) >= 20:
                cell.font = Font(name="Calibri", color=RED if v < 0 else BLUE, bold=abs(v) >= 50)
        if i % 2 == 0:
            for j in range(1, len(hdr) + 1):
                ds.cell(i, j).fill = PatternFill("solid", fgColor=CARD)
    ds.freeze_panes = "B2"
    ds.auto_filter.ref = f"A1:{get_column_letter(len(hdr))}{len(rows) + 1}"
    wb.active = 1
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    _freeze(path, last)
    return first, last


def _freeze(path: Path, day: str) -> None:
    """Same data, same file: without this the save time changes the bytes, and the hourly build commits a new file each time."""
    with zipfile.ZipFile(path) as z:
        parts = [(i.filename, z.read(i)) for i in z.infolist()]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts:
            if name == "docProps/core.xml":
                data = re.sub(rb"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", f"{day[:10]}T00:00:00Z".encode(), data)
            z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
