#!/usr/bin/env python3
"""Publish Bogura Drive-Test Report v2.41 with full detailed Call Drop_Fail RCA.

Re-grafts ``Call Drop_Fail RCA`` with explicit RCA answers (HO to GSM? drop after 2G?
GSM RF?) plus full Root Cause text and time-ordered LTE/GSM/Drop L3. Cover/maps stay.
"""
from __future__ import annotations

import io
import json
import re
import shutil
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from PIL import Image as PILImage

import analyze_volte_rca as rca

DROP_RED = "C0392B"
GSM_TEAL = "0B5F78"
GSM_FILL = "D5EFF7"
INK = "1A1A1A"

REPORT_VERSION = "2.41"
SRC = Path("output/Bogura_DriveTest_Report_v2.40.xlsx")
DEST = Path(f"output/Bogura_DriveTest_Report_v{REPORT_VERSION}.xlsx")
LATEST = Path("output/Bogura_DriveTest_Report.xlsx")
TMP_SHEET = Path("output/_volte_rca_sheet_v241.xlsx")
FINDINGS = Path("output/volte_rca_findings.json")

SHEET_NAME = "Call Drop_Fail RCA"
SHEET_PART = "xl/worksheets/sheet16.xml"
SHEET_RELS = "xl/worksheets/_rels/sheet16.xml.rels"
DRAWING_PART = "xl/drawings/drawing16.xml"
DRAWING_RELS = "xl/drawings/_rels/drawing16.xml.rels"
SHEET_RID = "rId18"
SHEET_ID = "16"

NAVY = "1B4F72"
WHITE = "FFFFFF"
YELLOW = "F4D03F"
LIGHT = "F4F6F7"
CARD = "EAF2F8"
RED = "C0392B"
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


def _write(
    ws,
    r,
    c,
    value,
    size=11,
    bold=False,
    color=NAVY,
    fill=None,
    wrap=True,
    align="left",
    valign="center",
):
    """Always wrap text; middle (center) vertical align per user request."""
    cell = ws.cell(r, c, value)
    cell.font = _font(size, bold, color)
    cell.alignment = Alignment(
        horizontal=align,
        vertical=valign,
        wrap_text=True if wrap else False,
    )
    cell.border = THIN
    if fill:
        cell.fill = _fill(fill)
    return cell


def _row_height_for(text: str, base: float = 36, per_line: float = 14, cap: float = 160) -> float:
    if not text:
        return base
    lines = max(1, str(text).count("\n") + 1)
    # Also estimate wrap lines from length
    approx = max(lines, 1 + len(str(text)) // 55)
    return min(cap, max(base, approx * per_line))


def _prefix_l3_line(line: str) -> tuple[str, str]:
    """Return (kind, display_line) with [DROP]/[2G] tags for plain summary cells."""
    kind = rca.classify_l3_line(line)
    text = str(line or "").strip()
    if kind == "drop" and not text.upper().startswith("[DROP]"):
        text = f"[DROP] {text}"
    elif kind == "gsm" and not text.upper().startswith("[2G]"):
        text = f"[2G] {text}"
    return kind, text


def _write_l3_line_row(ws, row: int, last_col: int, line: str, *, size: int = 10) -> int:
    """One evidence line = one Excel row; red/teal font only (no colour boxes)."""
    kind, text = _prefix_l3_line(line)
    if kind == "drop":
        color = DROP_RED
    elif kind == "gsm":
        color = GSM_TEAL
    else:
        color = INK
    fill = LIGHT
    tag = {"drop": "Drop/Fail L3", "gsm": "2G measure L3", "normal": "L3"}.get(kind, "L3")
    _write(ws, row, 1, tag, size=9, bold=True, color=color, fill=fill, align="left", valign="center")
    ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=last_col)
    _write(ws, row, 2, text, size=size, bold=(kind != "normal"), color=color, fill=fill, align="left", valign="center")
    for c in range(3, last_col + 1):
        ws.cell(row, c).fill = _fill(fill)
        ws.cell(row, c).alignment = Alignment(wrap_text=True, vertical="center", horizontal="left")
    ws.row_dimensions[row].height = _row_height_for(text, base=22, per_line=12, cap=56)
    return row + 1


def _sort_l3_lines(lines: list[str]) -> list[str]:
    """Earliest clock first — never regroup by colour."""
    def key(ln: str) -> float:
        m = re.search(r"(\d{2}:\d{2}:\d{2}\.\d+)", ln)
        if not m:
            return 0.0
        hh, mm, rest = m.group(1).split(":")
        return int(hh) * 3600 + int(mm) * 60 + float(rest)

    return sorted([ln for ln in lines if str(ln).strip()], key=key)


def _excel_rca_answers(f: dict) -> str:
    """Explicit detailed RCA answers for Excel (full sentences — never bare YES)."""
    root = str(f.get("root_cause") or "")
    contrib = str(f.get("contributing") or "")
    cat = str(f.get("primary_category") or "")
    blob = f"{root}\n{contrib}\n{cat}".lower()
    is_srvcc = "srvcc" in blob or "mobilityfromeutra" in blob or "handover / srvcc" in cat.lower()

    if is_srvcc:
        if "ho to gsm completed" in blob or "handover complete" in blob or "lte→gsm ho completed" in blob:
            ho = "Answer: Yes — LTE→GSM handover completed (Handover Complete seen in L3)"
        elif "mobilityfromeutra" in blob or "srvcc" in blob:
            ho = "Answer: SRVCC commanded — confirm Handover Complete in Key/Detail L3"
        else:
            ho = "Answer: See Key/Detail L3"
    else:
        ho = "Answer: N/A — not an SRVCC/HO-to-GSM case (VoLTE-side fail)"

    if "dropped after" in blob or "after the call was already on gsm" in blob or "after call already on 2g" in blob:
        after = "Answer: Yes — call dropped AFTER it was already on GSM/2G (not during the HO)"
    elif is_srvcc:
        after = "Answer: Likely after SRVCC — see Root Cause / Channel Release timing in L3"
    else:
        after = "Answer: N/A — clear while still on LTE/IMS (not a post-GSM drop)"

    if "gsm coverage/quality poor" in blob or ("rxqual" in blob and "poor" in blob) or "gsm rxlev/rxqual poor" in blob:
        gsm_rf = "Answer: Yes — post-HO GSM RXLEV/RXQUAL was poor (see Root Cause RXLEV lines)"
    elif "gsm coverage weak" in blob:
        gsm_rf = "Answer: Weak GSM after HO (see Root Cause)"
    elif is_srvcc and ("channel type not implemented" in blob):
        gsm_rf = "Answer: IMS/CS interworking ('Channel type not implemented') — not only GSM RF"
    elif is_srvcc:
        gsm_rf = "Answer: See Root Cause / GSM serving RXLEV lines in L3"
    else:
        gsm_rf = "Answer: N/A — no post-SRVCC GSM leg"

    return (
        f"• HO to GSM completed? {ho}\n"
        f"• Dropped after call received on GSM? {after}\n"
        f"• GSM coverage/quality after HO? {gsm_rf}\n"
        f"• Category: {cat or 'n/a'}\n"
        f"• First clear: {f.get('drop_fail_label') or 'n/a'}"
    )


def build_rca_workbook(findings: list[dict]) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = SHEET_NAME
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = None

    last_col = 15
    for col in range(1, last_col + 1):
        ws.column_dimensions[get_column_letter(col)].width = 14
    # Wide label column so detail labels stay readable (was width=5 → crushed text)
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 18
    ws.column_dimensions["C"].width = 20
    ws.column_dimensions["D"].width = 15
    ws.column_dimensions["E"].width = 15
    ws.column_dimensions["G"].width = 24
    ws.column_dimensions["H"].width = 26
    ws.column_dimensions["I"].width = 48
    ws.column_dimensions["J"].width = 32
    ws.column_dimensions["K"].width = 48
    ws.column_dimensions["L"].width = 48
    ws.column_dimensions["M"].width = 28
    ws.column_dimensions["N"].width = 16
    ws.column_dimensions["O"].width = 16

    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
    _write(
        ws,
        1,
        1,
        f"Bogura VoLTE Call Drop / Fail RCA (full detailed RCA) — Report v{REPORT_VERSION}",
        size=18,
        bold=True,
        color=WHITE,
        fill=NAVY,
        valign="center",
    )
    ws.row_dimensions[1].height = 30
    for c in range(1, last_col + 1):
        ws.cell(1, c).fill = _fill(NAVY)
        ws.cell(1, c).font = _font(18, True, WHITE)
        ws.cell(1, c).alignment = Alignment(wrap_text=True, vertical="center")

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=last_col)
    _write(
        ws,
        2,
        1,
        "• Detail L3 is A party | B party in one time order. Every message is written in full.\n"
        "• Root Cause uses full sentences (HO completed / Dropped AFTER on GSM) — no bare YES tokens.\n"
        "• Solution + Root Cause are complete (no ellipsis shortening). Key L3 is time-ordered.\n"
        "• Session Id A ↔ Layer 3; First Drop Side = who cleared first; RCA focus = root-cause side.",
        size=10,
        color=WHITE,
        fill=NAVY,
    )
    ws.row_dimensions[2].height = 68
    for c in range(1, last_col + 1):
        ws.cell(2, c).fill = _fill(NAVY)
        ws.cell(2, c).font = _font(10, False, WHITE)
        ws.cell(2, c).alignment = Alignment(wrap_text=True, vertical="top")

    # Summary table
    ws.merge_cells(start_row=4, start_column=1, end_row=4, end_column=last_col)
    _write(
        ws,
        4,
        1,
        "Summary — all Dropped & Failed calls (wrap text ON)",
        size=13,
        bold=True,
        color=NAVY,
        fill=YELLOW,
        align="center",
        valign="center",
    )
    ws.row_dimensions[4].height = 24
    for c in range(1, last_col + 1):
        ws.cell(4, c).fill = _fill(YELLOW)
        ws.cell(4, c).alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")

    headers = [
        "#",
        "Status",
        "Time",
        "Session Id A",
        "Session Id B",
        "L3 Match",
        "First Drop Side / RCA Focus",
        "Primary Category",
        "Root Cause (full detail RCA)",
        "Contributing",
        "Key L3 Evidence (time order: LTE cov + GSM + drop)",
        "Solution / Action",
        "First Drop/Fail Mark (L3)",
        "Min RSRP A/B",
        "Call Mode A/B",
    ]
    for i, h in enumerate(headers, 1):
        _write(ws, 5, i, h, size=10, bold=True, color=WHITE, fill=NAVY, align="center", valign="center")
    ws.row_dimensions[5].height = 36

    for i, f in enumerate(findings):
        r = 6 + i
        vals = [
            f["index"],
            f["call_status"],
            f["time"],
            f["session_id_a"],
            f["session_id_b"],
            f["l3_match"],
            f["drop_fail_side"],
            f["primary_category"],
            f["root_cause"],
            f["contributing"],
            f["key_evidence"],
            f["solution"],
            f.get("drop_fail_label") or "",
            f"{f['min_rsrp_a']} / {f['min_rsrp_b']}",
            f"{f['call_mode_a']} / {f['call_mode_b']}",
        ]
        fill = LIGHT if i % 2 == 0 else CARD
        # Prefix [DROP]/[2G] but keep original time order (do not regroup).
        prefixed = []
        for ln in _sort_l3_lines(str(vals[10] or "").split("\n")):
            _kind, disp = _prefix_l3_line(ln)
            prefixed.append(disp)
        vals[10] = "\n".join(prefixed) if prefixed else vals[10]
        for c, v in enumerate(vals, 1):
            _write(ws, r, c, v, size=9, fill=fill, align="left", valign="center")
        tallest = max(
            _row_height_for(str(v), base=90, per_line=13, cap=220)
            for v in (vals[6], vals[8], vals[9], vals[10], vals[11])
        )
        ws.row_dimensions[r].height = tallest

    # Per-call detail + plots
    row = 6 + len(findings) + 2
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last_col)
    _write(
        ws,
        row,
        1,
        "Per-call detail + single chart|map image (Call Start ≠ Drop/Fail). Min gap to next call.",
        size=13,
        bold=True,
        color=NAVY,
        fill=YELLOW,
        align="left",
        valign="center",
    )
    for c in range(1, last_col + 1):
        ws.cell(row, c).fill = _fill(YELLOW)
        ws.cell(row, c).alignment = Alignment(wrap_text=True, vertical="center", horizontal="left")
    row += 1

    plot_anchors: list[tuple[int, Path]] = []
    for f in findings:
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last_col)
        # Multi-line header, larger font + wrap so First Drop / Mark is readable
        title = (
            f"#{f['index']}  {f['call_status']}  Session A {f['session_id_a']}\n"
            f"{f['drop_fail_side']}\n"
            f"Mark: {f.get('drop_fail_label') or 'n/a'}  |  {f['primary_category']}"
        )
        _write(
            ws,
            row,
            1,
            title,
            size=13,
            bold=True,
            color=WHITE,
            fill=RED if f["call_status"] == "Dropped" else NAVY,
            align="left",
            valign="center",
        )
        for c in range(1, last_col + 1):
            ws.cell(row, c).fill = _fill(RED if f["call_status"] == "Dropped" else NAVY)
            ws.cell(row, c).font = _font(13, True, WHITE)
            ws.cell(row, c).alignment = Alignment(
                wrap_text=True, vertical="center", horizontal="left"
            )
        ws.row_dimensions[row].height = _row_height_for(
            title, base=64, per_line=18, cap=140
        )
        row += 1

        detail_rows = [
            ("Time / Lat,Lon", f"{f['time']}   ({f['lat']}, {f['lon']})"),
            (
                "Cells / Carriers",
                f"• A ECI {f['cell_a']} EARFCN {f['carrier_a']}\n"
                f"• B ECI {f['cell_b']} EARFCN {f['carrier_b']}",
            ),
            (
                "Start RF A/B",
                f"• RSRP {f['start_rsrp_a']} / {f['start_rsrp_b']}\n"
                f"• RSRQ {f['start_rsrq_a']} / {f['start_rsrq_b']}\n"
                f"• SINR {f['start_sinr_a']} / {f['start_sinr_b']}",
            ),
            (
                "L3 min RF A/B",
                f"• RSRP {f['min_rsrp_a']} / {f['min_rsrp_b']}\n"
                f"• RSRQ {f['min_rsrq_a']} / {f['min_rsrq_b']}\n"
                f"• MOS avg/min {f['avg_mos']} / {f['min_mos']}",
            ),
            ("First Drop/Fail Mark", f.get("drop_fail_label") or ""),
            ("First Drop Side / RCA Focus", f["drop_fail_side"]),
            ("Internal Status A", f["internal_a"]),
            ("Internal Status B", f["internal_b"]),
            ("RCA answers (detail)", _excel_rca_answers(f)),
            ("Root Cause (full detail)", f["root_cause"]),
            ("Contributing", f["contributing"]),
            ("Solution", f["solution"]),
        ]
        for label, value in detail_rows:
            _write(ws, row, 1, label, size=11, bold=True, fill=CARD, align="left", valign="center")
            ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=last_col)
            _write(ws, row, 2, value, size=11, fill=LIGHT, align="left", valign="center")
            for c in range(3, last_col + 1):
                ws.cell(row, c).alignment = Alignment(
                    wrap_text=True, vertical="center", horizontal="left"
                )
                if not ws.cell(row, c).fill or ws.cell(row, c).fill.fill_type is None:
                    ws.cell(row, c).fill = _fill(LIGHT)
            tall_labels = (
                "Root Cause (full detail)",
                "RCA answers (detail)",
                "Solution",
                "Internal Status A",
                "Internal Status B",
                "Contributing",
                "First Drop Side / RCA Focus",
            )
            ws.row_dimensions[row].height = max(
                _row_height_for(str(label), base=28, per_line=14, cap=80),
                _row_height_for(
                    str(value),
                    base=36 if label not in tall_labels else 84,
                    per_line=15,
                    cap=280 if label == "Root Cause (full detail)" else 220,
                ),
            )
            row += 1

        # Key L3 Evidence — time order, coloured text only (no boxes)
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last_col)
        _write(
            ws, row, 1,
            "Key L3 Evidence (time order) — LTE coverage + 2G measure + Drop/Fail",
            size=11, bold=True, color=WHITE, fill=NAVY, align="left", valign="center",
        )
        for c in range(1, last_col + 1):
            ws.cell(row, c).fill = _fill(NAVY)
            ws.cell(row, c).font = _font(11, True, WHITE)
        ws.row_dimensions[row].height = 24
        row += 1
        key_lines = _sort_l3_lines(str(f.get("key_evidence") or "").split("\n"))
        if not key_lines:
            row = _write_l3_line_row(ws, row, last_col, "• See L3 A/B files")
        else:
            for ln in key_lines:
                row = _write_l3_line_row(ws, row, last_col, ln, size=10)

        # Detail L3 — A party | B party, one shared time order (full text, no cut)
        from build_summary_ppt import (
            _ab_timeline, _drop_mark_window, _finding_l3_lines,
            _is_call_drop_line, _l3_line_kind, _l3_observation,
        )
        drop_window = _drop_mark_window(f)
        drop_border = Border(
            left=Side(style="medium", color=DROP_RED),
            right=Side(style="medium", color=DROP_RED),
            top=Side(style="medium", color=DROP_RED),
            bottom=Side(style="medium", color=DROP_RED),
        )

        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last_col)
        _write(
            ws, row, 1,
            "Detail L3 — A party (left) and B party (right), same time order. "
            "A blank cell means that party had no message at that time. "
            "The red border marks where the call dropped or failed.",
            size=11, bold=True, color=WHITE, fill=NAVY,
            align="left", valign="center",
        )
        for c in range(1, last_col + 1):
            ws.cell(row, c).fill = _fill(NAVY)
            ws.cell(row, c).font = _font(11, True, WHITE)
            ws.cell(row, c).alignment = Alignment(wrap_text=True, vertical="center", horizontal="left")
        ws.row_dimensions[row].height = 32
        row += 1

        note = _l3_observation(f)
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last_col)
        _write(ws, row, 1, note, size=10, color=INK, fill=YELLOW, align="left", valign="center")
        for c in range(2, last_col + 1):
            ws.cell(row, c).fill = _fill(YELLOW)
        ws.row_dimensions[row].height = _row_height_for(note, base=36, per_line=15, cap=90)
        row += 1

        mid = 8  # columns 1–7 = A, 8–15 = B
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=mid - 1)
        ws.merge_cells(start_row=row, start_column=mid, end_row=row, end_column=last_col)
        _write(ws, row, 1, "A party", size=12, bold=True, color=WHITE, fill=NAVY, align="left", valign="center")
        _write(ws, row, mid, "B party", size=12, bold=True, color=WHITE, fill=NAVY, align="left", valign="center")
        for c in range(1, mid):
            ws.cell(row, c).fill = _fill(NAVY)
            ws.cell(row, c).font = _font(12, True, WHITE)
        for c in range(mid, last_col + 1):
            ws.cell(row, c).fill = _fill(NAVY)
            ws.cell(row, c).font = _font(12, True, WHITE)
        ws.row_dimensions[row].height = 22
        row += 1

        ab_rows = _ab_timeline(_finding_l3_lines(f))
        if not ab_rows:
            row = _write_l3_line_row(ws, row, last_col, "• No Layer 3 messages were captured for this call.")
        for side, text in ab_rows:
            kind = _l3_line_kind(text)
            is_drop = _is_call_drop_line(text, drop_window)
            color = DROP_RED if is_drop or kind == "drop" else GSM_TEAL if kind == "gsm" else INK
            bold = kind != "normal" or is_drop
            row_fill = "FDEDEC" if is_drop else LIGHT
            a_txt = text if side == "A" else None
            b_txt = text if side == "B" else None
            ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=mid - 1)
            ws.merge_cells(start_row=row, start_column=mid, end_row=row, end_column=last_col)
            # Write only the side that has a message. A blank side stays an empty styled cell
            # (no empty inline string — that fails the xlsx package check).
            if a_txt:
                _write(ws, row, 1, a_txt, size=8, bold=bold, color=color, fill=row_fill, align="left", valign="center", wrap=False)
            if b_txt:
                _write(ws, row, mid, b_txt, size=8, bold=bold, color=color, fill=row_fill, align="left", valign="center", wrap=False)
            span = range(1, mid) if side == "A" else range(mid, last_col + 1)
            for c in range(1, last_col + 1):
                cell = ws.cell(row, c)
                cell.fill = _fill(row_fill if c in span and is_drop else LIGHT)
                cell.alignment = Alignment(wrap_text=False, vertical="center", horizontal="left")
                if is_drop and c in span:
                    cell.border = drop_border
                if cell.value == "":
                    cell.value = None
            ws.row_dimensions[row].height = 16
            row += 1

        # ONE combined image (chart | map) — Excel-safe, no dual-anchor overlap
        combo_path = Path(f.get("combo_path") or "")
        if not combo_path.exists():
            # Fallback: build combo on the fly
            combo_path = Path(f["plot_path"]).with_name(
                Path(f["plot_path"]).name.replace("rsrp_", "rsrp_combo_", 1)
                if "rsrp_" in Path(f["plot_path"]).name
                else f"rsrp_combo_{f['session_id_a']}.png"
            )
            rca.compose_chart_map(
                Path(f["plot_path"]),
                Path(f.get("map_path") or ""),
                combo_path,
                height=420,
            )
        if combo_path.exists():
            with PILImage.open(combo_path) as im:
                native_w, native_h = im.size
            # Fit width ~980 px display so chart|map stay side-by-side and readable
            disp_w = 980
            disp_h = max(280, int(round(native_h * (disp_w / max(1, native_w)))))
            img = XLImage(str(combo_path))
            img.width = disp_w
            img.height = disp_h
            ws.add_image(img, f"A{row}")
            plot_anchors.append((row, combo_path))
            # Reserve rows for image height (points ≈ px * 0.75); keep buffer so next
            # call text is never under the floating picture
            ws.row_dimensions[row].height = 20
            need = max(22, int(round(disp_h / 14.0)) + 2)
            for _ in range(need):
                row += 1
                ws.row_dimensions[row].height = 14
        # Minimum space before next drop/fail section
        row += 1

    TMP_SHEET.parent.mkdir(parents=True, exist_ok=True)
    if TMP_SHEET.exists():
        TMP_SHEET.unlink()
    wb.save(TMP_SHEET)
    return TMP_SHEET


def _shared_strings(parts: dict[str, bytes]) -> list[str]:
    raw = parts.get("xl/sharedStrings.xml")
    if not raw:
        return []
    text = raw.decode("utf-8")
    strings = []
    for si in re.finditer(r"<si>(.*?)</si>", text, re.S):
        body = si.group(1)
        parts_t = re.findall(r"<t[^>]*>(.*?)</t>", body, re.S)
        if parts_t:
            strings.append("".join(_xml_text(t) for t in parts_t))
        else:
            strings.append("")
    return strings


def _xml_text(t: str) -> str:
    return (
        t.replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", '"')
        .replace("&apos;", "'")
        .replace("&amp;", "&")
    )


def _list_style_children(block: str, tag: str) -> list[str]:
    """Return top-level child elements inside <tag>...</tag> (fonts/fills/borders/cellXfs).

    Do not use a self-closing alternative for container tags: ``<font><sz .../>`` would
    otherwise match as a whole element at the first nested ``/>``.
    """
    m = re.search(rf"<{tag}\b[^>]*>(.*?)</{tag}>", block, re.S)
    if not m:
        return []
    inner = m.group(1)
    singular = {
        "fonts": "font",
        "fills": "fill",
        "borders": "border",
        "cellXfs": "xf",
        "cellStyleXfs": "xf",
    }[tag]
    # xf often self-closes (<xf .../>). font/fill/border always use open+close and
    # contain nested /> so a self-closing alternative would truncate them.
    if singular == "xf":
        return re.findall(r"<xf\b[^>]*/>|<xf\b[^>]*>.*?</xf>", inner, re.S)
    return re.findall(rf"<{singular}\b[^>]*>.*?</{singular}>", inner, re.S)


def _merge_rca_styles(dest_styles: str, temp_styles: str, sheet_xml: str) -> tuple[str, str]:
    """Append temp workbook styles into destination and remap sheet16 style indexes.

    Temp openpyxl styles use low s= ids that collide with Cover/map styles in the
    main report, so wrapText would otherwise be lost after grafting.
    """
    dest_fonts = _list_style_children(dest_styles, "fonts")
    dest_fills = _list_style_children(dest_styles, "fills")
    dest_borders = _list_style_children(dest_styles, "borders")
    dest_xfs = _list_style_children(dest_styles, "cellXfs")
    temp_fonts = _list_style_children(temp_styles, "fonts")
    temp_fills = _list_style_children(temp_styles, "fills")
    temp_borders = _list_style_children(temp_styles, "borders")
    temp_xfs = _list_style_children(temp_styles, "cellXfs")

    font_off = len(dest_fonts)
    fill_off = len(dest_fills)
    border_off = len(dest_borders)
    xf_off = len(dest_xfs)

    def remap_xf(xf: str) -> str:
        def sub_id(attr: str, off: int, text: str) -> str:
            return re.sub(
                rf'{attr}="(\d+)"',
                lambda m: f'{attr}="{int(m.group(1)) + off}"',
                text,
                count=1,
            )

        out = xf
        out = sub_id("fontId", font_off, out)
        out = sub_id("fillId", fill_off, out)
        out = sub_id("borderId", border_off, out)
        # Force wrap + left + middle (center) vertical on every RCA style
        if 'wrapText="' in out:
            out = re.sub(r'wrapText="[^"]*"', 'wrapText="1"', out)
        elif "<alignment " in out:
            out = out.replace("<alignment ", '<alignment wrapText="1" ', 1)
        elif out.strip().endswith("/>"):
            out = re.sub(
                r"\s*/>\s*$",
                ' applyAlignment="1"><alignment wrapText="1" horizontal="left" vertical="center"/></xf>',
                out,
                count=1,
            )
            out = re.sub(r'(\sapplyAlignment="[^"]*"){2,}', ' applyAlignment="1"', out)
            if out.count("applyAlignment=") > 1:
                # keep a single applyAlignment on the opening xf tag
                out = re.sub(r'\sapplyAlignment="[^"]*"', "", out)
                out = out.replace("<xf ", '<xf applyAlignment="1" ', 1)
        elif "</xf>" in out:
            out = out.replace(
                "</xf>",
                '<alignment wrapText="1" horizontal="left" vertical="center"/></xf>',
                1,
            )
            if "applyAlignment=" not in out:
                out = out.replace("<xf ", '<xf applyAlignment="1" ', 1)
        if "<alignment " in out:
            if 'vertical="' in out:
                out = re.sub(r'vertical="[^"]*"', 'vertical="center"', out)
            else:
                out = out.replace("<alignment ", '<alignment vertical="center" ', 1)
            if 'horizontal="' in out:
                out = re.sub(r'horizontal="[^"]*"', 'horizontal="left"', out)
            else:
                out = out.replace("<alignment ", '<alignment horizontal="left" ', 1)
        return out

    new_fonts = dest_fonts + temp_fonts
    new_fills = dest_fills + temp_fills
    new_borders = dest_borders + temp_borders
    new_xfs = dest_xfs + [remap_xf(xf) for xf in temp_xfs]

    def replace_section(xml: str, tag: str, items: list[str]) -> str:
        return re.sub(
            rf"<{tag}\b[^>]*>.*?</{tag}>",
            f'<{tag} count="{len(items)}">' + "".join(items) + f"</{tag}>",
            xml,
            count=1,
            flags=re.S,
        )

    merged = dest_styles
    merged = replace_section(merged, "fonts", new_fonts)
    merged = replace_section(merged, "fills", new_fills)
    merged = replace_section(merged, "borders", new_borders)
    merged = replace_section(merged, "cellXfs", new_xfs)

    def remap_cell_style(m: re.Match) -> str:
        old = int(m.group(1))
        return f's="{old + xf_off}"'

    sheet_xml = re.sub(r'\bs="(\d+)"', remap_cell_style, sheet_xml)
    return merged, sheet_xml


def _inline_shared_strings(sheet_xml: str, strings: list[str]) -> str:
    def repl(match: re.Match) -> str:
        idx = int(match.group(1))
        value = strings[idx] if 0 <= idx < len(strings) else ""
        return f'<c t="inlineStr"{match.group(2)}><is><t xml:space="preserve">{escape(value)}</t></is></c>'

    # <c r="A1" t="s"><v>0</v></c> or with style s="1"
    pattern = re.compile(
        r'<c([^>]*?)\st="s"([^>]*)><v>(\d+)</v></c>|<c([^>]*?)\st="s"([^>]*)/>'
    )
    # Simpler two-pass
    pattern = re.compile(r'<c([^>]*?)\st="s"([^>]*)><v>(\d+)</v></c>')

    def repl2(m: re.Match) -> str:
        idx = int(m.group(3))
        value = strings[idx] if 0 <= idx < len(strings) else ""
        attrs = m.group(1) + m.group(2)
        # drop any leftover t=
        return f'<c{attrs} t="inlineStr"><is><t xml:space="preserve">{escape(value)}</t></is></c>'

    return pattern.sub(repl2, sheet_xml)


def _remap_drawing_media(
    drawing_xml: str,
    drawing_rels: str,
    media_files: dict[str, bytes],
    name_prefix: str,
) -> tuple[str, str, dict[str, bytes]]:
    """Copy media under xl/media/{prefix}_N.ext and rewrite targets."""
    new_media: dict[str, bytes] = {}
    rels = drawing_rels
    mapping: dict[str, str] = {}
    for i, (old_target, data) in enumerate(media_files.items(), start=1):
        ext = Path(old_target).suffix or ".png"
        new_name = f"xl/media/{name_prefix}_{i:02d}{ext}"
        new_media[new_name] = data
        # old target may be ../media/image1.png
        mapping[old_target] = f"/{new_name}"
        mapping[old_target.lstrip("/")] = f"/{new_name}"

    def retarget(target: str) -> str:
        t = target
        if t.startswith("/"):
            key = t.lstrip("/")
            return mapping.get(key, mapping.get(t, t))
        # relative from drawings/
        norm = str(Path("xl/drawings") / t).replace("\\", "/")
        # collapse ..
        parts = []
        for p in norm.split("/"):
            if p == "..":
                if parts:
                    parts.pop()
            elif p != ".":
                parts.append(p)
        key = "/".join(parts)
        return mapping.get(key, mapping.get(t, f"/{key}" if key.startswith("xl/") else t))

    def rel_repl(m: re.Match) -> str:
        target = m.group(1)
        return f'Target="{retarget(target)}"'

    rels = re.sub(r'Target="([^"]+)"', rel_repl, rels)
    return drawing_xml, rels, new_media


def graft_sheet(dest: Path, sheet_xlsx: Path) -> None:
    with zipfile.ZipFile(dest) as zf:
        names = zf.namelist()
        parts = {n: zf.read(n) for n in names}

    with zipfile.ZipFile(sheet_xlsx) as zf:
        sheet_names = zf.namelist()
        sheet_parts = {n: zf.read(n) for n in sheet_names}

    # Find worksheet part for our sheet
    wb_xml = sheet_parts["xl/workbook.xml"].decode("utf-8")
    rels_xml = sheet_parts["xl/_rels/workbook.xml.rels"].decode("utf-8")
    # first sheet
    rid = re.search(r'name="' + re.escape(SHEET_NAME) + r'"[^>]*r:id="(rId\d+)"', wb_xml)
    if rid is None:
        rid = re.search(r'<sheet[^>]*r:id="(rId\d+)"', wb_xml)
    rid_val = rid.group(1)
    target = re.search(rf'Id="{rid_val}"[^>]*Target="([^"]+)"|Target="([^"]+)"[^>]*Id="{rid_val}"', rels_xml)
    if target is None:
        # try reverse attribute order already in pattern
        raise SystemExit("Could not locate RCA sheet part in temp workbook")
    sheet_target = (target.group(1) or target.group(2)).lstrip("/")
    if not sheet_target.startswith("xl/"):
        sheet_target = "xl/" + sheet_target.replace("worksheets/", "worksheets/")
        if "worksheets/" in (target.group(1) or target.group(2)):
            sheet_target = "xl/worksheets/" + Path(target.group(1) or target.group(2)).name

    # Normalize
    raw_target = target.group(1) or target.group(2)
    if raw_target.startswith("/"):
        sheet_target = raw_target.lstrip("/")
    elif raw_target.startswith("worksheets/"):
        sheet_target = "xl/" + raw_target
    else:
        sheet_target = "xl/" + raw_target if not raw_target.startswith("xl/") else raw_target

    sheet_xml = sheet_parts[sheet_target].decode("utf-8")
    strings = _shared_strings(sheet_parts)
    if strings:
        sheet_xml = _inline_shared_strings(sheet_xml, strings)

    # Drawing
    sheet_rels_path = str(Path(sheet_target).parent / "_rels" / (Path(sheet_target).name + ".rels"))
    sheet_rels_path = sheet_rels_path.replace("\\", "/")
    drawing_xml = ""
    drawing_rels = ""
    media_files: dict[str, bytes] = {}
    if sheet_rels_path in sheet_parts:
        srels = sheet_parts[sheet_rels_path].decode("utf-8")
        dm = re.search(r'Target="([^"]*drawing[^"]*)"', srels)
        if dm:
            dtarget = dm.group(1)
            if dtarget.startswith("/"):
                dpath = dtarget.lstrip("/")
            else:
                dpath = str((Path(sheet_target).parent / dtarget)).replace("\\", "/")
                # normalize ..
                bits = []
                for p in dpath.split("/"):
                    if p == "..":
                        bits.pop() if bits else None
                    elif p != ".":
                        bits.append(p)
                dpath = "/".join(bits)
            drawing_xml = sheet_parts[dpath].decode("utf-8")
            drels_path = str(Path(dpath).parent / "_rels" / (Path(dpath).name + ".rels")).replace("\\", "/")
            if drels_path in sheet_parts:
                drawing_rels = sheet_parts[drels_path].decode("utf-8")
                for tm in re.finditer(r'Target="([^"]+)"', drawing_rels):
                    t = tm.group(1)
                    if t.startswith("/"):
                        mpath = t.lstrip("/")
                    else:
                        bits = []
                        for p in str(Path(dpath).parent / t).replace("\\", "/").split("/"):
                            if p == "..":
                                if bits:
                                    bits.pop()
                            elif p != ".":
                                bits.append(p)
                        mpath = "/".join(bits)
                    if mpath in sheet_parts:
                        media_files[mpath] = sheet_parts[mpath]

    # Ensure drawing namespaces
    if drawing_xml and "xmlns:a=" not in drawing_xml:
        drawing_xml = drawing_xml.replace(
            "<xdr:wsDr",
            '<xdr:wsDr xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" ',
            1,
        )
    if drawing_xml and drawing_xml.startswith("<?xml"):
        pass
    elif drawing_xml and not drawing_xml.startswith("<"):
        pass

    new_media: dict[str, bytes] = {}
    if drawing_xml and drawing_rels and media_files:
        # Convert PNG to JPEG to shrink like feeder sheet
        jpeg_media = {}
        for i, (path, data) in enumerate(media_files.items(), start=1):
            try:
                im = PILImage.open(io.BytesIO(data)).convert("RGB")
                buf = io.BytesIO()
                im.save(buf, "JPEG", quality=75, optimize=True)
                jpeg_media[path] = buf.getvalue()
            except Exception:
                jpeg_media[path] = data
        drawing_xml, drawing_rels, new_media = _remap_drawing_media(
            drawing_xml, drawing_rels, jpeg_media, "volte_rca"
        )
        # Point sheet to a single drawing16 relationship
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

    # Merge temp styles into destination so wrapText / fills survive grafting
    dest_styles = parts["xl/styles.xml"].decode("utf-8")
    temp_styles = sheet_parts["xl/styles.xml"].decode("utf-8")
    dest_styles, sheet_xml = _merge_rca_styles(dest_styles, temp_styles, sheet_xml)
    parts["xl/styles.xml"] = dest_styles.encode("utf-8")

    parts[SHEET_PART] = sheet_xml.encode("utf-8")
    parts[SHEET_RELS] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing" '
        f'Target="/{DRAWING_PART}" Id="rId1" /></Relationships>'
    ).encode("utf-8")
    if drawing_xml:
        if not drawing_xml.strip().startswith("<?xml"):
            drawing_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + drawing_xml
        # Use non-prefixed wsDr if needed — keep as-is from openpyxl
        parts[DRAWING_PART] = drawing_xml.encode("utf-8")
        if not drawing_rels.strip().startswith("<?xml"):
            drawing_rels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + drawing_rels
        parts[DRAWING_RELS] = drawing_rels.encode("utf-8")
    for media_name, data in new_media.items():
        parts[media_name] = data

    # workbook.xml — insert before _ChartData
    workbook = parts["xl/workbook.xml"].decode("utf-8")
    if f'name="{SHEET_NAME}"' not in workbook:
        workbook = workbook.replace(
            '<sheet name="_ChartData"',
            f'<sheet name="{SHEET_NAME}" sheetId="{SHEET_ID}" state="visible" r:id="{SHEET_RID}" />'
            '<sheet name="_ChartData"',
            1,
        )
        parts["xl/workbook.xml"] = workbook.encode("utf-8")

    wrels = parts["xl/_rels/workbook.xml.rels"].decode("utf-8")
    if f'Id="{SHEET_RID}"' not in wrels:
        wrels = wrels.replace(
            "</Relationships>",
            '<Relationship Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            f'Target="/{SHEET_PART}" Id="{SHEET_RID}" /></Relationships>',
            1,
        )
        parts["xl/_rels/workbook.xml.rels"] = wrels.encode("utf-8")

    content = parts["[Content_Types].xml"].decode("utf-8")
    if f"/{SHEET_PART}" not in content:
        content = content.replace(
            "</Types>",
            f'<Override PartName="/{SHEET_PART}" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml" />'
            f'<Override PartName="/{DRAWING_PART}" '
            'ContentType="application/vnd.openxmlformats-officedocument.drawing+xml" /></Types>',
            1,
        )
        parts["[Content_Types].xml"] = content.encode("utf-8")

    for extra in [SHEET_PART, SHEET_RELS, DRAWING_PART, DRAWING_RELS, *new_media.keys()]:
        if extra not in names:
            names.append(extra)

    tmp = dest.with_suffix(".xlsx.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            if name in parts:
                zf.writestr(name, parts[name])
        for name, data in parts.items():
            if name not in names:
                zf.writestr(name, data)
    tmp.replace(dest)


def publish() -> Path:
    if not SRC.exists():
        raise SystemExit(f"Missing {SRC}")

    print("Running VoLTE Drop/Fail RCA analysis", flush=True)
    findings = rca.run()
    FINDINGS.write_text(json.dumps(findings, indent=2, default=str))

    print("Building Call Drop_Fail RCA sheet workbook", flush=True)
    sheet_xlsx = build_rca_workbook(findings)

    print(f"Copy {SRC} -> {DEST}", flush=True)
    shutil.copy2(SRC, DEST)

    print("Grafting Call Drop_Fail RCA sheet", flush=True)
    graft_sheet(DEST, sheet_xlsx)

    shutil.copy2(DEST, LATEST)
    print(f"Wrote {DEST} ({DEST.stat().st_size / 1e6:.1f} MB)", flush=True)
    return DEST


if __name__ == "__main__":
    publish()
