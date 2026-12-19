#!/usr/bin/env python3
"""Publish Excel v2.47 with the 51 slow setups ordered from 5 seconds upward.

The sheet follows the call-drop layout: call flow, key evidence, A/B rows with the
long setup marked, then the coverage chart and map. Earlier sheets are copied
byte for byte from v2.42. Layer 3 for the A party and B party analysis is stated as not yet available.
"""

from __future__ import annotations

import io
import json
import re
import shutil
import zipfile
from pathlib import Path

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from PIL import Image as PILImage

import publish_cst_analysis as cst
from publish_report_v241 import (
    _inline_shared_strings,
    _merge_rca_styles,
    _remap_drawing_media,
    _shared_strings,
)

ROOT = Path(__file__).resolve().parent
FINDINGS = ROOT / "output" / "cst_rca" / "findings.json"
BASE = ROOT / "output" / "Bogura_DriveTest_Report_v2.42.xlsx"
DEST = ROOT / "output" / "Bogura_DriveTest_Report_v2.47.xlsx"
LATEST = ROOT / "output" / "Bogura_DriveTest_Report.xlsx"
TMP = ROOT / "output" / "_cst_v247_sheet.xlsx"
JPEG_DIR = ROOT / "output" / "cst_rca" / "jpeg"

SHEET_NAME = "CST Analysis"
SHEET_PART = "xl/worksheets/sheet19.xml"
SHEET_RELS = "xl/worksheets/_rels/sheet19.xml.rels"
DRAWING_PART = "xl/drawings/drawing19.xml"
DRAWING_RELS = "xl/drawings/_rels/drawing19.xml.rels"
SHEET_ID = "19"
SHEET_RID = "rId21"
LAST_COL = 13

NAVY = "1F4E79"
WHITE = "FFFFFF"
INK = "1A1A1A"
LIGHT = "F7F9FB"
CARD = "E8EEF4"
YELLOW = "FFF4CC"
SLOW = "FDEDEC"
OK = "E7F6EC"
AMBER = "FEF3E2"
DROP_RED = "C0392B"

THIN = Border(
    left=Side(style="thin", color="D0D7E2"),
    right=Side(style="thin", color="D0D7E2"),
    top=Side(style="thin", color="D0D7E2"),
    bottom=Side(style="thin", color="D0D7E2"),
)
RED_BORDER = Border(
    left=Side(style="medium", color=DROP_RED),
    right=Side(style="medium", color=DROP_RED),
    top=Side(style="medium", color=DROP_RED),
    bottom=Side(style="medium", color=DROP_RED),
)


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


def _banner(ws, row: int, text: str, fill: str = NAVY, size: int = 13) -> int:
    cst._merge_write(ws, row, 1, LAST_COL, text, size=size, bold=True, color=WHITE, fill=fill, height=26)
    return row + 1


def _build(findings: list[dict]) -> None:
    df = cst._load()
    summary = cst._summary_rows(cst._completed_a(df))
    wb = Workbook()
    ws = wb.active
    ws.title = SHEET_NAME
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
    ws.oddHeader.left.text = "Bogura drive test  ·  CST Analysis  ·  Excel v2.47"
    ws.sheet_view.zoomScale = 90

    row = 1
    row = _banner(ws, row, "CST Analysis  ·  every Robi setup of 5 seconds or more", size=18)
    intro = (
        "A-party completed calls, VoLTE and SRVCC together. SRVCC counts with VoLTE because the call starts on VoLTE. "
        "Each call below follows the call-drop layout: call flow, key evidence, A party and B party in one time order, "
        "then coverage. The red row is the A-party alert, where the setup is more than 5 seconds. "
        "On the paired calls, most of that time is the wait from the dial until the B party starts. "
        "Once the B party starts, its own setup is about 1.6 seconds. "
        "Layer 3 details are not available for the A party and B party analysis. They will be added later, after the Layer 3 details are received. "
        "Coverage is the Robi serving cell within 2 km of the call."
    )
    cst._merge_write(ws, row, 1, LAST_COL, intro, size=11, fill=YELLOW, height=cst._height(intro, 160, base=48, per=16))
    row += 2
    row = _banner(ws, row, "Summary  ·  A-party completed calls", size=14)
    headers = ["Operator", "Completed calls", "VoLTE", "SRVCC", "Median (s)", "Average (s)", "5 s or more", "Share", "Longest (s)"]
    for col, text in enumerate(headers, start=1):
        cst._write(ws, row, col, text, size=11, bold=True, color=WHITE, fill=NAVY)
    ws.row_dimensions[row].height = 22
    row += 1
    for item in summary:
        values = [
            item["operator"], f"{item['n']:,}", f"{item['volte']:,}", f"{item['srvcc']:,}",
            f"{item['median']:.3f}", f"{item['mean']:.3f}", f"{item['slow']:,}",
            f"{item['share'] * 100:.1f}%", f"{item['longest']:.3f}",
        ]
        fill = SLOW if item["operator"] == "Robi" else LIGHT
        for col, text in enumerate(values, start=1):
            cst._write(ws, row, col, text, size=11, bold=(col == 1), fill=fill)
        row += 1
    row += 1
    delays = [f["timing"]["a_to_b"] for f in findings if f.get("timing", {}).get("a_to_b") is not None]
    b_csts = [f["timing"]["b_cst"] for f in findings if f.get("timing", {}).get("b_cst") is not None]
    timing_note = (
        f"{len(delays)} of {len(findings)} calls have a paired B-party row. "
        f"Median wait from A start to B start is {sorted(delays)[len(delays)//2]:.3f} s. "
        f"Median B-party setup after it starts is {sorted(b_csts)[len(b_csts)//2]:.3f} s."
    )
    cst._merge_write(ws, row, 1, LAST_COL, timing_note, size=11, fill=CARD, height=cst._height(timing_note, 160, base=36, per=16))
    row += 2
    row = _banner(ws, row, "Why the 51 Robi setups were long", size=14)
    counts: dict[str, int] = {}
    for finding in findings:
        counts[finding["title"]] = counts.get(finding["title"], 0) + 1
    for col, text in enumerate(("Cause", "Calls"), start=1):
        cst._write(ws, row, col, text, size=11, bold=True, color=WHITE, fill=NAVY)
    ws.row_dimensions[row].height = 20
    row += 1
    for title, n in counts.items():
        cst._write(ws, row, 1, title, size=11, bold=True, fill=CARD)
        cst._write(ws, row, 2, str(n), size=11, fill=LIGHT)
        row += 1
    row += 2

    for finding in findings:
        row = _banner(
            ws, row,
            f"Call {finding['order']} of {len(findings)}  ·  {finding['time']}  ·  "
            f"setup {finding['cst']:.3f} s  ·  {finding['mode']}, called side {finding['bside']}  ·  {finding['title']}",
        )
        cov = finding["coverage"]
        cov_fill = SLOW if cov["klass"] in ("poor", "weak") else OK if cov["klass"] == "good" else AMBER
        pairs = [
            ("Time", finding["time"], LIGHT),
            ("Setup time", f"{finding['cst']:.3f} s", SLOW),
            ("Call mode", finding["mode"], LIGHT),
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
            "No Grameenphone A-party call starts within 5 seconds of this dial."
            if gp is None else
            f"Grameenphone A party starts at {gp['time']}. Call mode {gp['mode']}, status {gp['status']}, "
            f"setup {gp['cst']:.3f} s, session {gp['session']}.",
            fill=AMBER if gp is None else (SLOW if gp["cst"] >= 5 else OK),
        )
        row = cst._label_row(
            ws, row, "Banglalink",
            "No Banglalink A-party call starts within 5 seconds of this dial."
            if bl is None else
            f"Banglalink A party starts at {bl['time']}. Call mode {bl['mode']}, status {bl['status']}, "
            f"setup {bl['cst']:.3f} s, session {bl['session']}.",
            fill=AMBER if bl is None else (SLOW if bl["cst"] >= 5 else OK),
        )
        if b is None:
            b_text = "No Robi B-party row starts between this dial and 4 seconds after the alert."
        else:
            b_text = (
                f"Robi B party starts at {b['time']}. Call mode {b['mode']}, status {b['status']}, "
                f"setup {b['cst']:.3f} s, session {b['session']}."
            )
        row = cst._label_row(ws, row, "Robi B party", b_text)
        row = _banner(ws, row, "Call flow  ·  Robi beside Banglalink, same start", size=12)
        ladder = _jpeg(Path(finding["ladder"]), JPEG_DIR / f"ladder_{finding['n']:02d}.jpg", 1200)
        row = _place(ws, ladder, row, 920)
        row = _banner(ws, row, "Key evidence", size=12)
        for line in finding["evidence"]:
            fill = SLOW if line == cov["sentence"] and cov["klass"] in ("poor", "weak") else YELLOW
            cst._merge_write(ws, row, 1, LAST_COL, line, size=11, fill=fill, height=cst._height(line, 150, base=32, per=15, cap=120))
            row += 1
        row = _banner(
            ws, row,
            "A party and B party in one time order. The red row is the A-party alert.",
            size=12,
        )
        cst._merge_write(ws, row, 1, 6, "A party", size=12, bold=True, color=WHITE, fill=NAVY, height=22)
        cst._merge_write(ws, row, 7, LAST_COL, "B party", size=12, bold=True, color=WHITE, fill=NAVY, height=22)
        row += 1
        for event in finding["events"]:
            fill = SLOW if event["red"] else LIGHT
            border = RED_BORDER if event["red"] else THIN
            if event["a"]:
                ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
                cst._write(ws, row, 1, event["a"], size=10, fill=fill, color=DROP_RED if event["red"] else INK, bold=event["red"])
            else:
                ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
            if event["b"]:
                ws.merge_cells(start_row=row, start_column=7, end_row=row, end_column=LAST_COL)
                cst._write(ws, row, 7, event["b"], size=10, fill=fill)
            else:
                ws.merge_cells(start_row=row, start_column=7, end_row=row, end_column=LAST_COL)
            for col in range(1, LAST_COL + 1):
                cell = ws.cell(row, col)
                cell.fill = PatternFill("solid", fgColor=fill)
                cell.border = border
                cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="left")
                if cell.value == "":
                    cell.value = None
            shown = event["a"] or event["b"] or ""
            ws.row_dimensions[row].height = cst._height(shown, 90, base=30, per=14, cap=80)
            # Rewrite the text after the paint so the red font stays.
            if event["a"]:
                cst._write(ws, row, 1, event["a"], size=10, fill=fill, color=DROP_RED if event["red"] else INK, bold=event["red"])
            if event["b"]:
                cst._write(ws, row, 7, event["b"], size=10, fill=fill)
            row += 1
        row = cst._label_row(ws, row, "Reason", finding["reason"], fill=YELLOW)
        row = cst._label_row(ws, row, "Solution", finding["solution"], fill=OK)
        row = _banner(ws, row, "Coverage  ·  Robi RSRP through the setup, and the map", size=12)
        combo = _jpeg(Path(finding["combo"]), JPEG_DIR / f"combo_{finding['n']:02d}.jpg", 1400)
        row = _place(ws, combo, row, 980)
        row += 1

    if TMP.exists():
        TMP.unlink()
    wb.save(TMP)


def _graft() -> None:
    if DEST.exists():
        DEST.unlink()
    shutil.copyfile(BASE, DEST)
    with zipfile.ZipFile(DEST) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}
    with zipfile.ZipFile(TMP) as zf:
        sheet_parts = {name: zf.read(name) for name in zf.namelist()}

    workbook = parts["xl/workbook.xml"].decode("utf-8")
    rels = parts["xl/_rels/workbook.xml.rels"].decode("utf-8")
    if f'sheetId="{SHEET_ID}"' in workbook or SHEET_PART in parts:
        raise SystemExit("CST sheet id already exists in the base workbook")

    temp_wb = sheet_parts["xl/workbook.xml"].decode("utf-8")
    temp_rels = sheet_parts["xl/_rels/workbook.xml.rels"].decode("utf-8")
    rid = re.search(r'name="' + re.escape(SHEET_NAME) + r'"[^>]*r:id="(rId\d+)"', temp_wb).group(1)
    target = re.search(rf'Id="{rid}"[^>]*Target="([^"]+)"|Target="([^"]+)"[^>]*Id="{rid}"', temp_rels)
    raw = target.group(1) or target.group(2)
    sheet_target = "xl/" + raw if raw.startswith("worksheets/") else raw.lstrip("/")
    sheet_xml = sheet_parts[sheet_target].decode("utf-8")
    strings = _shared_strings(sheet_parts)
    if strings:
        sheet_xml = _inline_shared_strings(sheet_xml, strings)
    if 't="s"' in sheet_xml:
        raise SystemExit("shared strings remain")

    def zip_target(base: str, target: str) -> str:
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

    sheet_rels_path = "xl/worksheets/_rels/" + Path(sheet_target).name + ".rels"
    media: dict[str, bytes] = {}
    srels = sheet_parts[sheet_rels_path].decode("utf-8")
    dtarget = re.search(r'Target="([^"]*drawing[^"]*)"', srels).group(1)
    dpath = zip_target(sheet_target, dtarget)
    drawing_xml = sheet_parts[dpath].decode("utf-8")
    drels_path = str(Path(dpath).parent / "_rels" / (Path(dpath).name + ".rels")).replace("\\", "/")
    drawing_rels = sheet_parts[drels_path].decode("utf-8")
    for match in re.finditer(r'Target="([^"]+)"', drawing_rels):
        mpath = zip_target(dpath, match.group(1))
        media[mpath] = sheet_parts[mpath]

    jpeg_media = {}
    for path, data in media.items():
        im = PILImage.open(io.BytesIO(data)).convert("RGB")
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=72, optimize=True)
        jpeg_media[path] = buf.getvalue()
    drawing_xml, drawing_rels, new_media = _remap_drawing_media(drawing_xml, drawing_rels, jpeg_media, "cst")
    # The package default image type is jpg, not jpeg.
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
    parts[SHEET_PART] = sheet_xml.encode("utf-8")
    parts[SHEET_RELS] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing" '
        f'Target="/{DRAWING_PART}" Id="rId1"/></Relationships>'
    ).encode("utf-8")
    if not drawing_xml.startswith("<?xml"):
        drawing_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + drawing_xml
    parts[DRAWING_PART] = drawing_xml.encode("utf-8")
    if not drawing_rels.startswith("<?xml"):
        drawing_rels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + drawing_rels
    parts[DRAWING_RELS] = drawing_rels.encode("utf-8")
    for name, data in new_media.items():
        parts[name] = data

    parts["xl/workbook.xml"] = workbook.replace(
        '<sheet name="_ChartData"',
        f'<sheet name="{SHEET_NAME}" sheetId="{SHEET_ID}" state="visible" r:id="{SHEET_RID}"/>'
        '<sheet name="_ChartData"',
        1,
    ).encode("utf-8")
    parts["xl/_rels/workbook.xml.rels"] = rels.replace(
        "</Relationships>",
        '<Relationship Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        f'Target="/{SHEET_PART}" Id="{SHEET_RID}"/></Relationships>',
    ).encode("utf-8")
    content = parts["[Content_Types].xml"].decode("utf-8")
    content = content.replace(
        "</Types>",
        f'<Override PartName="/{SHEET_PART}" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        f'<Override PartName="/{DRAWING_PART}" ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/>'
        "</Types>",
    )
    parts["[Content_Types].xml"] = content.encode("utf-8")
    core = parts["docProps/core.xml"].decode("utf-8")
    note = " CST Analysis splits every Robi setup of more than 5 seconds into the wait before the B party starts, coverage, and the peer phones."
    if "call flow, evidence" not in core:
        core = core.replace("</dc:description>", note + "</dc:description>")
        parts["docProps/core.xml"] = core.encode("utf-8")

    tmp = DEST.with_suffix(".xlsx.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in parts.items():
            zf.writestr(name, data)
    tmp.replace(DEST)
    shutil.copyfile(DEST, LATEST)


def main() -> None:
    findings = json.loads(FINDINGS.read_text())
    if len(findings) != 51:
        raise SystemExit(f"expected 51 findings, got {len(findings)}")
    findings = sorted(findings, key=lambda item: (float(item["cst"]), item["time"]))
    for order, finding in enumerate(findings, start=1):
        finding["order"] = order
    print("building sheet", findings[0]["cst"], "to", findings[-1]["cst"], flush=True)
    _build(findings)
    print("grafting", flush=True)
    _graft()
    print("wrote", DEST, DEST.stat().st_size)


if __name__ == "__main__":
    main()
