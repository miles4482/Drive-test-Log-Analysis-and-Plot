#!/usr/bin/env python3
"""Publish Bogura Drive-Test Report v2.15 with VoLTE Call Drop/Fail RCA sheet.

Starts from openable v2.14, grafts a new sheet ``Call Drop_Fail RCA`` that lists
every Dropped and Failed call, Session-Id↔Layer-3 match, RCA, solutions, and
an embedded RSRP plot per call. Cover and Active maps are left untouched.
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

REPORT_VERSION = "2.24"
SRC = Path("output/Bogura_DriveTest_Report_v2.14.xlsx")
DEST = Path(f"output/Bogura_DriveTest_Report_v{REPORT_VERSION}.xlsx")
LATEST = Path("output/Bogura_DriveTest_Report.xlsx")
TMP_SHEET = Path("output/_volte_rca_sheet.xlsx")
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


def _write(ws, r, c, value, size=11, bold=False, color=NAVY, fill=None, wrap=True, align="left"):
    cell = ws.cell(r, c, value)
    cell.font = _font(size, bold, color)
    cell.alignment = Alignment(horizontal=align, vertical="center", wrap_text=wrap)
    cell.border = THIN
    if fill:
        cell.fill = _fill(fill)
    return cell


def build_rca_workbook(findings: list[dict]) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = SHEET_NAME
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = None

    last_col = 14
    for col in range(1, last_col + 1):
        ws.column_dimensions[get_column_letter(col)].width = 14
    ws.column_dimensions["A"].width = 5
    ws.column_dimensions["C"].width = 22
    ws.column_dimensions["D"].width = 16
    ws.column_dimensions["E"].width = 16
    ws.column_dimensions["G"].width = 28
    ws.column_dimensions["H"].width = 28
    ws.column_dimensions["I"].width = 55
    ws.column_dimensions["J"].width = 36
    ws.column_dimensions["K"].width = 55
    ws.column_dimensions["L"].width = 55
    ws.column_dimensions["Q"].width = 40
    ws.column_dimensions["R"].width = 40

    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
    _write(ws, 1, 1, f"Bogura VoLTE Call Drop / Fail RCA — Report v{REPORT_VERSION}", size=18, bold=True, color=WHITE, fill=NAVY)
    ws.row_dimensions[1].height = 28
    for c in range(1, last_col + 1):
        ws.cell(1, c).fill = _fill(NAVY)
        ws.cell(1, c).font = _font(18, True, WHITE)

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=last_col)
    _write(
        ws,
        2,
        1,
        "Session Id A matched to Layer 3 files {SessionIdA}_A.txt / _B.txt. "
        "RSRP from MeasurementReport (dBm = rsrpResult−140). All Dropped and Failed calls listed.",
        size=11,
        color=WHITE,
        fill=NAVY,
    )
    ws.row_dimensions[2].height = 22
    for c in range(1, last_col + 1):
        ws.cell(2, c).fill = _fill(NAVY)
        ws.cell(2, c).font = _font(11, False, WHITE)

    # Summary table
    ws.merge_cells(start_row=4, start_column=1, end_row=4, end_column=last_col)
    _write(ws, 4, 1, "Summary — all Dropped & Failed calls", size=13, bold=True, color=NAVY, fill=YELLOW, align="center")
    ws.row_dimensions[4].height = 22
    for c in range(1, last_col + 1):
        ws.cell(4, c).fill = _fill(YELLOW)

    headers = [
        "#",
        "Status",
        "Time",
        "Session Id A",
        "Session Id B",
        "L3 Match",
        "Drop/Fail Side",
        "Primary Category",
        "Root Cause (RCA)",
        "Contributing",
        "Key L3 Evidence",
        "Solution / Action",
        "Min RSRP A/B",
        "Call Mode A/B",
    ]
    for i, h in enumerate(headers, 1):
        _write(ws, 5, i, h, size=10, bold=True, color=WHITE, fill=NAVY, align="center")
    ws.row_dimensions[5].height = 30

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
            f"{f['min_rsrp_a']} / {f['min_rsrp_b']}",
            f"{f['call_mode_a']} / {f['call_mode_b']}",
        ]
        fill = LIGHT if i % 2 == 0 else CARD
        for c, v in enumerate(vals, 1):
            _write(ws, r, c, v, size=9, fill=fill)
        ws.row_dimensions[r].height = 72

    # Per-call detail + plots
    row = 6 + len(findings) + 2
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last_col)
    _write(
        ws,
        row,
        1,
        "Per-call detail + RSRP plots (A top, B bottom) from Layer 3 MeasurementReports",
        size=13,
        bold=True,
        color=NAVY,
        fill=YELLOW,
        align="center",
    )
    for c in range(1, last_col + 1):
        ws.cell(row, c).fill = _fill(YELLOW)
    row += 2

    plot_anchors: list[tuple[int, Path]] = []
    for f in findings:
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last_col)
        title = (
            f"#{f['index']}  {f['call_status']}  Session A {f['session_id_a']}  |  "
            f"{f['drop_fail_side']}  |  {f['primary_category']}"
        )
        _write(ws, row, 1, title, size=12, bold=True, color=WHITE, fill=RED if f["call_status"] == "Dropped" else NAVY)
        for c in range(1, last_col + 1):
            ws.cell(row, c).fill = _fill(RED if f["call_status"] == "Dropped" else NAVY)
            ws.cell(row, c).font = _font(12, True, WHITE)
        row += 1

        detail_rows = [
            ("Time / Lat,Lon", f"{f['time']}   ({f['lat']}, {f['lon']})"),
            ("Cells / Carriers", f"A ECI {f['cell_a']} EARFCN {f['carrier_a']}  |  B ECI {f['cell_b']} EARFCN {f['carrier_b']}"),
            (
                "Start RF A/B",
                f"RSRP {f['start_rsrp_a']}/{f['start_rsrp_b']}   "
                f"RSRQ {f['start_rsrq_a']}/{f['start_rsrq_b']}   "
                f"SINR {f['start_sinr_a']}/{f['start_sinr_b']}",
            ),
            (
                "L3 min RF A/B",
                f"RSRP {f['min_rsrp_a']}/{f['min_rsrp_b']}   RSRQ {f['min_rsrq_a']}/{f['min_rsrq_b']}   "
                f"MOS avg/min {f['avg_mos']}/{f['min_mos']}",
            ),
            ("Internal Status A", f["internal_a"]),
            ("Internal Status B", f["internal_b"]),
            ("Root Cause", f["root_cause"]),
            ("Contributing", f["contributing"]),
            ("Key L3 Evidence", f["key_evidence"]),
            ("Solution", f["solution"]),
        ]
        for label, value in detail_rows:
            _write(ws, row, 1, label, size=10, bold=True, fill=CARD)
            ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=last_col)
            _write(ws, row, 2, value, size=10, fill=LIGHT)
            ws.row_dimensions[row].height = 36 if label in ("Root Cause", "Key L3 Evidence", "Solution", "Internal Status A", "Internal Status B") else 20
            row += 1

        plot_path = Path(f["plot_path"])
        if plot_path.exists():
            plot_anchors.append((row, plot_path))
            img = XLImage(str(plot_path))
            img.width = 720
            img.height = 420
            ws.add_image(img, f"A{row}")
            ws.row_dimensions[row].height = 20
            # Reserve space under the picture
            for _ in range(22):
                row += 1
                ws.row_dimensions[row].height = 12
        row += 2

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
