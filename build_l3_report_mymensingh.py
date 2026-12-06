#!/usr/bin/env python3
"""L3 report for Mymensingh voice: Robi vs Grameenphone.

Source: Layer-3_Mymensingh_Voice.zip on branch Layer-3-message-analysis_Dhaka.
Robi files: 1_A, 1_B, 2_A, 2_B. GP files: 1-A_gp, 1-B_gp, 2-A_gp, 2-B_gp.
Same parameter list and section order as the Bogura report. Power is first.
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

import build_l3_report_bogra as bog

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / "output" / "L3_REPORT_FOR_MYMENSINGH.xlsx"

# Settings called out on the Summary sheet, in report order.
_SUMMARY_PARAMS = (
    ("Power", "p0_NominalPUSCH"),
    ("Power", "p0_NominalPUCCH"),
    ("Power", "alpha"),
    ("Power", "referenceSignalPower"),
    ("Power", "p_a"),
    ("Power", "p_b"),
    ("Idle mode", "s_NonIntraSearch"),
    ("Idle mode", "s_IntraSearch"),
    ("Idle mode", "q_RxLevMin"),
    ("Idle mode", "threshServingLow"),
    ("Idle mode", "t300"),
    ("Idle mode", "defaultPagingCycle"),
    ("Idle mode", "cellReselectionPriority"),
    ("Idle mode", "threshX_High"),
    ("Idle mode", "threshX_Low"),
    ("Mobility", "a3_Offset"),
    ("Mobility", "threshold_RSRP"),
    ("Frame structure", "subframeAssignment"),
    ("Frame structure", "specialSubframePatterns"),
    ("Frame structure", "ul_CyclicPrefixLength"),
    ("Security", "cipheringAlgorithm"),
    ("Security", "integrityProtAlgorithm"),
    ("Connected DRX", "onDurationTimer"),
    ("Connected DRX", "drx_InactivityTimer"),
    ("CQI and MIMO", "antennaPortsCount"),
)


def _first(text: str) -> str:
    line = (text or "").split("\n")[0].strip()
    return line if line and line != "—" else "not seen"


def _note(row: dict) -> str:
    if row["status"] == "Same (dominant)":
        return ""
    if row["status"] == "Robi only":
        return f"Seen on Robi ({_first(row['robi'])}). Not seen on GP."
    if row["status"] == "GP only":
        return f"Seen on GP ({_first(row['gp'])}). Not seen on Robi."
    return f"Robi dominant {_first(row['robi'])}. GP dominant {_first(row['gp'])}."


def _rows(values):
    saved = dict(bog._WHY)
    bog._WHY.clear()
    try:
        rows = bog._comparison_rows(values)
    finally:
        bog._WHY.update(saved)
    for row in rows:
        row["note"] = _note(row)
    return rows


def _thin():
    return Border(
        left=Side(style="thin", color="D9D9D9"),
        right=Side(style="thin", color="D9D9D9"),
        top=Side(style="thin", color="D9D9D9"),
        bottom=Side(style="thin", color="D9D9D9"),
    )


def _write_summary(ws, rows, msg_counts):
    ws.sheet_view.showGridLines = False
    ws["A1"] = "L3 REPORT FOR MYMENSINGH — voice"
    ws["A1"].font = Font(name="Calibri", size=20, bold=True, color="1F4E78")
    ws["A2"] = "Robi vs Grameenphone. The target is the difference, not alignment."
    ws["A2"].font = Font(name="Calibri", size=12, color="595959")
    robi_n = sum(msg_counts["Robi"].values())
    gp_n = sum(msg_counts["Grameenphone"].values())
    diff_n = sum(r["status"] != "Same (dominant)" for r in rows)
    ws["A3"] = (
        f"Source: Layer-3_Mymensingh_Voice.zip. "
        f"Robi {robi_n:,} messages (1_A, 1_B, 2_A, 2_B). "
        f"GP {gp_n:,} messages (1-A_gp, 1-B_gp, 2-A_gp, 2-B_gp). "
        f"{len(rows)} parameters. {diff_n} rows are not the same dominant value."
    )
    ws["A3"].alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells("A3:F3")
    ws.row_dimensions[3].height = 36

    headers = ("Section", "Parameters", "Different", "Robi only", "GP only", "Same")
    for col, header in enumerate(headers, 1):
        cell = ws.cell(5, col, header)
        cell.font = Font(name="Calibri", bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")
        cell.alignment = Alignment(horizontal="center")
    thin = _thin()
    row_i = 6
    for section in bog.COMPARE_SECTION_ORDER:
        part = [r for r in rows if r["section"] == section]
        if not part:
            continue
        values = (
            section,
            len(part),
            sum(r["status"] == "Different" for r in part),
            sum(r["status"] == "Robi only" for r in part),
            sum(r["status"] == "GP only" for r in part),
            sum(r["status"] == "Same (dominant)" for r in part),
        )
        for col, value in enumerate(values, 1):
            cell = ws.cell(row_i, col, value)
            cell.font = Font(name="Calibri", size=11, bold=(col == 1))
            cell.border = thin
            cell.alignment = Alignment(horizontal="center" if col > 1 else "left")
        row_i += 1

    start = row_i + 2
    ws.cell(start, 1, "Main settings").font = Font(name="Calibri", size=14, bold=True, color="1F4E78")
    focus_headers = ("Section", "Group", "Parameter", "Robi", "GP", "Status")
    for col, header in enumerate(focus_headers, 1):
        cell = ws.cell(start + 1, col, header)
        cell.font = Font(name="Calibri", bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")
    by_key: dict[tuple[str, str], list] = {}
    for row in rows:
        by_key.setdefault((row["section"], row["param"]), []).append(row)
    out_row = start + 2
    for section, param in _SUMMARY_PARAMS:
        matches = by_key.get((section, param), [])
        if param == "threshold_RSRP":
            matches = [r for r in matches if r["group"].startswith("Event A")]
        elif param == "cellReselectionPriority":
            matches = [r for r in matches if "Intra-freq" in r["group"] or "Serving" in r["group"]]
        elif param in {"threshX_High", "threshX_Low", "q_RxLevMin"}:
            matches = [r for r in matches if "Inter-freq" in r["group"] or (param == "q_RxLevMin" and "Intra-freq" in r["group"])]
            if param == "q_RxLevMin":
                matches = [r for r in by_key.get((section, param), []) if "Intra-freq" in r["group"]]
        if not matches:
            continue
        # One line per event for thresholds; otherwise the serving / intra row.
        for row in matches:
            values = (
                row["section"],
                row["group"],
                row["param"],
                _first(row["robi"]),
                _first(row["gp"]),
                row["status"],
            )
            for col, value in enumerate(values, 1):
                cell = ws.cell(out_row, col, value)
                cell.font = Font(name="Calibri", size=10, bold=(col == 6))
                cell.alignment = Alignment(wrap_text=True, vertical="top")
                cell.border = thin
            fill = {
                "Different": "FCE4D6",
                "Same (dominant)": "E2EFDA",
                "Robi only": "DDEBF7",
                "GP only": "FFF2CC",
            }.get(row["status"])
            if fill:
                ws.cell(out_row, 6).fill = PatternFill("solid", fgColor=fill)
            out_row += 1
    widths = (22, 36, 28, 42, 42, 18)
    for i, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.freeze_panes = "A6"
    ws.auto_filter.ref = f"A5:F{row_i - 1}"
    ws.row_dimensions[1].height = 28


def build(values, msg_counts, out_path: Path):
    rows = _rows(values)
    wb = Workbook()
    summary = wb.active
    summary.title = "Summary"
    _write_summary(summary, rows, msg_counts)

    comparison = wb.create_sheet("Comparison")
    bog._write_compare_sheet(comparison, rows)

    diff_rows = [r for r in rows if r["status"] in {"Different", "Robi only", "GP only"}]
    bog._write_compare_sheet(wb.create_sheet("Differences"), diff_rows)

    used = {"Summary", "Comparison", "Differences"}
    for section in bog.SECTION_ORDER:
        section_rows = [r for r in rows if r["section"] == section]
        if not section_rows:
            continue
        name = bog._sheet_name("", section)
        if name in used:
            name = name[:28] + " 2"
        used.add(name)
        bog._write_compare_sheet(wb.create_sheet(name), section_rows)
        section_diff = [r for r in section_rows if r["status"] in {"Different", "Robi only", "GP only"}]
        if not section_diff:
            continue
        dname = bog._sheet_name("Diff ", section)
        if dname in used:
            dname = ("D " + section)[:31]
        used.add(dname)
        bog._write_compare_sheet(wb.create_sheet(dname), section_diff)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    return rows, wb.sheetnames


def _markdown(rows, msg_counts) -> str:
    robi_n = sum(msg_counts["Robi"].values())
    gp_n = sum(msg_counts["Grameenphone"].values())
    lines = [
        "# L3 REPORT FOR MYMENSINGH — voice",
        "",
        "Robi vs Grameenphone from Layer-3_Mymensingh_Voice.zip.",
        "The target is the difference, not alignment.",
        "",
        f"Robi messages: {robi_n:,}. GP messages: {gp_n:,}.",
        f"Parameters: {len(rows)}. Rows that differ: {sum(r['status'] != 'Same (dominant)' for r in rows)}.",
        "",
        "| Section | Parameters | Different | Robi only | GP only | Same |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for section in bog.COMPARE_SECTION_ORDER:
        part = [r for r in rows if r["section"] == section]
        if not part:
            continue
        lines.append(
            "| {sec} | {n} | {d} | {ro} | {go} | {s} |".format(
                sec=section,
                n=len(part),
                d=sum(r["status"] == "Different" for r in part),
                ro=sum(r["status"] == "Robi only" for r in part),
                go=sum(r["status"] == "GP only" for r in part),
                s=sum(r["status"] == "Same (dominant)" for r in part),
            )
        )
    lines += ["", "## Main settings", ""]
    for section, param in _SUMMARY_PARAMS:
        matches = [r for r in rows if r["section"] == section and r["param"] == param]
        if param == "threshold_RSRP":
            matches = [r for r in matches if r["group"].startswith("Event A")]
        elif param == "q_RxLevMin":
            matches = [r for r in matches if "Intra-freq" in r["group"]]
        elif param == "cellReselectionPriority":
            matches = [r for r in matches if "Intra-freq" in r["group"] or "Serving" in r["group"]]
        elif param in {"threshX_High", "threshX_Low"}:
            matches = [r for r in matches if "Inter-freq" in r["group"]]
        for row in matches:
            lines.append(
                f"- {row['section']} / {row['group']} / {row['param']}: "
                f"Robi {_first(row['robi'])}; GP {_first(row['gp'])}; {row['status']}"
            )
    lines += [
        "",
        "## Read these two carefully",
        "",
        "Event A3 offset is close on both networks. The most common full handover profile on Robi and on GP is offset 1 dB, hysteresis 1 dB, time to trigger 320 ms, 4 cells, interval 240 ms, amount infinity. GP also has many −10 dB offsets, so the single-field dominant tips to −10 dB by a few samples.",
        "",
        "Event A4 is a real gap. Robi dominant is −124 dBm, one report, interval 5.12 s (76 of 93). GP dominant is −116 dBm, continuous reporting, interval 240 ms (36 of 49). The −114 dBm profile is not the dominant value on Robi in this voice log.",
        "",
        "SIB7 GERAN q-RxLevMin and threshX are in IRAT GERAN, not in the LTE serving or inter-frequency rows. GERAN q-RxLevMin 0 maps to −115 dBm.",
        "",
    ]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--l3-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()
    print(f"Scanning {args.l3_dir} ...")
    values, msg_counts, _events = bog.scan(args.l3_dir)
    rows, sheets = build(values, msg_counts, args.out)
    md = args.out.with_suffix(".md")
    md.write_text(_markdown(rows, msg_counts))
    print(f"Wrote {args.out}")
    print(f"Wrote {md}")
    print(f"  parameters: {len(rows)}")
    print(f"  not same: {sum(r['status'] != 'Same (dominant)' for r in rows)}")
    print(f"  sheets: {', '.join(sheets)}")
    for op, counts in msg_counts.items():
        print(f"  {op}: {sum(counts.values())} messages")


if __name__ == "__main__":
    main()
