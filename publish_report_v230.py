#!/usr/bin/env python3
"""Publish Bogura Drive-Test Report v2.30.

Starts from v2.29 (Call Drop_Fail RCA already present) and grafts two new sheets
from the L3 Bogura workstream:

- ``L3 parameter report`` — Robi vs GP L3 parameter comparison (Differences + summary)
- ``Volte Call Analysis`` — VoLTE CST segments, timings, and call list
"""
from __future__ import annotations

import re
import shutil
import zipfile
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

REPORT_VERSION = "2.30"
SRC = Path("output/Bogura_DriveTest_Report_v2.29.xlsx")
DEST = Path(f"output/Bogura_DriveTest_Report_v{REPORT_VERSION}.xlsx")
LATEST = Path("output/Bogura_DriveTest_Report.xlsx")
L3_SRC = Path("output/L3_REPORT_FOR_BOGRA_v8.xlsx")
TMP_SHEETS = Path("output/_l3_volte_sheets.xlsx")

SHEET_L3 = "L3 parameter report"
SHEET_VOLTE = "Volte Call Analysis"

SHEET_META = [
    {
        "name": SHEET_L3,
        "sheet_id": "17",
        "rid": "rId19",
        "part": "xl/worksheets/sheet17.xml",
    },
    {
        "name": SHEET_VOLTE,
        "sheet_id": "18",
        "rid": "rId20",
        "part": "xl/worksheets/sheet18.xml",
    },
]

NAVY = "1B4F72"
WHITE = "FFFFFF"
LIGHT = "F4F6F7"
CARD = "EAF2F8"
RED = "C0392B"
GREEN = "196F3D"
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


def build_l3_volte_workbook() -> Path:
    if not L3_SRC.exists():
        raise SystemExit(f"Missing {L3_SRC} — checkout from cursor/l3-report-bogra-0f09")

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
        "(48 both present but different, 14 Robi only, 3 GP only).\n"
        "• Idle mode is the main policy gap (s-NonIntraSearch 54 vs 10 dB; t300 1000 vs 200 ms).\n"
        "• Connected A3 matches; Event A4 differs (Robi dominant −124 dBm sparse vs GP −116 dBm continuous).\n"
        "• Frame: both TDD sa2; special subframe ssp7 (Robi) vs ssp5 (GP).\n"
        "• Interactive charts: output/L3_VOLTE_CALL_FLOW_v16.html (Bogura), "
        "output/L3_VOLTE_CALL_FLOW_DHAKA_v8.html (Dhaka) on branch cursor/l3-report-bogra-0f09."
    )
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=9)
    _write(ws, 2, 1, summary, size=10, color=WHITE, fill=NAVY)
    for c in range(1, 10):
        ws.cell(2, c).fill = _fill(NAVY)
    ws.row_dimensions[2].height = 90

    row = 4
    section_rows = [
        ("Section", "Params (approx)", "What differs"),
        ("Power", "28", "No dominant difference in this dump"),
        ("Idle mode", "70", "Largest gap — search, reselection, t300"),
        ("Mobility", "76", "A3 same; A4 threshold/profile differ"),
        ("Frame structure", "9", "ssp7 (Robi) vs ssp5 (GP)"),
        ("Connected DRX / MIMO / CA / SRS", "—", "Deployment differences (see Differences)"),
        ("Total", "247", "63 non-matching dominant rows"),
    ]
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=3)
    _write(ws, row, 1, "Section summary (dominant values)", size=12, bold=True, color=WHITE, fill=NAVY)
    for c in range(1, 4):
        ws.cell(row, c).fill = _fill(NAVY)
    row += 1
    for i, vals in enumerate(section_rows):
        for c, v in enumerate(vals, 1):
            if i == 0:
                _write(ws, row, c, v, size=10, bold=True, color=WHITE, fill=NAVY, align="center")
            else:
                _write(ws, row, c, v, size=10, fill=LIGHT if i % 2 == 0 else CARD)
        ws.row_dimensions[row].height = 22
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
        f"Volte Call Analysis — Bogura VoLTE CST & call list (L3) — Report v{REPORT_VERSION}",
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
        "On-net VoLTE setup from Bogura Active L3 (Robi / GP / Banglalink).\n"
        "• Call setup time (INVITE → 180 Ringing): Robi 2.87 s | GP 2.46 s | BL 0.84 s.\n"
        "• Robi extra delay is mainly caller QCI-1 dedicated bearer (~2.4 s vs GP ~0.22 s).\n"
        "• Interactive ladder charts: Bogura v16 = output/L3_VOLTE_CALL_FLOW_v16.html ; "
        "Dhaka v8 = output/L3_VOLTE_CALL_FLOW_DHAKA_v8.html (branch cursor/l3-report-bogra-0f09).\n"
        "• Drop/Fail RCA for individual sessions is on sheet Call Drop_Fail RCA."
    )
    ws2.merge_cells(start_row=2, start_column=1, end_row=2, end_column=11)
    _write(ws2, 2, 1, note, size=10, color=WHITE, fill=NAVY)
    for c in range(1, 12):
        ws2.cell(2, c).fill = _fill(NAVY)
    ws2.row_dimensions[2].height = 88

    row = 4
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
            # self-closing?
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
        # Expand self-closing <xf .../> into a proper open/close pair first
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
        # openpyxl may emit empty t="inlineStr" cells without <is> — strip those
        sheet_xml = re.sub(
            r'<c\b([^>]*?)\s*t="inlineStr"([^>]*)>\s*</c>',
            r"<c\1\2/>",
            sheet_xml,
        )
        sheet_xml = re.sub(r'\bs="(\d+)"', lambda mm: f's="{int(mm.group(1)) + xf_off}"', sheet_xml)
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
    print(f"Building {SHEET_L3} + {SHEET_VOLTE} from {L3_SRC}", flush=True)
    sheet_xlsx = build_l3_volte_workbook()
    print(f"Copy {SRC} -> {DEST}", flush=True)
    shutil.copy2(SRC, DEST)
    print("Grafting L3 parameter report + Volte Call Analysis sheets", flush=True)
    graft_data_sheets(DEST, sheet_xlsx)
    shutil.copy2(DEST, LATEST)
    print(f"Wrote {DEST} ({DEST.stat().st_size / 1e6:.1f} MB)", flush=True)
    return DEST


if __name__ == "__main__":
    publish()
