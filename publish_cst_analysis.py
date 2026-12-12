#!/usr/bin/env python3
"""Add the CST Analysis sheet to the end of the Bogura Excel report.

Excel-only. Copies v2.42 and grafts one sheet. The rest of the package
is left byte-for-byte so drawings in the earlier sheets stay intact.
"""

from __future__ import annotations

import re
import shutil
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent
SRC_XLSX = ROOT / "Call Setup Time_CST dial to alert_Bogra.xlsx"
BASE_XLSX = ROOT / "output" / "Bogura_DriveTest_Report_v2.42.xlsx"
OUT_XLSX = ROOT / "output" / "Bogura_DriveTest_Report_v2.43.xlsx"
LATEST_XLSX = ROOT / "output" / "Bogura_DriveTest_Report.xlsx"
TMP_SHEET = ROOT / "output" / "_cst_analysis_sheet.xlsx"

SHEET_NAME = "CST Analysis"
SHEET_PART = "xl/worksheets/sheet19.xml"
SHEET_ID = "19"
SHEET_RID = "rId21"
LAST_COL = 13

NAVY = "1F4E79"
WHITE = "FFFFFF"
INK = "1A1A1A"
MUTED = "4A5568"
LIGHT = "F7F9FB"
CARD = "E8EEF4"
YELLOW = "FFF4CC"
SLOW = "FDEDEC"
OK = "E7F6EC"
AMBER = "FEF3E2"

THIN = Border(
    left=Side(style="thin", color="D0D7E2"),
    right=Side(style="thin", color="D0D7E2"),
    top=Side(style="thin", color="D0D7E2"),
    bottom=Side(style="thin", color="D0D7E2"),
)

CAUSE_ORDER = (
    "move_to_gsm",
    "called_not_volte",
    "robi_path",
    "shared_slow",
    "no_pair",
)
CAUSE_TITLE = {
    "move_to_gsm": "Move to GSM during setup",
    "called_not_volte": "Called phone not on VoLTE",
    "robi_path": "Robi path only",
    "shared_slow": "Shared slow point",
    "no_pair": "Other phones not in the file",
}


def _fill(hex_color: str) -> PatternFill:
    return PatternFill("solid", fgColor=hex_color)


def _font(size: int, bold: bool = False, color: str = INK) -> Font:
    return Font(name="Calibri", size=size, bold=bold, color=color)


def _write(ws, row: int, col: int, value, *, size=11, bold=False, color=INK,
           fill=None, align="left", wrap=True) -> None:
    if value is None:
        return
    if isinstance(value, str) and value == "":
        return
    cell = ws.cell(row, col, value)
    cell.font = _font(size, bold, color)
    cell.alignment = Alignment(wrap_text=wrap, vertical="center", horizontal=align)
    if fill:
        cell.fill = _fill(fill)
    cell.border = THIN


def _paint(ws, row: int, start: int, end: int, fill: str) -> None:
    for col in range(start, end + 1):
        cell = ws.cell(row, col)
        cell.fill = _fill(fill)
        cell.border = THIN
        cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="left")
        if cell.value == "":
            cell.value = None


def _merge_write(ws, row: int, start: int, end: int, value, *, size=11, bold=False,
                 color=INK, fill=LIGHT, height=None) -> None:
    ws.merge_cells(start_row=row, start_column=start, end_row=row, end_column=end)
    _write(ws, row, start, value, size=size, bold=bold, color=color, fill=fill)
    _paint(ws, row, start, end, fill)
    # Re-apply the text cell after paint so font and value stay.
    _write(ws, row, start, value, size=size, bold=bold, color=color, fill=fill)
    if height is not None:
        ws.row_dimensions[row].height = height


def _height(text: str, width: int, base: int = 22, per: int = 15, cap: int = 180) -> float:
    lines = 0
    for para in str(text).split("\n"):
        lines += max(1, (len(para) + width - 1) // max(1, width))
    return float(min(cap, max(base, 10 + lines * per)))


def _fmt_time(value) -> str:
    ts = pd.Timestamp(value)
    return ts.strftime("%Y-%m-%d %H:%M:%S.") + f"{int(ts.microsecond / 1000):03d}"


def _fmt_s(value) -> str:
    return f"{float(value):.3f}"


def _load() -> pd.DataFrame:
    df = pd.read_excel(SRC_XLSX, sheet_name="CST Raw")
    df["Time"] = pd.to_datetime(df["Time"])
    return df


def _completed_a(df: pd.DataFrame) -> pd.DataFrame:
    return df[
        df["Call Mode"].isin(["VoLTE", "SRVCC"])
        & df["Status"].eq("Completed")
        & df["Side"].eq("A")
    ].copy()


def _nearest_a(df: pd.DataFrame, operator: str, when) -> pd.Series | None:
    window = pd.Timedelta(seconds=5)
    sub = df[
        df["Home Operator"].eq(operator)
        & df["Side"].eq("A")
        & ((df["Time"] - when).abs() <= window)
    ]
    if sub.empty:
        return None
    sub = sub.copy()
    sub["dt"] = (sub["Time"] - when).abs()
    prefer = sub[sub["Status"].eq("Completed") & sub["Call Mode"].isin(["VoLTE", "SRVCC"])]
    pool = prefer if len(prefer) else sub
    return pool.sort_values(["dt", "Time"]).iloc[0]


def _robi_b(df: pd.DataFrame, row: pd.Series) -> pd.Series | None:
    start = row["Time"]
    end = row["Time"] + pd.Timedelta(seconds=float(row["CST (S)"]) + 4)
    sub = df[
        df["Home Operator"].eq("Robi")
        & df["Side"].eq("B")
        & (df["Time"] >= start)
        & (df["Time"] <= end)
    ]
    if sub.empty:
        return None
    sub = sub.copy()
    target = row["Time"] + pd.Timedelta(seconds=float(row["CST (S)"]))
    sub["dt"] = (sub["Time"] - target).abs()
    return sub.sort_values(["dt", "Time"]).iloc[0]


def _slow_neighbours(gp, bl) -> list[tuple[str, float]]:
    found = []
    for name, row in (("Grameenphone", gp), ("Banglalink", bl)):
        if row is None:
            continue
        cst = float(row["CST (S)"])
        if cst >= 5:
            found.append((name, cst))
    return found


def _classify(row: pd.Series, gp, bl) -> str:
    if row["Call Mode"] == "SRVCC":
        return "move_to_gsm"
    if str(row["Call Mode B Side"]) in ("CS", "CSFB"):
        return "called_not_volte"
    both = gp is not None and bl is not None
    if both and float(gp["CST (S)"]) < 5 and float(bl["CST (S)"]) < 5:
        return "robi_path"
    if _slow_neighbours(gp, bl):
        return "shared_slow"
    return "no_pair"


def _party_sentence(name: str, row) -> str:
    if row is None:
        return f"No {name} A-party call starts within 5 seconds of this dial."
    mode = row["Call Mode"]
    status = row["Status"]
    cst = _fmt_s(row["CST (S)"])
    return (
        f"{name} A party starts at {_fmt_time(row['Time'])}. "
        f"Call mode {mode}, status {status}, setup {cst} s, session {row['Raw Session Id']}."
    )


def _b_sentence(b) -> str:
    if b is None:
        return (
            "No Robi B-party row starts between this dial and 4 seconds after the alert."
        )
    cst = float(b["CST (S)"])
    tail = (
        "Its own setup is under 5 seconds, so the long wait is on the A party before the alert."
        if cst < 5
        else "Its own setup is also 5 seconds or more."
    )
    return (
        f"Robi B party starts at {_fmt_time(b['Time'])}. "
        f"Call mode {b['Call Mode']}, status {b['Status']}, setup {_fmt_s(cst)} s, "
        f"session {b['Raw Session Id']}. {tail}"
    )


def _place_sentence(gp, bl) -> str:
    slow = _slow_neighbours(gp, bl)
    both = gp is not None and bl is not None
    if both and not slow:
        return (
            "Grameenphone and Banglalink both finish in under 5 seconds at this second, "
            "so the road is carrying those calls."
        )
    if slow and both:
        bits = " and ".join(f"{name} took {_fmt_s(cst)} s" for name, cst in slow)
        return f"{bits}, which is also 5 seconds or more."
    if slow and not both:
        name, cst = slow[0]
        other = "Banglalink" if name == "Grameenphone" else "Grameenphone"
        return (
            f"{name} took {_fmt_s(cst)} s, which is also 5 seconds or more. "
            f"No {other} A-party call starts within 5 seconds, so that phone is not compared."
        )
    missing = []
    if gp is None:
        missing.append("Grameenphone")
    if bl is None:
        missing.append("Banglalink")
    if len(missing) == 2:
        return "Neither Grameenphone nor Banglalink has an A-party call within 5 seconds, so this point is not compared."
    present = "Grameenphone" if gp is not None else "Banglalink"
    present_row = gp if gp is not None else bl
    return (
        f"{present} finishes in {_fmt_s(present_row['CST (S)'])} s. "
        f"No {missing[0]} A-party call starts within 5 seconds, so that phone is not compared."
    )


def _reason(row, gp, bl, b, cause: str) -> str:
    place = _place_sentence(gp, bl)
    bside = str(row["Call Mode B Side"])
    if b is None:
        bbit = "No Robi B-party row starts in this setup window."
    elif float(b["CST (S)"]) < 5:
        bbit = (
            f"The Robi B party sets up in {_fmt_s(b['CST (S)'])} s once it starts, "
            f"so the long wait is on the A party before the alert."
        )
    else:
        bbit = f"The Robi B party also takes {_fmt_s(b['CST (S)'])} s."
    if cause == "move_to_gsm":
        lead = (
            f"The call moves from LTE to GSM before it alerts. Call mode is SRVCC, "
            f"so the setup time includes that handover. The called side is recorded as {bside}."
        )
    elif cause == "called_not_volte":
        lead = (
            f"The called phone is not on VoLTE. This side is VoLTE and the called side is {bside}, "
            f"so the caller waits while the other phone answers on circuit voice."
        )
    elif cause == "robi_path":
        extra = ""
        if bside == "SRVCC":
            extra = " The called side is recorded as SRVCC, so the other phone moved from LTE to GSM."
        lead = "Both Robi ends are recorded on a VoLTE start." + extra
    elif cause == "shared_slow":
        lead = (
            f"This is not a Robi-only delay. Call mode is {row['Call Mode']} and the called side is {bside}."
        )
    else:
        lead = (
            f"Call mode is {row['Call Mode']} and the called side is {bside}. "
            f"A full comparison with both other phones is not in the file at this second."
        )
    return f"{lead} {bbit} {place}"


def _solution(row, gp, bl, cause: str) -> str:
    slow = _slow_neighbours(gp, bl)
    both_fast = gp is not None and bl is not None and not slow
    slow_bit = ""
    if slow:
        slow_bit = " " + " ".join(
            f"{name} also took {_fmt_s(cst)} s at this second, so check coverage and quality here for {name} as well."
            for name, cst in slow
        )
    if cause == "move_to_gsm":
        if both_fast:
            return (
                "Keep this call on LTE until it alerts. Check why the serving cell hands the setup to GSM. "
                "Grameenphone and Banglalink complete in under 5 seconds at this second, so a move to 2G "
                "is not needed to set the call up."
            )
        return (
            "Keep this call on LTE until it alerts, and check why the serving cell hands the setup to GSM."
            + slow_bit
        )
    if cause == "called_not_volte":
        base = (
            f"Set the called phone to answer on VoLTE. A called side of {row['Call Mode B Side']} "
            f"makes the caller wait before the alert."
        )
        if both_fast:
            return (
                base + " Grameenphone and Banglalink finish in under 5 seconds at this point, "
                "so the first action is the called phone, not a new site."
            )
        return base + slow_bit
    if cause == "robi_path":
        return (
            "Check the Robi path from the invite to the alert, and the voice bearer on the serving LTE cell "
            "at this point. Grameenphone and Banglalink complete in a few seconds here, so the first action "
            "is the Robi setup, not a new site."
        )
    if cause == "shared_slow":
        bits = []
        for name, other in (("Grameenphone", gp), ("Banglalink", bl)):
            if other is None or float(other["CST (S)"]) < 5:
                continue
            bits.append(f"{name} took {_fmt_s(other['CST (S)'])} s on {other['Call Mode']}")
        detail = " and ".join(bits) if bits else "another operator also took 5 seconds or more"
        names = " and ".join(name for name, _cst in slow) if slow else "the other operator"
        return (
            f"Treat this point as a common slow setup. {detail}. "
            f"Check coverage and quality for {names} at this point. "
            f"A change on the Robi core alone does not explain that setup time at the same second."
        )
    return (
        "The other phones were not both in the file within 5 seconds, so the place is still open. "
        "Check the Robi serving cell at this time, and check whether the called phone stayed on VoLTE."
        + slow_bit
    )


def _band_counts(series: pd.Series) -> list[int]:
    cuts = [2, 5, 10, 15, 20]
    labels_hi = cuts + [None]
    prev = None
    counts = []
    for hi in labels_hi:
        if prev is None:
            counts.append(int((series < hi).sum()))
        elif hi is None:
            counts.append(int((series >= prev).sum()))
        else:
            counts.append(int(((series >= prev) & (series < hi)).sum()))
        prev = hi
    return counts


def _summary_rows(completed: pd.DataFrame) -> list[dict]:
    rows = []
    for operator in ("Robi", "Banglalink", "Grameenphone"):
        sub = completed[completed["Home Operator"].eq(operator)]
        cst = sub["CST (S)"]
        slow = int((cst >= 5).sum())
        rows.append({
            "operator": operator,
            "n": int(len(sub)),
            "volte": int(sub["Call Mode"].eq("VoLTE").sum()),
            "srvcc": int(sub["Call Mode"].eq("SRVCC").sum()),
            "median": float(cst.median()),
            "mean": float(cst.mean()),
            "slow": slow,
            "share": slow / len(sub) if len(sub) else 0,
            "longest": float(cst.max()),
            "bands": _band_counts(cst),
        })
    return rows


def _calls(df: pd.DataFrame) -> list[dict]:
    completed = _completed_a(df)
    robi = completed[
        completed["Home Operator"].eq("Robi") & (completed["CST (S)"] >= 5)
    ].sort_values(["CST (S)", "Time"], ascending=[False, True])
    calls = []
    for _, row in robi.iterrows():
        gp = _nearest_a(df, "Grameenphone", row["Time"])
        bl = _nearest_a(df, "Banglalink", row["Time"])
        b = _robi_b(df, row)
        cause = _classify(row, gp, bl)
        calls.append({
            "row": row,
            "gp": gp,
            "bl": bl,
            "b": b,
            "cause": cause,
            "reason": _reason(row, gp, bl, b, cause),
            "solution": _solution(row, gp, bl, cause),
        })
    return calls


def _timeline(call: dict) -> list[tuple[pd.Timestamp, str, str | None, str | None]]:
    row = call["row"]
    b = call["b"]
    events: list[tuple[pd.Timestamp, str, str | None, str | None]] = []
    a_start = (
        f"{_fmt_time(row['Time'])}  A party Robi starts the call. "
        f"Call mode {row['Call Mode']}. The called side is recorded as {row['Call Mode B Side']}. "
        f"Session {row['Raw Session Id']}."
    )
    events.append((pd.Timestamp(row["Time"]), "a", a_start, None))
    alert_at = pd.Timestamp(row["Time"]) + pd.Timedelta(seconds=float(row["CST (S)"]))
    a_alert = (
        f"{_fmt_time(alert_at)}  A party alerts. The setup took {_fmt_s(row['CST (S)'])} s. "
        f"Status Completed."
    )
    if b is None:
        missing = (
            f"{_fmt_time(alert_at)}  No Robi B-party row starts between this dial and "
            f"4 seconds after the alert."
        )
        events.append((alert_at, "a_alert", a_alert, missing))
    else:
        events.append((alert_at, "a_alert", a_alert, None))
    if b is not None:
        b_start = (
            f"{_fmt_time(b['Time'])}  B party Robi starts. "
            f"Call mode {b['Call Mode']}. Status {b['Status']}. Session {b['Raw Session Id']}."
        )
        events.append((pd.Timestamp(b["Time"]), "b", None, b_start))
        b_alert_at = pd.Timestamp(b["Time"]) + pd.Timedelta(seconds=float(b["CST (S)"]))
        b_alert = (
            f"{_fmt_time(b_alert_at)}  B party alerts. Its own setup took {_fmt_s(b['CST (S)'])} s."
        )
        events.append((b_alert_at, "b", None, b_alert))
    events.sort(key=lambda item: (item[0], 0 if item[1].startswith("a") else 1))
    return events


def _neighbour_fill(row) -> str:
    if row is None:
        return AMBER
    return OK if float(row["CST (S)"]) < 5 else SLOW


def _label_row(ws, row: int, label: str, value: str, fill: str = LIGHT) -> int:
    _write(ws, row, 1, label, size=11, bold=True, fill=CARD)
    _paint(ws, row, 1, 1, CARD)
    _write(ws, row, 1, label, size=11, bold=True, fill=CARD)
    _merge_write(ws, row, 2, LAST_COL, value, size=11, fill=fill,
                 height=_height(value, 150, base=32, per=15, cap=160))
    return row + 1


def _build_sheet(summary: list[dict], calls: list[dict]) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = SHEET_NAME
    widths = [26, 18, 14, 16, 14, 16, 14, 16, 14, 18, 14, 16, 32]
    for i, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.sheet_view.showGridLines = False
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.tabColor = NAVY
    ws.oddHeader.left.text = "Bogura drive test  ·  CST Analysis  ·  Excel v2.43"
    ws.freeze_panes = "A2"

    row = 1
    _merge_write(
        ws, row, 1, LAST_COL,
        "CST Analysis  ·  A-party completed calls, VoLTE and SRVCC together",
        size=18, bold=True, color=WHITE, fill=NAVY, height=32,
    )
    row += 1
    intro = (
        "Filter: Home operator as named, call mode VoLTE or SRVCC, status Completed, side A. "
        "SRVCC is counted with VoLTE because the call starts on VoLTE and then moves to GSM. "
        "The three phones start together. Grameenphone and Banglalink are matched by start time, "
        "within 5 seconds, because the called number is not shared across operators. "
        "The closest A-party start is used. A completed VoLTE or SRVCC row is preferred when one is inside that window."
    )
    _merge_write(ws, row, 1, LAST_COL, intro, size=11, fill=YELLOW,
                 height=_height(intro, 160, base=48, per=16, cap=120))
    row += 2

    _merge_write(
        ws, row, 1, LAST_COL,
        "Summary  ·  A-party completed calls",
        size=14, bold=True, color=WHITE, fill=NAVY, height=24,
    )
    row += 1
    headers = [
        "Operator", "Completed calls", "VoLTE", "SRVCC", "Median (s)", "Average (s)",
        "5 s or more", "Share", "Longest (s)", "", "", "", "",
    ]
    for col, text in enumerate(headers, start=1):
        if not text:
            continue
        _write(ws, row, col, text, size=11, bold=True, color=WHITE, fill=NAVY)
        _paint(ws, row, col, col, NAVY)
        _write(ws, row, col, text, size=11, bold=True, color=WHITE, fill=NAVY)
    ws.row_dimensions[row].height = 22
    row += 1
    for item in summary:
        values = [
            item["operator"],
            f"{item['n']:,}",
            f"{item['volte']:,}",
            f"{item['srvcc']:,}",
            f"{item['median']:.3f}",
            f"{item['mean']:.3f}",
            f"{item['slow']:,}",
            f"{item['share'] * 100:.1f}%",
            f"{item['longest']:.3f}",
        ]
        fill = SLOW if item["operator"] == "Robi" else LIGHT
        for col, text in enumerate(values, start=1):
            _write(ws, row, col, text, size=11, bold=(col == 1), fill=fill)
        ws.row_dimensions[row].height = 20
        row += 1

    row += 1
    _merge_write(
        ws, row, 1, LAST_COL,
        "Setup time bands  ·  same A-party completed calls",
        size=14, bold=True, color=WHITE, fill=NAVY, height=24,
    )
    row += 1
    band_headers = [
        "Operator", "Under 2 s", "2 s to under 5 s", "5 s to under 10 s",
        "10 s to under 15 s", "15 s to under 20 s", "20 s or more",
    ]
    for col, text in enumerate(band_headers, start=1):
        _write(ws, row, col, text, size=11, bold=True, color=WHITE, fill=NAVY)
        _paint(ws, row, col, col, NAVY)
        _write(ws, row, col, text, size=11, bold=True, color=WHITE, fill=NAVY)
    ws.row_dimensions[row].height = 30
    row += 1
    for item in summary:
        values = [item["operator"]] + [f"{n:,}" for n in item["bands"]]
        fill = SLOW if item["operator"] == "Robi" else LIGHT
        for col, text in enumerate(values, start=1):
            _write(ws, row, col, text, size=11, bold=(col == 1), fill=fill)
        # Check the band total equals the call count.
        if sum(item["bands"]) != item["n"]:
            raise SystemExit(f"Band total mismatch for {item['operator']}")
        ws.row_dimensions[row].height = 20
        row += 1

    row += 1
    _merge_write(
        ws, row, 1, LAST_COL,
        "Robi calls of 5 seconds or more  ·  why the setup was long",
        size=14, bold=True, color=WHITE, fill=NAVY, height=24,
    )
    row += 1
    for col, text in enumerate(("Cause", "Calls", "What it means"), start=1):
        _write(ws, row, col, text, size=11, bold=True, color=WHITE, fill=NAVY)
    _paint(ws, row, 1, LAST_COL, NAVY)
    for col, text in enumerate(("Cause", "Calls", "What it means"), start=1):
        span_end = 1 if col == 1 else (2 if col == 2 else LAST_COL)
        # Headers are rewritten after the full paint. "What it means" is merged below.
        _write(ws, row, col, text, size=11, bold=True, color=WHITE, fill=NAVY)
    ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=LAST_COL)
    ws.row_dimensions[row].height = 22
    row += 1
    meanings = {
        "move_to_gsm": "Call mode is SRVCC. The setup includes the handover from LTE to GSM before the alert.",
        "called_not_volte": "Call mode is VoLTE and the called side is CS or CSFB. The caller waits while the other phone leaves LTE.",
        "robi_path": "The Robi call stays on a VoLTE start, and Grameenphone and Banglalink both finish in under 5 seconds at the same second.",
        "shared_slow": "Grameenphone or Banglalink also takes 5 seconds or more within 5 seconds of this dial. The call is not SRVCC, and the called side is not CS or CSFB.",
        "no_pair": "One or both of the other phones has no A-party call within 5 seconds. The call is not SRVCC, and the called side is not CS or CSFB.",
    }
    from collections import Counter
    counts = Counter(call["cause"] for call in calls)
    if sum(counts.values()) != len(calls):
        raise SystemExit("Cause count does not match the call list")
    for key in CAUSE_ORDER:
        meaning = meanings[key]
        _write(ws, row, 1, CAUSE_TITLE[key], size=11, bold=True, fill=CARD)
        _write(ws, row, 2, str(counts.get(key, 0)), size=11, fill=LIGHT)
        _merge_write(ws, row, 3, LAST_COL, meaning, size=11, fill=LIGHT, height=32)
        row += 1

    row += 1
    group = (
        "What to do, from the 51 Robi calls. "
        "Where the called side is CS or CSFB, set that phone to answer on VoLTE. "
        "Where the call mode is SRVCC and the other operators finish in under 5 seconds, keep the Robi call on LTE until it alerts and check the early handover to GSM. "
        "Where both other operators finish in under 5 seconds and both Robi ends stay on VoLTE, check the Robi path from the invite to the alert and the voice bearer on the serving LTE cell. "
        "Where Grameenphone or Banglalink also takes 5 seconds or more, treat the point as a common slow setup and check coverage there as well. "
        "Voice Layer 3 for these completed calls is not in the uploaded Bogura logs. "
        "Each call below still has the A party and the B party in one time order, taken from the call-setup file. "
        "The shaded row in that time order is the A-party alert, after a setup of 5 seconds or more."
    )
    _merge_write(ws, row, 1, LAST_COL, group, size=11, fill=YELLOW,
                 height=_height(group, 160, base=72, per=16, cap=160))
    row += 2

    _merge_write(
        ws, row, 1, LAST_COL,
        f"All {len(calls)} Robi calls that took 5 seconds or more, longest setup first",
        size=14, bold=True, color=WHITE, fill=NAVY, height=24,
    )
    row += 1
    index_headers = [
        "#", "Time", "Setup (s)", "Call mode", "Called side", "Session",
        "Latitude", "Longitude", "GP (s)", "BL (s)", "Robi B (s)", "Cause", "Campaign",
    ]
    for col, text in enumerate(index_headers, start=1):
        _write(ws, row, col, text, size=10, bold=True, color=WHITE, fill=NAVY, wrap=True)
        _paint(ws, row, col, col, NAVY)
        _write(ws, row, col, text, size=10, bold=True, color=WHITE, fill=NAVY, wrap=True)
    ws.row_dimensions[row].height = 32
    ws.auto_filter.ref = f"A{row}:{get_column_letter(LAST_COL)}{row + len(calls)}"
    ws.auto_filter.ref = f"A{row}:{get_column_letter(LAST_COL)}{row + len(calls)}"
    header_row = row
    row += 1
    for i, call in enumerate(calls, start=1):
        src = call["row"]
        gp = call["gp"]
        bl = call["bl"]
        b = call["b"]
        values = [
            str(i),
            _fmt_time(src["Time"]),
            _fmt_s(src["CST (S)"]),
            str(src["Call Mode"]),
            str(src["Call Mode B Side"]),
            str(src["Raw Session Id"]),
            f"{float(src['Latitude']):.5f}",
            f"{float(src['Longitude']):.5f}",
            "" if gp is None else _fmt_s(gp["CST (S)"]),
            "" if bl is None else _fmt_s(bl["CST (S)"]),
            "" if b is None else _fmt_s(b["CST (S)"]),
            CAUSE_TITLE[call["cause"]],
            str(src["Campaign"]),
        ]
        fill = SLOW if float(src["CST (S)"]) >= 15 else AMBER if float(src["CST (S)"]) >= 10 else LIGHT
        for col, text in enumerate(values, start=1):
            if text == "":
                _paint(ws, row, col, col, fill)
            else:
                _write(ws, row, col, text, size=10, fill=fill)
        ws.row_dimensions[row].height = 18
        row += 1
    # Filter must cover the header and the 51 rows, and must not swallow the detail below.
    ws.auto_filter.ref = f"A{header_row}:{get_column_letter(LAST_COL)}{header_row + len(calls)}"
    row += 2

    _merge_write(
        ws, row, 1, LAST_COL,
        "Each call  ·  Grameenphone, Banglalink, A party, B party, reason, and solution",
        size=14, bold=True, color=WHITE, fill=NAVY, height=24,
    )
    row += 2

    for i, call in enumerate(calls, start=1):
        src = call["row"]
        title = (
            f"Call {i} of {len(calls)}  ·  {_fmt_time(src['Time'])}  ·  "
            f"setup {_fmt_s(src['CST (S)'])} s  ·  {src['Call Mode']}, called side {src['Call Mode B Side']}  ·  "
            f"{CAUSE_TITLE[call['cause']]}"
        )
        _merge_write(ws, row, 1, LAST_COL, title, size=13, bold=True, color=WHITE, fill=NAVY, height=28)
        row += 1
        row = _label_row(ws, row, "Time", _fmt_time(src["Time"]))
        row = _label_row(ws, row, "Setup time", f"{_fmt_s(src['CST (S)'])} s", fill=SLOW)
        row = _label_row(ws, row, "Call mode", str(src["Call Mode"]))
        row = _label_row(ws, row, "Called side", str(src["Call Mode B Side"]))
        row = _label_row(ws, row, "Status", str(src["Status"]))
        row = _label_row(ws, row, "Session", str(src["Raw Session Id"]))
        row = _label_row(
            ws, row, "Location",
            f"Latitude {float(src['Latitude']):.5f}, longitude {float(src['Longitude']):.5f}.",
        )
        row = _label_row(
            ws, row, "Collection",
            f"{src['Collection']}. Campaign {src['Campaign']}.",
        )
        row = _label_row(ws, row, "Grameenphone", _party_sentence("Grameenphone", call["gp"]), fill=_neighbour_fill(call["gp"]))
        row = _label_row(ws, row, "Banglalink", _party_sentence("Banglalink", call["bl"]), fill=_neighbour_fill(call["bl"]))
        row = _label_row(ws, row, "Robi B party", _b_sentence(call["b"]))
        row = _label_row(ws, row, "Reason", call["reason"], fill=YELLOW)
        row = _label_row(ws, row, "Solution", call["solution"], fill=OK)
        l3_head = (
            "A party and B party in one time order. "
            "Decoded Layer 3 messages for this completed call are not in the uploaded Bogura logs. "
            "The rows below come from the call-setup file. A blank cell means that party had no event at that time. "
            "The shaded row is the A-party alert."
        )
        _merge_write(ws, row, 1, LAST_COL, l3_head, size=11, bold=True, color=WHITE, fill=NAVY,
                     height=_height(l3_head, 160, base=36, per=15, cap=80))
        row += 1
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
        ws.merge_cells(start_row=row, start_column=7, end_row=row, end_column=LAST_COL)
        _write(ws, row, 1, "A party", size=12, bold=True, color=WHITE, fill=NAVY)
        _write(ws, row, 7, "B party", size=12, bold=True, color=WHITE, fill=NAVY)
        _paint(ws, row, 1, 6, NAVY)
        _paint(ws, row, 7, LAST_COL, NAVY)
        _write(ws, row, 1, "A party", size=12, bold=True, color=WHITE, fill=NAVY)
        _write(ws, row, 7, "B party", size=12, bold=True, color=WHITE, fill=NAVY)
        ws.row_dimensions[row].height = 22
        row += 1
        for _ts, kind, a_txt, b_txt in _timeline(call):
            fill = SLOW if kind == "a_alert" else LIGHT
            if a_txt:
                ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
                _write(ws, row, 1, a_txt, size=10, fill=fill)
            else:
                ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
            _paint(ws, row, 1, 6, fill)
            if a_txt:
                _write(ws, row, 1, a_txt, size=10, fill=fill)
            if b_txt:
                ws.merge_cells(start_row=row, start_column=7, end_row=row, end_column=LAST_COL)
                _write(ws, row, 7, b_txt, size=10, fill=fill)
            else:
                ws.merge_cells(start_row=row, start_column=7, end_row=row, end_column=LAST_COL)
            _paint(ws, row, 7, LAST_COL, fill)
            if b_txt:
                _write(ws, row, 7, b_txt, size=10, fill=fill)
            shown = a_txt or b_txt or ""
            ws.row_dimensions[row].height = _height(shown, 90, base=28, per=14, cap=70)
            row += 1
        row += 1

    ws.row_dimensions[1].height = 32
    if TMP_SHEET.exists():
        TMP_SHEET.unlink()
    wb.save(TMP_SHEET)


def _xml_text(text: str) -> str:
    return (
        text.replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", '"')
        .replace("&apos;", "'")
        .replace("&amp;", "&")
    )


def _shared_strings(parts: dict[str, bytes]) -> list[str]:
    raw = parts.get("xl/sharedStrings.xml")
    if not raw:
        return []
    text = raw.decode("utf-8")
    strings = []
    for body in re.findall(r"<si>(.*?)</si>", text, re.S):
        parts_t = re.findall(r"<t[^>]*>(.*?)</t>", body, re.S)
        strings.append("".join(_xml_text(t) for t in parts_t) if parts_t else "")
    return strings


def _list_style_children(block: str, tag: str) -> list[str]:
    match = re.search(rf"<{tag}\b[^>]*>(.*?)</{tag}>", block, re.S)
    if not match:
        return []
    inner = match.group(1)
    singular = {"fonts": "font", "fills": "fill", "borders": "border", "cellXfs": "xf"}[tag]
    if singular == "xf":
        return re.findall(r"<xf\b[^>]*/>|<xf\b[^>]*>.*?</xf>", inner, re.S)
    return re.findall(rf"<{singular}\b[^>]*>.*?</{singular}>", inner, re.S)


def _merge_styles(dest_styles: str, temp_styles: str, sheet_xml: str) -> tuple[str, str]:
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

    def sub_id(attr: str, off: int, text: str) -> str:
        return re.sub(
            rf'{attr}="(\d+)"',
            lambda m: f'{attr}="{int(m.group(1)) + off}"',
            text,
            count=1,
        )

    def remap_xf(xf: str) -> str:
        out = sub_id("borderId", border_off, sub_id("fillId", fill_off, sub_id("fontId", font_off, xf)))
        if 'wrapText="' in out:
            return out
        if "<alignment " in out:
            return out.replace("<alignment ", '<alignment wrapText="1" ', 1)
        if out.rstrip().endswith("/>"):
            return re.sub(
                r"\s*/>\s*$",
                ' applyAlignment="1"><alignment wrapText="1" horizontal="left" vertical="center"/></xf>',
                out,
                count=1,
            )
        if "</xf>" in out:
            out = out.replace("</xf>", '<alignment wrapText="1" horizontal="left" vertical="center"/></xf>', 1)
            if "applyAlignment=" not in out:
                out = out.replace("<xf ", '<xf applyAlignment="1" ', 1)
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
    sheet_xml = re.sub(r'\bs="(\d+)"', lambda m: f's="{int(m.group(1)) + xf_off}"', sheet_xml)
    return merged, sheet_xml


def _inline_shared_strings(sheet_xml: str, strings: list[str]) -> str:
    pattern = re.compile(r'<c([^>]*?)\st="s"([^>]*)><v>(\d+)</v></c>')

    def repl(match: re.Match) -> str:
        value = strings[int(match.group(3))] if int(match.group(3)) < len(strings) else ""
        if value == "":
            raise SystemExit("Refusing an empty inline string in CST Analysis")
        attrs = match.group(1) + match.group(2)
        return f'<c{attrs} t="inlineStr"><is><t xml:space="preserve">{escape(value)}</t></is></c>'

    return pattern.sub(repl, sheet_xml)


def _graft() -> None:
    if OUT_XLSX.exists():
        OUT_XLSX.unlink()
    shutil.copyfile(BASE_XLSX, OUT_XLSX)
    with zipfile.ZipFile(OUT_XLSX) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}
    with zipfile.ZipFile(TMP_SHEET) as zf:
        sheet_parts = {name: zf.read(name) for name in zf.namelist()}

    workbook = parts["xl/workbook.xml"].decode("utf-8")
    rels = parts["xl/_rels/workbook.xml.rels"].decode("utf-8")
    if f'sheetId="{SHEET_ID}"' in workbook or f'Id="{SHEET_RID}"' in rels:
        raise SystemExit("sheet id or relationship id already used")
    if SHEET_PART in parts:
        raise SystemExit("sheet19 already exists")

    temp_wb = sheet_parts["xl/workbook.xml"].decode("utf-8")
    temp_rels = sheet_parts["xl/_rels/workbook.xml.rels"].decode("utf-8")
    rid = re.search(r'name="' + re.escape(SHEET_NAME) + r'"[^>]*r:id="(rId\d+)"', temp_wb)
    if rid is None:
        raise SystemExit("temp workbook has no CST Analysis sheet")
    target = re.search(
        rf'Id="{rid.group(1)}"[^>]*Target="([^"]+)"|Target="([^"]+)"[^>]*Id="{rid.group(1)}"',
        temp_rels,
    )
    raw_target = target.group(1) or target.group(2)
    sheet_target = raw_target.lstrip("/")
    if sheet_target.startswith("worksheets/"):
        sheet_target = "xl/" + sheet_target
    sheet_xml = sheet_parts[sheet_target].decode("utf-8")
    strings = _shared_strings(sheet_parts)
    if strings:
        sheet_xml = _inline_shared_strings(sheet_xml, strings)
    if 't="s"' in sheet_xml:
        raise SystemExit("shared strings remain in the CST sheet")

    dest_styles = parts["xl/styles.xml"].decode("utf-8")
    temp_styles = sheet_parts["xl/styles.xml"].decode("utf-8")
    dest_styles, sheet_xml = _merge_styles(dest_styles, temp_styles, sheet_xml)
    parts["xl/styles.xml"] = dest_styles.encode("utf-8")
    parts[SHEET_PART] = sheet_xml.encode("utf-8")

    workbook = workbook.replace(
        '<sheet name="_ChartData"',
        f'<sheet name="{SHEET_NAME}" sheetId="{SHEET_ID}" state="visible" r:id="{SHEET_RID}" />'
        '<sheet name="_ChartData"',
        1,
    )
    parts["xl/workbook.xml"] = workbook.encode("utf-8")
    rels = rels.replace(
        "</Relationships>",
        '<Relationship Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        f'Target="/{SHEET_PART}" Id="{SHEET_RID}" /></Relationships>',
        1,
    )
    parts["xl/_rels/workbook.xml.rels"] = rels.encode("utf-8")
    content = parts["[Content_Types].xml"].decode("utf-8")
    content = content.replace(
        "</Types>",
        f'<Override PartName="/{SHEET_PART}" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml" />'
        "</Types>",
        1,
    )
    parts["[Content_Types].xml"] = content.encode("utf-8")

    core = parts["docProps/core.xml"].decode("utf-8")
    note = " CST Analysis lists A-party completed VoLTE and SRVCC calls, and every Robi setup of 5 seconds or more."
    if "CST Analysis" not in core:
        core = core.replace("</dc:description>", note + "</dc:description>", 1)
        parts["docProps/core.xml"] = core.encode("utf-8")

    with zipfile.ZipFile(OUT_XLSX, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in parts.items():
            zf.writestr(name, data)
    shutil.copyfile(OUT_XLSX, LATEST_XLSX)


def _assert_unchanged() -> None:
    with zipfile.ZipFile(BASE_XLSX) as old, zipfile.ZipFile(OUT_XLSX) as new:
        skip = {
            "xl/styles.xml",
            "xl/workbook.xml",
            "xl/_rels/workbook.xml.rels",
            "[Content_Types].xml",
            "docProps/core.xml",
        }
        for name in old.namelist():
            if name in skip:
                continue
            if old.read(name) != new.read(name):
                raise SystemExit(f"Unexpected change in {name}")
        if SHEET_PART not in new.namelist():
            raise SystemExit("CST sheet part missing")


def main() -> None:
    df = _load()
    completed = _completed_a(df)
    summary = _summary_rows(completed)
    calls = _calls(df)
    if len(calls) != 51:
        raise SystemExit(f"Expected 51 Robi calls of 5 seconds or more, found {len(calls)}")
    sessions = {str(call["row"]["Raw Session Id"]) for call in calls}
    if len(sessions) != 51:
        raise SystemExit("Session ids are not unique across the 51 calls")
    for call in calls:
        for label, text in (("reason", call["reason"]), ("solution", call["solution"])):
            if "..." in text or "…" in text or re.search(r"\bYES\b", text):
                raise SystemExit(f"Bad token in {label}: {text[:80]}")
            if not text.endswith("."):
                raise SystemExit(f"{label} does not finish the sentence")
    print("operators")
    for item in summary:
        print(
            f"  {item['operator']}: n={item['n']} volte={item['volte']} srvcc={item['srvcc']} "
            f"median={item['median']:.3f} mean={item['mean']:.3f} slow={item['slow']} "
            f"share={item['share']*100:.1f}% longest={item['longest']:.3f} bands={item['bands']}"
        )
    from collections import Counter
    print("causes", Counter(call["cause"] for call in calls))
    print("longest", _fmt_time(calls[0]["row"]["Time"]), calls[0]["reason"][:180])
    _build_sheet(summary, calls)
    _graft()
    _assert_unchanged()
    print("wrote", OUT_XLSX, OUT_XLSX.stat().st_size)


if __name__ == "__main__":
    main()
