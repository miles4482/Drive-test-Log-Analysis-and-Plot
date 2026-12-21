#!/usr/bin/env python3
"""Publish Excel v2.51 with CSFB Call Analysis and CSFB CST Analysis.

Starts from v2.50 and grafts two sheets after VoLTE CST ANALYSIS.
Earlier sheets stay byte for byte.
"""

from __future__ import annotations

import io
import json
import re
import shutil
import zipfile
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from PIL import Image as PILImage

import build_csfb_rca as csfb
import publish_cst_analysis as cst
from publish_report_v241 import (
    _inline_shared_strings,
    _merge_rca_styles,
    _remap_drawing_media,
    _shared_strings,
)

ROOT = Path(__file__).resolve().parent
BASE = ROOT / "output" / "Bogura_DriveTest_Report_v2.50.xlsx"
DEST = ROOT / "output" / "Bogura_DriveTest_Report_v2.51.xlsx"
LATEST = ROOT / "output" / "Bogura_DriveTest_Report.xlsx"
FINDINGS = ROOT / "output" / "csfb_rca" / "findings.json"
TMP_CALL = ROOT / "output" / "_csfb_call_sheet.xlsx"
TMP_CST = ROOT / "output" / "_csfb_cst_sheet.xlsx"
JPEG_DIR = ROOT / "output" / "csfb_rca" / "jpeg"

NAVY = "1F4E79"
WHITE = "FFFFFF"
INK = "1A1A1A"
LIGHT = "F7F9FB"
CARD = "E8EEF4"
YELLOW = "FFF4CC"
SLOW = "FDEDEC"
OK = "E7F6EC"
AMBER = "FEF3E2"
RED = "C0392B"
GREEN = "1E8449"
LAST_COL = 13

THIN = Border(
    left=Side(style="thin", color="D0D7E2"),
    right=Side(style="thin", color="D0D7E2"),
    top=Side(style="thin", color="D0D7E2"),
    bottom=Side(style="thin", color="D0D7E2"),
)


def _fill(hex_color: str) -> PatternFill:
    return PatternFill("solid", fgColor=hex_color)


def _font(size: int, bold: bool = False, color: str = INK) -> Font:
    return Font(name="Calibri", size=size, bold=bold, color=color)


def _write(ws, row, col, value, *, size=11, bold=False, color=INK, fill=None, align="left") -> None:
    cell = ws.cell(row, col, value)
    cell.font = _font(size, bold, color)
    cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal=align)
    if fill:
        cell.fill = _fill(fill)
    cell.border = THIN


def _banner(ws, row: int, text: str, last_col: int, size: int = 14) -> None:
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last_col)
    for col in range(1, last_col + 1):
        cell = ws.cell(row, col)
        cell.fill = _fill(NAVY)
        cell.font = _font(size, True, WHITE)
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    ws.cell(row, 1, text)
    ws.row_dimensions[row].height = 26


def _jpeg(src: Path, dest: Path, width: int = 1100) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    im = PILImage.open(src).convert("RGB")
    if im.width > width:
        height = max(1, int(im.height * width / im.width))
        im = im.resize((width, height), PILImage.Resampling.LANCZOS)
    im.save(dest, "JPEG", quality=72, optimize=True)
    return dest


def _place(ws, path: Path, row: int, display_w: int = 980) -> int:
    with PILImage.open(path) as im:
        width, height = im.size
    disp_h = max(160, int(height * display_w / max(1, width)))
    img = XLImage(str(path))
    img.width = display_w
    img.height = disp_h
    ws.add_image(img, f"A{row}")
    need = max(12, int(disp_h / 14) + 2)
    for offset in range(need):
        ws.row_dimensions[row + offset].height = 14
    return row + need


def _fmt(value) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "—"
    return f"{float(value):.3f} s"


def _best_operator(summary: list[dict]) -> dict:
    usable = [row for row in summary if row["median"] is not None]
    return min(usable, key=lambda row: (row["median"], -row["n"]))


def build_call_sheet(summary: list[dict], calls_all: pd.DataFrame, slow: list[dict]) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "CSFB Call Analysis"
    last = 11
    for col, width in enumerate([36, 22, 22, 22, 28, 18, 16, 16, 18, 16, 22], start=1):
        ws.column_dimensions[get_column_letter(col)].width = width
    ws.sheet_view.showGridLines = False
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.tabColor = NAVY
    ws.oddHeader.left.text = "Bogura drive test  ·  CSFB Call Analysis  ·  Excel v2.51"

    best = _best_operator(summary)
    robi = next(row for row in summary if row["operator"] == "Robi")
    gp = next(row for row in summary if row["operator"] == "Grameenphone")
    bl = next(row for row in summary if row["operator"] == "Banglalink")
    gap = robi["median"] - best["median"]

    _banner(ws, 1, "CSFB Call Analysis — Robi vs Best call setup — Report v2.51", last, 14)
    note = (
        f"Target: Robi vs Best. For CSFB call setup, Best = {best['operator']}, "
        f"the operator with the lowest completed A-party CSFB median.\n"
        f"• Call setup time: Robi {_fmt(robi['median'])} | GP {_fmt(gp['median'])} | BL {_fmt(bl['median'])} (median, completed A-party CSFB).\n"
        f"• Robi completed A-party CSFB calls: {robi['n']}. Calls over 8 s: {robi['slow']}. Longest: {_fmt(robi['longest'])}.\n"
        "• Layer 3 for the Robi CSFB sessions is not in the Layer 3 files, so the SIP call-flow ladder cannot be drawn yet.\n"
        "• The CSFB setups over 8 seconds are analysed call by call on sheet CSFB CST Analysis."
    )
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=last)
    for col in range(1, last + 1):
        ws.cell(2, col).fill = _fill(NAVY)
        ws.cell(2, col).font = _font(10, False, WHITE)
        ws.cell(2, col).alignment = Alignment(wrap_text=True, vertical="center")
    ws.cell(2, 1, note)
    ws.row_dimensions[2].height = 96

    _banner(ws, 4, f"Robi vs Best ({best['operator']}) — CSFB CST scorecard", 5, 12)
    headers = ["Scenario", "Robi", f"Best ({best['operator']})", "Robi − Best", "Verdict"]
    for col, text in enumerate(headers, start=1):
        _write(ws, 5, col, text, size=10, bold=True, color=WHITE, fill=NAVY, align="center")
    rows = [
        (
            "Median CST (completed A-party CSFB)",
            _fmt(robi["median"]),
            _fmt(best["median"]),
            f"{gap:+.3f} s",
            f"{best['operator']} best" if gap > 0 else "Robi best",
        ),
        (
            "Completed A-party CSFB calls",
            str(robi["n"]),
            str(best["n"]),
            f"{robi['n'] - best['n']:+d}",
            "Sample size",
        ),
        (
            "A-party CSFB over 8 s",
            str(robi["slow"]),
            str(best["slow"]),
            f"{robi['slow'] - best['slow']:+d}",
            "Robi has more long setups" if robi["slow"] > best["slow"] else "Best has more long setups",
        ),
        (
            "Longest completed A-party CSFB",
            _fmt(robi["longest"]),
            _fmt(best["longest"]),
            f"{(robi['longest'] - best['longest']):+.3f} s",
            "Longest setup",
        ),
        (
            "Layer 3 call-flow ladder",
            "Not available",
            "Not available",
            "—",
            "CSFB Layer 3 is not in the files",
        ),
    ]
    for i, vals in enumerate(rows):
        for col, value in enumerate(vals, start=1):
            color = RED if col == 4 and str(value).startswith("+") else INK
            _write(ws, 6 + i, col, value, size=10, color=color, fill=LIGHT if i % 2 == 0 else CARD)
        ws.row_dimensions[6 + i].height = 22

    row = 12
    _banner(ws, row, "Call flow chart — CSFB Layer 3 ladder", last, 12)
    row = 13
    missing = (
        "The VoLTE Call Analysis sheet draws the SIP ladder from voice Layer 3: INVITE, paging, RRC, QCI 1 bearer, and 180 Ringing. "
        "Layer 3 for the Robi CSFB calls is not available in the Layer 3 files. "
        "The CSFB call-flow ladder will be added later, after the CSFB Layer 3 details are received. "
        "Until then, the setup time below comes from the Call Setup Time file."
    )
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last)
    for col in range(1, last + 1):
        ws.cell(row, col).fill = _fill(YELLOW)
        ws.cell(row, col).alignment = Alignment(wrap_text=True, vertical="center")
    ws.cell(row, 1, missing).font = _font(11, False, INK)
    ws.row_dimensions[row].height = 62

    row = 15
    _banner(ws, row, "Suggestion to improve CSFB CST", last, 13)
    for col in range(1, last + 1):
        ws.cell(row, col).fill = _fill(YELLOW)
        ws.cell(row, col).font = _font(13, True, NAVY)
    row = 17
    _write(ws, row, 1, "Findings (Robi vs Best)", size=12, bold=True, color=NAVY, fill=CARD)
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last)
    findings = [
        f"Median completed A-party CSFB setup: Robi {_fmt(robi['median'])} | GP {_fmt(gp['median'])} | BL {_fmt(bl['median'])}. Robi is {gap:+.3f} s vs Best ({best['operator']}).",
        f"Robi has {robi['slow']} completed A-party CSFB calls over 8 s, out of {robi['n']} completed A-party CSFB calls. Longest completed setup is {_fmt(robi['longest'])}.",
        "One further Robi A-party CSFB call, session 154618822668, ended as System Release with setup 20.375 s. That call is included on CSFB CST Analysis because its setup is over 8 s.",
        "B-party CSFB setup stays short. The long time is on the A-party CSFB setup.",
        "Layer 3 is not available for these CSFB sessions, so the wait cannot yet be split into paging, fallback, and bearer steps.",
    ]
    for text in findings:
        row += 1
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last)
        _write(ws, row, 1, text, size=10, fill=LIGHT)
        ws.row_dimensions[row].height = 32

    row += 2
    _write(ws, row, 1, "Suggestions (priority order)", size=12, bold=True, color=NAVY, fill=CARD)
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last)
    suggestions = [
        "1) Collect voice Layer 3 for the Robi CSFB sessions. The SIP ladder, paging, and fallback steps cannot be drawn from the current Layer 3 files.",
        f"2) Use {best['operator']} as the CSFB Best benchmark for Bogura. Its completed A-party CSFB median is {_fmt(best['median'])}, against Robi {_fmt(robi['median'])}.",
        "3) Review every Robi A-party CSFB setup over 8 seconds on sheet CSFB CST Analysis. Each call has the wait before the B party starts, the peer phones, and the coverage chart and map.",
        "4) Do not treat the B-party CSFB setup as the gap. B-party CSFB setup stays near 1.6 seconds.",
    ]
    for text in suggestions:
        row += 1
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last)
        _write(ws, row, 1, text, size=10, fill=LIGHT)
        ws.row_dimensions[row].height = 32

    row += 2
    _banner(ws, row, "CSFB calls (Call Setup Time list)", last, 12)
    row += 1
    headers = ["Operator", "Side", "Time", "Status", "CST (s)", "Session", "Called side", "Over 8 s"]
    for col, text in enumerate(headers, start=1):
        _write(ws, row, col, text, size=10, bold=True, color=WHITE, fill=NAVY, align="center")
    listing = calls_all[calls_all["Side"].eq("A")].sort_values(["Home Operator", "Time"])
    for _, item in listing.iterrows():
        row += 1
        over = float(item["CST (S)"]) > 8
        values = [
            item["Home Operator"],
            item["Side"],
            cst._fmt_time(item["Time"]),
            item["Status"],
            f"{float(item['CST (S)']):.3f}",
            str(item["Raw Session Id"]).split(".")[0],
            item["Call Mode B Side"],
            "Yes" if over else "No",
        ]
        fill = SLOW if item["Home Operator"] == "Robi" and over else LIGHT
        for col, value in enumerate(values, start=1):
            _write(ws, row, col, value, size=9, fill=fill)
    row += 2
    foot = (
        "A-party CSFB rows stored as both LTE and GSM are counted once. "
        "Call Mode CSFB is the filter. A call that starts on VoLTE and moves to GSM is labelled SRVCC in this file, and those rows are left out."
    )
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last)
    _write(ws, row, 1, foot, size=10, fill=CARD)
    ws.row_dimensions[row].height = 36
    wb.save(TMP_CALL)


def build_cst_sheet(findings: list[dict], summary: list[dict]) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "CSFB CST Analysis"
    for i, width in enumerate([26, 18, 14, 16, 14, 16, 14, 16, 14, 18, 14, 22, 28], start=1):
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.sheet_view.showGridLines = False
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.tabColor = NAVY
    ws.freeze_panes = "A2"
    ws.oddHeader.left.text = "Bogura drive test  ·  CSFB CST Analysis  ·  Excel v2.51"
    ws.sheet_view.zoomScale = 90

    row = 1
    cst._merge_write(ws, row, 1, LAST_COL, "CSFB CST Analysis  ·  every Robi CSFB setup over 8 seconds", size=18, bold=True, color=WHITE, fill=NAVY, height=28)
    row = 2
    intro = (
        "A-party CSFB calls with setup over 8 seconds. One call is one session, side, and start time. "
        "Each call below follows the VoLTE CST Analysis layout: call flow, key evidence, A party and B party in one time order, "
        "then coverage. The red row is the A-party setup end, where the setup is more than 8 seconds. "
        "Layer 3 details are not available for these CSFB sessions. They will be added later, after the CSFB Layer 3 details are received. "
        "Coverage is the Robi serving cell within 2 km of the call."
    )
    cst._merge_write(ws, row, 1, LAST_COL, intro, size=11, fill=YELLOW, height=cst._height(intro, 160, base=48, per=16))
    row = 4
    cst._merge_write(ws, row, 1, LAST_COL, "Summary  ·  A-party completed CSFB calls", size=14, bold=True, color=WHITE, fill=NAVY, height=26)
    row = 5
    headers = ["Operator", "Completed calls", "Median (s)", "Average (s)", "Over 8 s", "Share", "Longest (s)"]
    for col, text in enumerate(headers, start=1):
        cst._write(ws, row, col, text, size=11, bold=True, color=WHITE, fill=NAVY)
    row = 6
    for item in summary:
        values = [
            item["operator"],
            f"{item['n']:,}",
            "—" if item["median"] is None else f"{item['median']:.3f}",
            "—" if item["mean"] is None else f"{item['mean']:.3f}",
            f"{item['slow']:,}",
            f"{item['share'] * 100:.1f}%",
            "—" if item["longest"] is None else f"{item['longest']:.3f}",
        ]
        fill = SLOW if item["operator"] == "Robi" else LIGHT
        for col, text in enumerate(values, start=1):
            cst._write(ws, row, col, text, size=11, bold=(col == 1), fill=fill)
        row += 1
    row += 1
    delays = [f["timing"]["a_to_b"] for f in findings if f.get("timing", {}).get("a_to_b") is not None]
    b_csts = [f["timing"]["b_cst"] for f in findings if f.get("timing", {}).get("b_cst") is not None]
    if delays:
        timing_note = (
            f"{len(delays)} of {len(findings)} calls have a paired B-party CSFB row. "
            f"Median wait from A start to B start is {sorted(delays)[len(delays)//2]:.3f} s. "
            f"Median B-party setup after it starts is {sorted(b_csts)[len(b_csts)//2]:.3f} s."
        )
    else:
        timing_note = "No paired B-party CSFB row was found for these calls."
    cst._merge_write(ws, row, 1, LAST_COL, timing_note, size=11, fill=CARD, height=cst._height(timing_note, 160, base=36, per=16))
    row += 2
    cst._merge_write(ws, row, 1, LAST_COL, f"Why the {len(findings)} Robi CSFB setups were long", size=14, bold=True, color=WHITE, fill=NAVY, height=26)
    row += 1
    for col, text in enumerate(("Cause", "Calls"), start=1):
        cst._write(ws, row, col, text, size=11, bold=True, color=WHITE, fill=NAVY)
    counts: dict[str, int] = {}
    for finding in findings:
        counts[finding["title"]] = counts.get(finding["title"], 0) + 1
    row += 1
    for title, n in counts.items():
        cst._write(ws, row, 1, title, size=11, bold=True, fill=CARD)
        cst._write(ws, row, 2, str(n), size=11, fill=LIGHT)
        row += 1
    row += 1

    for finding in findings:
        cst._merge_write(
            ws, row, 1, LAST_COL,
            f"Call {finding['order']} of {len(findings)}  ·  {finding['time']}  ·  "
            f"setup {finding['cst']:.3f} s  ·  CSFB, called side {finding['bside']}  ·  {finding['status']}  ·  {finding['title']}",
            size=13, bold=True, color=WHITE, fill=NAVY, height=26,
        )
        row += 1
        cov = finding["coverage"]
        cov_fill = SLOW if cov["klass"] in ("poor", "weak") else OK if cov["klass"] == "good" else AMBER
        pairs = [
            ("Time", finding["time"], LIGHT),
            ("Setup time", f"{finding['cst']:.3f} s", SLOW),
            ("Call mode", "CSFB", LIGHT),
            ("Status", finding["status"], SLOW if finding["status"] != "Completed" else OK),
            ("Called side", finding["bside"], LIGHT),
            ("Session", finding["session"], LIGHT),
            ("Location", f"Latitude {finding['lat']:.5f}, longitude {finding['lon']:.5f}.", LIGHT),
            ("Collection", f"{finding['collection']}. Campaign {finding['campaign']}.", LIGHT),
            ("Coverage", cov["sentence"], cov_fill),
            ("A to B wait", finding["timing"]["sentence"], SLOW),
            ("Voice Layer 3", finding["timing"]["l3"], AMBER),
        ]
        for label, value, fill in pairs:
            row = cst._label_row(ws, row, label, value, fill=fill)
        gp = finding["gp"]
        bl = finding["bl"]
        b = finding["b"]
        row = cst._label_row(
            ws, row, "Grameenphone",
            "No Grameenphone A-party CSFB call starts within 5 seconds of this dial."
            if gp is None else
            f"Grameenphone A party starts at {gp['time']}. Call mode {gp['mode']}, status {gp['status']}, "
            f"setup {gp['cst']:.3f} s, session {gp['session']}.",
            fill=AMBER if gp is None else (SLOW if gp["cst"] > 8 else OK),
        )
        row = cst._label_row(
            ws, row, "Banglalink",
            "No Banglalink A-party CSFB call starts within 5 seconds of this dial."
            if bl is None else
            f"Banglalink A party starts at {bl['time']}. Call mode {bl['mode']}, status {bl['status']}, "
            f"setup {bl['cst']:.3f} s, session {bl['session']}.",
            fill=AMBER if bl is None else (SLOW if bl["cst"] > 8 else OK),
        )
        if b is None:
            b_text = "No Robi B-party CSFB row starts between this dial and 4 seconds after the setup time."
        else:
            b_text = (
                f"Robi B party starts at {b['time']}. Call mode {b['mode']}, status {b['status']}, "
                f"setup {b['cst']:.3f} s, session {b['session']}."
            )
        row = cst._label_row(ws, row, "Robi B party", b_text)
        cst._merge_write(ws, row, 1, LAST_COL, "Call flow  ·  Robi beside the peer phone, same start", size=12, bold=True, color=WHITE, fill=NAVY, height=24)
        row += 1
        ladder = _jpeg(Path(finding["ladder"]), JPEG_DIR / f"ladder_{finding['n']:02d}.jpg", 1200)
        row = _place(ws, ladder, row, 920)
        cst._merge_write(ws, row, 1, LAST_COL, "Key evidence", size=12, bold=True, color=WHITE, fill=NAVY, height=24)
        row += 1
        for line in finding["evidence"]:
            fill = SLOW if line == cov["sentence"] and cov["klass"] in ("poor", "weak") else YELLOW
            cst._merge_write(ws, row, 1, LAST_COL, line, size=11, fill=fill, height=cst._height(line, 160, base=28, per=15))
            row += 1
        cst._merge_write(ws, row, 1, 6, "A party", size=11, bold=True, color=WHITE, fill=NAVY, height=22)
        cst._merge_write(ws, row, 7, LAST_COL, "B party", size=11, bold=True, color=WHITE, fill=NAVY, height=22)
        row += 1
        for event in finding["events"]:
            fill = SLOW if event["red"] else LIGHT
            shown = event["a"] or event["b"] or ""
            ws.row_dimensions[row].height = cst._height(shown, 90, base=30, per=14, cap=80)
            if event["a"]:
                cst._merge_write(
                    ws, row, 1, 6, event["a"], size=10, fill=fill,
                    color=RED if event["red"] else INK, bold=event["red"],
                )
            else:
                ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
                cst._paint(ws, row, 1, 6, fill)
            if event["b"]:
                cst._merge_write(ws, row, 7, LAST_COL, event["b"], size=10, fill=fill)
            else:
                cst._paint(ws, row, 7, LAST_COL, fill)
            row += 1
        row = cst._label_row(ws, row, "Reason", finding["reason"], fill=YELLOW)
        row = cst._label_row(ws, row, "Solution", finding["solution"], fill=OK)
        cst._merge_write(ws, row, 1, LAST_COL, "Coverage  ·  Robi RSRP through the setup, and the map", size=12, bold=True, color=WHITE, fill=NAVY, height=24)
        row += 1
        combo = _jpeg(Path(finding["combo"]), JPEG_DIR / f"combo_{finding['n']:02d}.jpg", 1400)
        row = _place(ws, combo, row, 980)
        row += 1

    wb.save(TMP_CST)


def _zip_target(base: str, target: str) -> str:
    if target.startswith("/"):
        return target.lstrip("/")
    bits: list[str] = []
    for part in str(Path(base).parent / target).replace("\\", "/").split("/"):
        if part == "..":
            if bits:
                bits.pop()
        elif part not in (".", ""):
            bits.append(part)
    return "/".join(bits)


def _sheet_xml(sheet_parts: dict[str, bytes], sheet_name: str) -> tuple[str, str]:
    temp_wb = sheet_parts["xl/workbook.xml"].decode("utf-8")
    temp_rels = sheet_parts["xl/_rels/workbook.xml.rels"].decode("utf-8")
    rid = re.search(r'name="' + re.escape(sheet_name) + r'"[^>]*r:id="(rId\d+)"', temp_wb).group(1)
    target = re.search(rf'Id="{rid}"[^>]*Target="([^"]+)"|Target="([^"]+)"[^>]*Id="{rid}"', temp_rels)
    raw = target.group(1) or target.group(2)
    sheet_target = "xl/" + raw if raw.startswith("worksheets/") else raw.lstrip("/")
    sheet_xml = sheet_parts[sheet_target].decode("utf-8")
    strings = _shared_strings(sheet_parts)
    if strings:
        sheet_xml = _inline_shared_strings(sheet_xml, strings)
    if 't="s"' in sheet_xml:
        raise SystemExit(f"{sheet_name}: shared strings remain")
    return sheet_target, sheet_xml


def _graft_plain(parts: dict[str, bytes], tmp: Path, sheet_name: str, sheet_part: str, sheet_id: str, sheet_rid: str) -> None:
    with zipfile.ZipFile(tmp) as zf:
        sheet_parts = {name: zf.read(name) for name in zf.namelist()}
    _sheet_target, sheet_xml = _sheet_xml(sheet_parts, sheet_name)
    dest_styles, sheet_xml = _merge_rca_styles(
        parts["xl/styles.xml"].decode("utf-8"),
        sheet_parts["xl/styles.xml"].decode("utf-8"),
        sheet_xml,
    )
    parts["xl/styles.xml"] = dest_styles.encode("utf-8")
    parts[sheet_part] = sheet_xml.encode("utf-8")
    _register(parts, sheet_name, sheet_part, sheet_id, sheet_rid, drawing_part=None)


def _graft_drawn(parts: dict[str, bytes], tmp: Path, sheet_name: str, sheet_part: str, sheet_id: str, sheet_rid: str, drawing_part: str, media_prefix: str) -> None:
    with zipfile.ZipFile(tmp) as zf:
        sheet_parts = {name: zf.read(name) for name in zf.namelist()}
    sheet_target, sheet_xml = _sheet_xml(sheet_parts, sheet_name)
    sheet_rels_path = "xl/worksheets/_rels/" + Path(sheet_target).name + ".rels"
    srels = sheet_parts[sheet_rels_path].decode("utf-8")
    dtarget = re.search(r'Target="([^"]*drawing[^"]*)"', srels).group(1)
    dpath = _zip_target(sheet_target, dtarget)
    drawing_xml = sheet_parts[dpath].decode("utf-8")
    drels_path = str(Path(dpath).parent / "_rels" / (Path(dpath).name + ".rels")).replace("\\", "/")
    drawing_rels = sheet_parts[drels_path].decode("utf-8")
    media = {}
    for match in re.finditer(r'Target="([^"]+)"', drawing_rels):
        mpath = _zip_target(dpath, match.group(1))
        media[mpath] = sheet_parts[mpath]
    jpeg_media = {}
    for path, data in media.items():
        im = PILImage.open(io.BytesIO(data)).convert("RGB")
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=72, optimize=True)
        jpeg_media[path] = buf.getvalue()
    drawing_xml, drawing_rels, new_media = _remap_drawing_media(drawing_xml, drawing_rels, jpeg_media, media_prefix)
    drawing_rels = drawing_rels.replace(".jpeg", ".jpg")
    new_media = {name.replace(".jpeg", ".jpg"): data for name, data in new_media.items()}
    if "xmlns:a=" not in drawing_xml:
        drawing_xml = drawing_xml.replace(
            "<xdr:wsDr",
            '<xdr:wsDr xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" ',
            1,
        )
    sheet_xml = re.sub(r"<drawing\b[^>]*/>", "", sheet_xml)
    if "xmlns:r=" not in sheet_xml.split(">", 1)[0]:
        sheet_xml = sheet_xml.replace(
            "<worksheet ",
            '<worksheet xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" ',
            1,
        )
    sheet_xml = sheet_xml.replace("</worksheet>", '<drawing r:id="rId1"/></worksheet>')
    dest_styles, sheet_xml = _merge_rca_styles(
        parts["xl/styles.xml"].decode("utf-8"),
        sheet_parts["xl/styles.xml"].decode("utf-8"),
        sheet_xml,
    )
    parts["xl/styles.xml"] = dest_styles.encode("utf-8")
    parts[sheet_part] = sheet_xml.encode("utf-8")
    drawing_rels_part = "xl/drawings/_rels/" + Path(drawing_part).name + ".rels"
    parts[sheet_part.replace("xl/worksheets/", "xl/worksheets/_rels/") + ".rels"] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing" '
        f'Target="/{drawing_part}" Id="rId1"/></Relationships>'
    ).encode("utf-8")
    if not drawing_xml.startswith("<?xml"):
        drawing_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + drawing_xml
    parts[drawing_part] = drawing_xml.encode("utf-8")
    if not drawing_rels.startswith("<?xml"):
        drawing_rels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + drawing_rels
    parts[drawing_rels_part] = drawing_rels.encode("utf-8")
    for name, data in new_media.items():
        parts[name] = data
    _register(parts, sheet_name, sheet_part, sheet_id, sheet_rid, drawing_part=drawing_part)


def _register(parts, sheet_name, sheet_part, sheet_id, sheet_rid, drawing_part) -> None:
    workbook = parts["xl/workbook.xml"].decode("utf-8")
    rels = parts["xl/_rels/workbook.xml.rels"].decode("utf-8")
    if f'name="{sheet_name}"' in workbook or sheet_part in parts and f'sheetId="{sheet_id}"' in workbook:
        raise SystemExit(f"{sheet_name} already exists")
    workbook = workbook.replace(
        '<sheet name="_ChartData"',
        f'<sheet name="{sheet_name}" sheetId="{sheet_id}" state="visible" r:id="{sheet_rid}"/>'
        '<sheet name="_ChartData"',
        1,
    )
    rels = rels.replace(
        "</Relationships>",
        '<Relationship Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        f'Target="/{sheet_part}" Id="{sheet_rid}"/></Relationships>',
    )
    parts["xl/workbook.xml"] = workbook.encode("utf-8")
    parts["xl/_rels/workbook.xml.rels"] = rels.encode("utf-8")
    content = parts["[Content_Types].xml"].decode("utf-8")
    extra = (
        f'<Override PartName="/{sheet_part}" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
    )
    if drawing_part:
        extra += f'<Override PartName="/{drawing_part}" ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/>'
    parts["[Content_Types].xml"] = content.replace("</Types>", extra + "</Types>").encode("utf-8")


def graft() -> None:
    if DEST.exists():
        DEST.unlink()
    shutil.copyfile(BASE, DEST)
    with zipfile.ZipFile(DEST) as zf:
        parts = {name: zf.read(name) for name in zf.namelist()}
    _graft_plain(parts, TMP_CALL, "CSFB Call Analysis", "xl/worksheets/sheet20.xml", "20", "rId22")
    _graft_drawn(parts, TMP_CST, "CSFB CST Analysis", "xl/worksheets/sheet21.xml", "21", "rId23", "xl/drawings/drawing21.xml", "csfb")
    sheet19 = parts["xl/worksheets/sheet19.xml"].decode("utf-8")
    old_header = "VoLTE CST ANALYSIS  &#183;  Excel v2.50"
    new_header = "VoLTE CST ANALYSIS  &#183;  Excel v2.51"
    if sheet19.count(old_header) != 1:
        raise SystemExit("VoLTE CST ANALYSIS header was not the v2.50 label")
    parts["xl/worksheets/sheet19.xml"] = sheet19.replace(old_header, new_header, 1).encode("utf-8")
    core = parts["docProps/core.xml"].decode("utf-8")
    note = " CSFB Call Analysis compares Robi CSFB setup with the other operators. CSFB CST Analysis covers every Robi CSFB setup over 8 seconds."
    if "CSFB Call Analysis" not in core:
        core = core.replace("</dc:description>", note + "</dc:description>")
        parts["docProps/core.xml"] = core.encode("utf-8")
    tmp = DEST.with_suffix(".xlsx.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in parts.items():
            zf.writestr(name, data)
    tmp.replace(DEST)
    shutil.copyfile(DEST, LATEST)


def main() -> None:
    if not BASE.exists():
        raise SystemExit(f"Missing {BASE}")
    findings = json.loads(FINDINGS.read_text()) if FINDINGS.exists() else csfb.build()
    if len(findings) != 8:
        raise SystemExit(f"expected 8 CSFB findings, got {len(findings)}")
    findings = sorted(findings, key=lambda item: (float(item["cst"]), item["time"]))
    for order, finding in enumerate(findings, start=1):
        finding["order"] = order
        finding["ppt_order"] = order
    table = csfb.load_csfb()
    summary = csfb.summary_rows(table)
    print("building CSFB Call Analysis", flush=True)
    build_call_sheet(summary, table, findings)
    print("building CSFB CST Analysis", flush=True)
    build_cst_sheet(findings, summary)
    print("grafting", flush=True)
    graft()
    print("wrote", DEST, DEST.stat().st_size)


if __name__ == "__main__":
    main()
