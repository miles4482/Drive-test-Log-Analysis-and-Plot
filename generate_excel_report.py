#!/usr/bin/env python3
"""Build a Bogura drive-test Excel report with RSRP/RSRQ/SINR charts.

Worksheet rules for every sheet:
- freeze panes off
- gridlines off (screen and print)
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import hashlib
import math
import os
import re
import shutil
import xml.etree.ElementTree as ET
import zipfile

import cairosvg
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import MultipleLocator
from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.layout import Layout, ManualLayout
from openpyxl.chart.marker import Marker
from openpyxl.chart.text import RichText
from openpyxl.drawing.image import Image as XLImage
from openpyxl.drawing.text import CharacterProperties, Paragraph, ParagraphProperties, RichTextProperties
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from merge_and_analyze import (
    ACTIVE_CELL_TYPE,
    ACTIVE_ARCHIVE,
    ACTIVE_OPERATOR,
    OUTPUT_DIR,
    PLOTS_DIR,
    SITE_DB_PATH,
    MAP_RSRP_COLORS,
    MAP_RSRP_LABELS,
    MAP_RSRP_THRESHOLDS,
    MAP_RSRQ_COLORS,
    MAP_RSRQ_LABELS,
    MAP_SINR_COLORS,
    MAP_SINR_LABELS,
    REPORT_LAYERS,
    coverage_extent,
    downsample,
    earfcn_to_band,
    earfcn_to_layer,
    filter_by_layer,
    BAD_SPOT_MAX_ZOOMS,
    BAD_SPOT_RULES,
    consecutive_label,
    bad_spot_advice,
    remember_seen_sectors,
    find_bad_spots,
    logic_drift,
    LOGIC_LOCK,
    MAP_CIRCLE_PIXELS,
    min_consecutive_m,
    best_carrier,
    best_server,
    select_active_report,
    strongest_fix,
    strongest_location,
    _equirect_km,
    _km_per_deg_lon,
    plot_rsrp_bad_spot_map,
    plot_road_map,
    plot_rsrp_coverage_map,
    plot_rsrq_bad_spot_map,
    plot_rsrq_coverage_map,
    plot_sinr_bad_spot_map,
    plot_sinr_coverage_map,
    plot_bad_spot_serial_maps,
    plot_bad_spot_zoom_grid,
    plot_stacked_map_hist,
    rsrp_map_class,
    rsrp_range_counts,
    rsrq_map_class,
    sinr_map_class,
)

# Raise this on every report write. The versioned filename is the name that
# gets downloaded, so a new Excel or web report must not reuse the previous number.
REPORT_VERSION = "2.52"
SVG_DIR = PLOTS_DIR / "svg"
SVG_FALLBACK_SCALE = 3.0
SVG_BLIP_EXT_URI = "{96DAC541-7B7A-43D3-8B79-37D633B846F1}"
SVG_BLIP_NS = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"
IMAGE_REL_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"
# PNG fallback -> SVG it was rendered from; these pictures get an SVG layer in the workbook.
SVG_LAYERS: dict[Path, Path] = {}
# Every poor run is a bad spot, so a dense KPI produces over a thousand of them.
# The map marks them all; the table lists the longest ones a team can act on.
BAD_SPOT_TABLE_MAX = 300
REPORT_XLSX = OUTPUT_DIR / "Bogura_DriveTest_Report.xlsx"
VERSIONED_XLSX = OUTPUT_DIR / f"Bogura_DriveTest_Report_v{REPORT_VERSION}.xlsx"

# Locked Active bad-spot circle count (LOGIC_LOCK). Idle-area helpers use this.
ACTIVE_BAD_SPOT_N = LOGIC_LOCK["counts"]["Bad Spot RSRP_Active"][0]

NAVY = "1B4F72"
WHITE = "FFFFFF"
LIGHT = "F4F6F7"
CARD = "EAF2F8"
YELLOW = "F4D03F"
RSRP_COLOR = "C0392B"
RSRQ_COLOR = "1F618D"
SINR_COLOR = "117A65"
VS_SINR_LINE = "48C9B0"
VS_RSRQ_LINE = "5DADE2"
THIN = Border(
    left=Side(style="thin", color="D5D8DC"),
    right=Side(style="thin", color="D5D8DC"),
    top=Side(style="thin", color="D5D8DC"),
    bottom=Side(style="thin", color="D5D8DC"),
)


def apply_sheet_view(ws: Worksheet) -> None:
    """No freeze panes, no gridlines (on-screen or printed)."""
    ws.freeze_panes = None
    ws.sheet_view.showGridLines = False
    ws.print_options.gridLines = False
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_view.zoomScale = 100
    ws.sheet_view.view = "normal"


def fill(color: str) -> PatternFill:
    return PatternFill("solid", fgColor=color)


def font(size=11, bold=False, color=NAVY, name="Calibri") -> Font:
    return Font(name=name, size=size, bold=bold, color=color)


def write_cell(ws, row, col, value, *, size=11, bold=False, color=NAVY, fill_color=None, align="left", num_fmt=None, wrap=False):
    cell = ws.cell(row, col, value)
    cell.font = font(size=size, bold=bold, color=color)
    cell.alignment = Alignment(horizontal=align, vertical="center", wrap_text=wrap)
    if fill_color:
        cell.fill = fill(fill_color)
    if num_fmt:
        cell.number_format = num_fmt
    return cell


def set_widths(ws, widths: dict[str, float]) -> None:
    for col, width in widths.items():
        ws.column_dimensions[col].width = width


def kpi_stats(series: pd.Series) -> dict[str, float]:
    s = pd.to_numeric(series, errors="coerce").dropna()
    if s.empty:
        return {k: np.nan for k in ("Count", "Min", "P5", "Median", "Mean", "P95", "Max", "Std")}
    return {
        "Count": float(len(s)),
        "Min": float(s.min()),
        "P5": float(s.quantile(0.05)),
        "Median": float(s.median()),
        "Mean": float(s.mean()),
        "P95": float(s.quantile(0.95)),
        "Max": float(s.max()),
        "Std": float(s.std()),
    }


def map_range_counts(series: pd.Series, classifier, labels) -> pd.Series:
    return classifier(series).value_counts(dropna=True).reindex(labels, fill_value=0)


def add_image(ws: Worksheet, path: Path, anchor: str, width: int, height: int) -> tuple[int, int]:
    """Place the picture inside a width x height box without stretching it; returns its size."""
    img = XLImage(str(path))
    fit = min(width / img.width, height / img.height)
    img.width = round(img.width * fit)
    img.height = round(img.height * fit)
    ws.add_image(img, anchor)
    return img.width, img.height


def svg_with_fallback(svg_path: Path | None, png_path: Path) -> Path | None:
    """Render the PNG that viewers without SVG support show, and pair it with its SVG."""
    if svg_path is None:
        return None
    cairosvg.svg2png(
        url=str(svg_path), write_to=str(png_path), scale=SVG_FALLBACK_SCALE, background_color="white"
    )
    SVG_LAYERS[png_path.resolve()] = svg_path
    return png_path


def embed_svg_layers(path: Path) -> int:
    """Attach each paired SVG to its picture as an Office svgBlip.

    Excel 365 then draws the vector map; older Excel and other viewers keep the PNG.
    Returns the number of pictures that received an SVG layer.
    """
    by_digest = {
        hashlib.sha1(png.read_bytes()).hexdigest(): svg for png, svg in SVG_LAYERS.items() if png.exists()
    }
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}
    svg_for_media: dict[str, str] = {}
    for name in names:
        if name.startswith("xl/media/") and name.lower().endswith(".png"):
            svg = by_digest.get(hashlib.sha1(parts[name]).hexdigest())
            if svg is not None:
                svg_name = name[:-4] + ".svg"
                parts[svg_name] = svg.read_bytes()
                svg_for_media[name] = svg_name
    embedded = 0
    for rels_name in [n for n in names if re.fullmatch(r"xl/drawings/_rels/drawing\d+\.xml\.rels", n)]:
        drawing_name = "xl/drawings/" + rels_name.rsplit("/", 1)[1][: -len(".rels")]
        rels = parts[rels_name].decode("utf-8")
        drawing = parts[drawing_name].decode("utf-8")
        next_id = max((int(i) for i in re.findall(r'Id="rId(\d+)"', rels)), default=0) + 1
        added = []
        for rel in re.findall(r"<Relationship\b[^>]*/>", rels):
            rid = re.search(r'Id="([^"]+)"', rel).group(1)
            target = re.search(r'Target="([^"]+)"', rel).group(1)
            media = target.lstrip("/") if target.startswith("/") else "xl/media/" + target.rsplit("/", 1)[1]
            svg_name = svg_for_media.get(media)
            if svg_name is None:
                continue
            svg_rid = f"rId{next_id}"
            next_id += 1
            svg_target = "/" + svg_name if target.startswith("/") else "../media/" + svg_name.rsplit("/", 1)[1]
            added.append(f'<Relationship Type="{IMAGE_REL_TYPE}" Target="{svg_target}" Id="{svg_rid}" />')
            blip = re.compile(r'<a:blip\b([^>]*\br:embed="' + re.escape(rid) + r'"[^>]*?)\s*/>')
            drawing, hits = blip.subn(
                lambda m: (
                    f"<a:blip{m.group(1)}><a:extLst><a:ext uri=\"{SVG_BLIP_EXT_URI}\">"
                    f"<asvg:svgBlip xmlns:asvg=\"{SVG_BLIP_NS}\" r:embed=\"{svg_rid}\" />"
                    "</a:ext></a:extLst></a:blip>"
                ),
                drawing,
            )
            embedded += hits
        if added:
            parts[rels_name] = rels.replace("</Relationships>", "".join(added) + "</Relationships>").encode("utf-8")
            parts[drawing_name] = drawing.encode("utf-8")
    types = parts["[Content_Types].xml"].decode("utf-8")
    if svg_for_media and 'Extension="svg"' not in types:
        types = types.replace("<Override ", '<Default Extension="svg" ContentType="image/svg+xml" /><Override ', 1)
        parts["[Content_Types].xml"] = types.encode("utf-8")
    order = names + [n for n in parts if n not in names]
    tmp = path.with_suffix(".tmp.xlsx")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in order:
            zf.writestr(name, parts[name])
    tmp.replace(path)
    return embedded


def _sheet_drawings(parts: dict[str, bytes]) -> dict[str, str]:
    """Map a worksheet name to its drawing part, when the sheet has one."""
    main = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    rel_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    wb = ET.fromstring(parts["xl/workbook.xml"])
    book_rels = ET.fromstring(parts["xl/_rels/workbook.xml.rels"])
    rid_target = {rel.attrib["Id"]: rel.attrib["Target"].lstrip("/") for rel in book_rels}
    found = {}
    for sheet in wb.find(f"{main}sheets"):
        sheet_path = rid_target[sheet.attrib[f"{rel_ns}id"]]
        rels_path = sheet_path.replace("worksheets/", "worksheets/_rels/") + ".rels"
        if rels_path not in parts:
            continue
        for rel in ET.fromstring(parts[rels_path]):
            target = rel.attrib["Target"].lstrip("/")
            if "drawings/drawing" in target:
                found[sheet.attrib["name"]] = target
    return found


def embed_circle_shapes(path: Path) -> int:
    """Add one Excel oval per bad-spot circle, anchored on top of its map picture.

    Each oval is its own drawing object, so it can be dragged without moving the
    map or the other circles. Ovals are added only on Bad Spot sheets.
    """
    if not MAP_CIRCLE_PIXELS:
        return 0
    by_digest = {}
    for png, geom in MAP_CIRCLE_PIXELS.items():
        file = Path(png)
        if file.exists() and geom.get("circles"):
            by_digest[hashlib.sha1(file.read_bytes()).hexdigest()] = geom
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}
    media_digest = {
        name: hashlib.sha1(parts[name]).hexdigest()
        for name in names
        if name.startswith("xl/media/") and name.lower().endswith(".png")
    }
    placed = 0
    bad_spot_drawings = {
        drawing for sheet, drawing in _sheet_drawings(parts).items() if sheet.startswith("Bad Spot")
    }
    for rels_name in [n for n in names if re.fullmatch(r"xl/drawings/_rels/drawing\d+\.xml\.rels", n)]:
        drawing_name = "xl/drawings/" + rels_name.rsplit("/", 1)[1][: -len(".rels")]
        if drawing_name not in bad_spot_drawings:
            continue
        rels = parts[rels_name].decode("utf-8")
        drawing = parts[drawing_name].decode("utf-8")
        rid_media = {}
        for rel in re.findall(r"<Relationship\b[^>]*/>", rels):
            rid = re.search(r'Id="([^"]+)"', rel).group(1)
            target = re.search(r'Target="([^"]+)"', rel).group(1)
            media = target.lstrip("/") if target.startswith("/") else "xl/media/" + target.rsplit("/", 1)[1]
            rid_media[rid] = media
        next_shape = max((int(i) for i in re.findall(r'<cNvPr id="(\d+)"', drawing)), default=0) + 1
        extras = []
        for block in re.findall(r"<oneCellAnchor>.*?</oneCellAnchor>", drawing, flags=re.S):
            embed = re.search(r'r:embed="([^"]+)"', block)
            if embed is None:
                continue
            digest = media_digest.get(rid_media.get(embed.group(1), ""))
            geom = by_digest.get(digest or "")
            if geom is None:
                continue
            img_w, img_h = geom["size"]
            origin = re.search(
                r"<from><col>(\d+)</col><colOff>(\d+)</colOff><row>(\d+)</row><rowOff>(\d+)</rowOff></from><ext cx=\"(\d+)\" cy=\"(\d+)\"",
                block,
            )
            if origin is None or img_w <= 0 or img_h <= 0:
                continue
            col, col_off, row, row_off, pic_cx, pic_cy = (int(v) for v in origin.groups())
            for circle in geom["circles"]:
                extras.append(_circle_anchor(circle, next_shape, col, col_off, row, row_off, pic_cx, pic_cy, img_w, img_h))
                next_shape += 1
                placed += 1
        if extras:
            drawing = _bind_drawing_prefixes(drawing)
            drawing = drawing.replace("</wsDr>", "".join(extras) + "</wsDr>")
            parts[drawing_name] = drawing.encode("utf-8")
    if placed:
        tmp = path.with_suffix(".tmp.xlsx")
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
            for name in names:
                zf.writestr(name, parts[name])
        tmp.replace(path)
    spread_circle_anchors(path)
    return placed


def _bind_root_prefixes(xml: str, root_tag: str, prefixes: dict[str, str]) -> str:
    """Declare prefixes on the root element when a fragment added below uses them.

    Fresh openpyxl parts declare a: / r: only on the elements that use them, so
    an appended fragment with a: or r: is unbound and Excel calls the file corrupt.
    """
    match = re.match(rf"(<{root_tag}\b)([^>]*?)(/?>)", xml)
    if match is None:
        raise SystemExit(f"<{root_tag}> root not found")
    attrs = match.group(2)
    extra = "".join(
        f' xmlns:{prefix}="{uri}"' for prefix, uri in prefixes.items() if f"xmlns:{prefix}=" not in attrs
    )
    return xml[: match.end(2)] + extra + xml[match.end(2):]


def _bind_drawing_prefixes(drawing: str) -> str:
    return _bind_root_prefixes(
        drawing,
        "wsDr",
        {
            "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
            "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
        },
    )


def _circle_anchor(circle, shape_id, col, col_off, row, row_off, pic_cx, pic_cy, img_w, img_h) -> str:
    """One movable oval, positioned as a fraction of the picture it sits on."""
    left = max(0.0, min(float(circle["x"]), img_w - 1))
    top = max(0.0, min(float(circle["y"]), img_h - 1))
    width = max(1.0, min(float(circle["w"]), img_w - left))
    height = max(1.0, min(float(circle["h"]), img_h - top))
    dash = "sysDot" if circle.get("dotted") else "dash"
    cx = max(1, int(width / img_w * pic_cx))
    cy = max(1, int(height / img_h * pic_cy))
    return (
        "<oneCellAnchor>"
        f"<from><col>{col}</col><colOff>{col_off + int(left / img_w * pic_cx)}</colOff>"
        f"<row>{row}</row><rowOff>{row_off + int(top / img_h * pic_cy)}</rowOff></from>"
        f"<ext cx=\"{cx}\" cy=\"{cy}\"/>"
        "<sp><nvSpPr>"
        f"<cNvPr id=\"{shape_id}\" name=\"{circle['name']}\"/><cNvSpPr/></nvSpPr>"
        "<spPr><a:xfrm><a:off x=\"0\" y=\"0\"/>"
        f"<a:ext cx=\"{cx}\" cy=\"{cy}\"/>"
        "</a:xfrm><a:prstGeom prst=\"ellipse\"><a:avLst/></a:prstGeom><a:noFill/>"
        "<a:ln w=\"28575\"><a:solidFill><a:srgbClr val=\"FF6600\"/></a:solidFill>"
        f"<a:prstDash val=\"{dash}\"/></a:ln></spPr>"
        "<txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang=\"en-US\"/></a:p></txBody>"
        "</sp><clientData/></oneCellAnchor>"
    )


def _column_width_px(width: float) -> int:
    """Excel's display width for a stored column width, in pixels at 96 dpi."""
    if width < 1:
        return int(width * 12 + 0.5)
    return int(width * 7 + 0.5) + 5


def _sheet_metric(sheet_xml: bytes):
    """Column widths and row heights for one worksheet, in EMUs."""
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    root = ET.fromstring(sheet_xml)
    fmt = root.find(f"{ns}sheetFormatPr")
    default_pt = float(fmt.attrib.get("defaultRowHeight", "15")) if fmt is not None else 15.0
    default_width = 8.43
    if fmt is not None and "defaultColWidth" in fmt.attrib:
        default_width = float(fmt.attrib["defaultColWidth"])
    col_px: dict[int, int] = {}
    cols = root.find(f"{ns}cols")
    if cols is not None:
        for col in cols:
            px = _column_width_px(float(col.attrib.get("width", default_width)))
            for index in range(int(col.attrib["min"]), int(col.attrib["max"]) + 1):
                col_px[index] = px
    row_pt: dict[int, float] = {}
    for row in root.findall(f"{ns}sheetData/{ns}row"):
        if "ht" in row.attrib:
            row_pt[int(row.attrib["r"])] = float(row.attrib["ht"])
    return col_px, default_width, row_pt, default_pt


def _spread_drawing_anchors(drawing: str, sheet_xml: bytes) -> str:
    """Move each circle's anchor into the cell under its bad spot.

    A from-offset larger than the cell is ignored by Excel, which stacks every
    circle on the picture's first cell. The offset is split across the columns
    and rows the picture covers, and each circle keeps its own cell.
    """
    col_px, default_width, row_pt, default_pt = _sheet_metric(sheet_xml)
    px_emu = 9525
    pt_emu = 12700

    def col_emu(index0: int) -> int:
        return col_px.get(index0 + 1, _column_width_px(default_width)) * px_emu

    def row_emu(index0: int) -> int:
        return int(round(row_pt.get(index0 + 1, default_pt) * pt_emu))

    def prefix(count: int, size_of) -> list[int]:
        total = [0]
        for i in range(count):
            total.append(total[-1] + size_of(i))
        return total

    col_at = prefix(50, col_emu)
    row_at = prefix(8000, row_emu)

    def locate(at: list[int], absolute: int) -> tuple[int, int]:
        absolute = max(0, absolute)
        lo, hi = 0, len(at) - 2
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if at[mid] <= absolute:
                lo = mid
            else:
                hi = mid - 1
        offset = absolute - at[lo]
        room = at[lo + 1] - at[lo]
        if offset >= room:
            offset = max(0, room - 1)
        return lo, int(offset)

    def place(match: re.Match) -> str:
        block = match.group(0)
        if 'prst="ellipse"' not in block:
            return block
        found = re.search(
            r"<from><col>(\d+)</col><colOff>(\d+)</colOff><row>(\d+)</row><rowOff>(\d+)</rowOff></from>",
            block,
        )
        if found is None:
            return block
        col, col_off, row, row_off = (int(v) for v in found.groups())
        if col >= len(col_at) - 1 or row >= len(row_at) - 1:
            return block
        new_col, new_col_off = locate(col_at, col_at[col] + col_off)
        new_row, new_row_off = locate(row_at, row_at[row] + row_off)
        updated = (
            f"<from><col>{new_col}</col><colOff>{new_col_off}</colOff>"
            f"<row>{new_row}</row><rowOff>{new_row_off}</rowOff></from>"
        )
        return block.replace(found.group(0), updated, 1)

    return re.sub(r"<oneCellAnchor>.*?</oneCellAnchor>", place, drawing, flags=re.S)


def _worksheet_xml(parts: dict[str, bytes]) -> dict[str, bytes]:
    """Map a worksheet name to its worksheet XML."""
    main = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    rel_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    wb = ET.fromstring(parts["xl/workbook.xml"])
    book_rels = ET.fromstring(parts["xl/_rels/workbook.xml.rels"])
    rid_target = {rel.attrib["Id"]: rel.attrib["Target"].lstrip("/") for rel in book_rels}
    found = {}
    for node in wb.find(f"{main}sheets"):
        found[node.attrib["name"]] = parts[rid_target[node.attrib[f"{rel_ns}id"]]]
    return found


def _emu_prefix(sheet_xml: bytes):
    col_px, default_width, row_pt, default_pt = _sheet_metric(sheet_xml)

    def col_emu(index0: int) -> int:
        return col_px.get(index0 + 1, _column_width_px(default_width)) * 9525

    def row_emu(index0: int) -> int:
        return int(round(row_pt.get(index0 + 1, default_pt) * 12700))

    def prefix(count: int, size_of) -> list[int]:
        total = [0]
        for i in range(count):
            total.append(total[-1] + size_of(i))
        return total

    return prefix(60, col_emu), prefix(8000, row_emu)


def _drop_ellipses_on_picture(drawing: str, sheet_xml: bytes, picture_block: str, keep_last: int = 0) -> str:
    """Remove circle shapes that sit on this picture, optionally keeping the newest ones."""
    origin = re.search(
        r"<from><col>(\d+)</col><colOff>(\d+)</colOff><row>(\d+)</row><rowOff>(\d+)</rowOff></from><ext cx=\"(\d+)\" cy=\"(\d+)\"",
        picture_block,
    )
    if origin is None:
        return drawing
    col_at, row_at = _emu_prefix(sheet_xml)
    pcol, pcoff, prow, proff, pcx, pcy = (int(v) for v in origin.groups())
    if pcol >= len(col_at) - 1 or prow >= len(row_at) - 1:
        return drawing
    left, top = col_at[pcol] + pcoff, row_at[prow] + proff
    right, bottom = left + pcx, top + pcy
    blocks = list(re.finditer(r"<oneCellAnchor>.*?</oneCellAnchor>", drawing, flags=re.S))
    on_picture = []
    for match in blocks:
        block = match.group(0)
        if 'prst="ellipse"' not in block:
            continue
        found = re.search(
            r"<from><col>(\d+)</col><colOff>(\d+)</colOff><row>(\d+)</row><rowOff>(\d+)</rowOff></from><ext cx=\"(\d+)\" cy=\"(\d+)\"",
            block,
        )
        if found is None:
            continue
        col, coff, row, roff, cx, cy = (int(v) for v in found.groups())
        if col >= len(col_at) - 1 or row >= len(row_at) - 1:
            continue
        cx0 = col_at[col] + coff + cx / 2.0
        cy0 = row_at[row] + roff + cy / 2.0
        if left - 20000 <= cx0 <= right + 20000 and top - 20000 <= cy0 <= bottom + 20000:
            on_picture.append(match)
    drop = set(id(m) for m in on_picture[: max(0, len(on_picture) - keep_last)])
    if not drop:
        return drawing
    pieces = []
    cursor = 0
    for match in blocks:
        if id(match) in drop:
            pieces.append(drawing[cursor:match.start()])
            cursor = match.end()
    pieces.append(drawing[cursor:])
    return "".join(pieces)


def spread_circle_anchors(path: Path) -> int:
    """Re-anchor every bad-spot circle so Excel draws it on its own bad spot."""
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}
    moved = 0
    drawings = _sheet_drawings(parts)
    main = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    rel_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    wb = ET.fromstring(parts["xl/workbook.xml"])
    book_rels = ET.fromstring(parts["xl/_rels/workbook.xml.rels"])
    rid_target = {rel.attrib["Id"]: rel.attrib["Target"].lstrip("/") for rel in book_rels}
    sheet_part = {}
    for node in wb.find(f"{main}sheets"):
        sheet_part[node.attrib["name"]] = rid_target[node.attrib[f"{rel_ns}id"]]
    changed = False
    for sheet, drawing_name in drawings.items():
        if not sheet.startswith("Bad Spot"):
            continue
        original = parts[drawing_name].decode("utf-8")
        updated = _spread_drawing_anchors(original, parts[sheet_part[sheet]])
        if updated != original:
            parts[drawing_name] = updated.encode("utf-8")
            moved += original.count('prst="ellipse"')
            changed = True
    if changed:
        tmp = path.with_suffix(".tmp.xlsx")
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
            for name in names:
                zf.writestr(name, parts[name])
        tmp.replace(path)
    return moved


_CIRCLE_NOTE_OLD = (
    "Each circle is a separate orange shape on the satellite map, named "
    "Circle 1, Circle 2, and so on, in the same order as the table, so a circle can be dragged "
    "without moving the others."
)
_CIRCLE_NOTE_NEW = (
    "Each circle is a separate orange shape on the combined map, named "
    "Circle 1, Circle 2, and so on, in the same order as the table. Each zoom panel has that "
    "same circle as its own shape, not painted into the picture, so you can drag it. The RSRP, "
    "RSRQ and SINR sheets do not repeat these circles."
)
_PIE_NOTE_OLD = "The RSRP, RSRQ and SINR sheets do not repeat these circles."
_PIE_NOTE_NEW = (
    "The RSRP, RSRQ and SINR sheets do not repeat these circles. "
    "Each zoom panel draws a sector pie for every nearby site from System DUMP.xlsb. "
    "The label is the sector name. Where a sector shoots toward that bad spot, a yellow line shows the distance."
)


def refresh_zoom_circles(src: Path | None = None) -> Path:
    """Update an existing report without redrawing the sheets that stay the same.

    Removes the circle shapes from the RSRP, RSRQ and SINR sheets, redraws only
    the zoom pictures without a painted circle, and adds one movable circle on
    each zoom panel.
    """
    import io
    from PIL import Image

    from merge_and_analyze import ACTIVE_MERGED, MERGED_CSV, load_active_merged, load_merged_csv

    src = src or REPORT_XLSX
    print("Loading drive logs", flush=True)
    idle = load_merged_csv() if MERGED_CSV.exists() else None
    active = load_active_merged() if ACTIVE_MERGED.exists() else None
    if idle is None or active is None:
        raise SystemExit("Merged drive logs are missing; a full report build is required.")
    active = select_active_report(active)
    print(f"Idle rows {len(idle):,}  Active {ACTIVE_OPERATOR} {ACTIVE_CELL_TYPE} rows {len(active):,}", flush=True)
    idle_track = best_server(idle)
    active_track = best_carrier(active)
    MAP_CIRCLE_PIXELS.clear()
    zoom_for_sheet = {}
    for tag, frame in (("", idle_track), ("active", active_track)):
        suffix = f"_{tag}" if tag else ""
        zoom_bit = "Active" if tag else "first all-band map"
        for kpi, classify, labels, colors in (
            ("RSRP", rsrp_map_class, MAP_RSRP_LABELS, MAP_RSRP_COLORS),
            ("RSRQ", rsrq_map_class, MAP_RSRQ_LABELS, MAP_RSRQ_COLORS),
            ("SINR", sinr_map_class, MAP_SINR_LABELS, MAP_SINR_COLORS),
        ):
            print(f"Drawing {kpi} zooms ({tag or 'idle'})", flush=True)
            spots = find_bad_spots(frame, kpi)
            path = PLOTS_DIR / f"excel_bad_spots_{kpi.lower()}_zooms{suffix}.png"
            plot_bad_spot_zoom_grid(
                frame, spots, path, kpi, classify(frame[kpi]), labels, colors,
                f"{kpi} zoomed locations ({zoom_bit})", shapes=True,
            )
            sheet = f"Bad Spot {kpi}" + ("_Active" if tag else "")
            zoom_for_sheet[sheet] = path
            recorded = len(MAP_CIRCLE_PIXELS[str(path.resolve())]["circles"])
            print(f"  {sheet}: {recorded} movable circles", flush=True)

    print("Updating the workbook", flush=True)
    with zipfile.ZipFile(src) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}
    drawings = _sheet_drawings(parts)
    sheet_xml = _worksheet_xml(parts)
    for sheet, drawing_name in drawings.items():
        if sheet.startswith("Bad Spot"):
            continue
        drawing = parts[drawing_name].decode("utf-8")
        stripped = re.sub(
            r'<oneCellAnchor>(?:(?!</oneCellAnchor>).)*prst="ellipse".*?</oneCellAnchor>',
            "",
            drawing,
            flags=re.S,
        )
        parts[drawing_name] = stripped.encode("utf-8")

    for sheet, png in zoom_for_sheet.items():
        drawing_name = drawings[sheet]
        rels_name = drawing_name.replace("drawings/", "drawings/_rels/") + ".rels"
        rels = parts[rels_name].decode("utf-8")
        drawing = parts[drawing_name].decode("utf-8")
        rid_media = {}
        for rel in re.findall(r"<Relationship\b[^>]*/>", rels):
            rid = re.search(r'Id="([^"]+)"', rel).group(1)
            target = re.search(r'Target="([^"]+)"', rel).group(1)
            media = target.lstrip("/") if target.startswith("/") else "xl/media/" + target.rsplit("/", 1)[1]
            rid_media[rid] = media
        pictures = []
        for block in re.findall(r"<oneCellAnchor>.*?</oneCellAnchor>", drawing, flags=re.S):
            if "<pic>" not in block:
                continue
            row = int(re.search(r"<row>(\d+)</row>", block).group(1))
            pictures.append((row, block))
        _row, zoom_block = max(pictures)
        embed = re.search(r'r:embed="([^"]+)"', zoom_block).group(1)
        media = rid_media[embed]
        image = Image.open(png).convert("RGB")
        buf = io.BytesIO()
        image.save(buf, "JPEG", quality=74, optimize=True)
        parts[media] = buf.getvalue()
        geom = MAP_CIRCLE_PIXELS[str(Path(png).resolve())]
        img_w, img_h = geom["size"]
        origin = re.search(
            r"<from><col>(\d+)</col><colOff>(\d+)</colOff><row>(\d+)</row><rowOff>(\d+)</rowOff></from><ext cx=\"(\d+)\" cy=\"(\d+)\"",
            zoom_block,
        )
        col, col_off, row, row_off, pic_cx, pic_cy = (int(v) for v in origin.groups())
        drawing = _drop_ellipses_on_picture(drawing, sheet_xml[sheet], zoom_block, keep_last=0)
        next_shape = max(int(i) for i in re.findall(r'<cNvPr id="(\d+)"', drawing)) + 1
        extras = []
        for circle in geom["circles"]:
            extras.append(_circle_anchor(circle, next_shape, col, col_off, row, row_off, pic_cx, pic_cy, img_w, img_h))
            next_shape += 1
        parts[drawing_name] = drawing.replace("</wsDr>", "".join(extras) + "</wsDr>").encode("utf-8")
        print(f"  {sheet}: replaced zoom picture, added {len(extras)} circles", flush=True)

    note_hits = 0
    for name, body in list(parts.items()):
        if not name.endswith(".xml"):
            continue
        text = body.decode("utf-8")
        if _CIRCLE_NOTE_OLD not in text:
            continue
        parts[name] = text.replace(_CIRCLE_NOTE_OLD, _CIRCLE_NOTE_NEW).encode("utf-8")
        note_hits += text.count(_CIRCLE_NOTE_OLD)
    pie_hits = 0
    for name, body in list(parts.items()):
        if not name.endswith(".xml"):
            continue
        text = body.decode("utf-8")
        changed = False
        if _PIE_NOTE_OLD in text and "sector pie" not in text:
            text = text.replace(_PIE_NOTE_OLD, _PIE_NOTE_NEW)
            pie_hits += 1
            changed = True
        if "Physical_Site_Database_V2.0.xlsx" in text or "Physical_Site_Database_V1.0.xlsb" in text:
            text = text.replace("Physical_Site_Database_V2.0.xlsx", "System DUMP.xlsb")
            text = text.replace("Physical_Site_Database_V1.0.xlsb", "System DUMP.xlsb")
            changed = True
        if changed:
            parts[name] = text.encode("utf-8")
    print(f"Updated circle note in {note_hits} place(s) and sector-pie note in {pie_hits}", flush=True)

    order = [n for n in names if n in parts]
    tmp = src.with_suffix(".tmp.xlsx")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in order:
            zf.writestr(name, parts[name])
    tmp.replace(VERSIONED_XLSX)
    if VERSIONED_XLSX.resolve() != REPORT_XLSX.resolve():
        shutil.copy2(VERSIONED_XLSX, REPORT_XLSX)
    spread_circle_anchors(VERSIONED_XLSX)
    if VERSIONED_XLSX.resolve() != REPORT_XLSX.resolve():
        shutil.copy2(VERSIONED_XLSX, REPORT_XLSX)
    print(f"Wrote {VERSIONED_XLSX}", flush=True)
    return VERSIONED_XLSX


def compress_workbook_images(path: Path, quality: int = 74) -> int:
    """Store the satellite maps as JPEG so the workbook stays a normal download.

    Picture size and the circle shapes are unchanged; only the photo bytes shrink.
    """
    from PIL import Image
    import io

    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}
    renamed = {}
    for name in list(parts):
        if not (name.startswith("xl/media/") and name.lower().endswith(".png")):
            continue
        if len(parts[name]) < 400_000:
            continue
        image = Image.open(io.BytesIO(parts[name])).convert("RGB")
        buf = io.BytesIO()
        image.save(buf, "JPEG", quality=quality, optimize=True)
        jpg = name[:-4] + ".jpg"
        parts[jpg] = buf.getvalue()
        del parts[name]
        renamed[name] = jpg
    if not renamed:
        return 0
    for name, body in list(parts.items()):
        if not name.endswith(".rels"):
            continue
        text = body.decode("utf-8")
        for old, new in renamed.items():
            text = text.replace(old, new)
            text = text.replace(old.rsplit("/", 1)[1], new.rsplit("/", 1)[1])
        parts[name] = text.encode("utf-8")
    types = parts["[Content_Types].xml"].decode("utf-8")
    if 'Extension="jpg"' not in types:
        types = types.replace(
            "<Default ",
            '<Default Extension="jpg" ContentType="image/jpeg" /><Default ',
            1,
        )
        parts["[Content_Types].xml"] = types.encode("utf-8")
    order = [n for n in names if n in parts] + [n for n in parts if n not in names]
    tmp = path.with_suffix(".tmp.xlsx")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in order:
            zf.writestr(name, parts[name])
    tmp.replace(path)
    return len(renamed)


def banner(ws: Worksheet, title: str, subtitle: str, last_col: int = 12) -> None:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
    write_cell(ws, 1, 1, title, size=20, bold=True, color=WHITE, fill_color=NAVY, align="left")
    ws.row_dimensions[1].height = 28
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=last_col)
    write_cell(ws, 2, 1, subtitle, size=12, color=WHITE, fill_color=NAVY)
    ws.row_dimensions[2].height = 20
    for col in range(1, last_col + 1):
        ws.cell(1, col).fill = fill(NAVY)
        ws.cell(2, col).fill = fill(NAVY)
        ws.cell(1, col).font = font(20, bold=True, color=WHITE)
        ws.cell(2, col).font = font(12, color=WHITE)


def section_bar(ws: Worksheet, row: int, text: str, start_col: int, end_col: int, fill_color=YELLOW) -> None:
    """Yellow section header like IDLE Mode / Active Mode."""
    ws.merge_cells(start_row=row, start_column=start_col, end_row=row, end_column=end_col)
    write_cell(ws, row, start_col, text, size=13, bold=True, color=NAVY, fill_color=fill_color, align="center")
    ws.row_dimensions[row].height = 22
    for col in range(start_col, end_col + 1):
        ws.cell(row, col).fill = fill(fill_color)
        ws.cell(row, col).font = font(13, bold=True, color=NAVY)
        ws.cell(row, col).alignment = Alignment(horizontal="center", vertical="center")


def save_active_placeholder(path: Path) -> Path:
    """Blue placeholder shown until Active Mode logs are provided."""
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.4, 8.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.add_patch(plt.Rectangle((0.12, 0.38), 0.76, 0.24, facecolor="#2E86C1", edgecolor="none", linewidth=0))
    ax.text(
        0.5,
        0.50,
        "Later I will give you data,\nthen plot here",
        ha="center",
        va="center",
        color="white",
        fontsize=14,
        fontweight="bold",
    )
    fig.savefig(path, dpi=140, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    return path


def write_table(ws, start_row: int, start_col: int, headers: list[str], rows: list[list], header_fill=NAVY, num_formats: dict[int, str] | None = None):
    for i, h in enumerate(headers):
        cell = write_cell(ws, start_row, start_col + i, h, size=11, bold=True, color=WHITE, fill_color=header_fill, align="center")
        cell.border = THIN
    for r_i, row in enumerate(rows, start=start_row + 1):
        bg = LIGHT if (r_i - start_row) % 2 == 0 else WHITE
        for c_i, value in enumerate(row):
            fmt = (num_formats or {}).get(c_i)
            cell = write_cell(ws, r_i, start_col + c_i, value, fill_color=bg, align="center" if c_i else "left", num_fmt=fmt)
            cell.border = THIN
    return start_row + len(rows)


def _title_outside(title_obj) -> None:
    if title_obj is None:
        return
    try:
        title_obj.overlay = False
    except Exception:
        pass


def reserve_plot_area(chart, left=0.14, top=0.16, width=0.78, height=0.60) -> None:
    """Keep plot area inside the frame so axis titles and tick levels stay visible."""
    chart.layout = Layout(
        manualLayout=ManualLayout(
            xMode="edge",
            yMode="edge",
            x=left,
            y=top,
            w=width,
            h=height,
        )
    )


def apply_xy_levels(
    chart,
    x_title: str,
    y_title: str,
    y_min=None,
    y_max=None,
    show_all_x_ticks=True,
    x_tick_skip=None,
    rotate_x=False,
    y_major_unit=None,
    y_ax_pos="l",
    layout=True,
    y_num_fmt=None,
) -> None:
    """Put category levels on the bottom (X) and value levels on the left (Y).

    openpyxl defaults both axes to axPos='l', which Excel then draws without
    horizontal tick labels or a usable vertical scale — the bug in the v1.3 charts.
    """
    chart.x_axis.title = x_title
    chart.y_axis.title = y_title
    _title_outside(getattr(chart, "title", None))
    _title_outside(chart.x_axis.title)
    _title_outside(chart.y_axis.title)
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    chart.x_axis.axPos = "b"
    chart.y_axis.axPos = y_ax_pos
    chart.x_axis.tickLblPos = "nextTo"
    chart.y_axis.tickLblPos = "nextTo"
    chart.x_axis.majorTickMark = "out"
    chart.y_axis.majorTickMark = "out"
    chart.x_axis.minorTickMark = "none"
    chart.y_axis.minorTickMark = "none"
    if y_num_fmt:
        chart.y_axis.numFmt = y_num_fmt
    if x_tick_skip is not None:
        try:
            chart.x_axis.tickLblSkip = int(x_tick_skip)
            chart.x_axis.tickMarkSkip = int(x_tick_skip)
        except Exception:
            pass
    elif show_all_x_ticks:
        try:
            chart.x_axis.tickLblSkip = 1
            chart.x_axis.tickMarkSkip = 1
        except Exception:
            pass
    if y_min is not None:
        chart.y_axis.scaling.min = y_min
    if y_max is not None:
        chart.y_axis.scaling.max = y_max
    if y_major_unit is not None:
        try:
            chart.y_axis.majorUnit = y_major_unit
        except Exception:
            pass
    if rotate_x:
        # Rotation only — do not add an empty text run, which blanks tick labels.
        chart.x_axis.txPr = RichText(
            bodyPr=RichTextProperties(rot="-5400000", wrap="square", anchor="ctr"),
            p=[Paragraph(pPr=ParagraphProperties(defRPr=CharacterProperties(sz=700)))],
        )
    if layout:
        reserve_plot_area(chart)


def style_chart(chart, color: str, title: str, y_title: str, x_title: str, width=14, height=8, show_legend=False) -> None:
    chart.title = title
    chart.y_axis.title = y_title
    chart.x_axis.title = x_title
    chart.style = 10
    chart.width = width
    chart.height = height
    if show_legend:
        chart.legend.position = "b"
    else:
        chart.legend = None
    if chart.series:
        chart.series[0].graphicalProperties.solidFill = color
        chart.series[0].graphicalProperties.line.solidFill = color
    apply_xy_levels(chart, x_title, y_title, show_all_x_ticks=False, rotate_x=False)


def add_col_chart(ws_data, ws_dest, anchor, title, color, cat_col, data_col, min_row, max_row, y_title, x_title, width=14, height=8, show_legend=False):
    chart = BarChart()
    chart.type = "col"
    cats = Reference(ws_data, min_col=cat_col, min_row=min_row, max_row=max_row)
    data = Reference(ws_data, min_col=data_col, min_row=min_row - 1, max_row=max_row)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    style_chart(chart, color, title, y_title, x_title, width=width, height=height, show_legend=show_legend)
    chart.shape = 4
    ws_dest.add_chart(chart, anchor)
    return chart


def add_stacked_col_chart(ws_data, ws_dest, anchor, title, cat_col, data_min, data_max, min_row, max_row, y_title, x_title, colors, width=14, height=8):
    chart = BarChart()
    chart.type = "col"
    chart.grouping = "stacked"
    chart.overlap = 100
    cats = Reference(ws_data, min_col=cat_col, min_row=min_row, max_row=max_row)
    data = Reference(ws_data, min_col=data_min, max_col=data_max, min_row=min_row - 1, max_row=max_row)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.title = title
    chart.y_axis.title = y_title
    chart.x_axis.title = x_title
    chart.style = 10
    chart.width = width
    chart.height = height
    chart.legend.position = "b"
    apply_xy_levels(chart, x_title, y_title, show_all_x_ticks=False, rotate_x=False)
    for i, color in enumerate(colors):
        if i < len(chart.series):
            hexcol = color.lstrip("#")
            chart.series[i].graphicalProperties.solidFill = hexcol
            chart.series[i].graphicalProperties.line.solidFill = hexcol
    ws_dest.add_chart(chart, anchor)
    return chart


def add_line_chart(ws_data, ws_dest, anchor, title, color, cat_col, data_col, min_row, max_row, y_title, x_title, width=14, height=8, legend=False):
    chart = LineChart()
    cats = Reference(ws_data, min_col=cat_col, min_row=min_row, max_row=max_row)
    data = Reference(ws_data, min_col=data_col, min_row=min_row - 1, max_row=max_row)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    style_chart(chart, color, title, y_title, x_title, width=width, height=height)
    if legend:
        chart.legend.position = "b"
    chart.series[0].graphicalProperties.line.solidFill = color
    chart.series[0].graphicalProperties.line.width = 18000
    ws_dest.add_chart(chart, anchor)
    return chart


def align_hist_bins(fine_bins, boundaries) -> np.ndarray:
    """Insert legend boundaries so a fine bin never straddles two colours."""
    return np.unique(
        np.concatenate(
            [
                np.asarray(fine_bins, dtype=float),
                np.asarray(boundaries, dtype=float),
            ]
        )
    )


def write_stacked_hist(
    ws,
    start_col,
    values,
    fine_bins,
    class_series,
    class_labels,
    classify_fn=None,
):
    """Write stacked hist with at most one legend colour per x-bin.

    When ``classify_fn`` is set, each fine bin's full sample count goes to the
    series matching the bin midpoint. That stops boundary bins (e.g. -116 dBm
    straddling -115) from painting yellow and light-red in the same column.
    """
    values = pd.to_numeric(values, errors="coerce")
    mask = values.notna()
    values = values[mask]
    ws.cell(1, start_col, "bin")
    for j, lab in enumerate(class_labels):
        ws.cell(1, start_col + 1 + j, str(lab))
    lefts = fine_bins[:-1]
    rights = fine_bins[1:]
    if classify_fn is not None:
        counts_all, _ = np.histogram(values.to_numpy(), bins=fine_bins)
        mids = 0.5 * (np.asarray(lefts, dtype=float) + np.asarray(rights, dtype=float))
        mid_labels = classify_fn(pd.Series(mids)).astype(str).to_numpy()
        for i, (left, n, lab) in enumerate(zip(lefts, counts_all, mid_labels), start=2):
            ws.cell(i, start_col, float(left))
            for j, L in enumerate(class_labels):
                ws.cell(i, start_col + 1 + j, int(n) if str(lab) == str(L) else 0)
    else:
        classes = class_series.reindex(values.index).astype(str)
        for i, left in enumerate(lefts, start=2):
            ws.cell(i, start_col, float(left))
        for j, lab in enumerate(class_labels):
            subset = values[classes == str(lab)]
            counts, _ = np.histogram(subset.to_numpy(), bins=fine_bins)
            for i, n in enumerate(counts, start=2):
                ws.cell(i, start_col + 1 + j, int(n))
    return {
        "cat_col": start_col,
        "data_min": start_col + 1,
        "data_max": start_col + len(class_labels),
        "n": len(lefts),
    }


def write_chart_data(ws: Worksheet, df: pd.DataFrame) -> dict:
    """Hidden sheet holding all series used by Excel charts."""
    # Include -95 / -115 so 2 dBm bars do not straddle RSRP legend edges.
    rsrp_bins = align_hist_bins(np.arange(-140, -48, 2), MAP_RSRP_THRESHOLDS)
    rsrq_bins = np.arange(-24, -2.5, 0.5)
    sinr_bins = np.arange(-15, 31, 1)

    rsrp_cls = rsrp_map_class(df["RSRP"])
    rsrq_cls = rsrq_map_class(df["RSRQ"])
    sinr_cls = sinr_map_class(df["SINR"])

    blocks = {
        "RSRP": write_stacked_hist(
            ws, 26, df["RSRP"], rsrp_bins, rsrp_cls, MAP_RSRP_LABELS, rsrp_map_class
        ),
        "RSRQ": write_stacked_hist(
            ws, 35, df["RSRQ"], rsrq_bins, rsrq_cls, MAP_RSRQ_LABELS, rsrq_map_class
        ),
        "SINR": write_stacked_hist(
            ws, 41, df["SINR"], sinr_bins, sinr_cls, MAP_SINR_LABELS, sinr_map_class
        ),
    }

    percentiles = list(range(0, 101, 2))
    ws.cell(1, 7, "Percentile")
    ws.cell(1, 8, "RSRP_CDF")
    ws.cell(1, 9, "RSRQ_CDF")
    ws.cell(1, 10, "SINR_CDF")
    rsrp = df["RSRP"].dropna()
    rsrq = df["RSRQ"].dropna()
    sinr = df["SINR"].dropna()
    rsrp_p = np.nanpercentile(rsrp, percentiles)
    rsrq_p = np.nanpercentile(rsrq, percentiles)
    sinr_p = np.nanpercentile(sinr, percentiles)
    for i, p in enumerate(percentiles, start=2):
        ws.cell(i, 7, p)
        ws.cell(i, 8, float(rsrp_p[i - 2]))
        ws.cell(i, 9, float(rsrq_p[i - 2]))
        ws.cell(i, 10, float(sinr_p[i - 2]))
    blocks["cdf_n"] = len(percentiles)

    ws.cell(1, 12, "RSRP_quality")
    ws.cell(1, 13, "RSRP_quality_n")
    rsrp_q = rsrp_range_counts(df["RSRP"])
    for i, (label, n) in enumerate(rsrp_q.items(), start=2):
        ws.cell(i, 12, str(label))
        ws.cell(i, 13, int(n))
    blocks["rsrp_q_n"] = len(rsrp_q)
    ws.cell(1, 15, "RSRQ_quality")
    ws.cell(1, 16, "RSRQ_quality_n")
    for i, (label, n) in enumerate(map_range_counts(df["RSRQ"], rsrq_map_class, MAP_RSRQ_LABELS).items(), start=2):
        ws.cell(i, 15, str(label))
        ws.cell(i, 16, int(n))
    ws.cell(1, 18, "SINR_quality")
    ws.cell(1, 19, "SINR_quality_n")
    for i, (label, n) in enumerate(map_range_counts(df["SINR"], sinr_map_class, MAP_SINR_LABELS).items(), start=2):
        ws.cell(i, 18, str(label))
        ws.cell(i, 19, int(n))

    ts = (
        df.dropna(subset=["Time"])
        .set_index("Time")[["RSRP", "RSRQ", "SINR"]]
        .resample("10min")
        .mean()
        .dropna(how="all")
    )
    if len(ts) > 900:
        ts = ts.iloc[:: max(1, len(ts) // 900)]
    ws.cell(1, 21, "Time")
    ws.cell(1, 22, "RSRP")
    ws.cell(1, 23, "RSRQ")
    ws.cell(1, 24, "SINR")
    for i, (t, row) in enumerate(ts.iterrows(), start=2):
        cell = ws.cell(i, 21, pd.Timestamp(t).to_pydatetime())
        cell.number_format = "yyyy-mm-dd hh:mm"
        ws.cell(i, 22, None if pd.isna(row["RSRP"]) else float(row["RSRP"]))
        ws.cell(i, 23, None if pd.isna(row["RSRQ"]) else float(row["RSRQ"]))
        ws.cell(i, 24, None if pd.isna(row["SINR"]) else float(row["SINR"]))
    blocks["ts_n"] = len(ts)

    rsrp_vs_bins = list(range(-80, -126, -1))
    pair = df.copy()
    pair["rsrp_bin"] = pd.to_numeric(pair["RSRP"], errors="coerce").round().astype("Int64")
    ws.cell(1, 50, "RSRP_dBm")
    ws.cell(1, 51, "SINR")
    ws.cell(1, 52, "RSRQ")
    all_mean = pair.groupby("rsrp_bin")[["SINR", "RSRQ"]].mean()
    for i, b in enumerate(rsrp_vs_bins, start=2):
        ws.cell(i, 50, int(b))
        if b in all_mean.index:
            ws.cell(i, 51, None if pd.isna(all_mean.loc[b, "SINR"]) else float(all_mean.loc[b, "SINR"]))
            ws.cell(i, 52, None if pd.isna(all_mean.loc[b, "RSRQ"]) else float(all_mean.loc[b, "RSRQ"]))
    blocks["vs_n"] = len(rsrp_vs_bins)
    return blocks


def write_vs_block(ws: Worksheet, df: pd.DataFrame, cat_col: int, sinr_col: int, rsrq_col: int) -> int:
    """Mean SINR and RSRQ for each 1 dB RSRP bin, used by the RSRP vs KPIs charts."""
    rsrp_vs_bins = list(range(-80, -126, -1))
    pair = df.copy()
    pair["rsrp_bin"] = pd.to_numeric(pair["RSRP"], errors="coerce").round().astype("Int64")
    ws.cell(1, cat_col, "RSRP_dBm")
    ws.cell(1, sinr_col, "SINR")
    ws.cell(1, rsrq_col, "RSRQ")
    all_mean = pair.groupby("rsrp_bin")[["SINR", "RSRQ"]].mean()
    for i, b in enumerate(rsrp_vs_bins, start=2):
        ws.cell(i, cat_col, int(b))
        if b in all_mean.index:
            ws.cell(i, sinr_col, None if pd.isna(all_mean.loc[b, "SINR"]) else float(all_mean.loc[b, "SINR"]))
            ws.cell(i, rsrq_col, None if pd.isna(all_mean.loc[b, "RSRQ"]) else float(all_mean.loc[b, "RSRQ"]))
    return len(rsrp_vs_bins)


def _campaign_label(series: pd.Series) -> str:
    """Collapse SYS suffixes so AUTO VOICE_SYS01 and AUTO VOICE_SYS02 read as AUTO VOICE."""
    values = series.dropna().astype(str).str.strip()
    values = values[values.ne("") & values.str.lower().ne("nan")]
    if values.empty:
        return ""
    upper = values.str.upper()
    if upper.str.contains("AUTO VOICE").all():
        return "AUTO VOICE"
    if upper.str.contains("AUTO DATA").all():
        return "AUTO DATA"
    return str(values.mode().iloc[0])


def build_cover(
    ws: Worksheet,
    df: pd.DataFrame,
    active: pd.DataFrame | None = None,
    active_raw_n: int = 0,
    active_operator_n: int = 0,
) -> None:
    last_col = 20
    banner(
        ws,
        "  Bogura Drive-Test Report",
        f"  Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}  |  IDLE + Active Mode  |  Gridlines off  |  Freeze panes off",
        last_col=last_col,
    )
    set_widths(ws, {get_column_letter(i): 14 for i in range(1, last_col + 1)})
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 18
    ws.column_dimensions["E"].width = 20
    section_bar(ws, 3, "IDLE Mode", 1, last_col)

    write_cell(ws, 5, 1, "Dataset", size=14, bold=True)
    info_rows = [
        ["Mode", "IDLE (scanner)"],
        ["Generated", datetime.now().strftime("%Y-%m-%d %H:%M")],
        ["Archive", "Borga_Idle_V2.0.7z"],
        ["CSV files", int(df["Source"].nunique())],
        ["Merged samples", int(len(df))],
        ["Start time", df["Time"].min()],
        ["End time", df["Time"].max()],
        ["Unique Cell Ids", int(df["Cell Id"].nunique())],
        ["Longitude range", f"{df['Longitude'].min():.5f} – {df['Longitude'].max():.5f}"],
        ["Latitude range", f"{df['Latitude'].min():.5f} – {df['Latitude'].max():.5f}"],
        ["Site database", SITE_DB_PATH.name if SITE_DB_PATH.exists() else "not provided"],
    ]
    write_table(ws, 6, 1, ["Item", "Value"], info_rows, num_formats={1: "#,##0"})
    ws.cell(12, 2).number_format = "yyyy-mm-dd hh:mm:ss"
    ws.cell(13, 2).number_format = "yyyy-mm-dd hh:mm:ss"

    write_cell(ws, 5, 4, "Radio KPIs (all samples)", size=14, bold=True)
    stats_headers = ["KPI", "Count", "Min", "P5", "Median", "Mean", "P95", "Max"]
    stats_rows = []
    for name in ("RSRP", "RSRQ", "SINR"):
        st = kpi_stats(df[name])
        stats_rows.append(
            [name, st["Count"], st["Min"], st["P5"], st["Median"], st["Mean"], st["P95"], st["Max"]]
        )
    write_table(
        ws,
        6,
        4,
        stats_headers,
        stats_rows,
        num_formats={1: "#,##0", 2: "0.00", 3: "0.00", 4: "0.00", 5: "0.00", 6: "0.00", 7: "0.00"},
    )

    write_cell(ws, 18, 1, "How to read this workbook", size=14, bold=True)
    notes = [
        "Cover \u2014 Active Mode first, then Idle. The bad-spot summary lists Active, then Idle.",
        "RSRP / RSRQ / SINR \u2014 Active Mode Robi UE on the left (combined all-band map with bad spots, then L900 / L1800 / L2100 / L2600). Idle scanner on the right, same layers. No site pies.",
        "Bad Spot RSRP / RSRQ / SINR are Idle. Bad Spot RSRP_Active / RSRQ_Active / SINR_Active apply the same poor-run rules to the Active Robi track. Each bad spot is its own large map, in order. The combined view has no circles.",
        "Poor is RSRP below -120 dBm (red only; -115 through -120 is light red and is not poor), RSRQ at or below -20 dB (inside red -30 to -17), SINR at or below 0 dB (orange/red); every poor segment is circled, however short.",
        "RSRP vs KPIs is Idle. RSRP vs KPIs_Active is the same chart set for the Active Robi UE.",
        "Sample Log \u2014 evenly spaced subset of the Idle samples (full logs: output/Bogura_merged.csv.gz and output/Bogura_active_merged.csv.gz).",
    ]
    for i, text in enumerate(notes):
        ws.merge_cells(start_row=19 + i, start_column=1, end_row=19 + i, end_column=11)
        write_cell(ws, 19 + i, 1, text, wrap=True)
        ws.row_dimensions[19 + i].height = 18

    write_cell(ws, 25, 1, "Band mix (DL EARFCN)", size=14, bold=True)
    band = df["Band"].value_counts()
    band_rows = [[str(k), int(v), v / len(df)] for k, v in band.items()]
    write_table(ws, 26, 1, ["Band", "Samples", "Share"], band_rows, num_formats={1: "#,##0", 2: "0.0%"})

    write_cell(ws, 25, 5, "RSRP ranges (dBm)", size=14, bold=True)
    rsrp_q = rsrp_range_counts(df["RSRP"])
    rsrp_rows = [[str(label), int(n), n / len(df)] for label, n in rsrp_q.items()]
    write_table(
        ws,
        26,
        5,
        ["Range", "Samples", "Share"],
        rsrp_rows,
        num_formats={1: "#,##0", 2: "0.0%"},
    )
    write_cell(
        ws,
        36,
        5,
        "Ranges match the coverage-map legend: -95 to 0 (dark green), -110 to -95 (green), -115 to -110 (yellow), -120 to -115 (light red, from -115), -150 to -120 (red).",
        size=9,
        wrap=True,
    )
    ws.merge_cells(start_row=36, start_column=5, end_row=36, end_column=8)
    section_bar(ws, 42, "Active Mode", 1, last_col)
    if active is None or active.empty:
        write_cell(ws, 44, 1, "Active Mode log was not provided.", size=12, color="7F8C8D")
        return
    write_cell(ws, 44, 1, "Dataset", size=14, bold=True)
    plotted_n = int(len(active))
    operator_n = int(active_operator_n) if active_operator_n else plotted_n
    campaign = _campaign_label(active["Campaign"]) if "Campaign" in active.columns else ""
    voice = "VOICE" in campaign.upper()
    info_rows = [
        ["Mode", "Active (UE voice)" if voice else "Active (UE)"],
        ["Archive", ACTIVE_ARCHIVE.name],
        ["Campaign", campaign or "—"],
        ["Home Operator", ACTIVE_OPERATOR],
        ["Type", ACTIVE_CELL_TYPE],
        [f"{ACTIVE_OPERATOR} {ACTIVE_CELL_TYPE} rows", operator_n],
        ["Plotted samples", plotted_n],
        ["CSV files", int(active["Source"].nunique())],
        ["Start time", active["Time"].min()],
        ["End time", active["Time"].max()],
        ["Unique Cell Ids", int(active["Cell Id"].nunique())],
    ]
    write_table(ws, 45, 1, ["Item", "Value"], info_rows, num_formats={1: "#,##0"})
    ws.cell(54, 2).number_format = "yyyy-mm-dd hh:mm:ss"
    ws.cell(55, 2).number_format = "yyyy-mm-dd hh:mm:ss"
    write_cell(ws, 44, 4, f"Radio KPIs ({ACTIVE_OPERATOR}, plotted rows)", size=14, bold=True)
    stats_headers = ["KPI", "Count", "Min", "P5", "Median", "Mean", "P95", "Max"]
    stats_rows = []
    for name in ("RSRP", "RSRQ", "SINR"):
        st = kpi_stats(active[name])
        stats_rows.append(
            [name, st["Count"], st["Min"], st["P5"], st["Median"], st["Mean"], st["P95"], st["Max"]]
        )
    write_table(
        ws, 45, 4, stats_headers, stats_rows,
        num_formats={1: "#,##0", 2: "0.00", 3: "0.00", 4: "0.00", 5: "0.00", 6: "0.00", 7: "0.00"},
    )
    ws.merge_cells(start_row=50, start_column=4, end_row=51, end_column=11)
    write_cell(
        ws, 50, 4,
        f"Maps and bad spots use Home Operator {ACTIVE_OPERATOR} and Type {ACTIVE_CELL_TYPE}. "
        f"Where several of those rows share a latitude and longitude, the strongest RSRP is kept. "
        "That row is one band, and its RSRQ and SINR are the values drawn. "
        "Cell Id is the Cell Id column, or the last number of the CGI when that column is empty. "
        f"The log is {ACTIVE_ARCHIVE.name}. Start and end are the timestamps in that log.",
        size=9, wrap=True,
    )


def build_kpi_sheet(
    ws,
    name: str,
    unit: str,
    map_path: Path | None,
    active_map: Path | None,
    band_maps: dict[str, Path],
    active_band_maps: dict[str, Path] | None = None,
):
    last_col = 18
    em = "\u2014"
    banner(ws, f"  {name} Report", f"  Unit: {unit}  |  Active and Idle coverage maps  |  Gridlines off", last_col=last_col)
    set_widths(ws, {get_column_letter(i): 14 for i in range(1, last_col + 1)})
    section_bar(ws, 4, f"{name} coverage map {em} Active Mode  |  {ACTIVE_OPERATOR}", 1, 8)
    section_bar(ws, 4, f"{name} coverage map {em} IDLE Mode  |  Combined view  |  bad spots", 10, 18)
    if active_map and active_map.exists():
        add_image(ws, active_map, "A6", width=620, height=760)
    if map_path and map_path.exists():
        add_image(ws, map_path, "J6", width=620, height=760)

    start_row = 6 + 760 // 20 + 3
    block = 700 // 20 + 5
    active_band_maps = active_band_maps or {}
    for i, layer in enumerate(REPORT_LAYERS):
        row = start_row + i * block
        section_bar(ws, row, f"{name} coverage map {em} Active Mode_{layer}", 1, 8)
        section_bar(ws, row, f"{name} coverage map {em} IDLE Mode_{layer}", 10, 18)
        active_path = active_band_maps.get(layer)
        if active_path and active_path.exists():
            add_image(ws, active_path, f"A{row + 2}", width=560, height=700)
        band_path = band_maps.get(layer)
        if band_path and band_path.exists():
            add_image(ws, band_path, f"J{row + 2}", width=560, height=700)


def _kind_label(kind: object, kpi: object = None) -> str:
    text = str(kind or "")
    if text == "discrete":
        return "Discrete area \u2265 1 km\u00b2"
    return consecutive_label(str(kpi)) if kpi in BAD_SPOT_RULES else "Consecutive \u2265 200 m"


BAD_SPOT_KPI_NOTES = {
    "RSRP": (
        "Poor is RSRP below -120 dBm. Only the red bin is a bad spot. Light red, from -115 through -120, is not a bad spot. "
        "Every poor segment is covered by a circle. Nearby segments join one circle, up to 10 km across, "
        "and a longer poor road is split into several circles. "
        "The combined view at the top is the all-band best-server map on satellite imagery, the same basemap as the "
        "RSRP sheet. The legend is on the left with the sample count of each colour, and there are no circles. "
        "Best server is the strongest band per scanner sweep, so a weak band is never mapped as the coverage of a road."
    ),
    "RSRQ": (
        "Poor is RSRQ at or below -20 dB. That sits inside the red bin (-30 to -17); red above -20 is not a bad spot. "
        "Every poor segment is covered by a circle. "
        "Nearby runs join one circle, up to 10 km across, and separate pockets stay separate circles. "
        "The combined view at the top is the all-band best-server map on satellite imagery, the same basemap as the "
        "RSRP sheet. The legend is on the left with the sample count of each colour, and there are no circles."
    ),
    "SINR": (
        "Poor is SINR at or below 0 dB (orange and red), and every poor segment is covered by a circle. "
        "Nearby runs join one circle, up to 10 km across. Where the poor road is spread out, "
        "several circles sit inside the same 10 km neighbourhood instead of one circle covering the good road between them. "
        "The combined view at the top is the all-band best-server map on satellite imagery, with no circles."
    ),
}


def place_solution_summary(ws, row: int, plans: list[dict]) -> int:
    """Count of tilt, 4th sector, and new site, just above the bad-spot table."""
    counts = {"tune": 0, "fourth": 0, "new": 0, "ep": 0}
    for plan in plans:
        kind = str(plan.get("kind") or "")
        if kind in counts:
            counts[kind] += 1
    write_cell(ws, row, 1, "Summary of proposed solutions", size=14, bold=True, color=NAVY)
    write_table(
        ws,
        row + 2,
        1,
        ["Solution", "Count"],
        [
            ["Tilt and azimuth", counts["tune"]],
            ["4th sector, L900", counts["fourth"]],
            ["New 3-sector site", counts["new"]],
            ["On site EP Check", counts["ep"]],
            ["All bad spots", len(plans)],
        ],
        num_formats={1: "#,##0"},
    )
    return row + 9


def _bad_spot_table_rows(spots: pd.DataFrame, *, include_kpi: bool = True, plans: list[dict] | None = None) -> list[list]:
    rows = []
    for n, (_, s) in enumerate(spots.iterrows(), start=1):
        top_cell = "" if pd.isna(s.get("top_cell", pd.NA)) else int(s["top_cell"])
        length_m = s.get("length_m", np.nan)
        area_km2 = s.get("area_km2", np.nan)
        row = [
            f"Circle {n}",
            _kind_label(s.get("kind"), s.get("kpi")),
        ]
        if include_kpi:
            row.append(str(s["kpi"]))
        row.extend(
            [
                float(s["lat"]),
                float(s["lon"]),
                int(s["n"]),
                int(s["n_poor"]),
                float(s["map_poor_share"]) if "map_poor_share" in s.index and pd.notna(s.get("map_poor_share")) else float(s["poor_pct"]),
                float(s["mean"]),
                float(s["mean_rsrp"]),
                float(s["mean_rsrq"]),
                float(s["mean_sinr"]),
                None if pd.isna(length_m) else float(length_m),
                None if pd.isna(area_km2) else float(area_km2),
                top_cell,
            ]
        )
        if plans is not None:
            plan = plans[n - 1]
            row.extend([plan.get("site", ""), plan.get("population", ""), plan.get("final", "")])
        rows.append(row)
    return rows


def _detection_summary(kpi: str, spots: pd.DataFrame) -> str:
    """State how many spots the rules found and how many of them are drawn."""
    if spots is None or spots.empty:
        return (
            f"The rules find 0 poor {kpi} circle(s) and 0 discrete area(s). "
            f"No {kpi} location meets either rule."
        )
    total_consec = int(spots.attrs.get("total_consecutive", int((spots["kind"] == "consecutive").sum())))
    total_discrete = int(spots.attrs.get("total_discrete", int((spots["kind"] == "discrete").sum())))
    shown_consec = int((spots["kind"] == "consecutive").sum())
    minimum = min_consecutive_m(kpi)
    if minimum <= 0:
        text = (
            f"The rules find {total_consec:,} poor {kpi} circle(s), each drawn up to 10 km and together "
            f"covering every poor segment, and {total_discrete:,} discrete area(s) of at least 1 km\u00b2."
        )
    else:
        text = (
            f"The rules find {total_consec:,} consecutive {kpi} run(s) of at least {minimum:,.0f} m "
            f"and {total_discrete:,} discrete area(s) of at least 1 km\u00b2."
        )
    if total_consec > shown_consec:
        text += f" The {shown_consec:,} longest runs are mapped and listed below."
    longest_short = float(spots.attrs.get("longest_short_m", 0.0))
    if minimum > 0 and longest_short >= 50:
        text += (
            f" The longest poor segment that misses the rule is {math.floor(longest_short):,} m, "
            "so shorter poor patches on the map are left unmarked."
        )
    return text


def _zoom_display_height(path: Path | None, spots: pd.DataFrame, width: int = 860) -> int:
    n = 0 if spots is None or spots.empty else int(min(len(spots), 16))
    rows = max(1, (n + 3) // 4)
    return int(min(280 * rows, 1120))


def place_bad_spot_advice(ws, header_row: int, plan: dict) -> None:
    """Four description blocks on the right of one bad-spot map.

    Row heights stay at the default, so the movable circle on that map stays put.
    A full rebuild uses this path. The XML graft in write_bad_spot_advice uses the
    same titles, the same row spans, and the same text.
    """
    title = header_row + 2
    sections = plan.get("sections") or {}
    blocks = (
        ("Serving Cells details", sections.get("serving") or plan.get("serving") or ""),
        ("Bad Spot Details", sections.get("geography") or ""),
        ("Root Cause Analysis", sections.get("rca") or plan.get("finding") or ""),
        ("Suggestions", sections.get("suggestions") or plan.get("final") or ""),
    )
    spans = (8, 5, 5, 6)
    ws.merge_cells(start_row=title, start_column=9, end_row=title, end_column=16)
    write_cell(
        ws, title, 9, "Bad spot description",
        size=11, bold=True, color=NAVY, fill_color=LIGHT, align="center",
    )
    for col in range(9, 17):
        ws.cell(title, col).fill = fill(LIGHT)
        ws.cell(title, col).font = font(11, bold=True, color=NAVY)
        ws.cell(title, col).alignment = Alignment(horizontal="center", vertical="center")
    row = title + 1
    for (label, text), span in zip(blocks, spans):
        ws.merge_cells(start_row=row, start_column=9, end_row=row + span, end_column=9)
        ws.merge_cells(start_row=row, start_column=10, end_row=row + span, end_column=16)
        write_cell(ws, row, 9, label, size=11, bold=True, color=NAVY, align="center", wrap=True)
        write_cell(ws, row, 10, text, size=11, color=NAVY, align="left", wrap=True)
        ws.cell(row, 9).alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.cell(row, 10).alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        row += span + 1
    table_at = header_row + 32
    changes = plan.get("changes") or _parameter_changes(plan)
    ws.merge_cells(start_row=table_at, start_column=9, end_row=table_at, end_column=11)
    ws.merge_cells(start_row=table_at, start_column=12, end_row=table_at, end_column=15)
    ws.merge_cells(start_row=table_at, start_column=16, end_row=table_at, end_column=19)
    write_cell(ws, table_at, 9, "Parameter change", size=11, bold=True, color=NAVY, fill_color=LIGHT, align="center")
    write_cell(ws, table_at, 12, "Existing", size=11, bold=True, color=NAVY, fill_color=LIGHT, align="center")
    write_cell(ws, table_at, 16, "New Plan", size=11, bold=True, color=NAVY, fill_color=LIGHT, align="center")
    labels = ("Site", "Cell", "Sector", "Height", "Azimuth", "ET", "MT", "Height", "Azimuth", "ET", "MT")
    for index, text in enumerate(labels):
        write_cell(ws, table_at + 1, 9 + index, text, size=10, bold=True, color=NAVY, fill_color=LIGHT, align="center")
    shown = changes[:7]
    if not shown:
        ws.merge_cells(start_row=table_at + 2, start_column=9, end_row=table_at + 2, end_column=19)
        write_cell(ws, table_at + 2, 9, "No azimuth or tilt change.", size=10, color=NAVY, align="left")
        return
    for offset, item in enumerate(shown):
        values = (
            item.get("site") or "", item.get("cell") or "", item.get("sector") or "",
            _sheet_number(item.get("height")), _sheet_number(item.get("azimuth")),
            _sheet_number(item.get("et")), _sheet_number(item.get("mt")),
            _sheet_number(item.get("p_height")), _sheet_number(item.get("p_azimuth")),
            _sheet_number(item.get("p_et")), _sheet_number(item.get("p_mt")),
        )
        for index, text in enumerate(values):
            write_cell(ws, table_at + 2 + offset, 9 + index, text, size=10, color=NAVY, align="center" if index >= 3 else "left")


def build_kpi_bad_spot_sheet(
    ws,
    kpi: str,
    spots: pd.DataFrame,
    combined_map: Path,
    serial_maps: list[Path] | None,
    *,
    mode: str = "IDLE Mode",
    samples: pd.DataFrame | None = None,
) -> None:
    """Combined route with no circles, then one large map per bad spot down the left side."""
    last_col = 17
    map_span = 8
    em = "\u2014"
    banner(
        ws,
        f"  Bad Spot Analysis  {em}  {kpi}",
        f"  {mode}  |  Combined view has no circles  |  Bad spots in order  |  No numbering",
        last_col=last_col,
    )
    set_widths(ws, {get_column_letter(i): 13 for i in range(1, last_col + 1)})
    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["C"].width = 24
    ws.column_dimensions["O"].width = 18
    ws.column_dimensions["P"].width = 16
    ws.column_dimensions["Q"].width = 64
    section_bar(ws, 3, mode, 1, last_col)
    ws.merge_cells(start_row=4, start_column=1, end_row=7, end_column=last_col)
    active_rule = ""
    if mode.startswith("Active"):
        active_rule = (
            f"Active Mode uses Home Operator {ACTIVE_OPERATOR} and Type {ACTIVE_CELL_TYPE}, "
            "so one band is plotted at a location: the strongest RSRP. "
            "The RSRQ and SINR maps use that same row. "
        )
    note = (
        active_rule
        + BAD_SPOT_KPI_NOTES[kpi]
        + " Maps and rules read the same 50 m road bins: a bin is coloured by the median of the "
        "samples measured in it and counts as poor only when that median is "
        + ("below -120 dBm" if kpi == "RSRP" else "at or below the threshold")
        + ", and poor bins are drawn on top of good ones. A circle can therefore only sit on "
        "colour you can see. The combined view has no circles. Each bad spot below is one large map, "
        "Bad Spot 1 then Bad Spot 2, and its orange circle is a separate shape named Circle 1, "
        "Circle 2, and so on, in the same order as the table, so you can drag it. The RSRP, RSRQ and "
        "SINR sheets do not repeat these circles. Each bad-spot map draws a transparent cyan outline "
        "for every sector of a site that falls in that view, from System DUMP.xlsb. No sector of "
        "that site is left out, and the outline is not filled. The label on each arm is the Sector "
        "name. A yellow dashed line starts at the end of the serving sector, not at the middle of the site, "
        "and runs to each red sample inside the orange circle. That cell is the Cell Id on the sample, "
        "on L900, L1800, L2100 or L2600, and it has to be in System DUMP.xlsb. Every serving cell is drawn. "
        "The length beside the red is the full red stretch, and a short gap of good coverage stays in that length. "
        "The columns to the right of each map are a suggestion table. The solution comes from "
        "the nearest site that can be tilted or turned. A 4th sector is used only when no nearby "
        "sector can cover the spot, and it is hosted on the nearest site inside 3 km. An overshooter "
        "is downtilted by 1° only. A new 3-sector site is kept only when no host is inside 3 km. "
        "A blank with no plot inside the circle is counted "
        "with that bad spot. The list at the bottom has every bad spot, with Site, Population "
        "and Final solution on the right. "
        "Several circles can sit inside one 10 km neighbourhood when the poor "
        "road is not one stretch. A discrete patch of at least 1 km\u00b2 is a dotted circle. "
        + _detection_summary(kpi, spots)
        + " Numbers are not drawn on the maps."
    )
    if mode.startswith("Active"):
        note = note.replace(
            "Best server is the strongest band per scanner sweep, so a weak band is never mapped as the coverage of a road.",
            "That map keeps the strongest RSRP at each latitude and longitude, so only one Cell Id and one band are drawn there.",
        )
    write_cell(
        ws,
        4,
        1,
        note,
        size=11,
        wrap=True,
    )
    for row in range(4, 8):
        ws.row_dimensions[row].height = 36

    section_bar(ws, 9, f"Combined view {em} all-band {mode}  |  {kpi}  |  no circles", 1, last_col)
    map_h = 0
    if combined_map.exists():
        _, map_h = add_image(ws, combined_map, "A11", width=760, height=900)

    cursor = 11 + max(map_h, 660) // 20 + 3
    listed = spots if spots is None or len(spots) <= BAD_SPOT_TABLE_MAX else spots.head(BAD_SPOT_TABLE_MAX)
    plans = None
    if samples is not None and listed is not None and not listed.empty:
        plans = [bad_spot_advice(samples, kpi, listed.iloc[i], mode=mode) for i in range(len(listed))]
    maps = [p for p in (serial_maps or []) if p is not None and p.exists()]
    for i, path in enumerate(maps, start=1):
        section_bar(ws, cursor, f"Bad Spot {i}", 1, map_span)
        if plans is not None and i <= len(plans):
            place_bad_spot_advice(ws, cursor, plans[i - 1])
        _, spot_h = add_image(ws, path, f"A{cursor + 2}", width=780, height=720)
        cursor = cursor + 2 + max(spot_h, 360) // 20 + 3
    table_row = cursor if maps else cursor + 1
    if plans:
        table_row = place_solution_summary(ws, table_row, plans)

    table_title = f"Identified {kpi} bad spots"
    if spots is not None and len(spots) > BAD_SPOT_TABLE_MAX:
        table_title = f"{table_title}  \u2014  {BAD_SPOT_TABLE_MAX:,} longest of {len(spots):,}"
    write_cell(ws, table_row, 1, table_title, size=14, bold=True)
    headers = [
        "Circle",
        "Type",
        "Latitude",
        "Longitude",
        "Samples",
        "Poor samples",
        "Poor share",
        "Mean KPI",
        "Mean RSRP",
        "Mean RSRQ",
        "Mean SINR",
        "Length (m)",
        "Area (km\u00b2)",
        "Top Cell Id",
        "Site",
        "Population",
        "Final solution",
    ]
    rows = _bad_spot_table_rows(listed, include_kpi=False, plans=plans)
    write_table(
        ws,
        table_row + 1,
        1,
        headers,
        rows,
        num_formats={
            2: "0.00000",
            3: "0.00000",
            4: "#,##0",
            5: "#,##0",
            6: "0.0%",
            7: "0.00",
            8: "0.00",
            9: "0.00",
            10: "0.00",
            11: "#,##0",
            12: "0.00",
        },
    )
    if plans is not None:
        for offset in range(len(rows)):
            cell = ws.cell(table_row + 2 + offset, 17)
            cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            ws.row_dimensions[table_row + 2 + offset].height = 48
    note_row = table_row + 2 + len(rows)
    ws.merge_cells(start_row=note_row, start_column=1, end_row=note_row + 1, end_column=13)
    if kpi == "SINR":
        combined_line = "The combined view is the all-band coverage map on satellite imagery and has no circles. "
    else:
        combined_line = (
            "The combined view is the all-band coverage map on satellite imagery, the same basemap as the RSRP sheet. "
            "The legend is on the left with the sample count of each colour, and there are no circles. "
        )
    write_cell(
        ws,
        note_row,
        1,
        combined_line
        + "Each bad spot above is one large map. Its orange circle is a separate shape with the same "
        "name as the Circle column, so it can be dragged on its own. The space to the right of each "
        "map is that suggestion table. Site, Population and Final solution are filled for every bad spot "
        "in the table below. A blank with no plot inside the circle is counted with that bad spot. "
        "Poor share is the share of raw samples inside the spot box that are at or "
        "below the threshold. Length is the poor road inside the circle, and a single 50 m bin is "
        "reported as 50 m. Map numbers are omitted.",
        size=9,
        wrap=True,
    )
    ws.row_dimensions[note_row].height = 22
    ws.row_dimensions[note_row + 1].height = 22


def style_smooth_line(series, color: str, width=25000) -> None:
    hexcol = color.lstrip("#")
    series.graphicalProperties.line.solidFill = hexcol
    series.graphicalProperties.line.width = width
    series.smooth = True
    series.marker = Marker(symbol="none")


def add_vs_line_chart(ws_data, ws_dest, anchor, title, cat_col, data_min, data_max, min_row, max_row, y_title, colors, width=16, height=8):
    chart = LineChart()
    chart.style = 10
    chart.title = title
    chart.y_axis.title = y_title
    chart.x_axis.title = "RSRP (dBm)"
    chart.width = width
    chart.height = height
    chart.legend = None
    cats = Reference(ws_data, min_col=cat_col, min_row=min_row, max_row=max_row)
    data = Reference(ws_data, min_col=data_min, max_col=data_max, min_row=min_row - 1, max_row=max_row)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    for i, color in enumerate(colors):
        if i >= len(chart.series):
            break
        style_smooth_line(chart.series[i], color)
    if "RSRQ" in y_title:
        y_min, y_max, y_major, y_fmt = -20, 0, 5, "0.0"
    else:
        y_min, y_max, y_major, y_fmt = 0, 30, 5, "0"
    apply_xy_levels(
        chart, "RSRP (dBm)", y_title,
        y_min=y_min, y_max=y_max, show_all_x_ticks=False, x_tick_skip=5, rotate_x=False,
        y_major_unit=y_major, y_num_fmt=y_fmt,
    )
    reserve_plot_area(chart, left=0.12, top=0.14, width=0.82, height=0.70)
    ws_dest.add_chart(chart, anchor)
    return chart


def add_dual_axis_vs_chart(ws_data, ws_dest, anchor, n_rows, width=16, height=9, cat_col=50, sinr_col=51, rsrq_col=52):
    cats = Reference(ws_data, min_col=cat_col, min_row=2, max_row=1 + n_rows)
    sinr = LineChart()
    sinr.style = 10
    sinr.title = "RSRP vs SINR vs RSRQ"
    sinr.y_axis.title = "SINR (dB)"
    sinr.x_axis.title = "RSRP (dBm)"
    sinr.width = width
    sinr.height = height
    sinr.add_data(Reference(ws_data, min_col=sinr_col, min_row=1, max_row=1 + n_rows), titles_from_data=True)
    sinr.set_categories(cats)
    style_smooth_line(sinr.series[0], VS_SINR_LINE)
    sinr.legend.position = "b"

    rsrq = LineChart()
    rsrq.y_axis.axId = 200
    rsrq.y_axis.title = "RSRQ (dB)"
    rsrq.add_data(Reference(ws_data, min_col=rsrq_col, min_row=1, max_row=1 + n_rows), titles_from_data=True)
    style_smooth_line(rsrq.series[0], VS_RSRQ_LINE)
    sinr.y_axis.crosses = "min"
    rsrq.y_axis.crosses = "max"
    apply_xy_levels(
        sinr, "RSRP (dBm)", "SINR (dB)",
        y_min=0, y_max=30, show_all_x_ticks=False, x_tick_skip=5, rotate_x=False,
        y_major_unit=5, layout=False, y_num_fmt="0",
    )
    reserve_plot_area(sinr, left=0.12, top=0.14, width=0.74, height=0.58)
    rsrq.y_axis.delete = False
    rsrq.y_axis.axPos = "r"
    rsrq.y_axis.tickLblPos = "nextTo"
    rsrq.y_axis.majorTickMark = "out"
    rsrq.y_axis.minorTickMark = "none"
    rsrq.y_axis.title = "RSRQ (dB)"
    _title_outside(rsrq.y_axis.title)
    rsrq.y_axis.scaling.min = -20
    rsrq.y_axis.scaling.max = 0
    rsrq.y_axis.numFmt = "0.0"
    try:
        rsrq.y_axis.majorUnit = 10
    except Exception:
        pass
    sinr += rsrq
    ws_dest.add_chart(sinr, anchor)


def save_rsrp_scatter(df: pd.DataFrame, ycol: str, path: Path, ylabel: str, title: str, ylim=None) -> Path:
    sample = downsample(df.dropna(subset=["RSRP", ycol]), 18000)
    fig, ax = plt.subplots(figsize=(9.2, 6.2))
    ax.scatter(sample["RSRP"], sample[ycol], s=6, alpha=0.22, c="#1F618D", linewidths=0)
    x = sample["RSRP"].to_numpy()
    y = sample[ycol].to_numpy()
    if len(x) > 20:
        coeff = np.polyfit(x, y, 1)
        xs = np.linspace(np.nanmin(x), np.nanmax(x), 80)
        ax.plot(xs, np.polyval(coeff, xs), color="#17202A", lw=1.8, label="Trend")
        ax.legend(fontsize=8)
    ax.set_xlabel("RSRP (dBm)")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.set_xlim(-50, -130)
    if ylim:
        ax.set_ylim(*ylim)
    ax.xaxis.set_major_locator(MultipleLocator(5))
    ax.yaxis.set_major_locator(MultipleLocator(5 if "SINR" in ylabel else 2))
    ax.tick_params(axis="both", labelsize=8)
    ax.grid(True, alpha=0.35)
    fig.tight_layout()
    fig.savefig(path, dpi=140, facecolor="white")
    plt.close(fig)
    return path


def save_binned_vs_preview(df: pd.DataFrame, path: Path) -> Path:
    pair = df.dropna(subset=["RSRP", "SINR", "RSRQ"]).copy()
    pair["rsrp_bin"] = pair["RSRP"].round().astype(int)
    g = pair.groupby("rsrp_bin")[["SINR", "RSRQ"]].mean()
    g = g.loc[(g.index <= -80) & (g.index >= -125)].sort_index(ascending=False)
    fig, axes = plt.subplots(1, 3, figsize=(18.6, 5.2))

    ax = axes[0]
    ax.plot(g.index, g["SINR"], color=f"#{VS_SINR_LINE}", lw=2.4)
    ax.set_title("RSRP vs SINR")
    ax.set_xlabel("RSRP (dBm)")
    ax.set_ylabel("SINR (dB)")
    ax.set_xlim(-80, -125)
    ax.set_ylim(0, 30)
    ax.set_xticks(range(-80, -126, -5))
    ax.yaxis.set_major_locator(MultipleLocator(5))
    ax.grid(True, axis="y", color="#D5D8DC", lw=0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax = axes[1]
    ax.plot(g.index, g["RSRQ"], color=f"#{VS_RSRQ_LINE}", lw=2.4)
    ax.set_title("RSRP vs RSRQ")
    ax.set_xlabel("RSRP (dBm)")
    ax.set_ylabel("RSRQ (dB)")
    ax.set_xlim(-80, -125)
    ax.set_ylim(-20, 0)
    ax.set_xticks(range(-80, -126, -5))
    ax.yaxis.set_major_locator(MultipleLocator(5))
    ax.grid(True, axis="y", color="#D5D8DC", lw=0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax = axes[2]
    ax.plot(g.index, g["SINR"], color=f"#{VS_SINR_LINE}", lw=2.4, label="SINR")
    ax.set_ylim(0, 30)
    ax.set_ylabel("SINR (dB)")
    ax.yaxis.set_major_locator(MultipleLocator(5))
    ax2 = ax.twinx()
    ax2.plot(g.index, g["RSRQ"], color=f"#{VS_RSRQ_LINE}", lw=2.4, label="RSRQ")
    ax2.set_ylim(-20, 0)
    ax2.set_ylabel("RSRQ (dB)")
    ax2.yaxis.set_major_locator(MultipleLocator(10))
    ax.set_title("RSRP vs SINR vs RSRQ")
    ax.set_xlabel("RSRP (dBm)")
    ax.set_xlim(-80, -125)
    ax.set_xticks(range(-80, -126, -5))
    ax.grid(True, axis="y", color="#D5D8DC", lw=0.8)
    ax.spines["top"].set_visible(False)
    handles = ax.get_lines() + ax2.get_lines()
    labels = [h.get_label() for h in handles]
    ax.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2, frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=140, facecolor="white")
    plt.close(fig)
    return path


def build_rsrp_vs_sheet(
    ws, data_ws, n_rows: int, scatter_sinr: Path, scatter_rsrq: Path,
    *,
    title: str = "  RSRP vs KPIs IDLE Mode",
    subtitle: str = "  Idle V2.0 scanner  |  Smooth mean lines and scatter with trend  |  Gridlines off",
    cat_col: int = 50,
    sinr_col: int = 51,
    rsrq_col: int = 52,
) -> None:
    banner(ws, title, subtitle, last_col=12)
    set_widths(ws, {get_column_letter(i): 14 for i in range(1, 13)})
    add_vs_line_chart(
        data_ws, ws, "A4", "RSRP vs SINR",
        cat_col, sinr_col, sinr_col, 2, 1 + n_rows, "SINR (dB)",
        [VS_SINR_LINE], width=15, height=8,
    )
    add_vs_line_chart(
        data_ws, ws, "I4", "RSRP vs RSRQ",
        cat_col, rsrq_col, rsrq_col, 2, 1 + n_rows, "RSRQ (dB)",
        [VS_RSRQ_LINE], width=15, height=8,
    )
    add_dual_axis_vs_chart(
        data_ws, ws, "A22", n_rows, width=22, height=8,
        cat_col=cat_col, sinr_col=sinr_col, rsrq_col=rsrq_col,
    )
    write_cell(ws, 48, 1, "RSRP vs SINR scatter (trend line)", size=14, bold=True)
    write_cell(ws, 48, 8, "RSRP vs RSRQ scatter (trend line)", size=14, bold=True)
    if scatter_sinr.exists():
        add_image(ws, scatter_sinr, "A50", width=520, height=350)
    if scatter_rsrq.exists():
        add_image(ws, scatter_rsrq, "H50", width=520, height=350)


def build_sample_log(ws: Worksheet, df: pd.DataFrame, n: int = 8000) -> None:
    banner(ws, "  Sample Drive Log IDLE Mode", "  Evenly spaced subset for inspection  |  Full merged file is CSV  |  No freeze / no gridlines", last_col=10)
    sample = downsample(df, max_points=n).copy()
    cols = ["Time", "RSRP", "RSRQ", "SINR", "Longitude", "Latitude", "Cell Id", "DL EARFCN", "Source", "Band"]
    sample = sample[cols]
    for c, w in zip(cols, (22, 12, 12, 12, 14, 14, 14, 14, 10, 22)):
        ws.column_dimensions[get_column_letter(cols.index(c) + 1)].width = w
    headers = cols
    for i, h in enumerate(headers, start=1):
        write_cell(ws, 4, i, h, bold=True, color=WHITE, fill_color=NAVY, align="center")
    for r_i, row in enumerate(sample.itertuples(index=False), start=5):
        bg = LIGHT if r_i % 2 == 0 else WHITE
        values = list(row)
        for c_i, value in enumerate(values, start=1):
            if isinstance(value, pd.Timestamp):
                value = value.to_pydatetime()
            if hasattr(value, "item"):
                try:
                    value = value.item()
                except Exception:
                    pass
            if pd.isna(value):
                value = None
            cell = write_cell(ws, r_i, c_i, value, fill_color=bg, align="center")
            cell.border = THIN
            if c_i == 1 and value is not None:
                cell.number_format = "yyyy-mm-dd hh:mm:ss.000"
            if c_i in (2, 3, 4, 5, 6):
                cell.number_format = "0.000"


def _chart_title_text(title) -> str | None:
    if title is None:
        return None
    try:
        return str(title.tx.rich.p[0].r[0].t)
    except Exception:
        return str(title)


def verify_report(path: Path) -> dict:
    wb = load_workbook(path)
    info = {"sheets": {}, "chart_titles": [], "axis_check": [], "problems": []}
    for name in wb.sheetnames:
        ws = wb[name]
        freeze = ws.freeze_panes
        grid = ws.sheet_view.showGridLines
        print_grid = ws.print_options.gridLines
        n_charts = len(ws._charts)
        n_images = len(ws._images)
        info["sheets"][name] = {
            "freeze_panes": freeze,
            "showGridLines": grid,
            "print_gridLines": print_grid,
            "charts": n_charts,
            "images": n_images,
        }
        if freeze not in (None, "A1"):
            info["problems"].append(f"{name}: freeze_panes={freeze}")
        if grid is not False:
            info["problems"].append(f"{name}: showGridLines={grid}")
        if print_grid:
            info["problems"].append(f"{name}: print gridlines on")
        for ch in ws._charts:
            title = _chart_title_text(getattr(ch, "title", None))
            x_title = _chart_title_text(getattr(ch.x_axis, "title", None))
            y_title = _chart_title_text(getattr(ch.y_axis, "title", None))
            x_pos = getattr(ch.x_axis, "axPos", None)
            y_pos = getattr(ch.y_axis, "axPos", None)
            info["chart_titles"].append((name, title, type(ch).__name__))
            info["axis_check"].append((name, title, x_title, y_title, x_pos, y_pos))
            if x_pos != "b":
                info["problems"].append(f"{name}/{title}: x axPos={x_pos} (expected b)")
            if y_pos not in ("l", "r"):
                info["problems"].append(f"{name}/{title}: y axPos={y_pos} (expected l/r)")
            if not x_title:
                info["problems"].append(f"{name}/{title}: missing horizontal axis title")
            if not y_title:
                info["problems"].append(f"{name}/{title}: missing vertical axis title")
    for name in (
        "Bad Spot RSRP",
        "Bad Spot RSRP_Active",
    ):
        if name not in info["sheets"]:
            info["problems"].append(f"missing {name} sheet")
        elif info["sheets"][name]["images"] < 1:
            info["problems"].append(f"{name}: expected combined map image")
    if "RSRP vs KPIs_Active" not in info["sheets"]:
        info["problems"].append("missing RSRP vs KPIs_Active sheet")
    elif info["sheets"]["RSRP vs KPIs_Active"]["charts"] < 3:
        info["problems"].append("RSRP vs KPIs_Active: expected three charts")
    info["problems"].extend(logic_drift())
    count_re = re.compile(r"find ([\d,]+) .*? and ([\d,]+) discrete")
    for sheet, (runs, areas) in LOGIC_LOCK["counts"].items():
        text = str(wb[sheet].cell(4, 1).value or "") if sheet in wb.sheetnames else ""
        found = count_re.search(text)
        got = None if found is None else (int(found.group(1).replace(",", "")), int(found.group(2).replace(",", "")))
        if got != (runs, areas):
            info["problems"].append(f"{sheet}: bad-spot count {got}, locked {(runs, areas)}")
    wb.close()
    with zipfile.ZipFile(path) as zf:
        ellipses = sum(
            zf.read(n).decode("utf-8").count('prst="ellipse"')
            for n in zf.namelist()
            if re.fullmatch(r"xl/drawings/drawing\d+\.xml", n)
        )
        info["circle_shapes"] = ellipses
        # One movable circle on each serial bad-spot map. The combined view has none.
        expected_shapes = 0
        for sheet, (runs, areas) in LOGIC_LOCK["counts"].items():
            n = runs + areas
            shown = min(BAD_SPOT_MAX_ZOOMS, n)
            expected_shapes += shown
            images = info["sheets"].get(sheet, {}).get("images", 0)
            # Active RSRP has the wide map plus one idle-area map under it.
            expected_images = 1 + shown + (shown if sheet == "Bad Spot RSRP_Active" else 0)
            if sheet in info["sheets"] and images != expected_images:
                info["problems"].append(f"{sheet}: {images} images, expected {expected_images}")
        if ellipses != expected_shapes:
            info["problems"].append(f"{ellipses} circle shapes, expected {expected_shapes}")
        for item in zf.namelist():
            if not item.startswith("xl/charts/chart"):
                continue
            xml = zf.read(item).decode("utf-8")
            for cat in re.findall(r"<catAx>.*?</catAx>", xml):
                pos = re.search(r'<axPos val="([^"]+)"', cat)
                if not pos or pos.group(1) != "b":
                    info["problems"].append(f"{item}: category axis axPos is {pos.group(1) if pos else 'missing'} (need b)")
                if 'tickLblPos val="none"' in cat:
                    info["problems"].append(f"{item}: category tick labels hidden")
            for val in re.findall(r"<valAx>.*?</valAx>", xml):
                pos = re.search(r'<axPos val="([^"]+)"', val)
                if not pos or pos.group(1) not in ("l", "r"):
                    info["problems"].append(f"{item}: value axis axPos is {pos.group(1) if pos else 'missing'}")
                if 'tickLblPos val="none"' in val:
                    info["problems"].append(f"{item}: value tick labels hidden")
            if "<a:t></a:t>" in xml or "<a:t/>" in xml:
                info["problems"].append(f"{item}: empty text run would blank axis labels")
    return info


def route_length_km(df: pd.DataFrame) -> float:
    """Kilometres along the drive. A step longer than 500 m is a new pass, not road."""
    work = df.dropna(subset=["Time", "Latitude", "Longitude"]).copy()
    if "Time" in work.columns:
        work["Time"] = pd.to_datetime(work["Time"], errors="coerce")
        work = work.dropna(subset=["Time"])
    if len(work) < 2:
        return 0.0
    sort_cols = ["Source", "Time"] if "Source" in work.columns else ["Time"]
    work = work.sort_values(sort_cols)
    groups = work.groupby("Source", sort=False) if "Source" in work.columns else [(None, work)]
    total = 0.0
    for _, part in groups:
        if len(part) < 2:
            continue
        lat = part["Latitude"].to_numpy(dtype=float)
        lon = part["Longitude"].to_numpy(dtype=float)
        step = np.asarray(_equirect_km(lat[:-1], lon[:-1], lat[1:], lon[1:]), dtype=float)
        total += float(step[step < 0.5].sum())
    return total


def write_active_histograms(ws: Worksheet, df: pd.DataFrame) -> dict:
    """Legend-coloured histogram series for the plotted Active rows."""
    rsrp_bins = align_hist_bins(np.arange(-140, -48, 2), MAP_RSRP_THRESHOLDS)
    rsrq_bins = np.arange(-24, -2.5, 0.5)
    sinr_bins = np.arange(-15, 31, 1)
    return {
        "RSRP": write_stacked_hist(
            ws, 60, df["RSRP"], rsrp_bins, rsrp_map_class(df["RSRP"]), MAP_RSRP_LABELS, rsrp_map_class
        ),
        "RSRQ": write_stacked_hist(
            ws, 68, df["RSRQ"], rsrq_bins, rsrq_map_class(df["RSRQ"]), MAP_RSRQ_LABELS, rsrq_map_class
        ),
        "SINR": write_stacked_hist(
            ws, 76, df["SINR"], sinr_bins, sinr_map_class(df["SINR"]), MAP_SINR_LABELS, sinr_map_class
        ),
    }


def add_active_cover_extras(cover, data_ws, blocks, route_path: Path, active: pd.DataFrame) -> None:
    """Active histograms and the DT route. Idle charts and the other sheets stay put."""
    write_cell(cover, 44, 12, "Active histograms (plotted Robi rows)", size=14, bold=True)
    cover.merge_cells(start_row=44, start_column=12, end_row=44, end_column=20)
    add_stacked_col_chart(
        data_ws, cover, "L46", "RSRP histogram — Active",
        blocks["RSRP"]["cat_col"], blocks["RSRP"]["data_min"], blocks["RSRP"]["data_max"],
        2, 1 + blocks["RSRP"]["n"],
        "Samples", "RSRP (dBm)", MAP_RSRP_COLORS, width=9, height=6,
    )
    add_stacked_col_chart(
        data_ws, cover, "R46", "RSRQ histogram — Active",
        blocks["RSRQ"]["cat_col"], blocks["RSRQ"]["data_min"], blocks["RSRQ"]["data_max"],
        2, 1 + blocks["RSRQ"]["n"],
        "Samples", "RSRQ (dB)", MAP_RSRQ_COLORS, width=9, height=6,
    )
    add_stacked_col_chart(
        data_ws, cover, "L58", "SINR histogram — Active",
        blocks["SINR"]["cat_col"], blocks["SINR"]["data_min"], blocks["SINR"]["data_max"],
        2, 1 + blocks["SINR"]["n"],
        "Samples", "SINR (dB)", MAP_SINR_COLORS, width=9, height=6,
    )

    section_bar(cover, 72, "DT Route", 1, 20)
    write_cell(cover, 74, 1, "Drive details", size=14, bold=True)
    write_cell(cover, 74, 12, "DT route plot", size=14, bold=True)
    if route_path.exists():
        add_image(cover, route_path, "L76", width=520, height=640)
    ordered = active.dropna(subset=["Time", "Latitude", "Longitude"]).copy()
    ordered["Time"] = pd.to_datetime(ordered["Time"], errors="coerce")
    ordered = ordered.dropna(subset=["Time"]).sort_values("Time")
    start = ordered.iloc[0]
    end = ordered.iloc[-1]
    span = end["Time"] - start["Time"]
    hours = span.total_seconds() / 3600.0
    layers = pd.to_numeric(active["DL EARFCN"], errors="coerce").map(earfcn_to_layer)
    layer_bits = ", ".join(f"{name} {int(n):,}" for name, n in layers.value_counts().items() if name)
    detail_rows = [
        ["Mode", "Active (UE)"],
        ["Campaign", _campaign_label(active["Campaign"]) if "Campaign" in active.columns else "—"],
        ["Operator", ACTIVE_OPERATOR],
        ["Plotted samples", int(len(active))],
        ["Route length (km)", round(route_length_km(active), 1)],
        ["Duration (hours)", round(hours, 1)],
        ["Start time", start["Time"]],
        ["End time", end["Time"]],
        ["Start latitude", round(float(start["Latitude"]), 5)],
        ["Start longitude", round(float(start["Longitude"]), 5)],
        ["End latitude", round(float(end["Latitude"]), 5)],
        ["End longitude", round(float(end["Longitude"]), 5)],
        ["Unique Cell Ids", int(active["Cell Id"].nunique())],
        ["CSV files", int(active["Source"].nunique()) if "Source" in active.columns else "—"],
    ]
    write_table(cover, 75, 1, ["Item", "Value"], detail_rows)
    cover.cell(80, 2).number_format = "#,##0.0"
    cover.cell(81, 2).number_format = "#,##0.0"
    cover.cell(82, 2).number_format = "yyyy-mm-dd hh:mm:ss"
    cover.cell(83, 2).number_format = "yyyy-mm-dd hh:mm:ss"
    cover.merge_cells(start_row=91, start_column=1, end_row=93, end_column=11)
    write_cell(
        cover, 91, 1,
        "The route is the plotted Robi M-PCell track: one band at each latitude and longitude, "
        "the strongest RSRP. RSRQ and SINR on the histograms are the values from that same row. "
        f"Source is {ACTIVE_ARCHIVE.name}. "
        f"Plotted band mix: {layer_bits}.",
        size=9, wrap=True,
    )
    write_cell(
        cover, 19, 1,
        "Cover — Active Mode first, then Idle. The bad-spot summary lists Active, then Idle.",
        wrap=True,
    )


def add_cover_charts(cover, data_ws, blocks) -> None:
    write_cell(cover, 5, 12, "RSRP, RSRQ and SINR plots (native Excel charts with legends)", size=14, bold=True)
    cover.merge_cells(start_row=5, start_column=12, end_row=5, end_column=20)
    add_stacked_col_chart(
        data_ws, cover, "L6", "RSRP histogram",
        blocks["RSRP"]["cat_col"], blocks["RSRP"]["data_min"], blocks["RSRP"]["data_max"],
        2, 1 + blocks["RSRP"]["n"],
        "Samples", "RSRP (dBm)", MAP_RSRP_COLORS, width=11, height=7,
    )
    add_stacked_col_chart(
        data_ws, cover, "R6", "RSRQ histogram",
        blocks["RSRQ"]["cat_col"], blocks["RSRQ"]["data_min"], blocks["RSRQ"]["data_max"],
        2, 1 + blocks["RSRQ"]["n"],
        "Samples", "RSRQ (dB)", MAP_RSRQ_COLORS, width=11, height=7,
    )
    add_stacked_col_chart(
        data_ws, cover, "L23", "SINR histogram",
        blocks["SINR"]["cat_col"], blocks["SINR"]["data_min"], blocks["SINR"]["data_max"],
        2, 1 + blocks["SINR"]["n"],
        "Samples", "SINR (dB)", MAP_SINR_COLORS, width=11, height=7,
    )
    add_col_chart(
        data_ws, cover, "R23", "RSRP ranges (dBm)", RSRP_COLOR,
        12, 13, 2, 1 + blocks["rsrp_q_n"],
        "Samples", "RSRP range", width=11, height=7, show_legend=True,
    )


def save_report_preview(df: pd.DataFrame, path: Path) -> Path:
    fig, axes = plt.subplots(1, 3, figsize=(16, 5.2))
    plot_stacked_map_hist(
        axes[0], df["RSRP"], rsrp_map_class, MAP_RSRP_LABELS, MAP_RSRP_COLORS,
        np.arange(-140, -48, 2), "RSRP histogram", "RSRP (dBm)", "RSRP (dBm)", (-140, -50),
    )
    plot_stacked_map_hist(
        axes[1], df["RSRQ"], rsrq_map_class, MAP_RSRQ_LABELS, MAP_RSRQ_COLORS,
        np.arange(-24, -2.5, 0.5), "RSRQ histogram", "RSRQ (dB)", "RSRQ (dB)", (-24, -3),
    )
    plot_stacked_map_hist(
        axes[2], df["SINR"], sinr_map_class, MAP_SINR_LABELS, MAP_SINR_COLORS,
        np.arange(-15, 31, 1), "SINR histogram", "SINR (dB)", "SINR (dB)", (-15, 30),
    )
    for ax in axes:
        ax.grid(False)
        ax.set_facecolor("white")
    fig.suptitle("Bogura Drive-Test Report — RSRP / RSRQ / SINR", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(path, dpi=140, facecolor="white")
    plt.close(fig)
    return path


def _with_layers(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "Band" not in out.columns:
        out["Band"] = out["DL EARFCN"].map(earfcn_to_band)
    if "Layer" not in out.columns:
        out["Layer"] = pd.to_numeric(out["DL EARFCN"], errors="coerce").map(earfcn_to_layer)
    return out


def _render_mode(df: pd.DataFrame, tag: str, extent, mode_label: str | None) -> dict:
    """Coverage maps, bad-spot maps and spot tables for one mode.

    tag is "" for Idle (existing file names) and "active" for the Active Mode copies.
    Idle rows that share a latitude, longitude and timestamp collapse to the
    strongest RSRP, then the strongest band in each scanner sweep is kept.
    Active auto mode keeps one Cell Id and one band per latitude and longitude,
    the strongest RSRP, and RSRQ and SINR stay on that row.

    Set REUSE_IDLE_PLOTS=1 to keep existing Idle PNGs (Idle log unchanged) and only
    recompute spot tables — used when Active is retargeted to a new archive.
    """
    suffix = f"_{tag}" if tag else ""
    if tag == "active":
        base = strongest_location(df)
        map_df = base
    else:
        base = strongest_fix(df)
        map_df = best_server(base)

    reuse_idle = (not tag) and os.environ.get("REUSE_IDLE_PLOTS") == "1"
    if reuse_idle:
        rsrp_spots = find_bad_spots(map_df, "RSRP")
        rsrq_spots = find_bad_spots(map_df, "RSRQ")
        sinr_spots = find_bad_spots(map_df, "SINR")
        print(
            f"Reusing Idle plot PNGs; RSRP {len(rsrp_spots)} / "
            f"RSRQ {len(rsrq_spots)} / SINR {len(sinr_spots)} poor runs",
            flush=True,
        )
        rsrp_band = {layer: PLOTS_DIR / f"excel_route_rsrp_{layer}.png" for layer in REPORT_LAYERS}
        rsrq_band = {layer: PLOTS_DIR / f"excel_route_rsrq_{layer}.png" for layer in REPORT_LAYERS}
        sinr_band = {layer: PLOTS_DIR / f"excel_route_sinr_{layer}.png" for layer in REPORT_LAYERS}
        rsrp_zooms = sorted(PLOTS_DIR.glob("excel_bad_spots_rsrp_spot_[0-9][0-9].png"))
        if len(rsrp_zooms) < len(rsrp_spots):
            # Fall back to drawing Idle RSRP serials when the cache is incomplete.
            rsrp_zooms = plot_bad_spot_serial_maps(
                map_df, rsrp_spots, PLOTS_DIR, "excel_bad_spots_rsrp_spot",
                "RSRP", rsrp_map_class(map_df["RSRP"]), MAP_RSRP_LABELS, MAP_RSRP_COLORS,
                basemap_style="satellite", route_casing=True, mode="Idle",
            )
        return {
            "map_df": map_df,
            "rsrp_band": rsrp_band, "rsrq_band": rsrq_band, "sinr_band": sinr_band,
            "rsrp_spots": rsrp_spots, "rsrq_spots": rsrq_spots, "sinr_spots": sinr_spots,
            "rsrp_bad": PLOTS_DIR / "excel_bad_spots_rsrp.png",
            "rsrq_bad": PLOTS_DIR / "excel_bad_spots_rsrq.png",
            "sinr_bad": PLOTS_DIR / "excel_bad_spots_sinr.png",
            "rsrp_zooms": rsrp_zooms, "rsrq_zooms": [], "sinr_zooms": [],
        }

    plot_rsrp_coverage_map(map_df, PLOTS_DIR / f"excel_route_rsrp{suffix}.png", extent=extent, mode_label=mode_label)
    plot_rsrq_coverage_map(map_df, PLOTS_DIR / f"excel_route_rsrq{suffix}.png", extent=extent, mode_label=mode_label)
    plot_sinr_coverage_map(map_df, PLOTS_DIR / f"excel_route_sinr{suffix}.png", extent=extent, mode_label=mode_label)
    rsrp_band: dict[str, Path] = {}
    rsrq_band: dict[str, Path] = {}
    sinr_band: dict[str, Path] = {}
    for layer in REPORT_LAYERS:
        part = filter_by_layer(base, layer)
        if tag != "active":
            part = best_server(part)
        rsrp_band[layer] = plot_rsrp_coverage_map(
            part, PLOTS_DIR / f"excel_route_rsrp_{layer}{suffix}.png",
            layer=layer, extent=extent, mode_label=mode_label,
        )
        rsrq_band[layer] = plot_rsrq_coverage_map(
            part, PLOTS_DIR / f"excel_route_rsrq_{layer}{suffix}.png",
            layer=layer, extent=extent, mode_label=mode_label,
        )
        sinr_band[layer] = plot_sinr_coverage_map(
            part, PLOTS_DIR / f"excel_route_sinr_{layer}{suffix}.png",
            layer=layer, extent=extent, mode_label=mode_label,
        )
    # RSRP spots drive Bad Spot sheets. RSRQ/SINR spot enumeration on the Active
    # strongest-location track is extremely expensive (tens of thousands of poor
    # bins); KPI sheets only need the coloured route, so skip those spot lists.
    rsrp_spots = find_bad_spots(map_df, "RSRP")
    if tag == "active":
        rsrq_spots = pd.DataFrame()
        sinr_spots = pd.DataFrame()
        print(
            f"RSRP active: {len(rsrp_spots)} poor runs; "
            "RSRQ/SINR spot lists skipped (KPI route maps only)",
            flush=True,
        )
    else:
        rsrq_spots = find_bad_spots(map_df, "RSRQ")
        sinr_spots = find_bad_spots(map_df, "SINR")
    title_bit = f" — {mode_label}" if mode_label else ""
    bad_maps = {}
    zoom_maps = {}
    for kpi, plot_map, classify, labels, colors in (
        ("RSRP", plot_rsrp_bad_spot_map, rsrp_map_class, MAP_RSRP_LABELS, MAP_RSRP_COLORS),
        ("RSRQ", plot_rsrq_bad_spot_map, rsrq_map_class, MAP_RSRQ_LABELS, MAP_RSRQ_COLORS),
        ("SINR", plot_sinr_bad_spot_map, sinr_map_class, MAP_SINR_LABELS, MAP_SINR_COLORS),
    ):
        key = kpi.lower()
        spots = {"RSRP": rsrp_spots, "RSRQ": rsrq_spots, "SINR": sinr_spots}[kpi]
        total = int(spots.attrs.get("total_consecutive", len(spots))) if spots is not None and len(spots) else 0
        discrete = int(spots.attrs.get("total_discrete", 0)) if spots is not None and len(spots) else 0
        if not (tag == "active" and kpi != "RSRP"):
            print(f"{kpi} {tag or 'idle'}: {total} poor runs, {discrete} discrete", flush=True)

        extra = {}
        mode_name = "Active" if tag == "active" else "Idle"
        if kpi != "SINR":
            extra["legend_title"] = f"{mode_name} by {kpi}"
        bad_maps[kpi] = plot_map(
            map_df, spots, PLOTS_DIR / f"excel_bad_spots_{key}{suffix}.png",
            extent=extent, title=f"Combined view — {kpi}{title_bit}", shapes=False, outlines=False,
            **extra,
        )
        # Only RSRP bad-spot sheets ship serial maps. RSRQ/SINR keep the combined
        # overview on the KPI sheets; skipping their zooms saves hours on rebuild.
        if kpi == "RSRP":
            zoom_maps[kpi] = plot_bad_spot_serial_maps(
                map_df, spots, PLOTS_DIR, f"excel_bad_spots_{key}_spot{suffix}",
                kpi, classify(map_df[kpi]), labels, colors,
                basemap_style="satellite",
                route_casing=True,
                mode=mode_name,
            )
        else:
            zoom_maps[kpi] = []

    rsrp_bad, rsrq_bad, sinr_bad = bad_maps["RSRP"], bad_maps["RSRQ"], bad_maps["SINR"]
    rsrp_zooms, rsrq_zooms, sinr_zooms = zoom_maps["RSRP"], zoom_maps["RSRQ"], zoom_maps["SINR"]
    return {
        "map_df": map_df,
        "rsrp_band": rsrp_band, "rsrq_band": rsrq_band, "sinr_band": sinr_band,
        "rsrp_spots": rsrp_spots, "rsrq_spots": rsrq_spots, "sinr_spots": sinr_spots,
        "rsrp_bad": rsrp_bad, "rsrq_bad": rsrq_bad, "sinr_bad": sinr_bad,
        "rsrp_zooms": rsrp_zooms, "rsrq_zooms": rsrq_zooms, "sinr_zooms": sinr_zooms,
    }


def build_report(df: pd.DataFrame, active: pd.DataFrame | None = None, out_path: Path = REPORT_XLSX) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    df = _with_layers(df)
    active_raw_n = 0
    active_robi = None
    if active is not None and not active.empty:
        active = _with_layers(active)
        active_raw_n = len(active)
        active_robi = select_active_report(active)
        print(
            f"Active Mode {ACTIVE_OPERATOR} {ACTIVE_CELL_TYPE}: "
            f"{len(active_robi):,} rows of {active_raw_n:,}"
        )

    remember_seen_sectors("Idle", df)
    if active_robi is not None:
        remember_seen_sectors("Active", active_robi)
    idle_fixed = strongest_fix(df)
    print(f"Idle strongest row per lat/lon/time: {len(idle_fixed):,} of {len(df):,}", flush=True)
    idle_track = best_server(idle_fixed)
    extent = coverage_extent(idle_track)
    print(f"Idle extent {tuple(round(v, 5) for v in extent)}", flush=True)
    idle = _render_mode(df, "", extent, None)
    active_view = None
    active_plotted = None
    if active_robi is not None and not active_robi.empty:
        active_plotted = strongest_location(active_robi)
        print(
            f"Active plotted: {len(active_plotted):,} rows, one band per lat/lon",
            flush=True,
        )
        active_extent = coverage_extent(active_plotted)
        print(f"Active extent {tuple(round(v, 5) for v in active_extent)}", flush=True)
        active_view = _render_mode(active_robi, "active", active_extent, "Active")

    scatter_sinr = save_rsrp_scatter(idle_fixed, "SINR", PLOTS_DIR / "excel_scatter_rsrp_sinr.png", "SINR (dB)", "RSRP vs SINR", ylim=(-10, 32))
    scatter_rsrq = save_rsrp_scatter(idle_fixed, "RSRQ", PLOTS_DIR / "excel_scatter_rsrp_rsrq.png", "RSRQ (dB)", "RSRP vs RSRQ", ylim=(-24, 0))
    shutil.copy2(idle["rsrp_bad"], PLOTS_DIR / "08_bad_spots_rsrp.png")
    shutil.copy2(idle["rsrq_bad"], PLOTS_DIR / "08_bad_spots_rsrq.png")
    shutil.copy2(idle["sinr_bad"], PLOTS_DIR / "08_bad_spots_sinr.png")
    save_binned_vs_preview(idle_fixed, PLOTS_DIR / "excel_rsrp_vs_sinr_lines.png")
    save_report_preview(df, PLOTS_DIR / "excel_rsrp_rsrq_sinr_histograms.png")
    if active_view is not None:
        save_rsrp_scatter(
            active_plotted, "SINR", PLOTS_DIR / "excel_scatter_rsrp_sinr_active.png",
            "SINR (dB)", "RSRP vs SINR — Active", ylim=(-10, 32),
        )
        save_rsrp_scatter(
            active_plotted, "RSRQ", PLOTS_DIR / "excel_scatter_rsrp_rsrq_active.png",
            "RSRQ (dB)", "RSRP vs RSRQ — Active", ylim=(-24, 0),
        )

    wb = Workbook()
    cover = wb.active
    cover.title = "Cover"
    rsrp_ws = wb.create_sheet("RSRP")
    rsrq_ws = wb.create_sheet("RSRQ")
    sinr_ws = wb.create_sheet("SINR")
    bad_rsrp_ws = wb.create_sheet("Bad Spot RSRP")
    bad_rsrp_a = wb.create_sheet("Bad Spot RSRP_Active")
    time_ws = wb.create_sheet("RSRP vs KPIs")
    time_active_ws = wb.create_sheet("RSRP vs KPIs_Active")
    sample_ws = wb.create_sheet("Sample Log")
    data_ws = wb.create_sheet("_ChartData")
    data_ws.sheet_state = "hidden"

    blocks = write_chart_data(data_ws, df)
    blocks["vs_n"] = write_vs_block(data_ws, idle_fixed, 50, 51, 52)
    active_vs_n = blocks["vs_n"]
    if active_view is not None:
        active_vs_n = write_vs_block(data_ws, active_plotted, 54, 55, 56)
    build_cover(
        cover, df, active_plotted, active_raw_n,
        0 if active_robi is None else len(active_robi),
    )
    add_cover_charts(cover, data_ws, blocks)
    if active_plotted is not None and not active_plotted.empty:
        route_path = plot_road_map(
            active_plotted, PLOTS_DIR / "excel_cover_active_route.png",
        )
        add_active_cover_extras(
            cover, data_ws, write_active_histograms(data_ws, active_plotted), route_path, active_plotted,
        )
    empty_bands: dict[str, Path] = {}
    build_kpi_sheet(
        rsrp_ws, "RSRP", "dBm", idle["rsrp_bad"],
        None if active_view is None else active_view["rsrp_bad"],
        idle["rsrp_band"], empty_bands if active_view is None else active_view["rsrp_band"],
    )
    build_kpi_sheet(
        rsrq_ws, "RSRQ", "dB", idle["rsrq_bad"],
        None if active_view is None else active_view["rsrq_bad"],
        idle["rsrq_band"], empty_bands if active_view is None else active_view["rsrq_band"],
    )
    build_kpi_sheet(
        sinr_ws, "SINR", "dB", idle["sinr_bad"],
        None if active_view is None else active_view["sinr_bad"],
        idle["sinr_band"], empty_bands if active_view is None else active_view["sinr_band"],
    )
    build_kpi_bad_spot_sheet(
        bad_rsrp_ws, "RSRP", idle["rsrp_spots"], idle["rsrp_bad"], idle["rsrp_zooms"],
        samples=idle["map_df"],
    )
    if active_view is not None:
        build_kpi_bad_spot_sheet(
            bad_rsrp_a, "RSRP", active_view["rsrp_spots"], active_view["rsrp_bad"], active_view["rsrp_zooms"],
            mode="Active Mode", samples=active_view["map_df"],
        )
        build_rsrp_vs_sheet(
            time_active_ws, data_ws, active_vs_n,
            PLOTS_DIR / "excel_scatter_rsrp_sinr_active.png",
            PLOTS_DIR / "excel_scatter_rsrp_rsrq_active.png",
            title="  RSRP vs KPIs Active Mode",
            subtitle=f"  {ACTIVE_OPERATOR} UE  |  RSRQ and SINR from the strongest RSRP row  |  Gridlines off",
            cat_col=54, sinr_col=55, rsrq_col=56,
        )
    build_rsrp_vs_sheet(
        time_ws, data_ws, blocks["vs_n"], scatter_sinr, scatter_rsrq,
        subtitle="  Idle V2.0 scanner  |  RSRQ and SINR from the strongest RSRP row  |  Gridlines off",
    )
    build_sample_log(sample_ws, df)

    for ws in wb.worksheets:
        apply_sheet_view(ws)

    wb.properties.title = "Bogura Drive-Test Report IDLE and Active Mode"
    wb.properties.subject = "IDLE and Active Mode"
    wb.properties.description = (
        "Bogura drive-test report. Active Mode Robi UE on the left of RSRP, RSRQ and SINR. "
        "Idle scanner on the right and on Bad Spot RSRP. Active bad spots are on Bad Spot RSRP_Active. "
        "Poor segments use the same thresholds in both modes."
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    n_svg = embed_svg_layers(out_path)
    n_circles = embed_circle_shapes(out_path)
    n_jpg = compress_workbook_images(out_path)
    print(f"Embedded {n_svg} SVG layers and {n_circles} separate bad-spot circles; compressed {n_jpg} maps")
    shutil.copy2(out_path, VERSIONED_XLSX)
    print(f"Wrote Excel report: {out_path}")
    print(f"Wrote versioned copy: {VERSIONED_XLSX}")
    return out_path


_AIM_SENTENCE_OLD = (
    "The label on each arm is the Sector name. A yellow line shows the distance only from a sector whose azimuth "
    "points at that bad spot. A sector that faces another way has no line."
)
_AIM_SENTENCE_NEW = (
    "The label on each arm is the Sector name. A yellow dashed line starts at the end of the serving sector, "
    "not at the middle of the site, and runs to each red sample inside the orange circle. That cell is the Cell Id "
    "on the sample, on L900, L1800, L2100 or L2600, and it has to be in System DUMP.xlsb. Every serving cell is drawn. "
    "The length beside the red is the full red stretch, and a short gap of good coverage stays in that length."
)
_AIM_SENTENCE_CELL = (
    "The label on each arm is the Sector name. A yellow line runs from the serving cell to each red sample inside "
    "the orange circle. That cell is the Cell Id on the sample, on L900, L1800, L2100 or L2600, and it has to be in "
    "System DUMP.xlsb. The length of each red run is written beside it in metres."
)
_PIE_SENTENCE_OLD = (
    "Each bad-spot map draws a sector pie for every nearby site from System DUMP.xlsb. "
    "The label is the sector name. Where a sector shoots toward that bad spot, a yellow line shows the distance."
)
_PIE_SENTENCE_NEW = (
    "Each bad-spot map draws a transparent cyan outline for every sector of a site that falls in that view, "
    "from System DUMP.xlsb. No sector of that site is left out, and the outline is not filled. "
    "Where a sector shoots toward that bad spot, a yellow line shows the distance."
)


_BAD_SPOT_STRIDE = 41


def _sheet_part_path(parts: dict[str, bytes], sheet_name: str) -> str:
    main = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    rel_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    wb = ET.fromstring(parts["xl/workbook.xml"])
    book_rels = ET.fromstring(parts["xl/_rels/workbook.xml.rels"])
    rid_target = {rel.attrib["Id"]: rel.attrib["Target"].lstrip("/") for rel in book_rels}
    for node in wb.find(f"{main}sheets"):
        if node.attrib["name"] == sheet_name:
            return rid_target[node.attrib[f"{rel_ns}id"]]
    raise SystemExit(f"{sheet_name} was not found")


def _append_missing_bad_spot_maps(
    parts: dict[str, bytes],
    sheet_name: str,
    drawing: str,
    rels: str,
    paths: list[Path],
    plans: list[dict],
    first_number: int,
) -> tuple[str, str]:
    """Add one map, circle and suggestion table for each bad spot past the ones already drawn.

    The maps already in the sheet stay on their rows. The summary and the identified
    table move down to make room.
    """
    if len(paths) != len(plans):
        raise SystemExit(f"{sheet_name}: {len(paths)} new maps and {len(plans)} solutions")
    if not paths:
        return drawing, rels
    sheet_path = _sheet_part_path(parts, sheet_name)
    xml = parts[sheet_path].decode("utf-8")
    found = re.search(
        r'<row r="(\d+)"[^>]*>(?:(?!</row>).)*Summary of proposed solutions',
        xml,
        flags=re.S,
    )
    if found is None:
        raise SystemExit(f"{sheet_name}: summary row was not found, so the extra maps have nowhere to go")
    start = int(found.group(1))
    xml = _shift_rows_down(xml, start, len(paths) * _BAD_SPOT_STRIDE)
    rows: dict[int, str] = {}
    merges: list[str] = []
    anchors: list[str] = []
    next_shape = max((int(i) for i in re.findall(r'<cNvPr id="(\d+)"', drawing)), default=0) + 1
    next_rid = max((int(i) for i in re.findall(r'Id="rId(\d+)"', rels)), default=0) + 1
    media_numbers = [int(i) for i in re.findall(r"xl/media/image(\d+)\.jpg", "\n".join(parts))]
    next_media = max(media_numbers, default=0) + 1
    for offset, (png, plan) in enumerate(zip(paths, plans)):
        header = start + offset * _BAD_SPOT_STRIDE
        number = first_number + offset
        bar = [_inline_cell(f"A{header}", 5, f"Bad Spot {number}")]
        for col in range(2, 9):
            bar.append(f'<c r="{get_column_letter(col)}{header}" s="5" t="n" />')
        rows[header] = f'<row r="{header}" ht="22" customHeight="1">{"".join(bar)}</row>'
        merges.append(f"A{header}:H{header}")
        advice_rows, advice_merges = _advice_sheet_rows(header, plan)
        rows.update(advice_rows)
        merges.extend(advice_merges)
        media = f"xl/media/image{next_media}.jpg"
        next_media += 1
        parts[media] = _jpeg_bytes(png)
        rid = f"rId{next_rid}"
        next_rid += 1
        rels = rels.replace(
            "</Relationships>",
            f'<Relationship Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
            f'Target="/{media}" Id="{rid}" /></Relationships>',
            1,
        )
        drawing_row = header + 1
        anchors.append(
            f'<oneCellAnchor><from><col>0</col><colOff>0</colOff><row>{drawing_row}</row><rowOff>0</rowOff></from>'
            f'<ext cx="7286625" cy="6858000" /><pic><nvPicPr><cNvPr id="{next_shape}" name="Image {next_shape}" '
            f'descr="Picture" /><cNvPicPr /></nvPicPr><blipFill><a:blip cstate="print" r:embed="{rid}" />'
            f'<a:stretch><a:fillRect /></a:stretch></blipFill><spPr><a:prstGeom prst="rect" /></spPr></pic>'
            f'<clientData /></oneCellAnchor>'
        )
        geom = MAP_CIRCLE_PIXELS.get(str(Path(png).resolve()))
        if geom and geom.get("circles"):
            img_w, img_h = geom["size"]
            for circle in geom["circles"]:
                anchors.append(_circle_anchor(circle, next_shape + 1, 0, 0, drawing_row, 0, 7286625, 6858000, img_w, img_h))
                next_shape += 1
        next_shape += 1
    xml = _insert_sheet_rows(xml, rows, merges)
    parts[sheet_path] = xml.encode("utf-8")
    drawing = drawing.replace("</wsDr>", "".join(anchors) + "</wsDr>")
    print(f"  {sheet_name}: added {len(paths)} maps", flush=True)
    return drawing, rels


def refresh_bad_spot_pies(src: Path | None = None, *, active_only: bool = False) -> Path:
    """Redraw the serial bad-spot maps and swap them into the current workbook.

    Combined views, KPI sheets, and the circle count stay as they are. Each serial
    map gets every pocket circle as a movable shape. Spots that were not drawn
    before get a new map below the last one. active_only skips Idle when the
    workbook has no Bad Spot RSRP sheet (Session-ID Active package).
    """
    import io
    from PIL import Image

    from merge_and_analyze import (
        ACTIVE_MERGED,
        MERGED_CSV,
        bad_spot_advice,
        load_active_merged,
        load_merged_csv,
        remember_seen_sectors,
    )

    src = src or REPORT_XLSX
    if not src.exists():
        raise SystemExit(f"Missing workbook: {src}")
    print("Loading drive logs", flush=True)
    idle = load_merged_csv() if MERGED_CSV.exists() else None
    active = load_active_merged() if ACTIVE_MERGED.exists() else None
    if idle is None or active is None:
        raise SystemExit("Merged drive logs are missing; a full report build is required.")
    active = select_active_report(active)
    remember_seen_sectors("Idle", idle)
    remember_seen_sectors("Active", active)
    print(f"Idle rows {len(idle):,}  Active {ACTIVE_OPERATOR} {ACTIVE_CELL_TYPE} rows {len(active):,}", flush=True)
    idle_track = best_server(idle)
    active_track = best_carrier(active)
    MAP_CIRCLE_PIXELS.clear()
    zoom_for_sheet: dict[str, list[Path]] = {}
    plans_for_sheet: dict[str, list[dict]] = {}
    frames = (("active", active_track),) if active_only else (("", idle_track), ("active", active_track))
    for tag, frame in frames:
        suffix = f"_{tag}" if tag else ""
        for kpi, classify, labels, colors in (
            ("RSRP", rsrp_map_class, MAP_RSRP_LABELS, MAP_RSRP_COLORS),
        ):
            print(f"Drawing {kpi} bad spots ({tag or 'idle'})", flush=True)
            spots = find_bad_spots(frame, kpi)
            sheet_preview = f"Bad Spot {kpi}" + ("_Active" if tag else "")
            locked = LOGIC_LOCK["counts"].get(sheet_preview)
            if locked:
                spots = spots.head(int(locked[0])).copy()
            mode_name = "Active" if tag == "active" else "Idle"
            paths = plot_bad_spot_serial_maps(
                frame, spots, PLOTS_DIR, f"excel_bad_spots_{kpi.lower()}_spot{suffix}",
                kpi, classify(frame[kpi]), labels, colors,
                basemap_style="satellite",
                route_casing=True,
                mode=mode_name,
            )
            sheet = f"Bad Spot {kpi}" + ("_Active" if tag else "")
            zoom_for_sheet[sheet] = paths
            shown = spots.head(len(paths))
            plans_for_sheet[sheet] = [
                bad_spot_advice(frame, kpi, shown.iloc[i], mode=mode_name) for i in range(len(shown))
            ]
            print(f"  {sheet}: {len(paths)} maps", flush=True)

    print("Updating the workbook", flush=True)
    with zipfile.ZipFile(src) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}
    drawings = _sheet_drawings(parts)
    sheet_xml = _worksheet_xml(parts)
    for sheet, paths in list(zoom_for_sheet.items()):
        if sheet not in drawings:
            print(f"  skip {sheet}: sheet not in workbook", flush=True)
            zoom_for_sheet.pop(sheet, None)
            continue
        drawing_name = drawings[sheet]
        rels_name = drawing_name.replace("drawings/", "drawings/_rels/") + ".rels"
        rels = parts[rels_name].decode("utf-8")
        drawing = parts[drawing_name].decode("utf-8")
        rid_media = {}
        for rel in re.findall(r"<Relationship\b[^>]*/>", rels):
            rid = re.search(r'Id="([^"]+)"', rel).group(1)
            target = re.search(r'Target="([^"]+)"', rel).group(1)
            media = target.lstrip("/") if target.startswith("/") else "xl/media/" + target.rsplit("/", 1)[1]
            rid_media[rid] = media
        pictures = []
        for block in re.findall(r"<oneCellAnchor>.*?</oneCellAnchor>", drawing, flags=re.S):
            if "<pic>" not in block:
                continue
            # Idle-area and Scanner maps sit on the same drawing; only the Active
            # (or Idle) serial Image N pictures are replaced here.
            if re.search(r'name="Idle area \d+"', block):
                continue
            if re.search(r'name="Scanner Image \d+"', block):
                continue
            row = int(re.search(r"<row>(\d+)</row>", block).group(1))
            pictures.append((row, block))
        pictures.sort()
        serial = pictures[1:]
        if len(paths) != len(serial):
            raise SystemExit(f"{sheet}: {len(serial)} pictures, {len(paths)} new maps")
        # Drop movable circles that sit on Active serial maps only. Leave Idle
        # area pictures untouched; their anchors have no ellipse shapes.
        drawing = re.sub(
            r'<oneCellAnchor>(?:(?!</oneCellAnchor>).)*prst="ellipse".*?</oneCellAnchor>',
            "",
            drawing,
            flags=re.S,
        )
        next_shape = max((int(i) for i in re.findall(r'<cNvPr id="(\d+)"', drawing)), default=0) + 1
        extras = []
        for (_row, block), png in zip(serial, paths):
            embed = re.search(r'r:embed="([^"]+)"', block).group(1)
            media = rid_media[embed]
            image = Image.open(png).convert("RGB")
            buf = io.BytesIO()
            image.save(buf, "JPEG", quality=74, optimize=True)
            parts[media] = buf.getvalue()
            geom = MAP_CIRCLE_PIXELS[str(Path(png).resolve())]
            img_w, img_h = geom["size"]
            origin = re.search(
                r"<from><col>(\d+)</col><colOff>(\d+)</colOff><row>(\d+)</row><rowOff>(\d+)</rowOff></from><ext cx=\"(\d+)\" cy=\"(\d+)\"",
                block,
            )
            col, col_off, row, row_off, pic_cx, pic_cy = (int(v) for v in origin.groups())
            for circle in geom["circles"]:
                extras.append(_circle_anchor(circle, next_shape, col, col_off, row, row_off, pic_cx, pic_cy, img_w, img_h))
                next_shape += 1
        drawing = drawing.replace("</wsDr>", "".join(extras) + "</wsDr>")
        extra_paths = paths[len(serial):]
        if extra_paths:
            drawing, rels = _append_missing_bad_spot_maps(
                parts,
                sheet,
                drawing,
                rels,
                extra_paths,
                plans_for_sheet[sheet][len(serial):],
                len(serial) + 1,
            )
            parts[rels_name] = rels.encode("utf-8")
        parts[drawing_name] = drawing.encode("utf-8")
        print(f"  {sheet}: replaced {len(serial)} maps, added {len(extra_paths)}, {len(extras)} circles on the first maps", flush=True)

    note_hits = 0
    for name, body in list(parts.items()):
        if not name.endswith(".xml"):
            continue
        text = body.decode("utf-8")
        replaced = text
        if _PIE_SENTENCE_OLD in replaced:
            note_hits += replaced.count(_PIE_SENTENCE_OLD)
            replaced = replaced.replace(_PIE_SENTENCE_OLD, _PIE_SENTENCE_NEW)
        if _AIM_SENTENCE_OLD in replaced:
            note_hits += replaced.count(_AIM_SENTENCE_OLD)
            replaced = replaced.replace(_AIM_SENTENCE_OLD, _AIM_SENTENCE_NEW)
        if _AIM_SENTENCE_CELL in replaced:
            note_hits += replaced.count(_AIM_SENTENCE_CELL)
            replaced = replaced.replace(_AIM_SENTENCE_CELL, _AIM_SENTENCE_NEW)
        if replaced == text:
            continue
        parts[name] = replaced.encode("utf-8")
    print(f"Updated the pie note in {note_hits} place(s)", flush=True)

    tmp = src.with_suffix(".tmp.xlsx")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            zf.writestr(name, parts[name])
        for name, body in parts.items():
            if name not in names:
                zf.writestr(name, body)
    tmp.replace(VERSIONED_XLSX)
    spread_circle_anchors(VERSIONED_XLSX)
    if VERSIONED_XLSX.resolve() != REPORT_XLSX.resolve():
        shutil.copy2(VERSIONED_XLSX, REPORT_XLSX)
    print(f"Wrote {VERSIONED_XLSX}", flush=True)
    _write_circle_index()
    return VERSIONED_XLSX


def _write_circle_index() -> None:
    """Pixel boxes of every bad-spot circle, so the summary deck paints the same ovals."""
    import json

    payload = {}
    for png, geom in MAP_CIRCLE_PIXELS.items():
        circles = geom.get("circles") or []
        if not circles:
            continue
        payload[Path(png).name] = {
            "width": geom["size"][0],
            "height": geom["size"][1],
            "circles": [
                {
                    "x": circle["x"],
                    "y": circle["y"],
                    "w": circle["w"],
                    "h": circle["h"],
                    "dotted": bool(circle.get("dotted")),
                    "name": circle.get("name") or "",
                }
                for circle in circles
            ],
        }
    dest = PLOTS_DIR / "bad_spot_circles.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(payload))
    n_circles = sum(len(item["circles"]) for item in payload.values())
    print(f"Wrote {dest} ({len(payload)} maps, {n_circles} circles)", flush=True)


def place_active_idle_area_maps(src: Path, dest: Path, pngs: list[Path], clean_from: Path) -> Path:
    """Restore the clean active pictures, then put an idle-area map under each one.

    The idle picture uses the same width as the active picture and only the bad-spot
    area. Rows are inserted under that picture so the next bad spot stays clear.
    Other sheets are copied through. The orange circles stay on the active pictures.
    """
    import io
    from PIL import Image

    if len(pngs) != ACTIVE_BAD_SPOT_N:
        raise SystemExit(f"expected {ACTIVE_BAD_SPOT_N} idle-area maps, got {len(pngs)}")
    with zipfile.ZipFile(src) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}
    with zipfile.ZipFile(clean_from) as zf:
        clean_drawing = zf.read("xl/drawings/drawing8.xml")
        clean_media = {name: zf.read(name) for name in zf.namelist() if name.startswith("xl/media/")}
    parts["xl/drawings/drawing8.xml"] = clean_drawing
    rels = parts["xl/drawings/_rels/drawing8.xml.rels"].decode("utf-8")
    for target in re.findall(r'Target="([^"]+)"', rels):
        media = target.lstrip("/")
        if media in clean_media:
            parts[media] = clean_media[media]

    drawing = parts["xl/drawings/drawing8.xml"].decode("utf-8")
    pictures = []
    for block in re.findall(r"<oneCellAnchor>.*?</oneCellAnchor>", drawing, flags=re.S):
        if "<pic>" not in block:
            continue
        col = int(re.search(r"<col>(\d+)</col>", block).group(1))
        row = int(re.search(r"<row>(\d+)</row>", block).group(1))
        cx = int(re.search(r'<ext cx="(\d+)"', block).group(1))
        if col == 0:
            pictures.append((row, cx))
    pictures.sort()
    serial = pictures[1:]
    if len(serial) != ACTIVE_BAD_SPOT_N:
        raise SystemExit(f"active sheet has {len(serial)} serial maps, expected {ACTIVE_BAD_SPOT_N}")

    sheet_path = _sheet_part_path(parts, "Bad Spot RSRP_Active")
    xml = parts[sheet_path].decode("utf-8")
    row_emu = 15 * 12700
    inserts: list[tuple[int, int]] = []
    for number, png in enumerate(pngs, start=1):
        header = 59 + (number - 1) * _BAD_SPOT_STRIDE
        with Image.open(png) as image:
            aspect = image.height / image.width
        cx = serial[number - 1][1]
        cy = max(1, int(cx * aspect))
        rows = int(math.ceil(cy / row_emu)) + 1
        inserts.append((header + 37, rows, cy))

    for start, count, _cy in reversed(inserts):
        xml = _shift_rows_down(xml, start, count)

        def shift_row(match: re.Match, start: int = start, count: int = count) -> str:
            row = int(match.group(1))
            if row >= start:
                row += count
            return f"<row>{row}</row>"

        drawing = re.sub(r"<row>(\d+)</row>", shift_row, drawing)

    parts[sheet_path] = xml.encode("utf-8")
    next_shape = max((int(i) for i in re.findall(r'<cNvPr id="(\d+)"', drawing)), default=0) + 1
    next_rid = max((int(i) for i in re.findall(r'Id="rId(\d+)"', rels)), default=0) + 1
    media_numbers = [int(i) for i in re.findall(r"xl/media/image(\d+)\.jpg", "\n".join(parts))]
    next_media = max(media_numbers, default=0) + 1
    anchors: list[str] = []
    carried = 0
    for number, ((start, _count, cy), png) in enumerate(zip(inserts, pngs), start=1):
        row = start + carried
        carried += inserts[number - 1][1]
        buf = io.BytesIO()
        with Image.open(png) as image:
            image.convert("RGB").save(buf, "JPEG", quality=70, optimize=True)
        media = f"xl/media/image{next_media}.jpg"
        next_media += 1
        parts[media] = buf.getvalue()
        rid = f"rId{next_rid}"
        next_rid += 1
        rels = rels.replace(
            "</Relationships>",
            f'<Relationship Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
            f'Target="/{media}" Id="{rid}" /></Relationships>',
            1,
        )
        cx = serial[number - 1][1]
        anchors.append(
            f'<oneCellAnchor><from><col>0</col><colOff>0</colOff><row>{row}</row><rowOff>0</rowOff></from>'
            f'<ext cx="{cx}" cy="{cy}" /><pic><nvPicPr><cNvPr id="{next_shape}" name="Idle area {number}" '
            f'descr="Idle RSRP" /><cNvPicPr /></nvPicPr><blipFill><a:blip cstate="print" r:embed="{rid}" />'
            f'<a:stretch><a:fillRect /></a:stretch></blipFill><spPr><a:prstGeom prst="rect" /></spPr></pic>'
            f'<clientData /></oneCellAnchor>'
        )
        next_shape += 1
    parts["xl/drawings/drawing8.xml"] = (drawing.replace("</wsDr>", "".join(anchors) + "</wsDr>")).encode("utf-8")
    parts["xl/drawings/_rels/drawing8.xml.rels"] = rels.encode("utf-8")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".xlsx.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            zf.writestr(name, parts[name])
        for name, blob in parts.items():
            if name not in names:
                zf.writestr(name, blob)
    tmp.replace(dest)
    print(f"Wrote {dest} ({dest.stat().st_size / 1e6:.1f} MB)", flush=True)
    return dest


def refresh_idle_area_maps(src: Path, dest: Path, pngs: list[Path], notes: list[tuple[str, str]]) -> Path:
    """Replace the idle-area pictures and write the idle-versus-active note beside each one.

    The idle picture is a bit narrower than the active picture. The orange circle
    stays on the picture. The note sits under the parameter table, to the right
    of the idle map. Other sheets are copied through.
    """
    import io
    from PIL import Image

    if len(pngs) != ACTIVE_BAD_SPOT_N or len(notes) != ACTIVE_BAD_SPOT_N:
        raise SystemExit(f"expected {ACTIVE_BAD_SPOT_N} idle maps and notes, got {len(pngs)} and {len(notes)}")
    with zipfile.ZipFile(src) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}
    drawing = parts["xl/drawings/drawing8.xml"].decode("utf-8")
    rels = parts["xl/drawings/_rels/drawing8.xml.rels"].decode("utf-8")
    rid_to = {}
    for target, rid in re.findall(r'Target="([^"]+)"[^>]*Id="(rId\d+)"', rels):
        rid_to[rid] = target.lstrip("/")
    for rid, target in re.findall(r'Id="(rId\d+)"[^>]*Target="([^"]+)"', rels):
        rid_to[rid] = target.lstrip("/")

    def shrink(block: str) -> str:
        name = re.search(r'name="(Idle area \d+)"', block)
        if name is None:
            return block
        number = int(name.group(1).split()[-1])
        png = pngs[number - 1]
        with Image.open(png) as image:
            aspect = image.height / image.width
            buf = io.BytesIO()
            image.convert("RGB").save(buf, "JPEG", quality=70, optimize=True)
        rid = re.search(r'r:embed="(rId\d+)"', block).group(1)
        parts[rid_to[rid]] = buf.getvalue()
        cx = int(re.search(r'<ext cx="(\d+)"', block).group(1))
        cx = int(cx * 0.78)
        cy = max(1, int(cx * aspect))
        return re.sub(r'<ext cx="\d+" cy="\d+"', f'<ext cx="{cx}" cy="{cy}"', block, count=1)

    drawing = re.sub(r"<oneCellAnchor>.*?</oneCellAnchor>", lambda match: shrink(match.group(0)), drawing, flags=re.S)
    parts["xl/drawings/drawing8.xml"] = drawing.encode("utf-8")

    sheet_path = _sheet_part_path(parts, "Bad Spot RSRP_Active")
    xml = parts[sheet_path].decode("utf-8")
    headers = _title_rows(xml)
    if len(headers) != ACTIVE_BAD_SPOT_N:
        raise SystemExit(f"found {len(headers)} active bad-spot titles, expected {ACTIVE_BAD_SPOT_N}")

    # Refresh Idle-vs-active notes on the existing note rows (column F+, just after
    # each idle RSRP map within the spot band). Do not insert — that would collide
    # with advice / the next map.
    note_headers: dict[int, int] = {}
    for match in re.finditer(
        r'<c r="[F-J](\d+)"[^>]*>\s*<is>\s*<t(?: xml:space="preserve")?>Idle vs active</t>',
        xml,
    ):
        row = int(match.group(1))
        # Map each note to the nearest Active bad-spot title above it.
        above = [headers[n] for n in headers if headers[n] < row]
        if not above:
            continue
        number = max(
            (n for n in headers if headers[n] == max(above)),
            default=None,
        )
        if number is not None and number not in note_headers:
            note_headers[number] = row
    for number, (coverage, serving) in enumerate(notes, start=1):
        start = note_headers.get(number, headers[number] + 42)
        body = start + 1
        xml = _replace_inline_text(xml, start, "Idle vs active")
        xml = _replace_inline_text(xml, body, coverage + "\n" + serving)
    parts[sheet_path] = xml.encode("utf-8")

    tmp = dest.with_suffix(".xlsx.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            zf.writestr(name, parts[name])
    tmp.replace(dest)
    print(f"Wrote {dest} ({dest.stat().st_size / 1e6:.1f} MB)", flush=True)
    return dest


def refit_idle_area_scale(src: Path, dest: Path, pngs: list[Path]) -> Path:
    """Put each idle map on the same scale as the active map above it.

    The idle picture is 12% wider than the active picture because its window is
    12% wider. Kilometres per centimetre stay the same. Rows are inserted when
    the taller picture would reach the next bad spot.
    """
    import io
    from PIL import Image

    if len(pngs) != ACTIVE_BAD_SPOT_N:
        raise SystemExit(f"expected {ACTIVE_BAD_SPOT_N} idle maps, got {len(pngs)}")
    with zipfile.ZipFile(src) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}
    drawing = parts["xl/drawings/drawing8.xml"].decode("utf-8")
    rels = parts["xl/drawings/_rels/drawing8.xml.rels"].decode("utf-8")
    rid_to = {}
    for target, rid in re.findall(r'Target="([^"]+)"[^>]*Id="(rId\d+)"', rels):
        rid_to[rid] = target.lstrip("/")
    for rid, target in re.findall(r'Id="(rId\d+)"[^>]*Target="([^"]+)"', rels):
        rid_to[rid] = target.lstrip("/")

    blocks = re.findall(r"<oneCellAnchor>.*?</oneCellAnchor>", drawing, flags=re.S)
    active_cx: list[int] = []
    idle_index: dict[int, int] = {}
    for index, block in enumerate(blocks):
        if "<pic>" not in block:
            continue
        col = int(re.search(r"<col>(\d+)</col>", block).group(1))
        row = int(re.search(r"<row>(\d+)</row>", block).group(1))
        name = re.search(r'name="([^"]+)"', block).group(1)
        if col != 0:
            continue
        if name.startswith("Idle area"):
            idle_index[int(name.split()[-1])] = index
        else:
            active_cx.append((row, int(re.search(r'<ext cx="(\d+)"', block).group(1))))
    active_cx.sort()
    serial = active_cx[1:]
    if len(serial) != ACTIVE_BAD_SPOT_N or len(idle_index) != ACTIVE_BAD_SPOT_N:
        raise SystemExit(f"pictures active {len(serial)} idle {len(idle_index)}")

    aspects: dict[int, float] = {}
    new_cy: dict[int, int] = {}
    for number, png in enumerate(pngs, start=1):
        with Image.open(png) as image:
            aspects[number] = image.height / image.width
            buf = io.BytesIO()
            image.convert("RGB").save(buf, "JPEG", quality=70, optimize=True)
        block = blocks[idle_index[number]]
        rid = re.search(r'r:embed="(rId\d+)"', block).group(1)
        parts[rid_to[rid]] = buf.getvalue()
        cx = int(serial[number - 1][1] * 1.12)
        cy = max(1, int(cx * aspects[number]))
        new_cy[number] = cy
        blocks[idle_index[number]] = re.sub(
            r'<ext cx="\d+" cy="\d+"', f'<ext cx="{cx}" cy="{cy}"', block, count=1,
        )

    sheet_path = _sheet_part_path(parts, "Bad Spot RSRP_Active")
    xml = parts[sheet_path].decode("utf-8")
    headers: dict[int, int] = {}
    for match in re.finditer(r'<t(?: xml:space="preserve")?>Bad Spot (\d+)</t>', xml):
        start = xml.rfind("<row r=\"", 0, match.start())
        row = int(re.match(r'<row r="(\d+)"', xml[start:]).group(1))
        if 's="5"' in xml[start:match.start()]:
            headers[int(match.group(1))] = row
    if len(headers) != ACTIVE_BAD_SPOT_N:
        raise SystemExit(f"found {len(headers)} titles, expected {ACTIVE_BAD_SPOT_N}")

    # The comparison note occupies header+42 through header+48. The wider idle
    # picture starts on the next free row so it does not cover that note.
    idle_rows = {}
    for number, index in idle_index.items():
        idle_rows[number] = headers[number] + 50
        blocks[index] = re.sub(
            r"<row>\d+</row>", f"<row>{idle_rows[number]}</row>", blocks[index], count=1,
        )
    row_emu = 15 * 12700
    drawing = "".join(blocks)
    # The drawing was split on anchors; rebuild from the original wrapper.
    drawing = parts["xl/drawings/drawing8.xml"].decode("utf-8")
    drawing = re.sub(
        r"<oneCellAnchor>.*?</oneCellAnchor>",
        lambda match, blocks=blocks: _consume(blocks),
        drawing,
        flags=re.S,
    )

    content_rows = [int(row) for row in re.findall(r'<row r="(\d+)"', xml)]
    n_spots = ACTIVE_BAD_SPOT_N
    tail = [row for row in content_rows if row > headers[n_spots] + 48]
    bounds = {number: headers[number + 1] for number in range(1, n_spots)}
    if tail:
        bounds[n_spots] = tail[0]

    for number in range(n_spots, 0, -1):
        nxt = bounds.get(number)
        if nxt is None:
            continue
        end = idle_rows[number] + math.ceil(new_cy[number] / row_emu)
        if end < nxt - 1:
            continue
        count = end - (nxt - 2)
        xml = _shift_rows_down(xml, nxt, count)

        def shift_row(match: re.Match, start: int = nxt, count: int = count) -> str:
            row = int(match.group(1))
            return f"<row>{row + count if row >= start else row}</row>"

        drawing = re.sub(r"<row>(\d+)</row>", shift_row, drawing)
        print(f"  inserted {count} rows before bad spot {number + 1}", flush=True)

    parts[sheet_path] = xml.encode("utf-8")
    parts["xl/drawings/drawing8.xml"] = drawing.encode("utf-8")
    tmp = dest.with_suffix(".xlsx.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            zf.writestr(name, parts[name])
    tmp.replace(dest)
    print(f"Wrote {dest} ({dest.stat().st_size / 1e6:.1f} MB)", flush=True)
    return dest


def _col_index(letters: str) -> int:
    number = 0
    for char in letters:
        number = number * 26 + (ord(char) - 64)
    return number


def _col_letters(index: int) -> str:
    out = ""
    while index:
        index, rem = divmod(index - 1, 26)
        out = chr(65 + rem) + out
    return out


def _shift_sheet_columns(xml: str, first: int = 9, last: int = 19, delta: int = 7) -> str:
    """Move columns I–S seven places right, to P–Z. A–H stay where they are."""

    def moved(letters: str, row: str) -> str:
        index = _col_index(letters)
        if first <= index <= last:
            index += delta
        return f"{_col_letters(index)}{row}"

    xml = re.sub(
        r'\br="([A-Z]+)(\d+)"',
        lambda match: f'r="{moved(match.group(1), match.group(2))}"',
        xml,
    )
    xml = re.sub(
        r'ref="([A-Z]+)(\d+):([A-Z]+)(\d+)"',
        lambda match: (
            f'ref="{moved(match.group(1), match.group(2))}:{moved(match.group(3), match.group(4))}"'
        ),
        xml,
    )

    def dimension(match: re.Match) -> str:
        return f'<dimension ref="A1:Z{match.group(1)}" />'

    return re.sub(r'<dimension ref="[A-Z]+\d+:[A-Z]+(\d+)"\s*/>', dimension, xml, count=1)


def _replace_inline_text(xml: str, row: int, text: str) -> str:
    pattern = rf'(<row r="{row}"[^>]*>.*?<t(?: xml:space="preserve")?>)(.*?)(</t>)'
    updated, count = re.subn(
        pattern,
        lambda match: match.group(1) + _xml_text(text) + match.group(3),
        xml,
        count=1,
        flags=re.S,
    )
    if count != 1:
        raise SystemExit(f"note text on row {row} was not replaced")
    return updated


def _title_rows(xml: str) -> dict[int, int]:
    headers: dict[int, int] = {}
    for match in re.finditer(r'<t(?: xml:space="preserve")?>Bad Spot (\d+)</t>', xml):
        start = xml.rfind('<row r="', 0, match.start())
        row = int(re.match(r'<row r="(\d+)"', xml[start:]).group(1))
        if 's="5"' in xml[start:match.start()]:
            headers[int(match.group(1))] = row
    return headers


def _rescale_ellipses(drawing: str, sheet_xml: str, scales: list[dict]) -> str:
    """Shrink each movable circle onto the red-sample box. The picture itself stays."""
    col_px, default_width, row_pt, default_pt = _sheet_metric(sheet_xml.encode("utf-8"))
    px_emu = 9525
    pt_emu = 12700

    def col_emu(index0: int) -> int:
        return col_px.get(index0 + 1, _column_width_px(default_width)) * px_emu

    def row_emu(index0: int) -> int:
        return int(round(row_pt.get(index0 + 1, default_pt) * pt_emu))

    def walk(index: int, offset: float, size_of) -> tuple[int, int]:
        guard = 0
        while offset < 0 and index > 0 and guard < 40:
            index -= 1
            offset += size_of(index)
            guard += 1
        guard = 0
        while offset >= size_of(index) and guard < 40:
            offset -= size_of(index)
            index += 1
            guard += 1
        return index, int(max(0, round(offset)))

    def place(match: re.Match) -> str:
        block = match.group(0)
        if 'prst="ellipse"' not in block:
            return block
        name = re.search(r'name="Circle (\d+)"', block)
        found = re.search(
            r"<from><col>(\d+)</col><colOff>(\d+)</colOff><row>(\d+)</row><rowOff>(\d+)</rowOff></from>",
            block,
        )
        ext = re.search(r'<ext cx="(\d+)" cy="(\d+)"\s*/>', block)
        if name is None or found is None or ext is None:
            return block
        spec = scales[int(name.group(1)) - 1]
        old_w = float(spec["old_w"]) or 1.0
        old_h = float(spec["old_h"]) or 1.0
        col, col_off, row, row_off = (int(value) for value in found.groups())
        old_cx, old_cy = (int(value) for value in ext.groups())
        new_cx = max(1, int(round(old_cx * float(spec["new_w"]) / old_w)))
        new_cy = max(1, int(round(old_cy * float(spec["new_h"]) / old_h)))
        km_lon = _km_per_deg_lon(float(spec["old_lat"]))
        shift_x = (float(spec["new_lon"]) - float(spec["old_lon"])) * km_lon / old_w * old_cx
        shift_y = (float(spec["old_lat"]) - float(spec["new_lat"])) * 111.32 / old_h * old_cy
        new_col, new_col_off = walk(col, col_off + old_cx / 2.0 + shift_x - new_cx / 2.0, col_emu)
        new_row, new_row_off = walk(row, row_off + old_cy / 2.0 + shift_y - new_cy / 2.0, row_emu)
        block = re.sub(
            r"<from><col>\d+</col><colOff>\d+</colOff><row>\d+</row><rowOff>\d+</rowOff></from>",
            f"<from><col>{new_col}</col><colOff>{new_col_off}</colOff><row>{new_row}</row><rowOff>{new_row_off}</rowOff></from>",
            block,
            count=1,
        )
        return re.sub(
            r'cx="\d+" cy="\d+"',
            f'cx="{new_cx}" cy="{new_cy}"',
            block,
        )

    return re.sub(r"<oneCellAnchor>.*?</oneCellAnchor>", place, drawing, flags=re.S)


def feeder_summary_rows(swaps: list[dict]) -> list[dict]:
    """One summary row per sector, in the same order as the feeder maps."""
    rows: list[dict] = []
    for swap in swaps:
        arms = {arm["sector"]: arm for arm in (swap.get("arms") or [])}

        def row(sector: str, heard: str, role: str) -> dict:
            arm = arms.get(sector, {})
            azimuth = arm.get("az", swap.get("a_az"))
            pcis = arm.get("pcis") or []
            return {
                "site": swap["site"],
                "sector": sector,
                "azimuth": f"{int(round(float(azimuth)))}°",
                "pci": ", ".join(str(int(value)) for value in pcis),
                "heard": heard,
                "role": role,
            }

        if swap.get("kind") == "cycle":
            order = list(swap["cycle"])
            counts = [swap["a_n"], swap["b_n"], swap["c_n"]]
            for index, sector in enumerate(order):
                nxt = order[(index + 1) % 3]
                rows.append(row(sector, f"{counts[index]} on {nxt}", "3-sector swap"))
            continue
        rows.append(row(swap["a"], str(swap["a_n"]), "Swap"))
        rows.append(row(swap["b"], str(swap["b_n"]), "Swap"))
        for sector in arms:
            if sector not in (swap["a"], swap["b"]):
                rows.append(row(sector, "", "Third sector"))
    return rows


def _feeder_sheet_xml(titles: list[str], picture_rows: list[int], summary: list[dict] | None = None) -> bytes:
    rows = [
        f'<row r="1" ht="24" customHeight="1">{_inline_cell("A1", 5, "Feeder swap")}</row>',
        (
            '<row r="2" ht="36" customHeight="1">'
            + _inline_cell(
                "A2", 34,
                "Idle mode only. Two sectors of one site, each heard in the other's forward area, "
                "or all three sectors heard in a rotation. A sample within 500 m is left out.",
            )
            + "</row>"
        ),
        (
            '<row r="3" ht="36" customHeight="1">'
            + _inline_cell(
                "A3", 34,
                "Each site keeps three arms. A two-sector swap is red and cyan, and the third arm is yellow. "
                "A three-sector rotation uses red, cyan and violet. Dashes match the arm and run out to where that sector serves, including behind the azimuth.",
            )
            + "</row>"
        ),
        (
            '<row r="4" ht="36" customHeight="1">'
            + _inline_cell(
                "A4", 34,
                "BOSDR02 is a three-sector rotation: A is heard on C, C on B, and B on A. "
                "SGULP07A serves its own north road and SGULP07B serves its own south road, so that site is not a swap.",
            )
            + "</row>"
        ),
    ]
    merges = ["A1:L1", "A2:L2", "A3:L3", "A4:L4"]
    if summary:
        header = (
            '<row r="6" ht="20" customHeight="1">'
            + _inline_cell("A6", 33, "Site")
            + _inline_cell("B6", 33, "Sector")
            + _inline_cell("C6", 33, "Azimuth")
            + _inline_cell("D6", 33, "PCI")
            + _inline_cell("E6", 33, "Heard the other way")
            + _inline_cell("F6", 33, "Role")
            + "</row>"
        )
        rows.append(header)
        for offset, item in enumerate(summary):
            row = 7 + offset
            heard = "" if item.get("heard") in (None, "") else str(item["heard"])
            rows.append(
                f'<row r="{row}" ht="18" customHeight="1">'
                + _inline_cell(f"A{row}", 34, str(item["site"]))
                + _inline_cell(f"B{row}", 34, str(item["sector"]))
                + _inline_cell(f"C{row}", 34, str(item["azimuth"]))
                + _inline_cell(f"D{row}", 34, str(item["pci"]))
                + _inline_cell(f"E{row}", 34, heard)
                + _inline_cell(f"F{row}", 34, str(item["role"]))
                + "</row>"
            )
    for title, row in zip(titles, picture_rows):
        label_row = row - 1
        rows.append(
            f'<row r="{label_row}" ht="20" customHeight="1">{_inline_cell(f"A{label_row}", 33, title)}</row>'
        )
        merges.append(f"A{label_row}:L{label_row}")
    last = picture_rows[-1] + 40 if picture_rows else 4
    xml = (
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<sheetPr><outlinePr summaryBelow="1" summaryRight="1" /><pageSetUpPr fitToPage="1" /></sheetPr>'
        f'<dimension ref="A1:L{last}" />'
        '<sheetViews><sheetView showGridLines="0" view="normal" zoomScale="100" workbookViewId="0">'
        '<selection activeCell="A1" sqref="A1" /></sheetView></sheetViews>'
        '<sheetFormatPr baseColWidth="8" defaultRowHeight="15" />'
        '<cols><col width="14" customWidth="1" min="1" max="1" />'
        '<col width="16" customWidth="1" min="2" max="2" />'
        '<col width="12" customWidth="1" min="3" max="3" />'
        '<col width="22" customWidth="1" min="4" max="4" />'
        '<col width="22" customWidth="1" min="5" max="5" />'
        '<col width="16" customWidth="1" min="6" max="12" /></cols>'
        f'<sheetData>{"".join(rows)}</sheetData>'
        f'<mergeCells count="{len(merges)}">'
        + "".join(f'<mergeCell ref="{ref}"/>' for ref in merges)
        + "</mergeCells>"
        '<printOptions gridLines="0" />'
        '<pageMargins left="0.5" right="0.5" top="0.6" bottom="0.6" header="0.3" footer="0.3" />'
        '<pageSetup orientation="landscape" paperSize="9" fitToHeight="0" fitToWidth="1" />'
        '<drawing xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" r:id="rId1" />'
        "</worksheet>"
    )
    return xml.encode("utf-8")


def _add_feeder_sheet(
    parts: dict[str, bytes],
    names: list[str],
    pngs: list[tuple[str, Path]],
    summary: list[dict] | None = None,
) -> list[str]:
    """Add the idle-only Feeder swap sheet. Each swap gets one map and its dashed serving lines."""
    import io
    from PIL import Image

    if not pngs:
        raise SystemExit("no feeder swaps to place")
    titles = [title for title, _path in pngs]
    # The summary table sits above the maps. 42 rows clears a picture about 36 rows tall.
    first_picture = 9 + len(summary or [])
    picture_rows = [first_picture + index * 42 for index in range(len(pngs))]
    parts["xl/worksheets/sheet16.xml"] = _feeder_sheet_xml(titles, picture_rows, summary)
    parts["xl/worksheets/_rels/sheet16.xml.rels"] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing" '
        'Target="/xl/drawings/drawing16.xml" Id="rId1" /></Relationships>'
    ).encode("utf-8")

    anchors = []
    rels = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
    ]
    row_emu = 15 * 12700
    for index, ((_title, path), sheet_row) in enumerate(zip(pngs, picture_rows), start=1):
        with Image.open(path) as image:
            aspect = image.height / image.width
            buf = io.BytesIO()
            image.convert("RGB").save(buf, "JPEG", quality=70, optimize=True)
        media = f"xl/media/feeder_swap_{index:02d}.jpg"
        parts[media] = buf.getvalue()
        rels.append(
            '<Relationship Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
            f'Target="/{media}" Id="rId{index}" />'
        )
        cx = 6800000
        cy = max(1, int(cx * aspect))
        # Keep the picture inside the rows reserved for this swap.
        cap = 40 * row_emu
        if cy > cap:
            cy = cap
            cx = max(1, int(cy / aspect))
        drawing_row = sheet_row - 1
        anchors.append(
            "<oneCellAnchor>"
            f"<from><col>0</col><colOff>0</colOff><row>{drawing_row}</row><rowOff>0</rowOff></from>"
            f'<ext cx="{cx}" cy="{cy}" />'
            "<pic><nvPicPr>"
            f'<cNvPr id="{index + 1}" name="Feeder swap {index}" descr="Feeder swap" /><cNvPicPr /></nvPicPr>'
            f'<blipFill><a:blip cstate="print" r:embed="rId{index}" /><a:stretch><a:fillRect /></a:stretch></blipFill>'
            '<spPr><a:prstGeom prst="rect" /></spPr></pic><clientData /></oneCellAnchor>'
        )
    rels.append("</Relationships>")
    parts["xl/drawings/_rels/drawing16.xml.rels"] = "".join(rels).encode("utf-8")
    parts["xl/drawings/drawing16.xml"] = (
        '<wsDr xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing">'
        + "".join(anchors)
        + "</wsDr>"
    ).encode("utf-8")

    workbook = parts["xl/workbook.xml"].decode("utf-8")
    if 'name="Feeder swap"' not in workbook:
        workbook = workbook.replace(
            '<sheet name="_ChartData"',
            '<sheet name="Feeder swap" sheetId="16" state="visible" r:id="rId18" />'
            '<sheet name="_ChartData"',
            1,
        )
        parts["xl/workbook.xml"] = workbook.encode("utf-8")
    rels_xml = parts["xl/_rels/workbook.xml.rels"].decode("utf-8")
    if 'Id="rId18"' not in rels_xml:
        rels_xml = rels_xml.replace(
            "</Relationships>",
            '<Relationship Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            'Target="/xl/worksheets/sheet16.xml" Id="rId18" /></Relationships>',
            1,
        )
        parts["xl/_rels/workbook.xml.rels"] = rels_xml.encode("utf-8")
    content = parts["[Content_Types].xml"].decode("utf-8")
    if "/xl/worksheets/sheet16.xml" not in content:
        content = content.replace(
            "</Types>",
            '<Override PartName="/xl/worksheets/sheet16.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml" />'
            '<Override PartName="/xl/drawings/drawing16.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.drawing+xml" /></Types>',
            1,
        )
        parts["[Content_Types].xml"] = content.encode("utf-8")
    if "xl/worksheets/sheet16.xml" not in names:
        names.append("xl/worksheets/sheet16.xml")
    for extra in (
        "xl/worksheets/_rels/sheet16.xml.rels",
        "xl/drawings/drawing16.xml",
        "xl/drawings/_rels/drawing16.xml.rels",
    ):
        if extra not in names:
            names.append(extra)
    for index in range(1, len(pngs) + 1):
        media = f"xl/media/feeder_swap_{index:02d}.jpg"
        if media not in names:
            names.append(media)
    return names


def publish_report_v182(
    src: Path,
    dest: Path,
    idle_pngs: list[Path],
    notes: list[tuple[str, str]],
    active_scales: list[dict],
    idle_scales: list[dict],
    feeder_pngs: list[tuple[str, Path]],
) -> Path:
    """v1.82 layout on the v1.80 workbook.

    Idle pictures match the active picture size. Eight rows stay clear under each
    picture so the next bad-spot name is not covered. The description moves from
    columns I–S to P–Z. Circles shrink onto the red samples. A Feeder swap sheet
    is added. The workbook is not opened with openpyxl, so the circles stay.
    """
    import io
    from PIL import Image

    if len(idle_pngs) != ACTIVE_BAD_SPOT_N or len(notes) != ACTIVE_BAD_SPOT_N or len(active_scales) != ACTIVE_BAD_SPOT_N:
        raise SystemExit(f"v1.82 expects {ACTIVE_BAD_SPOT_N} idle maps, notes and circle scales")
    with zipfile.ZipFile(src) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}

    active_sheet = _sheet_part_path(parts, "Bad Spot RSRP_Active")
    idle_sheet = _sheet_part_path(parts, "Bad Spot RSRP")
    xml = parts[active_sheet].decode("utf-8")
    headers = _title_rows(xml)
    if len(headers) != ACTIVE_BAD_SPOT_N:
        raise SystemExit(f"found {len(headers)} active titles, expected {ACTIVE_BAD_SPOT_N}")
    for number, (coverage, serving) in enumerate(notes, start=1):
        xml = _replace_inline_text(xml, headers[number] + 42, "Idle vs active")
        xml = _replace_inline_text(xml, headers[number] + 43, coverage + "\n" + serving)
    xml = _shift_sheet_columns(xml)
    parts[idle_sheet] = _shift_sheet_columns(parts[idle_sheet].decode("utf-8")).encode("utf-8")

    drawing = parts["xl/drawings/drawing8.xml"].decode("utf-8")
    rels = parts["xl/drawings/_rels/drawing8.xml.rels"].decode("utf-8")
    rid_to = {}
    for target, rid in re.findall(r'Target="([^"]+)"[^>]*Id="(rId\d+)"', rels):
        rid_to[rid] = target.lstrip("/")
    for rid, target in re.findall(r'Id="(rId\d+)"[^>]*Target="([^"]+)"', rels):
        rid_to[rid] = target.lstrip("/")
    blocks = re.findall(r"<oneCellAnchor>.*?</oneCellAnchor>", drawing, flags=re.S)
    active_size: list[tuple[int, int, int]] = []
    idle_index: dict[int, int] = {}
    for index, block in enumerate(blocks):
        if "<pic>" not in block:
            continue
        col = int(re.search(r"<col>(\d+)</col>", block).group(1))
        if col != 0:
            continue
        name = re.search(r'name="([^"]+)"', block).group(1)
        row = int(re.search(r"<row>(\d+)</row>", block).group(1))
        if name.startswith("Idle area"):
            idle_index[int(name.split()[-1])] = index
        else:
            ext = re.search(r'<ext cx="(\d+)" cy="(\d+)"', block)
            active_size.append((row, int(ext.group(1)), int(ext.group(2))))
    active_size.sort()
    serial = active_size[1:]
    if len(serial) != ACTIVE_BAD_SPOT_N or len(idle_index) != ACTIVE_BAD_SPOT_N:
        raise SystemExit(f"pictures active {len(serial)} idle {len(idle_index)}")

    new_cy: dict[int, int] = {}
    for number, png in enumerate(idle_pngs, start=1):
        with Image.open(png) as image:
            buf = io.BytesIO()
            image.convert("RGB").save(buf, "JPEG", quality=70, optimize=True)
        block = blocks[idle_index[number]]
        rid = re.search(r'r:embed="(rId\d+)"', block).group(1)
        parts[rid_to[rid]] = buf.getvalue()
        _row, cx, cy = serial[number - 1]
        new_cy[number] = cy
        blocks[idle_index[number]] = re.sub(
            r'<ext cx="\d+" cy="\d+"', f'<ext cx="{cx}" cy="{cy}"', block, count=1,
        )
    idle_rows = {}
    for number, index in idle_index.items():
        idle_rows[number] = headers[number] + 50
        blocks[index] = re.sub(
            r"<row>\d+</row>", f"<row>{idle_rows[number]}</row>", blocks[index], count=1,
        )
    drawing = re.sub(
        r"<oneCellAnchor>.*?</oneCellAnchor>",
        lambda match, pending=blocks: _consume(pending),
        drawing,
        flags=re.S,
    )
    row_emu = 15 * 12700
    content_rows = [int(row) for row in re.findall(r'<row r="(\d+)"', xml)]
    n_spots = ACTIVE_BAD_SPOT_N
    tail = [row for row in content_rows if row > headers[n_spots] + 48]
    bounds = {number: headers[number + 1] for number in range(1, n_spots)}
    if tail:
        bounds[n_spots] = tail[0]
    for number in range(n_spots, 0, -1):
        nxt = bounds.get(number)
        if nxt is None:
            continue
        end = idle_rows[number] + math.ceil(new_cy[number] / row_emu)
        if end <= nxt - 9:
            continue
        count = end - (nxt - 9)

        def shift_row(match: re.Match, start: int = nxt, count: int = count) -> str:
            row = int(match.group(1))
            return f"<row>{row + count if row >= start else row}</row>"

        xml = _shift_rows_down(xml, nxt, count)
        drawing = re.sub(r"<row>(\d+)</row>", shift_row, drawing)
        print(f"  inserted {count} rows before bad spot {number + 1}", flush=True)

    parts[active_sheet] = xml.encode("utf-8")
    drawing = _rescale_ellipses(drawing, xml, active_scales)
    parts["xl/drawings/drawing8.xml"] = drawing.encode("utf-8")
    idle_drawing = parts["xl/drawings/drawing5.xml"].decode("utf-8")
    parts["xl/drawings/drawing5.xml"] = _rescale_ellipses(
        idle_drawing, parts[idle_sheet].decode("utf-8"), idle_scales,
    ).encode("utf-8")
    names = _add_feeder_sheet(parts, names, feeder_pngs)

    tmp = dest.with_suffix(".xlsx.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            zf.writestr(name, parts[name])
    tmp.replace(dest)
    print(f"Wrote {dest} ({dest.stat().st_size / 1e6:.1f} MB)", flush=True)
    return dest


def _consume(blocks: list[str]) -> str:
    return blocks.pop(0)


# v1.83. Both bad-spot pictures shrink by the same amount, and the description
# starts just to the right of that spot's map instead of a fixed eight inches over.
MAP_SCALE = 0.70
TEXT_GAP_EMU = int(0.40 * 914400)
TEXT_COL_FIRST = 16  # P, where v1.82 left the description
TEXT_COL_LAST = 26  # Z
ROW_CLEAR = 3


def _col_prefix(sheet_xml: str) -> list[int]:
    col_px, default_width, _row_pt, _default_pt = _sheet_metric(sheet_xml.encode("utf-8"))
    prefix = [0]
    for index in range(40):
        prefix.append(prefix[-1] + col_px.get(index + 1, _column_width_px(default_width)) * 9525)
    return prefix


def _anchor_box(block: str) -> tuple[int, int, int, int, int, int] | None:
    found = re.search(
        r"<from><col>(\d+)</col><colOff>(\d+)</colOff><row>(\d+)</row><rowOff>(\d+)</rowOff></from>",
        block,
    )
    ext = re.search(r'<ext cx="(\d+)" cy="(\d+)"', block)
    if found is None or ext is None:
        return None
    col, col_off, row, row_off = (int(value) for value in found.groups())
    return col, col_off, row, row_off, int(ext.group(1)), int(ext.group(2))


def _abs_along(index: int, offset: int, size_of) -> int:
    total = offset
    for step in range(index):
        total += size_of(step)
    return total


def _walk_along(absolute: float, size_of) -> tuple[int, int]:
    index = 0
    guard = 0
    while absolute >= size_of(index) and guard < 20000:
        absolute -= size_of(index)
        index += 1
        guard += 1
    return index, int(max(0, round(absolute)))


def _sheet_axes(sheet_xml: str):
    col_px, default_width, row_pt, default_pt = _sheet_metric(sheet_xml.encode("utf-8"))

    def col_emu(index0: int) -> int:
        return col_px.get(index0 + 1, _column_width_px(default_width)) * 9525

    def row_emu(index0: int) -> int:
        return int(round(row_pt.get(index0 + 1, default_pt) * 12700))

    return col_emu, row_emu


def _fit_maps(drawing: str, sheet_xml: str, factor: float) -> str:
    """Shrink serial bad-spot pictures, and the circle that sits on each one."""
    col_emu, row_emu = _sheet_axes(sheet_xml)
    blocks = re.findall(r"<oneCellAnchor>.*?</oneCellAnchor>", drawing, flags=re.S)
    pictures: list[dict] = []
    scaled_circles = 0
    for index, block in enumerate(blocks):
        if "<pic>" not in block:
            continue
        name = re.search(r'name="([^"]+)"', block)
        box = _anchor_box(block)
        if name is None or box is None or box[0] != 0:
            continue
        if name.group(1) == "Image 1":
            continue
        col, col_off, row, row_off, cx, cy = box
        pictures.append({
            "index": index,
            "x": _abs_along(col, col_off, col_emu),
            "y": _abs_along(row, row_off, row_emu),
            "cx": cx,
            "cy": cy,
        })
        new_cx = max(1, int(round(cx * factor)))
        new_cy = max(1, int(round(cy * factor)))
        blocks[index] = re.sub(
            r'cx="\d+" cy="\d+"',
            f'cx="{new_cx}" cy="{new_cy}"',
            block,
        )

    def on_picture(center_y: float) -> dict | None:
        for picture in pictures:
            if picture["y"] <= center_y <= picture["y"] + picture["cy"]:
                return picture
        return None

    for index, block in enumerate(blocks):
        if 'prst="ellipse"' not in block:
            continue
        box = _anchor_box(block)
        if box is None:
            continue
        col, col_off, row, row_off, cx, cy = box
        left = _abs_along(col, col_off, col_emu)
        top = _abs_along(row, row_off, row_emu)
        picture = on_picture(top + cy / 2.0)
        if picture is None:
            continue
        new_left = picture["x"] + (left - picture["x"]) * factor
        new_top = picture["y"] + (top - picture["y"]) * factor
        new_cx = max(1, int(round(cx * factor)))
        new_cy = max(1, int(round(cy * factor)))
        new_col, new_col_off = _walk_along(new_left, col_emu)
        new_row, new_row_off = _walk_along(new_top, row_emu)
        updated = re.sub(
            r"<from><col>\d+</col><colOff>\d+</colOff><row>\d+</row><rowOff>\d+</rowOff></from>",
            f"<from><col>{new_col}</col><colOff>{new_col_off}</colOff>"
            f"<row>{new_row}</row><rowOff>{new_row_off}</rowOff></from>",
            block,
            count=1,
        )
        blocks[index] = re.sub(
            r'cx="\d+" cy="\d+"',
            f'cx="{new_cx}" cy="{new_cy}"',
            updated,
        )
        scaled_circles += 1
    print(f"  scaled {len(pictures)} pictures and {scaled_circles} circles", flush=True)
    return re.sub(
        r"<oneCellAnchor>.*?</oneCellAnchor>",
        lambda match, pending=blocks: _consume(pending),
        drawing,
        flags=re.S,
    )


def _text_column(prefix: list[int], map_right: int) -> int:
    """1-based column where the description starts, just past this map."""
    target = map_right + TEXT_GAP_EMU
    origin = TEXT_COL_FIRST
    for index in range(3, len(prefix) - 1):
        if prefix[index] >= target:
            origin = index + 1
            break
    return max(4, min(origin, TEXT_COL_FIRST))


def _pic_boxes(drawing: str) -> list[tuple[str, tuple]]:
    boxes = []
    for block in re.findall(r"<oneCellAnchor>.*?</oneCellAnchor>", drawing, flags=re.S):
        if "<pic>" not in block:
            continue
        name = re.search(r'name="([^"]+)"', block)
        box = _anchor_box(block)
        if name is None or box is None or name.group(1) == "Image 1":
            continue
        boxes.append((name.group(1), box))
    return boxes


def _spot_end(headers: dict[int, int], number: int, tail: int | None) -> int:
    nxt = headers.get(number + 1)
    if nxt is not None:
        return nxt
    if tail is not None:
        return tail
    return headers[number] + 60


def _shift_description(xml: str, row_from: int, row_to: int, delta: int) -> str:
    """Move this spot's P–Z block left by delta columns. Other rows stay."""
    if delta == 0:
        return xml

    def letters(value: str) -> str:
        index = _col_index(value)
        if TEXT_COL_FIRST <= index <= TEXT_COL_LAST:
            index += delta
        return _col_letters(index)

    def one_row(match: re.Match) -> str:
        row = int(match.group(1))
        body = match.group(0)
        if not (row_from <= row < row_to):
            return body
        return re.sub(
            r'\br="([A-Z]+)(\d+)"',
            lambda found: f'r="{letters(found.group(1))}{found.group(2)}"',
            body,
        )

    xml = re.sub(r'<row r="(\d+)"[^>]*>.*?</row>', one_row, xml, flags=re.S)

    def one_merge(match: re.Match) -> str:
        r1 = int(match.group(2))
        r2 = int(match.group(4))
        if not (row_from <= r1 and r2 < row_to):
            return match.group(0)
        return f'ref="{letters(match.group(1))}{r1}:{letters(match.group(3))}{r2}"'

    return re.sub(r'ref="([A-Z]+)(\d+):([A-Z]+)(\d+)"', one_merge, xml)


def _row_has_cells(xml: str, row: int) -> bool:
    found = re.search(rf'<row r="{row}"[^>]*>(.*?)</row>', xml, flags=re.S)
    return found is not None and "<c " in found.group(1)


def _merge_hits(xml: str, start: int, end: int) -> bool:
    for match in re.finditer(r'<mergeCell ref="[A-Z]+(\d+):[A-Z]+(\d+)"', xml):
        top = int(match.group(1))
        bottom = int(match.group(2))
        if top < end and bottom >= start:
            return True
    return False


def _delete_rows(xml: str, start: int, count: int) -> str:
    """Remove empty Excel rows [start, start+count) and close the gap."""
    if count <= 0:
        return xml
    end = start + count

    def drop(match: re.Match) -> str:
        row = int(match.group(1))
        return "" if start <= row < end else match.group(0)

    xml = re.sub(r'<row r="(\d+)"[^>]*>.*?</row>', drop, xml, flags=re.S)
    xml = re.sub(r'<row r="(\d+)"[^>]*/>', drop, xml)

    def shift_r(match: re.Match) -> str:
        row = int(match.group(2))
        if row >= end:
            row -= count
        return f'r="{match.group(1)}{row}"'

    def shift_ref(match: re.Match) -> str:
        r1 = int(match.group(2))
        r2 = int(match.group(4))
        if r1 >= end:
            r1 -= count
        if r2 >= end:
            r2 -= count
        return f'ref="{match.group(1)}{r1}:{match.group(3)}{r2}"'

    xml = re.sub(r'\br="([A-Z]*)(\d+)"', shift_r, xml)
    xml = re.sub(r'ref="([A-Z]+)(\d+):([A-Z]+)(\d+)"', shift_ref, xml)
    return re.sub(
        r'<dimension ref="([A-Z]+)(\d+):([A-Z]+)(\d+)"\s*/>',
        lambda match: f'<dimension ref="{match.group(1)}{match.group(2)}:{match.group(3)}{int(match.group(4)) - count}" />',
        xml,
        count=1,
    )


def _close_tail(xml: str, drawing: str, headers: dict[int, int], tail: int | None) -> tuple[str, str]:
    """Leave ROW_CLEAR rows under the lower picture, then the next title."""
    row_emu = 15 * 12700
    content_rows = [
        int(row) for row in re.findall(r'<row r="(\d+)"[^>]*>\s*<c ', xml)
    ]
    for number in range(max(headers), 0, -1):
        nxt = _spot_end(headers, number, tail)
        header = headers[number]
        pictures = [
            box for _name, box in _pic_boxes(drawing)
            if header <= box[2] + 1 < nxt
        ]
        if not pictures:
            continue
        lower = max(pictures, key=lambda box: box[2])
        draw_row, cy = lower[2], lower[5]
        last = draw_row + math.ceil(cy / row_emu)
        content = [row for row in content_rows if header <= row < nxt]
        floor = max([last, *content]) if content else last
        target = floor + ROW_CLEAR + 1
        if nxt <= target:
            continue
        if any(target <= row < nxt for row in content_rows) or _merge_hits(xml, target, nxt):
            continue
        count = nxt - target
        xml = _delete_rows(xml, target, count)
        content_rows = [row if row < target else row - count for row in content_rows]

        def shift_drawing(match: re.Match, start: int = target, count: int = count) -> str:
            row = int(match.group(1))
            if row + 1 >= start:
                row -= count
            return f"<row>{row}</row>"

        drawing = re.sub(r"<row>(\d+)</row>", shift_drawing, drawing)
        # Later (higher) spots keep their original header numbers: this cut is below them.
        print(f"  closed {count} rows under bad spot {number}", flush=True)
    return xml, drawing


def _place_descriptions(xml: str, drawing: str, tail: int | None) -> str:
    prefix = _col_prefix(xml)
    headers = _title_rows(xml)
    boxes = _pic_boxes(drawing)
    gaps = []
    for number in sorted(headers):
        header = headers[number]
        nxt = _spot_end(headers, number, tail)
        widths = [box[4] for _name, box in boxes if header <= box[2] + 1 < nxt]
        if not widths:
            print(f"  no picture beside bad spot {number}", flush=True)
            continue
        map_right = max(widths)
        origin = _text_column(prefix, map_right)
        delta = origin - TEXT_COL_FIRST
        xml = _shift_description(xml, header, nxt, delta)
        gaps.append((prefix[origin - 1] - map_right) / 914400)
    if gaps:
        gaps.sort()
        print(
            f"  text gap inches min {gaps[0]:.2f} median {gaps[len(gaps)//2]:.2f} max {gaps[-1]:.2f}",
            flush=True,
        )
    return xml


def _tail_row(xml: str, headers: dict[int, int]) -> int | None:
    last = headers[max(headers)]
    for match in re.finditer(r'<row r="(\d+)"[^>]*>(.*?)</row>', xml, flags=re.S):
        row = int(match.group(1))
        if row > last and "Identified RSRP bad spots" in match.group(2):
            return row
    return None


def publish_report_v183(src: Path, dest: Path) -> Path:
    """Smaller bad-spot maps, with the description moved in beside each one."""
    with zipfile.ZipFile(src) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}
    active_sheet = _sheet_part_path(parts, "Bad Spot RSRP_Active")
    idle_sheet = _sheet_part_path(parts, "Bad Spot RSRP")

    for sheet_key, drawing_name in (
        (active_sheet, "xl/drawings/drawing8.xml"),
        (idle_sheet, "xl/drawings/drawing5.xml"),
    ):
        xml = parts[sheet_key].decode("utf-8")
        drawing = _fit_maps(parts[drawing_name].decode("utf-8"), xml, MAP_SCALE)
        tail = _tail_row(xml, _title_rows(xml))
        xml = _place_descriptions(xml, drawing, tail)
        xml, drawing = _close_tail(xml, drawing, _title_rows(xml), tail)
        parts[sheet_key] = xml.encode("utf-8")
        parts[drawing_name] = drawing.encode("utf-8")
        print(f"  fitted {sheet_key} tail {tail}", flush=True)

    tmp = dest.with_suffix(".xlsx.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            zf.writestr(name, parts[name])
    tmp.replace(dest)
    print(f"Wrote {dest} ({dest.stat().st_size / 1e6:.1f} MB)", flush=True)
    return dest


def _pull_idle_under_active(drawing: str, sheet_xml: str) -> str:
    """Sit each idle map on the row where the active map above it ends.

    The two pictures share a width, so the idle map stays clear of the text
    that starts just to the right. The orange circle on the active map stays.
    """
    _col_emu, row_emu = _sheet_axes(sheet_xml)
    blocks = re.findall(r"<oneCellAnchor>.*?</oneCellAnchor>", drawing, flags=re.S)
    pictures = []
    for index, block in enumerate(blocks):
        if "<pic>" not in block:
            continue
        name = re.search(r'name="([^"]+)"', block)
        box = _anchor_box(block)
        if name is None or box is None or box[0] != 0 or name.group(1) == "Image 1":
            continue
        pictures.append((index, name.group(1), box))
    actives = [item for item in pictures if not item[1].startswith("Idle")]
    moved = 0
    for index, _name, box in pictures:
        if not _name.startswith("Idle"):
            continue
        above = [item for item in actives if item[2][2] < box[2]]
        if not above:
            continue
        active = max(above, key=lambda item: item[2][2])
        top = _abs_along(active[2][2], active[2][3], row_emu) + active[2][5]
        new_row, new_off = _walk_along(top, row_emu)
        old_top = _abs_along(box[2], box[3], row_emu)
        delta = top - old_top
        blocks[index] = re.sub(
            r"<from><col>\d+</col><colOff>\d+</colOff><row>\d+</row><rowOff>\d+</rowOff></from>",
            f"<from><col>0</col><colOff>0</colOff><row>{new_row}</row><rowOff>{new_off}</rowOff></from>",
            blocks[index],
            count=1,
        )
        # A circle painted on this idle picture moves with it. The active circle does not.
        if delta:
            for shape, shape_block in enumerate(blocks):
                if 'prst="ellipse"' not in shape_block:
                    continue
                found = _anchor_box(shape_block)
                if found is None:
                    continue
                center = _abs_along(found[2], found[3], row_emu) + found[5] / 2.0
                if old_top <= center <= old_top + box[5]:
                    shape_row, shape_off = _walk_along(
                        _abs_along(found[2], found[3], row_emu) + delta, row_emu,
                    )
                    blocks[shape] = re.sub(
                        r"<from><col>(\d+)</col><colOff>(\d+)</colOff><row>\d+</row><rowOff>\d+</rowOff></from>",
                        lambda match, row=shape_row, off=shape_off: (
                            f"<from><col>{match.group(1)}</col><colOff>{match.group(2)}</colOff>"
                            f"<row>{row}</row><rowOff>{off}</rowOff></from>"
                        ),
                        shape_block,
                        count=1,
                    )
        moved += 1
    print(f"  pulled {moved} idle maps up under the active map", flush=True)
    return re.sub(
        r"<oneCellAnchor>.*?</oneCellAnchor>",
        lambda match, pending=blocks: _consume(pending),
        drawing,
        flags=re.S,
    )


def _open_idle_gap(drawing: str, sheet_xml: str, gap_emu: int) -> str:
    """Drop each idle map a short way below the active map so the legend stays visible.

    The two navy bars were touching, so the active legend read as part of the idle
    title. The idle picture and any circle that sits on it move together.
    """
    col_emu, row_emu = _sheet_axes(sheet_xml)
    blocks = re.findall(r"<oneCellAnchor>.*?</oneCellAnchor>", drawing, flags=re.S)
    pictures = []
    for index, block in enumerate(blocks):
        if "<pic>" not in block:
            continue
        name = re.search(r'name="([^"]+)"', block)
        box = _anchor_box(block)
        if name is None or box is None or not name.group(1).startswith("Idle"):
            continue
        pictures.append((index, box))
    for index, box in pictures:
        old_top = _abs_along(box[2], box[3], row_emu)
        new_top = old_top + gap_emu
        row, row_off = _walk_along(new_top, row_emu)
        blocks[index] = re.sub(
            r"<from><col>\d+</col><colOff>\d+</colOff><row>\d+</row><rowOff>\d+</rowOff></from>",
            f"<from><col>0</col><colOff>0</colOff><row>{row}</row><rowOff>{row_off}</rowOff></from>",
            blocks[index],
            count=1,
        )
        bottom = old_top + box[5]
        for shape, shape_block in enumerate(blocks):
            if 'prst="ellipse"' not in shape_block:
                continue
            found = _anchor_box(shape_block)
            if found is None:
                continue
            center = _abs_along(found[2], found[3], row_emu) + found[5] / 2.0
            if not (old_top <= center <= bottom):
                continue
            shape_row, shape_off = _walk_along(
                _abs_along(found[2], found[3], row_emu) + gap_emu, row_emu,
            )
            blocks[shape] = re.sub(
                r"<from><col>(\d+)</col><colOff>(\d+)</colOff><row>\d+</row><rowOff>\d+</rowOff></from>",
                lambda match, row=shape_row, off=shape_off: (
                    f"<from><col>{match.group(1)}</col><colOff>{match.group(2)}</colOff>"
                    f"<row>{row}</row><rowOff>{off}</rowOff></from>"
                ),
                blocks[shape],
                count=1,
            )
    return re.sub(
        r"<oneCellAnchor>.*?</oneCellAnchor>",
        lambda _match, pending=blocks: _consume(pending),
        drawing,
        flags=re.S,
    )


def _move_circle_on_picture(drawing: str, sheet_xml: str, name: str, old: dict, new: dict) -> str:
    """Move one oval by the same fraction the bad-spot outline moved on its map."""
    col_emu, row_emu = _sheet_axes(sheet_xml)
    blocks = re.findall(r"<oneCellAnchor>.*?</oneCellAnchor>", drawing, flags=re.S)
    circles = []
    pictures = []
    for index, block in enumerate(blocks):
        found = re.search(r'name="([^"]+)"', block)
        if found is None:
            continue
        if found.group(1) == name and 'prst="ellipse"' in block:
            circles.append(index)
        elif "<pic>" in block:
            pictures.append(index)
    if len(circles) != 1:
        raise SystemExit(f"{name} not found")
    circle = _anchor_box(blocks[circles[0]])
    if circle is None:
        raise SystemExit(f"{name} has no anchor")
    cleft = _abs_along(circle[0], circle[1], col_emu)
    ctop = _abs_along(circle[2], circle[3], row_emu)
    ccx, ccy = cleft + circle[4] / 2.0, ctop + circle[5] / 2.0
    host = None
    for index in pictures:
        box = _anchor_box(blocks[index])
        if box is None:
            continue
        left = _abs_along(box[0], box[1], col_emu)
        top = _abs_along(box[2], box[3], row_emu)
        if left <= ccx <= left + box[4] and top <= ccy <= top + box[5]:
            host = (left, top, box[4], box[5])
            break
    if host is None:
        raise SystemExit(f"{name} is not on a picture")
    left, top, pic_w, pic_h = host
    fx = (cleft - left) / pic_w
    fy = (ctop - top) / pic_h
    fw = circle[4] / pic_w
    fh = circle[5] / pic_h
    km = _km_per_deg_lon(float(old["outline_lat"]))
    old_w = float(old["outline_width_km"]) / km
    old_h = float(old["outline_height_km"]) / 111.32
    new_w = float(new["outline_width_km"]) / _km_per_deg_lon(float(new["outline_lat"]))
    new_h = float(new["outline_height_km"]) / 111.32
    cx = fx + fw / 2.0 + (float(new["outline_lon"]) - float(old["outline_lon"])) / old_w * fw
    cy = fy + fh / 2.0 - (float(new["outline_lat"]) - float(old["outline_lat"])) / old_h * fh
    fw *= new_w / old_w
    fh *= new_h / old_h
    nx = max(0.0, cx - fw / 2.0)
    ny = max(0.0, cy - fh / 2.0)
    fw = min(fw, 1.0 - nx)
    fh = min(fh, 1.0 - ny)
    abs_x = left + nx * pic_w
    abs_y = top + ny * pic_h
    col, col_off = _walk_along(abs_x, col_emu)
    row, row_off = _walk_along(abs_y, row_emu)
    ext_x, ext_y = max(1, int(round(fw * pic_w))), max(1, int(round(fh * pic_h)))
    updated = re.sub(
        r"<from><col>\d+</col><colOff>\d+</colOff><row>\d+</row><rowOff>\d+</rowOff></from>",
        f"<from><col>{col}</col><colOff>{col_off}</colOff><row>{row}</row><rowOff>{row_off}</rowOff></from>",
        blocks[circles[0]],
        count=1,
    )
    updated = re.sub(r'<ext cx="\d+" cy="\d+"\s*/>', f'<ext cx="{ext_x}" cy="{ext_y}"/>', updated)
    updated = re.sub(r'<a:ext cx="\d+" cy="\d+"/>', f'<a:ext cx="{ext_x}" cy="{ext_y}"/>', updated)
    blocks[circles[0]] = updated
    return re.sub(
        r"<oneCellAnchor>.*?</oneCellAnchor>",
        lambda _match, pending=blocks: _consume(pending),
        drawing,
        flags=re.S,
    )


def publish_report_v190(src: Path, dest: Path, extra_in: float = 0.20) -> Path:
    """Open the active-to-idle gap on Bad Spot RSRP_Active to match the gap beside the map.

    v1.88 left 0.20 inch. The text beside each map sits about 0.40 inch clear of the
    picture, so the idle map moves down by the same extra 0.20 inch. Every other
    sheet stays as it was.
    """
    with zipfile.ZipFile(src) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}
    active_sheet = _sheet_part_path(parts, "Bad Spot RSRP_Active")
    xml = parts[active_sheet].decode("utf-8")
    parts["xl/drawings/drawing8.xml"] = _open_idle_gap(
        parts["xl/drawings/drawing8.xml"].decode("utf-8"), xml, int(round(extra_in * 914400)),
    ).encode("utf-8")
    tmp = dest.with_suffix(".xlsx.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            zf.writestr(name, parts[name])
    tmp.replace(dest)
    print(f"Wrote {dest} ({dest.stat().st_size / 1e6:.1f} MB)", flush=True)
    return dest


def publish_report_v194(src: Path, dest: Path) -> Path:
    """Excel-openable Neon pass: recolour styles + scrub clutter on v1.90 bytes."""
    from publish_report_v194 import publish

    path = publish(src, dest)
    if dest.resolve() != REPORT_XLSX.resolve():
        shutil.copy2(dest, REPORT_XLSX)
    return path


def publish_report_v195(src: Path, dest: Path) -> Path:
    """Collapse dual-colour RSRP hist bins; keep v1.94 package otherwise intact."""
    from publish_report_v195 import publish

    path = publish(src, dest)
    if dest.resolve() != REPORT_XLSX.resolve():
        shutil.copy2(dest, REPORT_XLSX)
    return path


def publish_report_v196(src: Path, dest: Path) -> Path:
    """Serving lines on idle maps, missed-pocket solutions, dotted proposed azimuth."""
    from publish_report_v196 import publish

    path = publish(src, dest)
    if dest.resolve() != REPORT_XLSX.resolve():
        shutil.copy2(dest, REPORT_XLSX)
    return path


def publish_report_v197(src: Path, dest: Path) -> Path:
    """One Bad Spot sheet (Active then Scanner), Cover executive summary, multi-circle."""
    from publish_report_v197 import publish

    path = publish(src, dest)
    if dest.resolve() != REPORT_XLSX.resolve():
        shutil.copy2(dest, REPORT_XLSX)
    return path


def publish_report_v191(src: Path, dest: Path) -> Path:
    """Gemini 4 Neon executive restyle across every sheet, preserving maps and circles.

    Also used for v1.92 (same transform; chart title rPr nesting fixed).
    """
    from publish_report_v191 import publish

    path = publish(src, dest)
    if dest.resolve() != REPORT_XLSX.resolve():
        shutil.copy2(dest, REPORT_XLSX)
    return path


def publish_report_v188(src: Path, dest: Path, idle_pngs: dict[int, Path], gap_in: float = 0.20) -> Path:
    """Open a short gap under each active map and use the orange idle circles."""
    with zipfile.ZipFile(src) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}
    sheet = _sheet_part_path(parts, "Bad Spot RSRP_Active")
    xml = parts[sheet].decode("utf-8")
    drawing = _open_idle_gap(
        parts["xl/drawings/drawing8.xml"].decode("utf-8"), xml, int(round(gap_in * 914400)),
    )
    parts["xl/drawings/drawing8.xml"] = drawing.encode("utf-8")
    rels = parts["xl/drawings/_rels/drawing8.xml.rels"].decode("utf-8")
    rid_media = {}
    for rel in re.findall(r"<Relationship\b[^>]*/>", rels):
        rid = re.search(r'Id="([^"]+)"', rel).group(1)
        target = re.search(r'Target="([^"]+)"', rel).group(1)
        if target.startswith("../"):
            rid_media[rid] = "xl/" + target[3:]
        else:
            rid_media[rid] = "xl/media/" + target.rsplit("/", 1)[-1]
    replaced = 0
    for block in re.findall(r"<oneCellAnchor>.*?</oneCellAnchor>", drawing, flags=re.S):
        name = re.search(r'name="Idle area (\d+)"', block)
        embed = re.search(r'r:embed="([^"]+)"', block)
        if name is None or embed is None:
            continue
        number = int(name.group(1))
        media = rid_media.get(embed.group(1))
        png = idle_pngs.get(number)
        if media is None or png is None:
            raise SystemExit(f"Idle area {number} has no picture")
        parts[media] = _jpeg_bytes(png)
        replaced += 1
    if replaced != len(idle_pngs):
        raise SystemExit(f"Replaced {replaced} idle maps, expected {len(idle_pngs)}")
    tmp = dest.with_suffix(".xlsx.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            zf.writestr(name, parts[name])
    tmp.replace(dest)
    print(f"Wrote {dest} ({dest.stat().st_size / 1e6:.1f} MB, {replaced} idle maps)", flush=True)
    return dest


def publish_report_v187(src: Path, dest: Path, idle_png: Path, old: dict, new: dict) -> Path:
    """Shift Active Bad Spot 4 onto its blank, and use that orange circle on the idle map."""
    with zipfile.ZipFile(src) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}
    sheet = _sheet_part_path(parts, "Bad Spot RSRP_Active")
    xml = parts[sheet].decode("utf-8")
    drawing = parts["xl/drawings/drawing8.xml"].decode("utf-8")
    drawing = _move_circle_on_picture(drawing, xml, "Circle 4", old, new)
    parts["xl/drawings/drawing8.xml"] = drawing.encode("utf-8")
    rels = parts["xl/drawings/_rels/drawing8.xml.rels"].decode("utf-8")
    rid = None
    for block in re.findall(r"<oneCellAnchor>.*?</oneCellAnchor>", drawing, flags=re.S):
        if 'name="Idle area 4"' not in block:
            continue
        found = re.search(r'r:embed="([^"]+)"', block)
        rid = found.group(1) if found else None
        break
    if rid is None:
        raise SystemExit("Idle area 4 picture is missing")
    target = re.search(rf'Id="{re.escape(rid)}"[^>]*Target="([^"]+)"', rels)
    if target is None:
        target = re.search(rf'Target="([^"]+)"[^>]*Id="{re.escape(rid)}"', rels)
    if target is None:
        raise SystemExit("Idle area 4 media is missing")
    media = "xl/" + target.group(1)[3:] if target.group(1).startswith("../") else "xl/media/" + target.group(1).rsplit("/", 1)[-1]
    parts[media] = _jpeg_bytes(idle_png)
    tmp = dest.with_suffix(".xlsx.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            zf.writestr(name, parts[name])
    tmp.replace(dest)
    print(f"Wrote {dest} ({dest.stat().st_size / 1e6:.1f} MB)", flush=True)
    return dest


def publish_report_v186(src: Path, dest: Path, pngs: list[tuple[str, Path]], summary: list[dict]) -> Path:
    """Brighter feeder colours, and the idle map flush under the active map."""
    with zipfile.ZipFile(src) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}
    active_sheet = _sheet_part_path(parts, "Bad Spot RSRP_Active")
    xml = parts[active_sheet].decode("utf-8")
    drawing = _pull_idle_under_active(parts["xl/drawings/drawing8.xml"].decode("utf-8"), xml)
    headers = _title_rows(xml)
    xml, drawing = _close_tail(xml, drawing, headers, _tail_row(xml, headers))
    parts[active_sheet] = xml.encode("utf-8")
    parts["xl/drawings/drawing8.xml"] = drawing.encode("utf-8")
    names = _add_feeder_sheet(parts, names, pngs, summary)
    tmp = dest.with_suffix(".xlsx.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            zf.writestr(name, parts[name])
    tmp.replace(dest)
    print(f"Wrote {dest} ({dest.stat().st_size / 1e6:.1f} MB)", flush=True)
    return dest


def publish_report_v184(src: Path, dest: Path, pngs: list[tuple[str, Path]], summary: list[dict]) -> Path:
    """Replace only the Feeder swap sheet. Every other sheet stays as in v1.83."""
    with zipfile.ZipFile(src) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}
    names = _add_feeder_sheet(parts, names, pngs, summary)
    tmp = dest.with_suffix(".xlsx.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            zf.writestr(name, parts[name])
    tmp.replace(dest)
    print(f"Wrote {dest} ({dest.stat().st_size / 1e6:.1f} MB)", flush=True)
    return dest



def _jpeg_bytes(path: Path) -> bytes:
    import io
    from PIL import Image

    image = Image.open(path).convert("RGB")
    buf = io.BytesIO()
    image.save(buf, "JPEG", quality=74, optimize=True)
    return buf.getvalue()


def _named_sheet_pictures(parts: dict[str, bytes], sheet_name: str) -> list[tuple[str, str]]:
    """Picture name and media path on one sheet."""
    drawings = _sheet_drawings(parts)
    drawing_name = drawings[sheet_name]
    rels_name = drawing_name.replace("drawings/", "drawings/_rels/") + ".rels"
    rels = parts[rels_name].decode("utf-8")
    rid_media = {}
    for rel in re.findall(r"<Relationship\b[^>]*/>", rels):
        rid = re.search(r'Id="([^"]+)"', rel).group(1)
        target = re.search(r'Target="([^"]+)"', rel).group(1)
        if target.startswith("/"):
            media = target.lstrip("/")
        elif target.startswith("../"):
            media = "xl/" + target[3:]
        else:
            media = "xl/media/" + target.rsplit("/", 1)[-1]
        rid_media[rid] = media
    drawing = parts[drawing_name].decode("utf-8")
    pics = []
    for block in re.findall(r"<oneCellAnchor>.*?</oneCellAnchor>", drawing, flags=re.S):
        if "<pic>" not in block:
            continue
        name = re.search(r'name="([^"]+)"', block)
        embed = re.search(r'r:embed="([^"]+)"', block)
        if name is None or embed is None:
            continue
        pics.append((name.group(1), rid_media[embed.group(1)]))
    return pics


def _sheet_pictures(parts: dict[str, bytes], sheet_name: str) -> list[tuple[int, int, str]]:
    """Pictures on a sheet as (row, col, media path), top to bottom and left to right."""
    drawings = _sheet_drawings(parts)
    drawing_name = drawings[sheet_name]
    rels_name = drawing_name.replace("drawings/", "drawings/_rels/") + ".rels"
    rels = parts[rels_name].decode("utf-8")
    rid_media = {}
    for rel in re.findall(r"<Relationship\b[^>]*/>", rels):
        rid = re.search(r'Id="([^"]+)"', rel).group(1)
        target = re.search(r'Target="([^"]+)"', rel).group(1)
        if target.startswith("/"):
            media = target.lstrip("/")
        elif target.startswith("../"):
            media = "xl/" + target[3:]
        else:
            media = "xl/media/" + target.rsplit("/", 1)[-1]
        rid_media[rid] = media
    drawing = parts[drawing_name].decode("utf-8")
    pics = []
    for block in re.findall(r"<oneCellAnchor>.*?</oneCellAnchor>", drawing, flags=re.S):
        if "<pic>" not in block:
            continue
        row = int(re.search(r"<row>(\d+)</row>", block).group(1))
        col = int(re.search(r"<col>(\d+)</col>", block).group(1))
        embed = re.search(r'r:embed="([^"]+)"', block).group(1)
        pics.append((row, col, rid_media[embed]))
    pics.sort()
    return pics


def refresh_sheet_maps(src: Path | None = None) -> Path:
    """Redraw coverage maps, combined views and the DT route with a scale bar.

    Serial bad-spot maps are left for refresh-pies. Pictures are swapped in the
    zip so the movable circles stay.
    """
    from merge_and_analyze import ACTIVE_MERGED, MERGED_CSV, load_active_merged, load_merged_csv

    src = src or REPORT_XLSX
    if not src.exists():
        raise SystemExit(f"Missing workbook: {src}")
    print("Loading drive logs", flush=True)
    idle_raw = load_merged_csv() if MERGED_CSV.exists() else None
    active_raw = load_active_merged() if ACTIVE_MERGED.exists() else None
    if idle_raw is None or active_raw is None:
        raise SystemExit("Merged drive logs are missing.")
    idle_raw = _with_layers(idle_raw)
    active_raw = select_active_report(_with_layers(active_raw))
    idle_fixed = strongest_fix(idle_raw)
    idle_track = best_server(idle_fixed)
    active_track = strongest_location(active_raw)
    idle_extent = coverage_extent(idle_track)
    active_extent = coverage_extent(active_track)
    sheet_images: dict[str, list[Path]] = {}
    combined: dict[tuple[str, str], Path] = {}
    for kpi, plot_cov, plot_bad, labels in (
        ("RSRP", plot_rsrp_coverage_map, plot_rsrp_bad_spot_map, MAP_RSRP_LABELS),
        ("RSRQ", plot_rsrq_coverage_map, plot_rsrq_bad_spot_map, MAP_RSRQ_LABELS),
        ("SINR", plot_sinr_coverage_map, plot_sinr_bad_spot_map, MAP_SINR_LABELS),
    ):
        del labels
        ordered: list[Path] = []
        for tag, base, track, extent, mode_label in (
            ("", idle_fixed, idle_track, idle_extent, None),
            ("active", active_raw, active_track, active_extent, "Active"),
        ):
            suffix = f"_{tag}" if tag else ""
            print(f"Drawing {kpi} combined ({tag or 'idle'})", flush=True)
            spots = find_bad_spots(track, kpi)
            mode_name = "Active" if tag == "active" else "Idle"
            title = f"Combined view — {kpi}" + (f" — {mode_label}" if mode_label else "")
            bad_kwargs = {"extent": extent, "title": title, "shapes": False, "outlines": False}
            if kpi != "SINR":
                bad_kwargs["legend_title"] = f"{mode_name} by {kpi}"
            path = plot_bad(
                track, spots, PLOTS_DIR / f"excel_bad_spots_{kpi.lower()}{suffix}.png",
                **bad_kwargs,
            )
            combined[(kpi, tag)] = path
            ordered.append(path)
            band_paths = []
            for layer in REPORT_LAYERS:
                print(f"Drawing {kpi} {layer} ({tag or 'idle'})", flush=True)
                part = filter_by_layer(base, layer)
                if tag != "active":
                    part = best_server(part)
                band_paths.append(plot_cov(
                    part, PLOTS_DIR / f"excel_route_{kpi.lower()}_{layer}{suffix}.png",
                    layer=layer, extent=extent, mode_label=mode_label,
                ))
            if tag == "":
                idle_bands = band_paths
            else:
                for left, right in zip(idle_bands, band_paths):
                    ordered.append(left)
                    ordered.append(right)
        sheet_images[kpi] = ordered
        print(f"  {kpi}: {len(ordered)} maps", flush=True)

    print("Drawing the DT route", flush=True)
    route = plot_road_map(active_track, PLOTS_DIR / "excel_cover_active_route.png")

    print("Updating the workbook", flush=True)
    with zipfile.ZipFile(src) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}
    for sheet, paths in sheet_images.items():
        pics = _sheet_pictures(parts, sheet)
        if len(pics) != len(paths):
            raise SystemExit(f"{sheet}: {len(pics)} pictures, {len(paths)} new maps")
        for (_row, _col, media), path in zip(pics, paths):
            parts[media] = _jpeg_bytes(path)
        print(f"  {sheet}: replaced {len(paths)} maps", flush=True)
    for sheet, key in (("Bad Spot RSRP", ("RSRP", "")), ("Bad Spot RSRP_Active", ("RSRP", "active"))):
        pics = _sheet_pictures(parts, sheet)
        if not pics:
            raise SystemExit(f"{sheet}: no pictures")
        _row, _col, media = pics[0]
        parts[media] = _jpeg_bytes(combined[key])
        print(f"  {sheet}: replaced the combined view", flush=True)
    cover_pics = _sheet_pictures(parts, "Cover")
    route_pics = [pic for pic in cover_pics if pic[0] >= 70]
    if len(route_pics) != 1:
        raise SystemExit(f"Cover: expected one DT route picture, found {len(cover_pics)}")
    parts[route_pics[0][2]] = _jpeg_bytes(route)
    print("  Cover: replaced the DT route", flush=True)

    tmp = src.with_suffix(".tmp.xlsx")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            zf.writestr(name, parts[name])
    tmp.replace(VERSIONED_XLSX)
    if VERSIONED_XLSX.resolve() != REPORT_XLSX.resolve():
        shutil.copy2(VERSIONED_XLSX, REPORT_XLSX)
    print(f"Wrote {VERSIONED_XLSX}", flush=True)
    return VERSIONED_XLSX


_ADVICE_NOTE_OLD = (
    "The columns to the right of each map are a suggestion table. Azimuth and tilt are used when a sector is within about 2.5 km, and downtilt is limited to 2°. A larger downtilt becomes a 4th L900 sector on a site within 1 km. A 4th sector also replaces a new site when a host inside 3 km can aim at the bad spot. A new 3-sector site is kept only when the nearest site is farther than that. A blank with no plot inside the circle is counted with that bad spot.",
    "The space to the right of each map is that suggestion table. Site, Population and Final solution are filled for every bad spot in the table below. A blank with no plot inside the circle is counted with that bad spot.",
)
_ADVICE_NOTE_NEW = (
    "The columns to the right of each map are Serving Cells details, Bad Spot Details, Root Cause Analysis, and Suggestions. The solution comes from the nearest site that can be tilted or turned. A 4th sector is used only when no nearby sector can cover the spot, and it is hosted on the nearest site inside 3 km. An overshooter is downtilted by 1° only. A blank with no plot inside the circle is counted with that poor segment.",
    "The space to the right of each map is that description. Site, Population and Final solution are filled for every bad spot in the table below. A blank with no plot inside the circle is counted with that bad spot.",
)
_DROP_BAD_SPOT_SHEETS = (
    "Bad Spot RSRQ",
    "Bad Spot SINR",
    "Bad Spot RSRQ_Active",
    "Bad Spot SINR_Active",
)


def _xml_text(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "&#10;")
    )


def _advice_sheet_rows(header: int, plan: dict) -> tuple[dict[int, str], list[str]]:
    """Four description blocks beside one bad-spot map.

    The block stays inside the rows reserved for this spot, so the next map
    and its movable circle are left where they are. Parameter change uses
    three colour groups (identity / Existing / New Plan) plus a Solutions column.
    """
    title = header + 2
    sections = plan.get("sections") or {}
    blocks = (
        ("Serving Cells details", sections.get("serving") or plan.get("serving") or ""),
        ("Bad Spot Details", sections.get("geography") or ""),
        ("Root Cause Analysis", sections.get("rca") or plan.get("finding") or ""),
        ("Suggestions", sections.get("suggestions") or plan.get("final") or ""),
    )
    # Compact spans so the block fits when serial maps sit ~31–40 rows apart
    # (fresh Active Session-ID rebuild packs tighter than the old 41-row stride).
    spans = (5, 3, 3, 4)
    changes = plan.get("changes") or []
    # Style indices from _add_advice_styles: identity / Existing / New Plan / Solutions.
    style_id, style_exist, style_new, style_sol = _ADVICE_COLOR_STYLES
    plan_solution = _SOLUTION_NAME.get(str(plan.get("kind") or ""), str(plan.get("badge") or plan.get("kind") or ""))

    def cell(ref: str, style: int, text: str | None = None) -> str:
        if text is None:
            return f'<c r="{ref}" s="{style}"/>'
        return (
            f'<c r="{ref}" s="{style}" t="inlineStr"><is>'
            f'<t xml:space="preserve">{_xml_text(text)}</t></is></c>'
        )

    def styled_row(row: int, cells: list[str]) -> str:
        return f'<row r="{row}">{"".join(cells)}</row>'

    rows = {
        title: styled_row(title, [cell(f"I{title}", 32, "Bad spot description")] + [
            cell(f"{get_column_letter(col)}{title}", 32) for col in range(10, 17)
        ]),
    }
    merges = [f"I{title}:P{title}"]
    row = title + 1
    for (label, text), span in zip(blocks, spans):
        rows[row] = styled_row(row, [
            cell(f"I{row}", 36, label),
            cell(f"J{row}", 37, text),
        ])
        merges.append(f"I{row}:I{row + span}")
        merges.append(f"J{row}:P{row + span}")
        row += span + 1
    # Parameter table sits after the description; keep clear of the next title.
    table_at = header + 22
    rows[table_at] = styled_row(table_at, [
        cell(f"I{table_at}", style_id, "Parameter change"),
        cell(f"J{table_at}", style_id),
        cell(f"K{table_at}", style_id),
        cell(f"L{table_at}", style_exist, "Existing"),
        cell(f"M{table_at}", style_exist),
        cell(f"N{table_at}", style_exist),
        cell(f"O{table_at}", style_exist),
        cell(f"P{table_at}", style_new, "New Plan"),
        cell(f"Q{table_at}", style_new),
        cell(f"R{table_at}", style_new),
        cell(f"S{table_at}", style_new),
        cell(f"T{table_at}", style_sol, "Solutions"),
    ])
    merges.append(f"I{table_at}:K{table_at}")
    merges.append(f"L{table_at}:O{table_at}")
    merges.append(f"P{table_at}:S{table_at}")
    labels = (
        ("Site", style_id), ("Cell", style_id), ("Sector", style_id),
        ("Height", style_exist), ("Azimuth", style_exist), ("ET", style_exist), ("MT", style_exist),
        ("Height", style_new), ("Azimuth", style_new), ("ET", style_new), ("MT", style_new),
        ("Solutions", style_sol),
    )
    head = table_at + 1
    rows[head] = styled_row(head, [
        cell(f"{get_column_letter(9 + index)}{head}", style, text)
        for index, (text, style) in enumerate(labels)
    ])
    shown = changes[:5]
    if not shown:
        note = head + 1
        rows[note] = styled_row(note, [
            cell(f"I{note}", 37, "No azimuth or tilt change."),
            cell(f"T{note}", 37, plan_solution),
        ])
        merges.append(f"I{note}:S{note}")
        return rows, merges
    for offset, item in enumerate(shown):
        data = head + 1 + offset
        solution = str(item.get("action") or plan_solution)
        values = (
            (item.get("site") or "", style_id),
            (item.get("cell") or "", style_id),
            (item.get("sector") or "", style_id),
            (_sheet_number(item.get("height")), style_exist),
            (_sheet_number(item.get("azimuth")), style_exist),
            (_sheet_number(item.get("et")), style_exist),
            (_sheet_number(item.get("mt")), style_exist),
            (_sheet_number(item.get("p_height")), style_new),
            (_sheet_number(item.get("p_azimuth")), style_new),
            (_sheet_number(item.get("p_et")), style_new),
            (_sheet_number(item.get("p_mt")), style_new),
            (solution, style_sol),
        )
        rows[data] = styled_row(data, [
            cell(f"{get_column_letter(9 + index)}{data}", style, text)
            for index, (text, style) in enumerate(values)
        ])
    return rows, merges


def _sheet_number(value) -> str:
    """Blank when the dump has no value. A new site leaves Existing empty."""
    if value is None or value == "":
        return ""
    number = float(value)
    if abs(number - round(number)) < 0.05:
        return str(int(round(number)))
    return f"{number:.1f}"


def _drop_stray_parameter_tables(xml: str, headers: list[tuple[int, int]]) -> str:
    """Keep one Parameter change table per Active spot; drop leftover copies.

    Older grafts left a second table at header+33. On a tight gap that leftover
    lands on the next spot's header+1 and survives the normal strip window.
    Match the I-column title cell only (not body text that mentions the words).
    Within each Active spot range keep the last title and drop earlier copies
    plus their label/data rows. Scanner tables below the Circle index stay.
    """
    circle = re.search(
        r'<c r="A(\d+)"[^>]*>\s*<is><t(?:\s[^>]*)?>Circle 1</t>',
        xml,
    )
    limit = int(circle.group(1)) if circle else 10**9
    pc_rows = sorted(
        int(match.group(1))
        for match in re.finditer(
            r'<c r="I(\d+)"[^>]*>\s*<is><t(?:\s[^>]*)?>Parameter change</t>',
            xml,
        )
        if int(match.group(1)) < limit
    )
    drop: set[int] = set()
    for index, (header, _number) in enumerate(headers):
        next_header = headers[index + 1][0] if index + 1 < len(headers) else limit
        # Skip the Bad Spot title row itself; only look at description/table rows.
        here = [row for row in pc_rows if header < row < next_header]
        if len(here) <= 1:
            continue
        for row in here[:-1]:
            drop.add(row)
            drop.update(range(row + 1, min(row + 8, next_header, limit)))

    if not drop:
        return xml

    def keep_row(match: re.Match) -> str:
        number = int(re.search(r'\br="(\d+)"', match.group(0)).group(1))
        return "" if number in drop else match.group(0)

    xml = re.sub(r"<row\b.*?</row>", keep_row, xml, flags=re.S)

    def keep_merge(match: re.Match) -> str:
        rows = [int(value) for value in re.findall(r"\d+", match.group(0))]
        return "" if any(row in drop for row in rows) else match.group(0)

    xml = re.sub(r"<mergeCell\b[^>]*/>", keep_merge, xml)
    count = len(re.findall(r"<mergeCell\b", xml))
    xml = re.sub(r'<mergeCells count="\d+"', f'<mergeCells count="{count}"', xml, count=1)
    return xml


def _strip_advice_rows(xml: str, headers: list[tuple[int, int]]) -> str:
    """Remove a previous suggestion block so the new table can take its rows."""
    # Clear every row from the description title through the row before the next
    # Bad Spot header. That removes both the coloured Parameter change table and
    # the leftover second copy older grafts left at header+33. Cap the last spot
    # at +40 so the Circle index table below the maps is left alone.
    drop: set[int] = set()
    for index, (header, _number) in enumerate(headers):
        next_header = headers[index + 1][0] if index + 1 < len(headers) else header + 40
        drop.update(range(header + 2, next_header))

    def keep_row(match: re.Match) -> str:
        number = int(re.search(r'\br="(\d+)"', match.group(0)).group(1))
        return "" if number in drop else match.group(0)

    xml = re.sub(r"<row\b.*?</row>", keep_row, xml, flags=re.S)

    def keep_merge(match: re.Match) -> str:
        rows = [int(value) for value in re.findall(r"\d+", match.group(0))]
        return "" if any(row in drop for row in rows) else match.group(0)

    xml = re.sub(r"<mergeCell\b[^>]*/>", keep_merge, xml)
    count = len(re.findall(r"<mergeCell\b", xml))
    xml = re.sub(r'<mergeCells count="\d+"', f'<mergeCells count="{count}"', xml, count=1)
    return xml


def _insert_sheet_rows(xml: str, rows: dict[int, str], merges: list[str]) -> str:
    match = re.search(r"(<sheetData>)(.*?)(</sheetData>)", xml, flags=re.S)
    if match is None:
        raise SystemExit("Worksheet has no sheetData")
    existing = re.findall(r"<row\b.*?</row>", match.group(2), flags=re.S)
    by_row: dict[int, str] = {}
    for row in existing:
        number = int(re.search(r'\br="(\d+)"', row).group(1))
        by_row[number] = row
    for number, row in rows.items():
        if number in by_row:
            raise SystemExit(f"Row {number} already exists; the suggestions table would overwrite it")
        by_row[number] = row
    body = "".join(by_row[number] for number in sorted(by_row))
    xml = xml[: match.start(2)] + body + xml[match.end(2) :]
    merge = re.search(r'<mergeCells count="(\d+)">', xml)
    if merge is None:
        raise SystemExit("Worksheet has no mergeCells")
    count = int(merge.group(1)) + len(merges)
    extra = "".join(f'<mergeCell ref="{ref}"/>' for ref in merges)
    xml = xml.replace(merge.group(0), f'<mergeCells count="{count}">', 1)
    xml = xml.replace("</mergeCells>", extra + "</mergeCells>", 1)
    return xml


# Style indices for Parameter change colour groups (updated by _add_advice_styles).
_ADVICE_COLOR_STYLES = (38, 39, 40, 41)


def _add_advice_styles(styles: str) -> str:
    """Ensure Parameter-change colour fills/xfs exist; works on fresh and legacy books."""
    global _ADVICE_COLOR_STYLES

    fill_match = re.search(r'<fills count="(\d+)">', styles)
    if fill_match is None:
        raise SystemExit("Workbook fills were not found")
    fill_count = int(fill_match.group(1))
    if "FFD6EAF8" not in styles:
        styles = styles.replace(f'<fills count="{fill_count}">', f'<fills count="{fill_count + 4}">', 1)
        styles = styles.replace(
            "</fills>",
            '<fill><patternFill patternType="solid"><fgColor rgb="FFD6EAF8"/><bgColor indexed="64"/></patternFill></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FFD5F5E3"/><bgColor indexed="64"/></patternFill></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FFFDEBD0"/><bgColor indexed="64"/></patternFill></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FFE8DAEF"/><bgColor indexed="64"/></patternFill></fill>'
            "</fills>",
            1,
        )
        fill_count += 4
    id_fill, exist_fill, new_fill, sol_fill = fill_count - 4, fill_count - 3, fill_count - 2, fill_count - 1

    xf_match = re.search(r'<cellXfs count="(\d+)">', styles)
    if xf_match is None:
        raise SystemExit("Workbook cellXfs were not found")
    xf_count = int(xf_match.group(1))

    # Already have the four coloured xfs appended on a prior pass.
    if f'fillId="{id_fill}"' in styles and f'fillId="{sol_fill}"' in styles and xf_count >= 42:
        _ADVICE_COLOR_STYLES = (xf_count - 4, xf_count - 3, xf_count - 2, xf_count - 1)
        return styles

    font_id = "8" if re.search(r'<fonts count="(\d+)">', styles) and int(re.search(r'<fonts count="(\d+)">', styles).group(1)) > 8 else "0"
    colored = (
        f'<xf numFmtId="0" fontId="{font_id}" fillId="{id_fill}" borderId="1" applyFill="1" applyAlignment="1" xfId="0">'
        '<alignment horizontal="center" vertical="center" wrapText="1"/></xf>'
        f'<xf numFmtId="0" fontId="{font_id}" fillId="{exist_fill}" borderId="1" applyFill="1" applyAlignment="1" xfId="0">'
        '<alignment horizontal="center" vertical="center" wrapText="1"/></xf>'
        f'<xf numFmtId="0" fontId="{font_id}" fillId="{new_fill}" borderId="1" applyFill="1" applyAlignment="1" xfId="0">'
        '<alignment horizontal="center" vertical="center" wrapText="1"/></xf>'
        f'<xf numFmtId="0" fontId="{font_id}" fillId="{sol_fill}" borderId="1" applyFill="1" applyAlignment="1" xfId="0">'
        '<alignment horizontal="center" vertical="center" wrapText="1"/></xf>'
    )
    styles = styles.replace(f'<cellXfs count="{xf_count}">', f'<cellXfs count="{xf_count + 4}">', 1)
    styles = styles.replace("</cellXfs>", colored + "</cellXfs>", 1)
    _ADVICE_COLOR_STYLES = (xf_count, xf_count + 1, xf_count + 2, xf_count + 3)
    return styles


def _inline_cell(ref: str, style: int, text: str) -> str:
    return (
        f'<c r="{ref}" s="{style}" t="inlineStr"><is>'
        f'<t xml:space="preserve">{_xml_text(text)}</t></is></c>'
    )


def _add_solution_columns(xml: str, plans: list[dict]) -> str:
    """Add Site, Population and Final solution to the right of the bad-spot table."""
    header = re.search(
        r'<row r="(\d+)"[^>]*>(?:(?!</row>).)*<t>Top Cell Id</t>(?:(?!</row>).)*</row>',
        xml,
        flags=re.S,
    )
    if header is None:
        raise SystemExit("Bad-spot table header was not found")
    header_row = header.group(1)
    if "Final solution" not in header.group(0):
        extra = (
            _inline_cell(f"O{header_row}", 7, "Site")
            + _inline_cell(f"P{header_row}", 7, "Population")
            + _inline_cell(f"Q{header_row}", 7, "Final solution")
        )
        xml = xml.replace(header.group(0), header.group(0).replace("</row>", extra + "</row>"), 1)
    found = []
    for match in re.finditer(r'<row r="(\d+)"([^>]*)>(.*?)</row>', xml, flags=re.S):
        row_n = match.group(1)
        if re.search(rf'<c r="A{row_n}"[^>]*>\s*<is><t>Circle \d+</t>', match.group(0)):
            found.append(match)
    if len(found) != len(plans):
        raise SystemExit(f"Bad-spot table has {len(found)} rows and {len(plans)} solutions")
    pieces = []
    last = 0
    for match, plan in zip(found, plans):
        row_n = match.group(1)
        attrs = match.group(2)
        body = match.group(3)
        lines = str(plan.get("final") or "").count("\n") + 1
        height = max(52, min(16 * lines + 8, 120))
        if re.search(r'\bht="', attrs):
            attrs = re.sub(r'\bht="[\d.]+"', f'ht="{height}"', attrs)
        else:
            attrs += f' ht="{height}" customHeight="1"'
        pieces.append(xml[last:match.start()])
        updates = (
            (f"O{row_n}", 20, str(plan.get("site", ""))),
            (f"P{row_n}", 20, str(plan.get("population", ""))),
            (f"Q{row_n}", 37, str(plan.get("final", ""))),
        )
        if f'r="Q{row_n}"' not in body:
            if not re.search(r'\bht="', attrs):
                attrs += ' ht="52" customHeight="1"'
            body += "".join(_inline_cell(ref, style, text) for ref, style, text in updates)
        else:
            for ref, style, text in updates:
                body = re.sub(
                    rf'<c r="{ref}"[^>]*>.*?</c>',
                    _inline_cell(ref, style, text),
                    body,
                    count=1,
                    flags=re.S,
                )
        pieces.append(f'<row r="{row_n}"{attrs}>{body}</row>')
        last = match.end()
    pieces.append(xml[last:])
    xml = "".join(pieces)
    xml = re.sub(
        r'<col width="13" customWidth="1" min="15" max="15" />',
        '<col width="18" customWidth="1" min="15" max="15" />',
        xml,
        count=1,
    )
    xml = re.sub(
        r'<col width="13" customWidth="1" min="16" max="16" />',
        '<col width="16" customWidth="1" min="16" max="16" />',
        xml,
        count=1,
    )
    if 'min="17"' not in xml:
        xml = xml.replace("</cols>", '<col width="64" customWidth="1" min="17" max="17" /></cols>', 1)
    xml = re.sub(r'(<dimension ref="A1:)[A-Z]+(\d+")', r"\1Q\2", xml, count=1)
    marker = "Site, Population and Final solution on the right are filled for every bad spot in this table."
    if marker not in xml and "Map numbers are omitted." in xml:
        xml = xml.replace("Map numbers are omitted.", "Map numbers are omitted. " + marker, 1)
    return xml


def _shift_rows_down(xml: str, start: int, count: int) -> str:
    """Move every row at or below start down by count. Drawings are left as they are."""
    def shift_r(match: re.Match) -> str:
        row = int(match.group(2))
        if row >= start:
            row += count
        return f'r="{match.group(1)}{row}"'

    def shift_ref(match: re.Match) -> str:
        r1 = int(match.group(2))
        r2 = int(match.group(4))
        if r1 >= start:
            r1 += count
        if r2 >= start:
            r2 += count
        return f'ref="{match.group(1)}{r1}:{match.group(3)}{r2}"'

    xml = re.sub(r'\br="([A-Z]*)(\d+)"', shift_r, xml)
    return re.sub(r'ref="([A-Z]+)(\d+):([A-Z]+)(\d+)"', shift_ref, xml)


def _replace_summary_counts(xml: str, counts: dict[str, int], total: int) -> str:
    """Refresh the four count cells when the summary table is already on the sheet."""
    values = {
        "Tilt and azimuth": f"{counts['tune']:,}",
        "4th sector, L900": f"{counts['fourth']:,}",
        "New 3-sector site": f"{counts['new']:,}",
        "All bad spots": f"{total:,}",
    }

    def repl_row(match: re.Match) -> str:
        row = match.group(0)
        for label, value in values.items():
            if f">{label}<" not in row:
                continue
            return re.sub(
                r'(<c r="B\d+"[^>]*>.*?<t[^>]*>)([^<]*)(</t>)',
                lambda found: found.group(1) + value + found.group(3),
                row,
                count=1,
                flags=re.S,
            )
        return row

    return re.sub(r"<row r=\"\d+\"[^>]*>(?:(?!</row>).)*</row>", repl_row, xml)


def _drop_on_sheet_summary(xml: str) -> str:
    """Take the count table off the bad-spot sheet. The Cover sheet holds it."""
    found = re.search(
        r'<row r="(\d+)"[^>]*>(?:(?!</row>).)*Summary of proposed solutions',
        xml,
        flags=re.S,
    )
    if found is None:
        return xml
    start = int(found.group(1))
    ident = re.search(
        r'<row r="(\d+)"[^>]*>(?:(?!</row>).)*Identified ',
        xml,
        flags=re.S,
    )
    end = int(ident.group(1)) - 1 if ident is not None else start + 7
    span = end - start + 1

    def keep_row(match: re.Match) -> str:
        row = int(match.group(1))
        return "" if start <= row <= end else match.group(0)

    def keep_merge(match: re.Match) -> str:
        rows = [int(number) for number in re.findall(r"\d+", match.group(1))]
        return "" if rows and any(start <= row <= end for row in rows) else match.group(0)

    xml = re.sub(r'<row r="(\d+)"[^>]*>.*?</row>', keep_row, xml, flags=re.S)
    xml = re.sub(r'<mergeCell ref="([^"]+)" />', keep_merge, xml)
    xml = _shift_rows_down(xml, end + 1, -span)
    count = len(re.findall(r"<mergeCell ", xml))
    return re.sub(r'<mergeCells count="\d+">', f'<mergeCells count="{count}">', xml, count=1)


def _insert_solution_summary(xml: str, plans: list[dict]) -> str:
    """Put the solution counts between the last map and the identified-spots table."""
    counts = {"tune": 0, "fourth": 0, "new": 0}
    for plan in plans:
        kind = str(plan.get("kind") or "")
        if kind in counts:
            counts[kind] += 1
    if "Summary of proposed solutions" in xml:
        return _replace_summary_counts(xml, counts, len(plans))
    found = re.search(
        r'<row r="(\d+)"[^>]*>(?:(?!</row>).)*Identified [^<]*bad spots(?:(?!</row>).)*</row>',
        xml,
        flags=re.S,
    )
    if found is None:
        raise SystemExit("Identified bad-spot title was not found")
    start = int(found.group(1))
    xml = _shift_rows_down(xml, start, 8)
    lines = [
        (start, "Summary of proposed solutions", None, 6),
        (start + 2, "Solution", "Count", 7),
        (start + 3, "Tilt and azimuth", f"{counts['tune']:,}", 20),
        (start + 4, "4th sector, L900", f"{counts['fourth']:,}", 20),
        (start + 5, "New 3-sector site", f"{counts['new']:,}", 20),
        (start + 6, "All bad spots", f"{len(plans):,}", 7),
    ]
    rows = {}
    for row, left, right, style in lines:
        cells = [_inline_cell(f"A{row}", style, left)]
        if right is not None:
            cells.append(_inline_cell(f"B{row}", style, right))
        rows[row] = f'<row r="{row}" ht="20" customHeight="1">{"".join(cells)}</row>'
    return _insert_sheet_rows(xml, rows, [])


def _drop_workbook_sheets(parts: dict[str, bytes], sheet_names: tuple[str, ...]) -> None:
    """Remove named sheets, their drawings, and pictures nothing else uses."""
    wb_xml = parts["xl/workbook.xml"].decode("utf-8")
    rels_xml = parts["xl/_rels/workbook.xml.rels"].decode("utf-8")
    worksheets = []
    for name in sheet_names:
        match = re.search(
            rf'<sheet\b[^>]*\bname="{re.escape(name)}"[^>]*\br:id="([^"]+)"[^>]*/>',
            wb_xml,
        )
        if match is None:
            continue
        rid = match.group(1)
        wb_xml = wb_xml.replace(match.group(0), "")
        rel = re.search(rf'<Relationship\b[^>]*Id="{rid}"[^>]*/>', rels_xml)
        if rel is None:
            raise SystemExit(f"Workbook relationship {rid} for {name} was not found")
        target = re.search(r'Target="([^"]+)"', rel.group(0)).group(1).lstrip("/")
        rels_xml = rels_xml.replace(rel.group(0), "")
        worksheets.append(target)
    parts["xl/workbook.xml"] = wb_xml.encode("utf-8")
    parts["xl/_rels/workbook.xml.rels"] = rels_xml.encode("utf-8")
    if not worksheets:
        return
    drop = set(worksheets)
    for sheet in worksheets:
        rels_name = sheet.replace("worksheets/", "worksheets/_rels/") + ".rels"
        rels = parts.get(rels_name, b"").decode("utf-8")
        for target in re.findall(r'Target="([^"]+)"', rels):
            path = target.lstrip("/")
            if path.startswith("xl/"):
                drop.add(path)
                drawing_rels = path.replace("drawings/", "drawings/_rels/") + ".rels"
                drawing = parts.get(drawing_rels, b"").decode("utf-8")
                for media in re.findall(r'Target="([^"]+)"', drawing):
                    drop.add(media.lstrip("/"))
                drop.add(drawing_rels)
        drop.add(rels_name)
    kept_text = []
    for name, body in parts.items():
        if name in drop or not name.endswith(".rels"):
            continue
        kept_text.append(body.decode("utf-8"))
    still_used = "\n".join(kept_text)
    for path in list(drop):
        if path.startswith("xl/media/") and path in still_used:
            drop.remove(path)
    content = parts["[Content_Types].xml"].decode("utf-8")
    for path in drop:
        content = re.sub(rf'<Override PartName="/{re.escape(path)}"[^>]*/>', "", content)
        parts.pop(path, None)
    parts["[Content_Types].xml"] = content.encode("utf-8")


_COVER_SUMMARY_ROW = 110
_EP_SHEET = "xl/worksheets/sheet15.xml"
_EP_RID = "rId17"
_SOLUTION_NAME = {
    "tune": "Tilt and azimuth",
    "fourth": "4th sector, L900",
    "new": "New 3-sector site",
    "ep": "On site EP Check",
}


def _drop_cover_summary(xml: str) -> str:
    """Remove a previous BAD Spot Summary so a second advise does not stack it."""
    if "BAD Spot Summary" not in xml and "Executive Summary" not in xml:
        return xml

    def keep_row(match: re.Match) -> str:
        return "" if int(match.group(1)) >= _COVER_SUMMARY_ROW else match.group(0)

    def keep_merge(match: re.Match) -> str:
        rows = [int(number) for number in re.findall(r"\d+", match.group(1))]
        return "" if rows and max(rows) >= _COVER_SUMMARY_ROW else match.group(0)

    xml = re.sub(r'<row r="(\d+)"[^>]*>.*?</row>', keep_row, xml, flags=re.S)
    xml = re.sub(r'<mergeCell ref="([^"]+)"\s*/>', keep_merge, xml)
    count = len(re.findall(r"<mergeCell ", xml))
    return re.sub(r'<mergeCells count="\d+">', f'<mergeCells count="{count}">', xml, count=1)


def _graft_cover_summary(xml: str, idle_plans: list[dict], active_plans: list[dict]) -> str:
    """Executive summary for bad spots — counts and narrative, no per-spot list."""
    xml = _drop_cover_summary(xml)
    rows: list[str] = []
    merges: list[str] = []
    row = _COVER_SUMMARY_ROW

    def counts_of(plans: list[dict]) -> dict[str, int]:
        counts = {"tune": 0, "fourth": 0, "new": 0, "ep": 0}
        for plan in plans:
            kind = str(plan.get("kind") or "")
            if kind in counts:
                counts[kind] += 1
        return counts

    idle_counts = counts_of(idle_plans)
    active_counts = counts_of(active_plans)
    bar = [_inline_cell(f"A{row}", 5, "Executive Summary — Bad Spots")]
    for col in range(2, 21):
        bar.append(f'<c r="{get_column_letter(col)}{row}" s="5" t="n" />')
    rows.append(f'<row r="{row}" ht="22" customHeight="1">{"".join(bar)}</row>')
    merges.append(f"A{row}:T{row}")
    row += 2

    exec_text = (
        f"Active Mode (UE) first: {len(active_plans)} bad spots on the Robi M-PCell track "
        f"(tilt/azimuth {active_counts['tune']}, 4th sector {active_counts['fourth']}, "
        f"new site {active_counts['new']}, EP check {active_counts['ep']}). "
        f"Scanner (Idle) second: {len(idle_plans)} bad spots "
        f"(tilt/azimuth {idle_counts['tune']}, 4th sector {idle_counts['fourth']}, "
        f"new site {idle_counts['new']}, EP check {idle_counts['ep']}). "
        "Scanner coverage does not reflect actual UE coverage; Active Mode solutions are the "
        "primary action list. Scanner solutions stay in the Scanner Bad Spot section only. "
        "Each Active spot shows an Idle RSRP comparison map so the difference is visible. "
        "Detail maps and parameter tables are on Bad Spot RSRP_Active."
    )
    rows.append(
        f'<row r="{row}" ht="72" customHeight="1">'
        f'{_inline_cell(f"A{row}", 37, exec_text)}</row>'
    )
    merges.append(f"A{row}:T{row}")
    row += 2
    rows.append(
        f'<row r="{row}" ht="18" customHeight="1">'
        f'{_inline_cell(f"A{row}", 7, "Solution")}'
        f'{_inline_cell(f"B{row}", 7, "Active")}'
        f'{_inline_cell(f"C{row}", 7, "Scanner")}</row>'
    )
    row += 1
    for label, key in (
        ("Tilt and azimuth", "tune"),
        ("4th sector, L900", "fourth"),
        ("New 3-sector site", "new"),
        ("On site EP Check", "ep"),
        ("All bad spots", None),
    ):
        idle_value = str(len(idle_plans) if key is None else idle_counts[key])
        active_value = str(len(active_plans) if key is None else active_counts[key])
        style = 7 if key is None else 20
        rows.append(
            f'<row r="{row}" ht="18" customHeight="1">'
            f'{_inline_cell(f"A{row}", style, label)}'
            f'{_inline_cell(f"B{row}", style, active_value)}'
            f'{_inline_cell(f"C{row}", style, idle_value)}</row>'
        )
        row += 1
    last = row - 1
    xml = xml.replace("</sheetData>", "".join(rows) + "</sheetData>", 1)
    existing = set(re.findall(r'<mergeCell ref="([^"]+)"', xml))
    fresh = [ref for ref in merges if ref not in existing]
    if fresh:
        xml = re.sub(
            r'(<mergeCells count=")(\d+)(">)',
            lambda match: match.group(1) + str(int(match.group(2)) + len(fresh)) + match.group(3),
            xml,
            count=1,
        )
        xml = xml.replace("</mergeCells>", "".join(f'<mergeCell ref="{ref}"/>' for ref in fresh) + "</mergeCells>", 1)
    xml = re.sub(r'<dimension ref="A1:[A-Z]+\d+"', f'<dimension ref="A1:T{last}"', xml, count=1)
    xml = _place_cover_summary_beside_route(xml, idle_plans, active_plans)
    return xml


def _place_cover_summary_beside_route(xml: str, idle_plans: list[dict], active_plans: list[dict]) -> str:
    """Put the Idle and Active counts to the right of the DT route."""
    counts = {"tune": 0, "fourth": 0, "new": 0, "ep": 0}
    idle_counts = dict(counts)
    active_counts = dict(counts)
    for plan in idle_plans:
        kind = str(plan.get("kind") or "")
        if kind in idle_counts:
            idle_counts[kind] += 1
    for plan in active_plans:
        kind = str(plan.get("kind") or "")
        if kind in active_counts:
            active_counts[kind] += 1
    xml = xml.replace(
        '<col width="14" customWidth="1" min="16" max="16" />',
        '<col width="22" customWidth="1" min="16" max="16" />',
        1,
    )

    def write(row: int, cells: dict[str, str]) -> None:
        nonlocal xml
        match = re.search(rf'(<row r="{row}"[^>]*>)(.*?)(</row>)', xml, flags=re.S)
        if match is None:
            raise SystemExit(f"Cover row {row} was not found for the summary")
        body = match.group(2)
        for col in cells:
            body = re.sub(
                rf'<c r="{col}{row}"[^>]*(?:/>|>.*?</c>)',
                "",
                body,
                count=1,
                flags=re.S,
            )
        body += "".join(cells[col] for col in ("P", "Q", "R", "S", "T") if col in cells)
        xml = xml[: match.start()] + match.group(1) + body + match.group(3) + xml[match.end() :]

    title = {col: f'<c r="{col}74" s="5" t="n" />' for col in "QRST"}
    title["P"] = _inline_cell("P74", 5, "Executive Summary — Bad Spots")
    write(74, title)
    write(76, {
        "P": _inline_cell("P76", 7, "Solution"),
        "Q": _inline_cell("Q76", 7, "Active"),
        "R": _inline_cell("R76", 7, "Scanner"),
    })
    data_rows = (
        (77, "Tilt and azimuth", idle_counts["tune"], active_counts["tune"], 20),
        (78, "4th sector, L900", idle_counts["fourth"], active_counts["fourth"], 20),
        (79, "New 3-sector site", idle_counts["new"], active_counts["new"], 20),
        (80, "On site EP Check", idle_counts["ep"], active_counts["ep"], 20),
        (81, "All bad spots", len(idle_plans), len(active_plans), 7),
    )
    for row, label, idle_n, active_n, style in data_rows:
        write(row, {
            "P": _inline_cell(f"P{row}", style, label),
            "Q": _inline_cell(f"Q{row}", style, str(active_n)),
            "R": _inline_cell(f"R{row}", style, str(idle_n)),
        })
    if 'ref="P74:T74"' not in xml:
        xml = re.sub(
            r'(<mergeCells count=")(\d+)(">)',
            lambda match: match.group(1) + str(int(match.group(2)) + 1) + match.group(3),
            xml,
            count=1,
        )
        xml = xml.replace("</mergeCells>", '<mergeCell ref="P74:T74"/></mergeCells>', 1)
    return xml


def _plan_sector_cell(plan: dict) -> tuple[str, str]:
    """Sector names and serving-cell names proposed for one bad spot."""
    sectors: list[str] = []
    cells: list[str] = []
    for action in plan.get("actions") or []:
        sector = str(action.get("sector") or "").strip()
        cell = str(action.get("cell") or "").strip()
        if sector and sector not in sectors:
            sectors.append(sector)
        if cell and cell not in cells:
            cells.append(cell)
    return ", ".join(sectors), ", ".join(cells)


def _ep_text(value: object) -> str:
    if value is None or value == "":
        return ""
    if isinstance(value, float):
        if abs(value - round(value)) < 0.05:
            return str(int(round(value)))
        return f"{value:.1f}"
    return str(value)


def _ep_rows(mode: str, plans: list[dict]) -> list[dict]:
    rows = []
    for index, plan in enumerate(plans, 1):
        for action in plan.get("actions") or []:
            item = dict(action)
            item["mode"] = mode
            item["spot"] = f"Bad spot {index}"
            rows.append(item)
    return rows


def _ep_sheet_xml(actions: list[dict]) -> bytes:
    """Sector and cell engineering-parameter tracker. Existing plan is blank for a new sector."""
    rest = "".join(f'<c r="{col}{{0}}" s="{{1}}" t="n" />' for col in "BCDEFGHIJKLMN")
    rows = [
        '<row r="1" ht="24" customHeight="1">'
        + _inline_cell("A1", 6, "EP Details")
        + rest.format(1, 6)
        + "</row>",
        '<row r="2" ht="32" customHeight="1">'
        + _inline_cell(
            "A2",
            16,
            "Engineering Parameter action tracker. One row is one sector or cell change for one bad spot. "
            "Existing Plan is blank when the sector is new. Height is metres. Azimuth, ET and MT are degrees.",
        )
        + rest.format(2, 16)
        + "</row>",
    ]
    top = {
        "A": "Site",
        "B": "Sector",
        "C": "Serving cell name",
        "D": "Existing Plan",
        "H": "Proposed Plan",
        "L": "Mode",
        "M": "Bad spot",
        "N": "Action",
    }
    sub = {
        "D": "Height",
        "E": "Azimuth",
        "F": "ET",
        "G": "MT",
        "H": "Height",
        "I": "Azimuth",
        "J": "ET",
        "K": "MT",
    }
    row3 = "".join(_inline_cell(f"{col}3", 7, top.get(col, "")) for col in "ABCDEFGHIJKLMN")
    row4 = "".join(
        _inline_cell(f"{col}4", 7, sub[col]) if col in sub else f'<c r="{col}4" s="7" t="n" />'
        for col in "ABCDEFGHIJKLMN"
    )
    rows.append(f'<row r="3" ht="20" customHeight="1">{row3}</row>')
    rows.append(f'<row r="4" ht="20" customHeight="1">{row4}</row>')
    fields = (
        "site", "sector", "cell",
        "height", "azimuth", "et", "mt",
        "p_height", "p_azimuth", "p_et", "p_mt",
        "mode", "spot", "action",
    )
    for offset, action in enumerate(actions):
        number = 5 + offset
        cells = []
        for col, field in zip("ABCDEFGHIJKLMN", fields):
            style = 20 if col in "ABCLMN" else 36
            if col == "C":
                style = 37
            cells.append(_inline_cell(f"{col}{number}", style, _ep_text(action.get(field))))
        rows.append(f'<row r="{number}" ht="22" customHeight="1">{"".join(cells)}</row>')
    last = 4 + max(len(actions), 1)
    merges = (
        "A1:N1", "A2:N2",
        "A3:A4", "B3:B4", "C3:C4",
        "D3:G3", "H3:K3",
        "L3:L4", "M3:M4", "N3:N4",
    )
    cols = (
        '<col width="28" customWidth="1" min="1" max="1" />'
        '<col width="16" customWidth="1" min="2" max="2" />'
        '<col width="28" customWidth="1" min="3" max="3" />'
        + "".join(
            f'<col width="12" customWidth="1" min="{index}" max="{index}" />'
            for index in range(4, 12)
        )
        + '<col width="12" customWidth="1" min="12" max="12" />'
        '<col width="16" customWidth="1" min="13" max="13" />'
        '<col width="22" customWidth="1" min="14" max="14" />'
    )
    xml = (
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<sheetPr><outlinePr summaryBelow="1" summaryRight="1" /><pageSetUpPr fitToPage="1" /></sheetPr>'
        f'<dimension ref="A1:N{last}" />'
        '<sheetViews><sheetView showGridLines="0" view="normal" zoomScale="100" workbookViewId="0">'
        '<selection activeCell="A1" sqref="A1" /></sheetView></sheetViews>'
        '<sheetFormatPr baseColWidth="8" defaultRowHeight="15" />'
        f"<cols>{cols}</cols>"
        f'<sheetData>{"".join(rows)}</sheetData>'
        f'<mergeCells count="{len(merges)}">'
        + "".join(f'<mergeCell ref="{ref}"/>' for ref in merges)
        + "</mergeCells>"
        '<printOptions gridLines="0" />'
        '<pageMargins left="0.5" right="0.5" top="0.6" bottom="0.6" header="0.3" footer="0.3" />'
        '<pageSetup orientation="landscape" paperSize="9" fitToHeight="0" fitToWidth="1" />'
        "</worksheet>"
    )
    return xml.encode("utf-8")


def _ensure_ep_sheet(parts: dict[str, bytes]) -> None:
    workbook = parts["xl/workbook.xml"].decode("utf-8")
    if 'name="EP Details"' not in workbook:
        # Fresh openpyxl sheets carry xmlns:r on each tag, not on <workbook>; bind
        # r: on the root so the inserted r:id is not an unbound prefix.
        workbook = _bind_root_prefixes(
            workbook,
            "workbook",
            {"r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"},
        )
        chart = re.search(r'<sheet\b[^>]*\bname="_ChartData"[^>]*/>', workbook)
        if chart is None:
            raise SystemExit("Could not find _ChartData sheet to insert EP Details before it")
        insert = (
            f'<sheet name="EP Details" sheetId="15" state="visible" r:id="{_EP_RID}"/>'
        )
        workbook = workbook[: chart.start()] + insert + workbook[chart.start() :]
        parts["xl/workbook.xml"] = workbook.encode("utf-8")
    rels = parts["xl/_rels/workbook.xml.rels"].decode("utf-8")
    if f'Id="{_EP_RID}"' not in rels:
        rels = rels.replace(
            "</Relationships>",
            '<Relationship Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            f'Target="/xl/worksheets/sheet15.xml" Id="{_EP_RID}" /></Relationships>',
            1,
        )
        parts["xl/_rels/workbook.xml.rels"] = rels.encode("utf-8")
    content = parts["[Content_Types].xml"].decode("utf-8")
    if "/xl/worksheets/sheet15.xml" not in content:
        content = content.replace(
            "</Types>",
            '<Override PartName="/xl/worksheets/sheet15.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>',
            1,
        )
        parts["[Content_Types].xml"] = content.encode("utf-8")


def _values_differ(old, new) -> bool:
    if old is None and new is None:
        return False
    if old is None or new is None:
        return True
    return abs(float(old) - float(new)) >= 0.5


def _parameter_changes(plan: dict) -> list[dict]:
    """Rows where azimuth or tilt changes. A new site has no existing values."""
    rows = []
    for row in plan.get("actions") or []:
        if row.get("p_azimuth") is None and row.get("p_et") is None and row.get("p_mt") is None:
            continue
        if not (
            _values_differ(row.get("azimuth"), row.get("p_azimuth"))
            or _values_differ(row.get("et"), row.get("p_et"))
            or _values_differ(row.get("mt"), row.get("p_mt"))
        ):
            continue
        rows.append({
            "site": row.get("site") or "",
            "cell": row.get("cell") or "",
            "sector": row.get("sector") or "",
            "height": row.get("height"),
            "azimuth": row.get("azimuth"),
            "et": row.get("et"),
            "mt": row.get("mt"),
            "p_height": row.get("p_height"),
            "p_azimuth": row.get("p_azimuth"),
            "p_et": row.get("p_et"),
            "p_mt": row.get("p_mt"),
            "action": row.get("action") or "",
        })
    return rows


def _map_caption(changes: list[dict], kind: str) -> tuple[str, str]:
    """Short header line and the badge on the bad-spot map."""
    def degree(value) -> str:
        return "" if value is None else f"{float(value):.0f}"

    new_site = [row for row in changes if "New 3-sector" in row.get("action", "")]
    fourth = [row for row in changes if "4th" in row.get("action", "")]
    used = set(id(row) for row in new_site + fourth)
    turns = [
        row for row in changes
        if id(row) not in used and row.get("azimuth") is not None and _values_differ(row.get("azimuth"), row.get("p_azimuth"))
    ]
    tilts = [row for row in changes if id(row) not in used and row not in turns]
    bits = []
    if new_site:
        azimuths = " / ".join(f"{float(row['p_azimuth']):.0f}°" for row in new_site if row.get("p_azimuth") is not None)
        bits.append(f"New 3-sector L900 ({azimuths})")
    for row in fourth:
        bits.append(f"{row.get('site')} 4th L900 ({degree(row.get('p_azimuth'))}°)")
    for row in turns:
        delta = (float(row["p_azimuth"]) - float(row["azimuth"]) + 180.0) % 360.0 - 180.0
        bit = f"Turn {row.get('sector')} to {float(row['p_azimuth']):.0f}° ({delta:+.0f}°)"
        if _values_differ(row.get("et"), row.get("p_et")):
            bit += f", E_tilt {degree(row.get('et'))}° to {degree(row.get('p_et'))}°"
        bits.append(bit)
    for row in tilts:
        who = row.get("cell") or row.get("sector")
        if _values_differ(row.get("et"), row.get("p_et")):
            bits.append(f"{who} E_tilt {degree(row.get('et'))}° to {degree(row.get('p_et'))}°")
        elif _values_differ(row.get("mt"), row.get("p_mt")):
            bits.append(f"{who} M_tilt {degree(row.get('mt'))}° to {degree(row.get('p_mt'))}°")
    proposed = " + ".join(bits) if bits else "No azimuth or tilt change"
    if new_site:
        badge = "New 3-Sector Site"
    elif fourth and turns:
        badge = "4th L900 + Azimuth Turn"
    elif fourth and tilts:
        badge = "4th L900 + Tilt"
    elif fourth:
        badge = "4th L900"
    elif turns and tilts:
        badge = "Azimuth + Tilt"
    elif turns:
        badge = "Azimuth"
    elif tilts:
        badge = "Tilt"
    elif kind == "ep":
        badge = "On site EP Check"
    else:
        badge = "Parameter change"
    return badge, proposed


def _write_bad_spot_descriptions(advice_for: dict[str, list[dict]]) -> Path:
    """Same four sections for the PPT and the web. The Excel sheet is grafted separately."""
    import json

    records = []
    for sheet, plans in advice_for.items():
        mode = "Active" if "Active" in sheet else "Idle"
        for index, plan in enumerate(plans, start=1):
            sections = plan.get("sections") or {}
            outline = plan.get("outline") or {}
            changes = _parameter_changes(plan)
            plan["changes"] = changes
            badge, proposed = _map_caption(changes, str(plan.get("kind") or ""))
            records.append({
                "mode": mode,
                "n": index,
                "kind": plan.get("kind"),
                "badge": badge,
                "proposed": proposed,
                "lat": outline.get("lat"),
                "lon": outline.get("lon"),
                "width_km": outline.get("width_km"),
                "height_km": outline.get("height_km"),
                "serving": sections.get("serving") or "",
                "geography": sections.get("geography") or "",
                "rca": sections.get("rca") or "",
                "suggestions": sections.get("suggestions") or plan.get("final") or "",
                "changes": changes,
            })
    dest = OUTPUT_DIR / "bad_spot_descriptions.json"
    dest.write_text(json.dumps(records, ensure_ascii=False))
    web_js = Path(__file__).resolve().parent / "web" / "bad_spot_descriptions.js"
    web_js.write_text("const BAD_SPOTS = " + json.dumps(records, ensure_ascii=False) + ";\n")
    print(f"Wrote {dest} and {web_js} ({len(records)} spots)", flush=True)
    return dest


def write_bad_spot_advice(
    src: Path | None = None,
    *,
    sheets: tuple[str, ...] | None = None,
) -> Path:
    """Graft the findings table onto the bad-spot sheets without rewriting the file.

    openpyxl save drops the movable circles, so the cells are inserted into the
    worksheet XML. Row heights stay at the default, and the drawings are copied
    through unchanged.

    sheets: when set, only those sheets are rewritten (e.g. Active only). Idle
    sheet gaps are 38–40 rows in the Neon package, too tight for a fresh 41-row
    parameter block, so Active-only refreshes leave Idle text as-is.
    """
    from merge_and_analyze import ACTIVE_MERGED, MERGED_CSV, load_active_merged, load_merged_csv

    src = src or REPORT_XLSX
    if not src.exists():
        raise SystemExit(f"Missing workbook: {src}")
    print("Loading drive logs", flush=True)
    idle = load_merged_csv() if MERGED_CSV.exists() else None
    active = load_active_merged() if ACTIVE_MERGED.exists() else None
    if idle is None or active is None:
        raise SystemExit("Merged drive logs are missing; a full report build is required.")
    active = select_active_report(active)
    remember_seen_sectors("Idle", idle)
    remember_seen_sectors("Active", active)
    idle_track = best_server(idle)
    active_track = best_carrier(active)
    tracks = {
        "Bad Spot RSRP": (idle_track, "RSRP"),
        "Bad Spot RSRP_Active": (active_track, "RSRP"),
    }
    write_sheets = set(sheets) if sheets is not None else set(tracks)
    unknown = write_sheets - set(tracks)
    if unknown:
        raise SystemExit(f"Unknown advice sheets: {sorted(unknown)}")
    advice_for: dict[str, list[dict]] = {}
    for sheet, (frame, kpi) in tracks.items():
        print(f"Advice for {sheet}", flush=True)
        spots = find_bad_spots(frame, kpi)
        locked = LOGIC_LOCK["counts"].get(sheet)
        cap = int(locked[0]) if locked else BAD_SPOT_TABLE_MAX
        if len(spots) > cap:
            spots = spots.head(cap)
        mode_name = "Active" if "Active" in sheet else "Idle"
        advice_for[sheet] = [
            bad_spot_advice(frame, kpi, spots.iloc[i], mode=mode_name) for i in range(len(spots))
        ]
        kinds: dict[str, int] = {}
        for plan in advice_for[sheet]:
            kinds[plan["kind"]] = kinds.get(plan["kind"], 0) + 1
        print(f"  {len(advice_for[sheet])} spots {kinds}", flush=True)
    _write_bad_spot_descriptions(advice_for)

    with zipfile.ZipFile(src) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}
    drawings_before = {
        name: parts[name] for name in names if name.startswith("xl/drawings/")
    }
    # Append colour styles first so _advice_sheet_rows picks the right xf indices.
    parts["xl/styles.xml"] = _add_advice_styles(parts["xl/styles.xml"].decode("utf-8")).encode("utf-8")
    sheet_xml = _worksheet_xml(parts)
    for sheet, pairs in advice_for.items():
        if sheet not in write_sheets:
            print(f"  skip rewriting {sheet} (leave existing advice text)", flush=True)
            continue
        xml = sheet_xml[sheet].decode("utf-8")
        headers = [
            (int(row), int(number))
            for row, number in re.findall(
                r'<c r="A(\d+)"[^>]*>\s*<is><t(?:\s[^>]*)?>Bad Spot (\d+)</t>',
                xml,
            )
        ]
        if len(headers) != len(pairs):
            raise SystemExit(f"{sheet}: {len(headers)} headers, {len(pairs)} advice rows")
        ordered = sorted(row for row, _number in headers)
        for earlier, later in zip(ordered, ordered[1:]):
            if later - earlier < 31:
                raise SystemExit(
                    f"{sheet}: bad spots at rows {earlier} and {later} are too close "
                    f"for the compact parameter table (gap {later - earlier}, need ≥ 31)"
                )
        map_plans = pairs
        rows: dict[int, str] = {}
        merges: list[str] = []
        xml = _strip_advice_rows(xml, headers)
        for (header, number), plan in zip(headers, map_plans):
            if number < 1:
                raise SystemExit(f"{sheet}: unexpected header {number}")
            added_rows, added_merges = _advice_sheet_rows(header, plan)
            rows.update(added_rows)
            merges.extend(added_merges)
        xml = _insert_sheet_rows(xml, rows, merges)
        xml = _drop_stray_parameter_tables(xml, headers)
        xml = _add_solution_columns(xml, pairs)
        xml = _drop_on_sheet_summary(xml)
        for old, new in zip(_ADVICE_NOTE_OLD, _ADVICE_NOTE_NEW):
            if old in xml:
                xml = xml.replace(old, new)
            # Fresh builds may omit the legacy note; per-spot advice rows are enough.
        written = xml.count(">Serving Cells details<")
        # Scanner section on the same sheet keeps its own Serving Cells blocks, so
        # the sheet total can exceed the Active header count.
        if written < len(headers):
            raise SystemExit(
                f"{sheet}: wrote Serving Cells details {written} times for {len(headers)} bad spots"
            )
        sheet_xml[sheet] = xml.encode("utf-8")
    # write the updated sheet bytes back onto their zip paths
    main = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    rel_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    wb = ET.fromstring(parts["xl/workbook.xml"])
    book_rels = ET.fromstring(parts["xl/_rels/workbook.xml.rels"])
    rid_target = {rel.attrib["Id"]: rel.attrib["Target"].lstrip("/") for rel in book_rels}
    cover_path = None
    for node in wb.find(f"{main}sheets"):
        name = node.attrib["name"]
        path = rid_target[node.attrib[f"{rel_ns}id"]]
        if name == "Cover":
            cover_path = path
        if name in sheet_xml and isinstance(sheet_xml[name], (bytes, bytearray)):
            parts[path] = sheet_xml[name]
    if cover_path is None:
        raise SystemExit("Cover sheet was not found")
    parts[cover_path] = _graft_cover_summary(
        parts[cover_path].decode("utf-8"),
        advice_for["Bad Spot RSRP"],
        advice_for["Bad Spot RSRP_Active"],
    ).encode("utf-8")
    parts[_EP_SHEET] = _ep_sheet_xml(
        _ep_rows("Active", advice_for["Bad Spot RSRP_Active"])
        + _ep_rows("Idle", advice_for["Bad Spot RSRP"])
    )
    _ensure_ep_sheet(parts)
    for name, body in drawings_before.items():
        if parts.get(name) != body:
            raise SystemExit(f"Drawing changed while adding advice: {name}")
    _put_active_on_the_left(parts)
    _drop_workbook_sheets(parts, _DROP_BAD_SPOT_SHEETS)
    tmp = src.with_suffix(".tmp.xlsx")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            if name in parts:
                zf.writestr(name, parts[name])
        for name, body in parts.items():
            if name not in names:
                zf.writestr(name, body)
    tmp.replace(VERSIONED_XLSX)
    if VERSIONED_XLSX.resolve() != REPORT_XLSX.resolve():
        shutil.copy2(VERSIONED_XLSX, REPORT_XLSX)
    print(f"Wrote {VERSIONED_XLSX}", flush=True)
    return VERSIONED_XLSX


def _put_active_on_the_left(parts: dict[str, bytes]) -> None:
    """Active Mode maps on the left of RSRP, RSRQ and SINR. Idle maps move to the right."""
    main = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    rel_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    wb = ET.fromstring(parts["xl/workbook.xml"])
    book_rels = ET.fromstring(parts["xl/_rels/workbook.xml.rels"])
    rid_target = {rel.attrib["Id"]: rel.attrib["Target"].lstrip("/") for rel in book_rels}
    drawings = _sheet_drawings(parts)
    for node in wb.find(f"{main}sheets"):
        name = node.attrib["name"]
        if name not in ("RSRP", "RSRQ", "SINR"):
            if name == "Cover":
                path = rid_target[node.attrib[f"{rel_ns}id"]]
                text = parts[path].decode("utf-8")
                text = text.replace(
                    "Cover — Idle dataset and plots on top. Active Mode dataset, histograms and the DT route are below.",
                    "Cover — Active Mode first, then Idle. The bad-spot summary lists Active, then Idle.",
                )
                text = text.replace(
                    "RSRP / RSRQ / SINR — Idle scanner on the left (combined all-band map with bad spots, then L900 / L1800 / L2100 / L2600). Active Mode Robi UE on the right, same layers. No site pies.",
                    "RSRP / RSRQ / SINR — Active Mode Robi UE on the left (combined all-band map with bad spots, then L900 / L1800 / L2100 / L2600). Idle scanner on the right, same layers. No site pies.",
                )
                parts[path] = text.encode("utf-8")
            continue
        path = rid_target[node.attrib[f"{rel_ns}id"]]
        xml = parts[path].decode("utf-8")
        if xml.find("coverage map — Active Mode") < xml.find("coverage map — IDLE Mode"):
            continue
        xml = xml.replace(
            f"{name} coverage map — IDLE Mode  |  Combined view  |  bad spots",
            f"{name} coverage map — MODEHOLD",
        )
        xml = xml.replace(
            f"{name} coverage map — Active Mode  |  {ACTIVE_OPERATOR}",
            f"{name} coverage map — IDLE Mode  |  Combined view  |  bad spots",
        )
        xml = xml.replace(
            f"{name} coverage map — MODEHOLD",
            f"{name} coverage map — Active Mode  |  {ACTIVE_OPERATOR}",
        )
        xml = xml.replace(f"{name} coverage map — IDLE Mode_", f"{name} coverage map — MODEHOLD_")
        xml = xml.replace(f"{name} coverage map — Active Mode_", f"{name} coverage map — IDLE Mode_")
        xml = xml.replace(f"{name} coverage map — MODEHOLD_", f"{name} coverage map — Active Mode_")
        xml = xml.replace("IDLE and Active coverage maps", "Active and Idle coverage maps")
        parts[path] = xml.encode("utf-8")
        drawing_name = drawings[name]
        drawing = parts[drawing_name].decode("utf-8")
        drawing = drawing.replace("<from><col>0</col>", "<from><col>TMP</col>")
        drawing = drawing.replace("<from><col>9</col>", "<from><col>0</col>")
        drawing = drawing.replace("<from><col>TMP</col>", "<from><col>9</col>")
        parts[drawing_name] = drawing.encode("utf-8")


def _map_content_start(image) -> int:
    """First satellite row, below the title band and any header already drawn."""
    width, height = image.size
    for y in range(min(height, 160)):
        photo = 0
        samples = 0
        for x in range(0, width, 6):
            red, green, blue = image.getpixel((x, y))
            samples += 1
            if red > 245 and green > 245 and blue > 245:
                continue
            if abs(red - green) < 24 and abs(green - blue) < 24:
                continue
            if abs(red - 14) < 16 and abs(green - 42) < 16 and abs(blue - 74) < 16:
                continue
            photo += 1
        if samples and photo > samples * 0.28:
            return y
    return 70


def frame_bad_spot_maps(only: set[str] | None = None) -> int:
    """Add the sample header and legend to every serial map without resizing it.

    The Excel circle is a fraction of this picture, so the pixel size stays put.
    The PPT reads the same file and paints the same circle.
    """
    import json
    from PIL import Image, ImageDraw, ImageFont

    records = {
        (item["mode"], int(item["n"])): item
        for item in json.loads((OUTPUT_DIR / "bad_spot_descriptions.json").read_text())
    }
    bold = ImageFont.truetype("/usr/share/fonts/truetype/macos/Inter-Bold.ttf", 22)
    regular = ImageFont.truetype("/usr/share/fonts/truetype/macos/Inter-Medium.ttf", 15)
    small = ImageFont.truetype("/usr/share/fonts/truetype/macos/Inter-Medium.ttf", 13)
    tiny = ImageFont.truetype("/usr/share/fonts/truetype/macos/Inter-Medium.ttf", 12)
    navy = (14, 42, 74)
    white = (255, 255, 255)
    gold = (232, 168, 56)
    framed = 0
    for path in sorted(PLOTS_DIR.glob("excel_bad_spots_rsrp_spot_*.png")):
        name = path.name
        if only is not None and name not in only:
            continue
        if name.startswith("excel_bad_spots_rsrp_spot_active_"):
            mode, number = "Active", int(name.rsplit("_", 1)[-1].split(".")[0])
        else:
            mode, number = "Idle", int(name.rsplit("_", 1)[-1].split(".")[0])
        record = records.get((mode, number))
        if record is None:
            continue
        image = Image.open(path).convert("RGB")
        draw = ImageDraw.Draw(image)
        start = _map_content_start(image)
        header_h = max(34, min(start, 78))
        draw.rectangle((0, 0, image.width, header_h), fill=navy)
        draw.rectangle((0, 0, 8, header_h), fill=gold)
        geography = record.get("geography") or ""
        poor = re.search(r"Poor segment [\d,]+ m", geography)
        blank = re.search(r"Blank inside the circle [\d,]+ m", geography)
        caption = poor.group(0) if poor else "Bad spot"
        if blank:
            caption += "  +  " + blank.group(0).replace("Blank inside the circle", "blank")
        title = f"{mode} Bad Spot {number}   ·   {caption}"
        proposed = str(record.get("proposed") or "")
        badge = str(record.get("badge") or "")
        if header_h >= 58:
            draw.text((18, 6), title, font=bold, fill=white)
            draw.text((18, 32), "Proposed: " + proposed, font=regular, fill=(214, 228, 240))
        else:
            draw.text((18, max(4, (header_h - 22) // 2)), title, font=small, fill=white)
        if badge:
            box = small.getbbox(badge)
            badge_w = (box[2] - box[0]) + 22
            badge_h = 24
            left = image.width - badge_w - 14
            top = max(6, (header_h - badge_h) // 2)
            draw.rounded_rectangle((left, top, left + badge_w, top + badge_h), radius=11, outline=gold, width=2)
            draw.text((left + 11, top + 3), badge, font=small, fill=white)
        footer_h = 30
        top = image.height - footer_h
        draw.rectangle((0, top, image.width, image.height), fill=navy)
        legend = [
            ((214, 48, 49), "Poor RSRP (< −120)"),
            ((244, 168, 168), "−120 to −115"),
            ((255, 255, 255), "Blank road"),
            ((255, 102, 0), "Bad-spot circle"),
            ((245, 196, 0), "Serving cell"),
            ((143, 216, 224), "Existing sector"),
            ((211, 84, 0), "Proposed 4th L900"),
            ((108, 52, 131), "New L900 site"),
            ((61, 126, 255), "Proposed azimuth"),
        ]
        x = 12
        for color, label in legend:
            draw.rectangle((x, top + 9, x + 14, top + 21), fill=color)
            draw.text((x + 18, top + 7), label, font=tiny, fill=white)
            x += 18 + tiny.getbbox(label)[2] + 14
            if x > image.width - 40:
                break
        image.save(path, format="PNG")
        framed += 1
    print(f"Framed {framed} bad-spot maps", flush=True)
    return framed


def swap_framed_maps(src: Path | None = None) -> Path:
    """Replace the serial-map pictures inside the workbook. Drawings stay put."""
    import io
    from PIL import Image

    src = src or VERSIONED_XLSX
    with zipfile.ZipFile(src) as zf:
        names = zf.namelist()
        parts = {name: zf.read(name) for name in names}
    replaced = 0
    drawings = _sheet_drawings(parts)
    for sheet, stem in (
        ("Bad Spot RSRP", "excel_bad_spots_rsrp_spot_"),
        ("Bad Spot RSRP_Active", "excel_bad_spots_rsrp_spot_active_"),
    ):
        if sheet not in drawings:
            print(f"  skip {sheet}: sheet not in workbook", flush=True)
            continue
        by_name = dict(_named_sheet_pictures(parts, sheet))
        serial = []
        index = 2
        while f"Image {index}" in by_name:
            serial.append(by_name[f"Image {index}"])
            index += 1
        pngs = sorted(
            path for path in PLOTS_DIR.glob(stem + "*.png")
            if path.name.startswith(stem) and path.stem[len(stem):].isdigit()
        )
        if len(serial) != len(pngs):
            raise SystemExit(f"{sheet}: {len(serial)} pictures, {len(pngs)} framed maps")
        if sheet == "Bad Spot RSRP_Active":
            scanner = []
            index = 1
            if "Scanner Image 1" not in by_name and "Scanner Image 2" in by_name:
                index = 2
            while f"Scanner Image {index}" in by_name:
                scanner.append(by_name[f"Scanner Image {index}"])
                index += 1
            idle_pngs = [
                PLOTS_DIR / f"excel_bad_spots_rsrp_spot_{number:02d}.png"
                for number in range(1, len(scanner) + 1)
            ]
            missing = [path.name for path in idle_pngs if not path.exists()]
            if missing:
                raise SystemExit(f"{sheet}: missing scanner maps {missing[:3]}")
            if len(scanner) != len(idle_pngs):
                raise SystemExit(f"{sheet}: {len(scanner)} scanner pictures, {len(idle_pngs)} idle maps")
            serial = serial + scanner
            pngs = pngs + idle_pngs
        for media, png in zip(serial, pngs):
            image = Image.open(png).convert("RGB")
            buf = io.BytesIO()
            image.save(buf, "JPEG", quality=70, optimize=True)
            parts[media] = buf.getvalue()
            replaced += 1
    tmp = src.with_suffix(".tmp.xlsx")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            zf.writestr(name, parts[name])
    tmp.replace(src)
    if src.resolve() != REPORT_XLSX.resolve():
        shutil.copy2(src, REPORT_XLSX)
    print(f"Swapped {replaced} framed maps into {src}", flush=True)
    return src


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "refresh-circles":
        raise SystemExit(
            "The bad-spot sheets are a vertical series of maps. Run this script with no arguments "
            "so the workbook is rebuilt."
        )
    if len(sys.argv) > 1 and sys.argv[1] == "refresh-cover":
        raise SystemExit(
            "Do not openpyxl-save this workbook. That rewrite drops the movable bad-spot circles. "
            "A full rebuild (no arguments) writes the Cover histograms and DT route with every sheet. "
            "A Cover-only update has to be grafted into the xlsx zip."
        )
    if len(sys.argv) > 1 and sys.argv[1] == "frame-maps":
        frame_bad_spot_maps()
        swap_framed_maps()
        raise SystemExit(0)
    if len(sys.argv) > 1 and sys.argv[1] == "advise":
        path = write_bad_spot_advice()
        result = verify_report(path)
        print(result["problems"], result.get("circle_shapes"))
        if result["problems"]:
            raise SystemExit("Excel view checks failed: " + "; ".join(result["problems"]))
        print("Verified: findings table added and the movable circles are still present.")
        raise SystemExit(0)
    if len(sys.argv) > 1 and sys.argv[1] == "refresh-maps":
        path = refresh_sheet_maps()
        result = verify_report(path)
        print(result["problems"], result.get("circle_shapes"))
        if result["problems"]:
            raise SystemExit("Excel view checks failed: " + "; ".join(result["problems"]))
        print("Verified: scale bars on the sheet maps, and the movable circles are still present.")
        raise SystemExit(0)
    if len(sys.argv) > 1 and sys.argv[1] == "refresh-pies":
        path = refresh_bad_spot_pies()
        result = verify_report(path)
        print(result["problems"], result.get("circle_shapes"))
        if result["problems"]:
            raise SystemExit("Excel view checks failed: " + "; ".join(result["problems"]))
        print("Verified: transparent sector outlines on the bad-spot maps.")
        raise SystemExit(0)
    from merge_and_analyze import (
        ACTIVE_ARCHIVE,
        ACTIVE_MERGED,
        MERGED_CSV,
        extract_archives,
        load_active_merged,
        load_merged_csv,
        merge_active,
        merge_parts,
    )

    if MERGED_CSV.exists():
        frame = load_merged_csv()
    else:
        extract_archives()
        frame = merge_parts()
    source_newer = (
        ACTIVE_ARCHIVE.exists()
        and ACTIVE_MERGED.exists()
        and ACTIVE_ARCHIVE.stat().st_mtime >= ACTIVE_MERGED.stat().st_mtime
    )
    if ACTIVE_ARCHIVE.exists() and (not ACTIVE_MERGED.exists() or source_newer):
        active_frame = merge_active()
    elif ACTIVE_MERGED.exists():
        active_frame = load_active_merged()
    else:
        active_frame = None
    path = build_report(frame, active_frame)
    result = verify_report(path)
    print(result)
    if result["problems"]:
        raise SystemExit("Excel view checks failed: " + "; ".join(result["problems"]))
    print("Verified: no freeze panes, no gridlines, Idle and Active sheets present.")
