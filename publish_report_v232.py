#!/usr/bin/env python3
"""Publish Bogura Drive-Test Report v2.32.

Starts from v2.31 and refreshes L3 parameter report + Volte Call Analysis:

- L3 sheet uses the full Summary table (Section / Parameters / Different /
  Robi only / GP only / Same) from L3 REPORT FOR BOGRA v8.
- Volte Call Analysis fills ``Suggestion to improve VoLTE CST`` with Robi vs
  Best (BL) findings and actions (replacing the placeholder).
"""
from __future__ import annotations

import io
import re
import shutil
import zipfile
from collections import Counter, OrderedDict
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from PIL import Image as PILImage

REPORT_VERSION = "2.32"
SRC = Path("output/Bogura_DriveTest_Report_v2.31.xlsx")
DEST = Path(f"output/Bogura_DriveTest_Report_v{REPORT_VERSION}.xlsx")
LATEST = Path("output/Bogura_DriveTest_Report.xlsx")
L3_SRC = Path("output/L3_REPORT_FOR_BOGRA_v8.xlsx")
TMP_SHEETS = Path("output/_l3_volte_sheets_v232.xlsx")

FLOW_IDLE = Path("output/plots/volte_call_flow_robi_vs_bl_idle.png")
FLOW_CONN = Path("output/plots/volte_call_flow_robi_vs_bl_conn.png")

SHEET_L3 = "L3 parameter report"
SHEET_VOLTE = "Volte Call Analysis"

SHEET_META = [
    {
        "name": SHEET_L3,
        "sheet_id": "17",
        "rid": "rId19",
        "part": "xl/worksheets/sheet17.xml",
        "rels": "xl/worksheets/_rels/sheet17.xml.rels",
        "drawing": None,
        "drawing_rels": None,
        "media_prefix": None,
    },
    {
        "name": SHEET_VOLTE,
        "sheet_id": "18",
        "rid": "rId20",
        "part": "xl/worksheets/sheet18.xml",
        "rels": "xl/worksheets/_rels/sheet18.xml.rels",
        "drawing": "xl/drawings/drawing18.xml",
        "drawing_rels": "xl/drawings/_rels/drawing18.xml.rels",
        "media_prefix": "volte_flow",
    },
]

NAVY = "1B4F72"
WHITE = "FFFFFF"
LIGHT = "F4F6F7"
CARD = "EAF2F8"
RED = "C0392B"
GREEN = "196F3D"
YELLOW = "F4D03F"
THIN = Border(
    left=Side(style="thin", color="D5D8DC"),
    right=Side(style="thin", color="D5D8DC"),
    top=Side(style="thin", color="D5D8DC"),
    bottom=Side(style="thin", color="D5D8DC"),
)


def _fill(color: str) -> PatternFill:
    return PatternFill("solid", fgColor=color)


def _font(size=11, bold=False, color=NAVY) -> Font:
    return Font(name="Calibri", size=size, bold=bold, color=color)


def _write(ws, r, c, value, size=11, bold=False, color=NAVY, fill=None, align="left"):
    cell = ws.cell(r, c, value)
    cell.font = _font(size, bold, color)
    cell.alignment = Alignment(horizontal=align, vertical="center", wrap_text=True)
    cell.border = THIN
    if fill:
        cell.fill = _fill(fill)
    return cell


def _section_summary_rows(src) -> list[tuple]:
    """Build Summary table matching L3_REPORT_FOR_BOGRA.md format."""
    ws = src["Comparison"]
    rows = list(ws.iter_rows(values_only=True))
    by_sec: OrderedDict[str, Counter] = OrderedDict()
    for r in rows[1:]:
        if not r or not r[0]:
            continue
        sec = str(r[0])
        status = str(r[5] or "").strip()
        by_sec.setdefault(sec, Counter())
        by_sec[sec]["Parameters"] += 1
        if status == "Different":
            by_sec[sec]["Different"] += 1
        elif status == "Robi only":
            by_sec[sec]["Robi only"] += 1
        elif status == "GP only":
            by_sec[sec]["GP only"] += 1
        elif status.startswith("Same"):
            by_sec[sec]["Same"] += 1
    out = [("Section", "Parameters", "Different", "Robi only", "GP only", "Same")]
    totals = Counter()
    for sec, c in by_sec.items():
        row = (
            sec,
            c["Parameters"],
            c["Different"],
            c["Robi only"],
            c["GP only"],
            c["Same"],
        )
        out.append(row)
        for k in ("Parameters", "Different", "Robi only", "GP only", "Same"):
            totals[k] += c[k]
    out.append(
        (
            "Total",
            totals["Parameters"],
            totals["Different"],
            totals["Robi only"],
            totals["GP only"],
            totals["Same"],
        )
    )
    return out


def _copy_table(ws_out, start_row: int, src_ws, *, title: str | None = None) -> int:
    row = start_row
    last_col = max(int(src_ws.max_column or 1), 1)
    if title:
        ws_out.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last_col)
        _write(ws_out, row, 1, title, size=12, bold=True, color=WHITE, fill=NAVY)
        for c in range(1, last_col + 1):
            ws_out.cell(row, c).fill = _fill(NAVY)
            ws_out.cell(row, c).font = _font(12, True, WHITE)
        ws_out.row_dimensions[row].height = 24
        row += 1

    for r_idx, src_row in enumerate(src_ws.iter_rows(values_only=True), start=1):
        is_hdr = r_idx == 1
        for c_idx, val in enumerate(src_row, start=1):
            text = "" if val is None else str(val)
            if is_hdr:
                _write(
                    ws_out, row, c_idx, text, size=10, bold=True, color=WHITE, fill=NAVY, align="center"
                )
            else:
                fill = LIGHT if (r_idx % 2 == 0) else CARD
                status = str(src_row[5]) if len(src_row) > 5 and src_row[5] is not None else ""
                color = NAVY
                if status == "Different":
                    color = RED
                elif "only" in status.lower():
                    color = GREEN
                _write(ws_out, row, c_idx, text, size=9, color=color, fill=fill)
        longest = max((len(str(v)) for v in src_row if v is not None), default=20)
        lines = max(1, max((str(v).count("\n") + 1 for v in src_row if v is not None), default=1))
        ws_out.row_dimensions[row].height = min(120, max(18, lines * 14, (1 + longest // 60) * 12))
        row += 1
    return row + 1


def _embed_flow(ws, row: int, path: Path, *, title: str, disp_w: int = 980) -> int:
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=11)
    _write(ws, row, 1, title, size=12, bold=True, color=WHITE, fill=NAVY)
    for c in range(1, 12):
        ws.cell(row, c).fill = _fill(NAVY)
        ws.cell(row, c).font = _font(12, True, WHITE)
    ws.row_dimensions[row].height = 24
    row += 1
    if not path.exists():
        _write(ws, row, 1, f"(missing chart: {path})", size=10, color=RED)
        return row + 2
    with PILImage.open(path) as im:
        native_w, native_h = im.size
    disp_h = max(280, int(round(native_h * (disp_w / max(1, native_w)))))
    img = XLImage(str(path))
    img.width = disp_w
    img.height = disp_h
    ws.add_image(img, f"A{row}")
    ws.row_dimensions[row].height = 20
    need = max(22, int(round(disp_h / 14.0)) + 2)
    for _ in range(need):
        row += 1
        ws.row_dimensions[row].height = 14
    return row + 1


def build_l3_volte_workbook() -> Path:
    if not L3_SRC.exists():
        raise SystemExit(f"Missing {L3_SRC} — checkout from cursor/l3-report-bogra-0f09")
    if not FLOW_IDLE.exists() or not FLOW_CONN.exists():
        raise SystemExit(
            f"Missing call-flow PNGs ({FLOW_IDLE.name}, {FLOW_CONN.name}). "
            "Generate Robi-vs-BL ladders first."
        )

    src = load_workbook(L3_SRC, data_only=True)
    wb = Workbook()

    ws = wb.active
    ws.title = SHEET_L3
    ws.sheet_view.showGridLines = False
    for col, width in enumerate([16, 28, 28, 42, 42, 16, 12, 12, 36], start=1):
        ws.column_dimensions[get_column_letter(col)].width = width

    _write(
        ws,
        1,
        1,
        f"L3 parameter report — Bogura Robi vs GP (L3 REPORT FOR BOGRA v8) — Report v{REPORT_VERSION}",
        size=14,
        bold=True,
        color=WHITE,
        fill=NAVY,
    )
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=9)
    for c in range(1, 10):
        ws.cell(1, c).fill = _fill(NAVY)
        ws.cell(1, c).font = _font(14, True, WHITE)
    ws.row_dimensions[1].height = 28

    summary = (
        "Source: Layer 3_Active Mode_Data_Robi_v1.7z (decoded LTE-RRC / NAS / SIP).\n"
        "Scope: 247 network-configured L3 parameters. 63 rows differ on dominant value "
        "(46 both present but different, 14 Robi only, 3 GP only).\n"
        "• Idle mode is the main policy gap (s-NonIntraSearch 54 vs 10 dB; t300 1000 vs 200 ms).\n"
        "• Connected A3 matches; Event A4 differs (Robi dominant −124 dBm sparse vs GP −116 dBm continuous).\n"
        "• Frame: both TDD sa2; special subframe ssp7 (Robi) vs ssp5 (GP).\n"
        "• Summary table below matches L3 REPORT FOR BOGRA v8 section counts."
    )
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=9)
    _write(ws, 2, 1, summary, size=10, color=WHITE, fill=NAVY)
    for c in range(1, 10):
        ws.cell(2, c).fill = _fill(NAVY)
    ws.row_dimensions[2].height = 90

    row = 4
    section_rows = _section_summary_rows(src)
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
    _write(
        ws,
        row,
        1,
        "Summary — Robi vs GP L3 parameters (dominant values)",
        size=12,
        bold=True,
        color=WHITE,
        fill=NAVY,
    )
    for c in range(1, 7):
        ws.cell(row, c).fill = _fill(NAVY)
    row += 1
    for i, vals in enumerate(section_rows):
        is_total = i == len(section_rows) - 1 and vals[0] == "Total"
        for c, v in enumerate(vals, 1):
            if i == 0:
                _write(ws, row, c, v, size=10, bold=True, color="1F4E79", fill=YELLOW, align="center")
            elif is_total:
                _write(ws, row, c, v, size=10, bold=True, fill=CARD, align="center" if c > 1 else "left")
            else:
                # Highlight sections with differences
                color = NAVY
                if c in (3, 4, 5) and isinstance(v, int) and v > 0:
                    color = RED
                _write(
                    ws,
                    row,
                    c,
                    v,
                    size=10,
                    bold=(c == 1 and isinstance(vals[2], int) and vals[2] >= 10),
                    color=color,
                    fill=LIGHT if i % 2 == 0 else CARD,
                    align="center" if c > 1 else "left",
                )
        ws.row_dimensions[row].height = 20
        row += 1
    row += 1

    row = _copy_table(ws, row, src["Differences"], title="All Differences (Robi vs GP dominant)")
    if "Diff Idle mode" in src.sheetnames:
        row = _copy_table(ws, row, src["Diff Idle mode"], title="Idle mode differences")
    if "Diff Mobility" in src.sheetnames:
        row = _copy_table(ws, row, src["Diff Mobility"], title="Mobility differences (incl. Event A4)")
    if "Diff Frame structure" in src.sheetnames:
        _copy_table(ws, row, src["Diff Frame structure"], title="Frame structure differences")

    ws2 = wb.create_sheet(SHEET_VOLTE)
    ws2.sheet_view.showGridLines = False
    for col, width in enumerate([36, 22, 22, 22, 22, 18, 14, 14, 14, 14, 18], start=1):
        ws2.column_dimensions[get_column_letter(col)].width = width

    _write(
        ws2,
        1,
        1,
        f"Volte Call Analysis — Robi vs Best (Banglalink) call flow — Report v{REPORT_VERSION}",
        size=14,
        bold=True,
        color=WHITE,
        fill=NAVY,
    )
    ws2.merge_cells(start_row=1, start_column=1, end_row=1, end_column=11)
    for c in range(1, 12):
        ws2.cell(1, c).fill = _fill(NAVY)
        ws2.cell(1, c).font = _font(14, True, WHITE)
    ws2.row_dimensions[1].height = 28

    note = (
        "Target: Robi vs Best. For VoLTE call setup, Best = Banglalink (BL).\n"
        "• Call setup time (INVITE → 180 Ringing): Robi 2.87 s | GP 2.46 s | BL 0.84 s (median path).\n"
        "• Strongest apple-to-apple: connected UE-B — Robi CST 3.05 s vs BL 0.76 s (+2.29 s). "
        "Idle UE-B — Robi 2.49 s vs BL 2.29 s.\n"
        "• Main Robi gaps vs BL: (1) INVITE reach UE-B / paging wait, (2) late UE-A QCI-1 bearer → slow 183 return.\n"
        "• Charts below are the web ladder (L3_VOLTE_CALL_FLOW_v16) filtered to Robi | BL. "
        "Interactive HTML: output/L3_VOLTE_CALL_FLOW_Robi_vs_BL.html.\n"
        "• Drop/Fail RCA for individual sessions is on sheet Call Drop_Fail RCA."
    )
    ws2.merge_cells(start_row=2, start_column=1, end_row=2, end_column=11)
    _write(ws2, 2, 1, note, size=10, color=WHITE, fill=NAVY)
    for c in range(1, 12):
        ws2.cell(2, c).fill = _fill(NAVY)
    ws2.row_dimensions[2].height = 108

    # Robi vs Best scorecard
    row = 4
    ws2.merge_cells(start_row=row, start_column=1, end_row=row, end_column=5)
    _write(ws2, row, 1, "Robi vs Best (BL) — VoLTE CST scorecard", size=12, bold=True, color=WHITE, fill=NAVY)
    for c in range(1, 6):
        ws2.cell(row, c).fill = _fill(NAVY)
    row += 1
    scorecard = [
        ("Scenario", "Robi", "Best (BL)", "Robi − BL", "Verdict"),
        ("UE-B idle, paged (strongest avail.)", "2.49 s", "2.29 s", "+0.19 s", "BL slightly ahead"),
        ("UE-B connected, not paged", "3.05 s", "0.76 s", "+2.29 s", "BL best — large gap"),
        ("Median CST (all on-net VoLTE)", "2.87 s", "0.84 s", "+2.03 s", "BL best"),
        ("Gap 1: INVITE → UE-B (connected)", "2.02 s", "0.34 s", "+1.68 s", "IMS/core before page"),
        ("Gap 2: 183 return / late QCI-1 A", "0.72 s", "0.09 s", "+0.62 s", "Bearer starts late on Robi"),
    ]
    for i, vals in enumerate(scorecard):
        for c, v in enumerate(vals, 1):
            if i == 0:
                _write(ws2, row, c, v, size=10, bold=True, color=WHITE, fill=NAVY, align="center")
            else:
                color = RED if c == 4 and str(v).startswith("+") else (GREEN if c == 3 else NAVY)
                _write(ws2, row, c, v, size=10, color=color, fill=LIGHT if i % 2 == 0 else CARD)
        ws2.row_dimensions[row].height = 22
        row += 1
    row += 1

    row = _embed_flow(
        ws2,
        row,
        FLOW_IDLE,
        title="Call flow chart (web ladder) — UE-B idle, paged | Robi vs Best (BL)",
    )
    row = _embed_flow(
        ws2,
        row,
        FLOW_CONN,
        title="Call flow chart (web ladder) — UE-B connected, not paged | Robi vs Best (BL)",
    )

    # Suggestion block right after ladders (replaces placeholder text)
    ws2.merge_cells(start_row=row, start_column=1, end_row=row, end_column=11)
    _write(
        ws2,
        row,
        1,
        "Suggestion to improve VoLTE CST",
        size=13,
        bold=True,
        color="1F4E79",
        fill=YELLOW,
    )
    for c in range(1, 12):
        ws2.cell(row, c).fill = _fill(YELLOW)
        ws2.cell(row, c).font = _font(13, True, "1F4E79")
    ws2.row_dimensions[row].height = 26
    row += 2

    findings = [
        (
            "Findings (Robi vs Best = Banglalink)",
            [
                "Median CST (INVITE → 180 Ringing): Robi 2.87 s | GP 2.46 s | BL 0.84 s → Robi is +2.03 s vs Best.",
                "Connected UE-B apple-to-apple: Robi CST 3.05 s vs BL 0.76 s (+2.29 s). Idle UE-B: Robi 2.49 s vs BL 2.29 s.",
                "Gap 1 — INVITE reach UE-B (connected): Robi 2.02 s vs BL 0.34 s (+1.68 s). Wait is in IMS/core before the page, not radio.",
                "Gap 2 — late UE-A QCI-1 bearer / slow 183 return: Robi caller QCI-1 median 2.41 s vs BL 0.09 s. "
                "183 return after B’s 183 is ~0.67–0.72 s on Robi vs ~0.09 s on BL.",
                "Segment that dominates median path: 100 Trying → caller voice bearer = Robi 2.34 s vs BL 0.05 s (+2.29 s).",
                "Air after page is already fast (~0.08–0.20 s). 183→180 (~0.3 s) and answer delay (~1.8 s) match across operators — not the CST gap.",
            ],
        ),
        (
            "Suggestions (priority order)",
            [
                "1) Originating dedicated bearer (highest impact): bring caller QCI-1 under ~200 ms. "
                "UE is already RRC-connected before INVITE — check Rx/Gx path P-CSCF → PCRF → PGW → create-bearer to calling UE. "
                "Match BL pattern: start A bearer right after INVITE (~0.08–0.20 s), not after B’s 183.",
                "2) Terminating INVITE / paging: shorten INVITE → paging for idle called UE (Robi page ~1.76 s). "
                "Fixing only the caller bearer leaves this wait and setup would look like GP (~2.5 s), not BL (~0.8 s).",
                "3) Keep BL as the VoLTE Best benchmark for Bogura: connected CST 0.76 s and early A-bearer are the target shape on the ladder charts above.",
                "4) Do not tune ringing or answer delay for this CST gap — those steps already match Robi/GP/BL. Setup success is already high (Robi 23/24 alerted).",
            ],
        ),
    ]
    for title, bullets in findings:
        ws2.merge_cells(start_row=row, start_column=1, end_row=row, end_column=11)
        _write(ws2, row, 1, title, size=11, bold=True, color=WHITE, fill=NAVY)
        for c in range(1, 12):
            ws2.cell(row, c).fill = _fill(NAVY)
        ws2.row_dimensions[row].height = 22
        row += 1
        for b in bullets:
            ws2.merge_cells(start_row=row, start_column=1, end_row=row, end_column=11)
            _write(ws2, row, 1, b, size=10, color=NAVY, fill=CARD)
            for c in range(1, 12):
                ws2.cell(row, c).fill = _fill(CARD)
            ws2.row_dimensions[row].height = max(36, 14 * (1 + len(b) // 110))
            row += 1
        row += 1

    if "CST segments" in src.sheetnames:
        row = _copy_table(ws2, row, src["CST segments"], title="CST segments (median path)")
    if "VoLTE CST" in src.sheetnames:
        row = _copy_table(ws2, row, src["VoLTE CST"], title="VoLTE CST step timings")
    if "VoLTE actions" in src.sheetnames:
        row = _copy_table(ws2, row, src["VoLTE actions"], title="VoLTE actions / notes")
    if "VoLTE calls" in src.sheetnames:
        _copy_table(ws2, row, src["VoLTE calls"], title="VoLTE calls (Bogura L3 list)")

    TMP_SHEETS.parent.mkdir(parents=True, exist_ok=True)
    if TMP_SHEETS.exists():
        TMP_SHEETS.unlink()
    wb.save(TMP_SHEETS)
    return TMP_SHEETS


def _list_style_children(styles: str, tag: str) -> list[str]:
    m = re.search(rf"<{tag}\b[^>]*>(.*?)</{tag}>", styles, re.S)
    if not m:
        return []
    body = m.group(1)
    if tag == "fonts":
        return re.findall(r"<font\b.*?</font>|<font\b[^>]*/>", body, re.S)
    if tag == "fills":
        return re.findall(r"<fill\b.*?</fill>|<fill\b[^>]*/>", body, re.S)
    if tag == "borders":
        return re.findall(r"<border\b.*?</border>|<border\b[^>]*/>", body, re.S)
    if tag == "cellXfs":
        items = []
        i = 0
        while True:
            m = re.search(r"<xf\b", body[i:])
            if not m:
                break
            start = i + m.start()
            end_sc = re.match(r"<xf\b[^>]*/>", body[start:])
            if end_sc:
                items.append(body[start : start + end_sc.end()])
                i = start + end_sc.end()
                continue
            end = body.find("</xf>", start)
            if end < 0:
                break
            items.append(body[start : end + len("</xf>")])
            i = end + len("</xf>")
        return items
    return []


def _merge_styles_once(dest_styles: str, temp_styles: str) -> tuple[str, int]:
    dest_fonts = _list_style_children(dest_styles, "fonts")
    dest_fills = _list_style_children(dest_styles, "fills")
    dest_borders = _list_style_children(dest_styles, "borders")
    dest_xfs = _list_style_children(dest_styles, "cellXfs")
    temp_fonts = _list_style_children(temp_styles, "fonts")
    temp_fills = _list_style_children(temp_styles, "fills")
    temp_borders = _list_style_children(temp_styles, "borders")
    temp_xfs = _list_style_children(temp_styles, "cellXfs")
    font_off, fill_off, border_off, xf_off = (
        len(dest_fonts),
        len(dest_fills),
        len(dest_borders),
        len(dest_xfs),
    )

    def remap_xf(xf: str) -> str:
        def sub_id(attr: str, off: int, text: str) -> str:
            return re.sub(
                rf'{attr}="(\d+)"',
                lambda m: f'{attr}="{int(m.group(1)) + off}"',
                text,
                count=1,
            )

        out = sub_id("fontId", font_off, xf)
        out = sub_id("fillId", fill_off, out)
        out = sub_id("borderId", border_off, out)
        if re.search(r"<xf\b[^>]*/>\s*$", out.strip()):
            out = re.sub(r"\s*/>\s*$", ">", out.strip(), count=1) + "</xf>"
        if "<alignment " not in out:
            out = out.replace(
                "</xf>",
                '<alignment wrapText="1" horizontal="left" vertical="center"/></xf>',
                1,
            )
            if "applyAlignment=" not in out:
                out = out.replace("<xf ", '<xf applyAlignment="1" ', 1)
        else:
            out = re.sub(r'wrapText="[^"]*"', 'wrapText="1"', out)
            if 'wrapText="' not in out:
                out = out.replace("<alignment ", '<alignment wrapText="1" ', 1)
            if 'vertical="' in out:
                out = re.sub(r'vertical="[^"]*"', 'vertical="center"', out)
            else:
                out = out.replace("<alignment ", '<alignment vertical="center" ', 1)
            if 'horizontal="' in out:
                out = re.sub(r'horizontal="[^"]*"', 'horizontal="left"', out)
            else:
                out = out.replace("<alignment ", '<alignment horizontal="left" ', 1)
        if not out.rstrip().endswith("</xf>"):
            out = out.rstrip() + "</xf>"
        return out

    def replace_section(xml: str, tag: str, items: list[str]) -> str:
        return re.sub(
            rf"<{tag}\b[^>]*>.*?</{tag}>",
            f'<{tag} count="{len(items)}">' + "".join(items) + f"</{tag}>",
            xml,
            count=1,
            flags=re.S,
        )

    merged = dest_styles
    merged = replace_section(merged, "fonts", dest_fonts + temp_fonts)
    merged = replace_section(merged, "fills", dest_fills + temp_fills)
    merged = replace_section(merged, "borders", dest_borders + temp_borders)
    merged = replace_section(merged, "cellXfs", dest_xfs + [remap_xf(xf) for xf in temp_xfs])
    return merged, xf_off


def _shared_strings(parts: dict[str, bytes]) -> list[str]:
    raw = parts.get("xl/sharedStrings.xml")
    if not raw:
        return []
    text = raw.decode("utf-8")
    out = []
    for si in re.finditer(r"<si>(.*?)</si>", text, re.S):
        parts_t = re.findall(r"<t[^>]*>(.*?)</t>", si.group(1), re.S)
        if parts_t:
            out.append(
                "".join(
                    t.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&").replace("&quot;", '"')
                    for t in parts_t
                )
            )
        else:
            out.append("")
    return out


def _inline_shared_strings(sheet_xml: str, strings: list[str]) -> str:
    def repl(m: re.Match) -> str:
        idx = int(m.group(1))
        text = strings[idx] if 0 <= idx < len(strings) else ""
        esc = (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
        )
        open_tag = re.sub(r'\st="s"', "", m.group(0).split(">", 1)[0]) + ">"
        space = ' xml:space="preserve"' if ("\n" in text or text[:1] == " " or text[-1:] == " ") else ""
        return f'{open_tag[:-1]} t="inlineStr"><is><t{space}>{esc}</t></is></c>'

    return re.sub(r'<c\b[^>]*\st="s"[^>]*>\s*<v>(\d+)</v>\s*</c>', repl, sheet_xml)


def _temp_sheet_target(temp_wb: str, temp_rels: str, sheet_name: str) -> str:
    m = re.search(
        rf'name="{re.escape(sheet_name)}"[^>]*r:id="(rId\d+)"|'
        rf'r:id="(rId\d+)"[^>]*name="{re.escape(sheet_name)}"',
        temp_wb,
    )
    if not m:
        raise SystemExit(f"Missing sheet {sheet_name} in temp workbook")
    rid = m.group(1) or m.group(2)
    tm = re.search(rf'Id="{rid}"[^>]*Target="([^"]+)"|Target="([^"]+)"[^>]*Id="{rid}"', temp_rels)
    if not tm:
        raise SystemExit(f"Missing rel for {sheet_name}")
    raw = tm.group(1) or tm.group(2)
    if raw.startswith("/"):
        return raw.lstrip("/")
    if raw.startswith("worksheets/"):
        return "xl/" + raw
    return raw if raw.startswith("xl/") else "xl/" + raw


def _norm_zip_path(base: str, target: str) -> str:
    if target.startswith("/"):
        return target.lstrip("/")
    bits: list[str] = []
    for p in str(Path(base).parent / target).replace("\\", "/").split("/"):
        if p == "..":
            if bits:
                bits.pop()
        elif p != ".":
            bits.append(p)
    return "/".join(bits)


def _remap_drawing_media(
    drawing_xml: str,
    drawing_rels: str,
    media_files: dict[str, bytes],
    name_prefix: str,
) -> tuple[str, str, dict[str, bytes]]:
    new_media: dict[str, bytes] = {}
    mapping: dict[str, str] = {}
    for i, (old_target, data) in enumerate(media_files.items(), start=1):
        # Prefer JPEG (.jpg) for size — Content_Types already maps jpg → image/jpeg
        try:
            im = PILImage.open(io.BytesIO(data)).convert("RGB")
            buf = io.BytesIO()
            im.save(buf, "JPEG", quality=78, optimize=True)
            data = buf.getvalue()
            ext = ".jpg"
        except Exception:
            ext = Path(old_target).suffix or ".png"
        new_name = f"xl/media/{name_prefix}_{i:02d}{ext}"
        new_media[new_name] = data
        mapping[old_target] = f"/{new_name}"
        mapping[old_target.lstrip("/")] = f"/{new_name}"

    def retarget(target: str) -> str:
        t = target
        if t.startswith("/"):
            key = t.lstrip("/")
            return mapping.get(key, mapping.get(t, t))
        norm = str(Path("xl/drawings") / t).replace("\\", "/")
        parts = []
        for p in norm.split("/"):
            if p == "..":
                if parts:
                    parts.pop()
            elif p != ".":
                parts.append(p)
        key = "/".join(parts)
        return mapping.get(key, mapping.get(t, f"/{key}" if key.startswith("xl/") else t))

    rels = re.sub(r'Target="([^"]+)"', lambda m: f'Target="{retarget(m.group(1))}"', drawing_rels)
    return drawing_xml, rels, new_media


def graft_data_sheets(dest: Path, sheet_xlsx: Path) -> None:
    with zipfile.ZipFile(dest) as zf:
        names = list(zf.namelist())
        parts = {n: zf.read(n) for n in names}

    with zipfile.ZipFile(sheet_xlsx) as zf:
        sheet_parts = {n: zf.read(n) for n in zf.namelist()}

    temp_wb = sheet_parts["xl/workbook.xml"].decode("utf-8")
    temp_rels = sheet_parts["xl/_rels/workbook.xml.rels"].decode("utf-8")
    strings = _shared_strings(sheet_parts)
    dest_styles = parts["xl/styles.xml"].decode("utf-8")
    temp_styles = sheet_parts["xl/styles.xml"].decode("utf-8")
    merged_styles, xf_off = _merge_styles_once(dest_styles, temp_styles)

    workbook = parts["xl/workbook.xml"].decode("utf-8")
    wrels = parts["xl/_rels/workbook.xml.rels"].decode("utf-8")
    content = parts["[Content_Types].xml"].decode("utf-8")

    for meta in SHEET_META:
        sheet_target = _temp_sheet_target(temp_wb, temp_rels, meta["name"])
        sheet_xml = sheet_parts[sheet_target].decode("utf-8")
        if strings:
            sheet_xml = _inline_shared_strings(sheet_xml, strings)
        sheet_xml = re.sub(
            r'<c\b([^>]*?)\s*t="inlineStr"([^>]*)>\s*</c>',
            r"<c\1\2/>",
            sheet_xml,
        )
        sheet_xml = re.sub(r'\bs="(\d+)"', lambda mm: f's="{int(mm.group(1)) + xf_off}"', sheet_xml)

        new_media: dict[str, bytes] = {}
        if meta["drawing"]:
            sheet_rels_path = str(
                Path(sheet_target).parent / "_rels" / (Path(sheet_target).name + ".rels")
            ).replace("\\", "/")
            drawing_xml = ""
            drawing_rels = ""
            media_files: dict[str, bytes] = {}
            if sheet_rels_path in sheet_parts:
                srels = sheet_parts[sheet_rels_path].decode("utf-8")
                dm = re.search(r'Target="([^"]*drawing[^"]*)"', srels)
                if dm:
                    dpath = _norm_zip_path(sheet_target, dm.group(1))
                    drawing_xml = sheet_parts[dpath].decode("utf-8")
                    drels_path = str(
                        Path(dpath).parent / "_rels" / (Path(dpath).name + ".rels")
                    ).replace("\\", "/")
                    if drels_path in sheet_parts:
                        drawing_rels = sheet_parts[drels_path].decode("utf-8")
                        for tm in re.finditer(r'Target="([^"]+)"', drawing_rels):
                            mpath = _norm_zip_path(dpath, tm.group(1))
                            if mpath in sheet_parts:
                                media_files[mpath] = sheet_parts[mpath]

            if drawing_xml and "xmlns:a=" not in drawing_xml:
                drawing_xml = drawing_xml.replace(
                    "<xdr:wsDr",
                    '<xdr:wsDr xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
                    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" ',
                    1,
                )
            if drawing_xml and drawing_rels and media_files:
                drawing_xml, drawing_rels, new_media = _remap_drawing_media(
                    drawing_xml, drawing_rels, media_files, meta["media_prefix"]
                )
                sheet_xml = re.sub(r"<drawing\b[^>]*?/>", "", sheet_xml)
                sheet_xml = re.sub(r"<drawing\b[^>]*>.*?</drawing>", "", sheet_xml, flags=re.S)
                if "xmlns:r=" not in sheet_xml.split(">", 1)[0]:
                    sheet_xml = sheet_xml.replace(
                        "<worksheet ",
                        '<worksheet xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" ',
                        1,
                    )
                if "</worksheet>" in sheet_xml:
                    sheet_xml = sheet_xml.replace(
                        "</worksheet>",
                        '<drawing r:id="rId1"/></worksheet>',
                        1,
                    )
                parts[meta["rels"]] = (
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing" '
                    f'Target="/{meta["drawing"]}" Id="rId1" /></Relationships>'
                ).encode("utf-8")
                if not drawing_xml.strip().startswith("<?xml"):
                    drawing_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + drawing_xml
                parts[meta["drawing"]] = drawing_xml.encode("utf-8")
                if not drawing_rels.strip().startswith("<?xml"):
                    drawing_rels = (
                        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + drawing_rels
                    )
                parts[meta["drawing_rels"]] = drawing_rels.encode("utf-8")
                for media_name, data in new_media.items():
                    parts[media_name] = data
                if f'/{meta["drawing"]}' not in content:
                    content = content.replace(
                        "</Types>",
                        f'<Override PartName="/{meta["drawing"]}" '
                        'ContentType="application/vnd.openxmlformats-officedocument.drawing+xml" />'
                        "</Types>",
                        1,
                    )
                for extra in [meta["rels"], meta["drawing"], meta["drawing_rels"], *new_media.keys()]:
                    if extra not in names:
                        names.append(extra)

        parts[meta["part"]] = sheet_xml.encode("utf-8")

        if f'name="{meta["name"]}"' not in workbook:
            workbook = workbook.replace(
                '<sheet name="_ChartData"',
                f'<sheet name="{meta["name"]}" sheetId="{meta["sheet_id"]}" state="visible" '
                f'r:id="{meta["rid"]}" />'
                '<sheet name="_ChartData"',
                1,
            )
        if f'Id="{meta["rid"]}"' not in wrels:
            wrels = wrels.replace(
                "</Relationships>",
                '<Relationship Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
                f'Target="/{meta["part"]}" Id="{meta["rid"]}" /></Relationships>',
                1,
            )
        if f'/{meta["part"]}' not in content:
            content = content.replace(
                "</Types>",
                f'<Override PartName="/{meta["part"]}" '
                'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml" />'
                "</Types>",
                1,
            )
        if meta["part"] not in names:
            names.append(meta["part"])

    parts["xl/styles.xml"] = merged_styles.encode("utf-8")
    parts["xl/workbook.xml"] = workbook.encode("utf-8")
    parts["xl/_rels/workbook.xml.rels"] = wrels.encode("utf-8")
    parts["[Content_Types].xml"] = content.encode("utf-8")

    tmp = dest.with_suffix(".xlsx.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        written = set()
        for name in names:
            if name in parts:
                zf.writestr(name, parts[name])
                written.add(name)
        for name, data in parts.items():
            if name not in written:
                zf.writestr(name, data)
    tmp.replace(dest)


def publish() -> Path:
    if not SRC.exists():
        raise SystemExit(f"Missing {SRC}")
    print(f"Building {SHEET_L3} + {SHEET_VOLTE} (with Robi-vs-BL call-flow charts)", flush=True)
    sheet_xlsx = build_l3_volte_workbook()
    print(f"Copy {SRC} -> {DEST}", flush=True)
    shutil.copy2(SRC, DEST)
    print("Grafting refreshed L3 + Volte Call Analysis sheets (with drawings)", flush=True)
    graft_data_sheets(DEST, sheet_xlsx)
    shutil.copy2(DEST, LATEST)
    print(f"Wrote {DEST} ({DEST.stat().st_size / 1e6:.1f} MB)", flush=True)
    return DEST


if __name__ == "__main__":
    publish()
