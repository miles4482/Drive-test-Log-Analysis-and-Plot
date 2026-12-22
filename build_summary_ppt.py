#!/usr/bin/env python3
"""Bogura summary deck: intro + Active bad-spot summary, KPIs, maps, and examples.

Slide 1 introduces the Bogura Active Mode campaign (region, route, time, area)
with the DT route plot on the right. Slide 2 is the Active Mode bad-spot summary
only. Proposed azimuth, E_tilt and M_tilt are the nearest whole degree. Half a
degree rounds up. The workbook uses the same rounding.
"""
from __future__ import annotations

import json
import math
import re
import zipfile
from datetime import datetime
from io import BytesIO
from pathlib import Path
from lxml import etree

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"
REPORT = OUTPUT / "Bogura_DriveTest_Report_v2.14.xlsx"
IDLE_NOTES = OUTPUT / "idle_vs_active_notes.json"
PLOTS = OUTPUT / "plots"
DESCRIPTIONS = OUTPUT / "bad_spot_descriptions.json"
ROUTE_PLOT = PLOTS / "excel_cover_active_route.png"
SUMMARY_VERSION = "2.52"
_TOC_SLIDE = None  # set during build(); footers link back here
INTRO_RSRP_MAP = PLOTS / "ppt_intro_active_rsrp.png"
DEST = OUTPUT / f"Bogura_DriveTest_Summary_v{SUMMARY_VERSION}.pptx"
LATEST_PPT = OUTPUT / "Bogura_DriveTest_Summary.pptx"
EXCEL_VERSION = "2.52"
# Drop/Fail right panel — When / Solution / Key L3 only (full Root lives under map).
# Never ellipsis-truncate Solution/Root; add a 3rd full-text slide per call when needed.
DROP_PANEL_LEFT = 7.75
DROP_PANEL_W = 5.25
DROP_PANEL_TOP = 0.64
DROP_PANEL_BOTTOM = 7.00  # above footer
DROP_RED = RGBColor(0xC0, 0x39, 0x2B)
GSM_INK = RGBColor(0x0B, 0x5F, 0x78)
VOLTE_FINDINGS = OUTPUT / "volte_rca_findings.json"
CST_FINDINGS = OUTPUT / "cst_rca" / "findings.json"
CSFB_FINDINGS = OUTPUT / "csfb_rca" / "findings.json"
L3_REPORT = OUTPUT / "L3_REPORT_FOR_BOGRA_v8.xlsx"
FEEDER_JSON = OUTPUT / "feeder_swaps.json"
FEEDER_DIR = PLOTS / "feeder"
FLOW_IDLE = PLOTS / "ppt_volte_flow" / "idle_setup.png"
FLOW_CONN = PLOTS / "ppt_volte_flow" / "conn_setup.png"
EXEC_HIST_DIR = PLOTS / "ppt_exec_v198"
EXEC_HIST = {
    "RSRP": EXEC_HIST_DIR / "active_rsrp_hist.png",
    "RSRQ": EXEC_HIST_DIR / "active_rsrq_hist.png",
    "SINR": EXEC_HIST_DIR / "active_sinr_hist.png",
}
CIRCLES = PLOTS / "bad_spot_circles.json"

# Neon navy to match Excel v1.91+ restyle
NAVY = RGBColor(0x0F, 0x29, 0x42)
INK = RGBColor(0x1A, 0x1A, 0x1A)
MUTED = RGBColor(0x5D, 0x6D, 0x7E)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PAPER = RGBColor(0xF7, 0xF9, 0xFB)
LINE = RGBColor(0xD5, 0xDD, 0xE4)
GOLD = RGBColor(0xB7, 0x86, 0x0B)
ORANGE = RGBColor(0xD3, 0x54, 0x00)
PURPLE = RGBColor(0x6C, 0x34, 0x83)


GREEN = RGBColor(0x1A, 0x7A, 0x4C)
TEAL = RGBColor(0x0F, 0x6C, 0x8C)
LINK = RGBColor(0x05, 0x63, 0xC1)
YELLOW = RGBColor(0xF4, 0xD0, 0x3F)

SOLUTION_COLOR = {
    "Azimuth": GOLD,
    "Tilt": GREEN,
    "4th sector, L900": ORANGE,
    "New 3-sector site": PURPLE,
    "On site EP Check": TEAL,
}
SOLUTION_LABEL = {
    "Azimuth": "Azimuth",
    "Tilt": "Tilt",
    "4th sector, L900": "4th Sector, L900",
    "New 3-sector site": "New 3-sector site",
    "On site EP Check": "On site EP Check",
}
SOLUTION_ORDER = (
    "Azimuth",
    "Tilt",
    "4th sector, L900",
    "New 3-sector site",
    "On site EP Check",
)


def _whole_degrees(text: str) -> str:
    """Nearest whole degree. Half a degree rounds up. A no-longer-visible change stays."""
    def repl(match: re.Match) -> str:
        whole = int(math.floor(float(match.group(1)) + 0.5))
        return f"{whole}°"

    text = re.sub(r"(\d+\.\d+)\s*°", repl, text)
    return re.sub(r"(E_tilt|M_tilt|azimuth) (\d+)° to \2°", r"\1 stays \2°", text)


def _slide_solution(cells: dict[str, str]) -> str:
    """Cover column G, with tilt-and-azimuth split by whether an azimuth is turned."""
    kind = cells.get("G", "")
    if kind in ("4th sector, L900", "New 3-sector site", "On site EP Check"):
        return kind
    if re.search(r"azimuth \d+° to \d+°", cells.get("H", "")):
        return "Azimuth"
    return "Tilt"


def _lead_line(final: str) -> str:
    lines = [re.sub(r"^\d+\.\s*", "", line).strip() for line in final.split("\n") if line.strip()]
    if not lines:
        return ""
    lead = lines[0]
    if lead.lower().startswith("on site ep check") and len(lines) > 1:
        lead = lines[1]
    if len(lead) > 260:
        lead = lead[:257].rstrip() + "..."
    return lead


def _example_groups(rows: dict[tuple[str, int], dict[str, str]]) -> list[dict]:
    """Up to five examples of each solution, taken from the cover sheet in spot order."""
    buckets: dict[tuple[str, str], list[int]] = {}
    for (mode, number), cells in rows.items():
        buckets.setdefault((mode, _slide_solution(cells)), []).append(number)
    groups = []
    for mode in ("Active", "Idle"):
        for solution in SOLUTION_ORDER:
            spots = sorted(buckets.get((mode, solution), []))
            if not spots:
                continue
            shown = spots if len(spots) <= 5 else spots[:5]
            groups.append({
                "solution": solution,
                "mode": mode,
                "spots": len(spots),
                "items": [
                    {"n": number, "why": _lead_line(rows[(mode, number)].get("H", ""))}
                    for number in shown
                ],
            })
    return groups

def _cover_rows() -> dict[tuple[str, int], dict[str, str]]:
    """Bad-spot rows for example slides.

    v1.97 Cover keeps an executive summary only (no per-spot list), so rows come
    from bad_spot_descriptions.json. Shape matches the former Cover columns.
    """
    solution_name = {
        "tune": "Tilt and azimuth",
        "fourth": "4th sector, L900",
        "new": "New 3-sector site",
        "ep": "On site EP Check",
    }
    found: dict[tuple[str, int], dict[str, str]] = {}
    if not DESCRIPTIONS.exists():
        return found
    for item in json.loads(DESCRIPTIONS.read_text()):
        mode = str(item.get("mode") or "")
        if mode not in ("Idle", "Active"):
            continue
        number = int(item.get("n") or 0)
        if number < 1:
            continue
        kind = str(item.get("kind") or "")
        badge = str(item.get("badge") or "")
        # Match former Cover column G: tilt/azimuth split later by _slide_solution.
        if kind == "tune":
            g = "Tilt and azimuth"
        else:
            g = solution_name.get(kind, badge or kind)
        final = str(item.get("suggestions") or item.get("proposed") or "")
        serving = str(item.get("serving") or "")
        # Prefer a short serving cell id when the serving block is multi-line.
        serving_cell = serving.split(",")[0].split(".")[-1].strip() if serving else ""
        found[(mode, number)] = {
            "A": mode,
            "B": f"Bad spot {number}",
            "C": str((item.get("changes") or [{}])[0].get("site") or ""),
            "D": str((item.get("changes") or [{}])[0].get("sector") or ""),
            "E": serving_cell or serving[:80],
            "F": "",
            "G": g,
            "H": final,
        }
    return found


def _map_path(mode: str, number: int) -> Path:
    if mode == "Idle":
        return PLOTS / f"excel_bad_spots_rsrp_spot_{number:02d}.png"
    return PLOTS / f"excel_bad_spots_rsrp_spot_active_{number:02d}.png"


def _idle_area_path(number: int) -> Path | None:
    path = PLOTS / f"excel_bad_spots_rsrp_spot_active_idle_{number:02d}.png"
    return path if path.exists() else None


def _idle_note(number: int) -> dict | None:
    if not IDLE_NOTES.exists():
        return None
    if not hasattr(_idle_note, "rows"):
        rows = {}
        for item in json.loads(IDLE_NOTES.read_text()):
            rows[int(item["n"])] = item
        _idle_note.rows = rows
    return _idle_note.rows.get(number)


def _circle_boxes(path: Path) -> list[dict]:
    """Every orange oval recorded for this map (one or many pockets)."""
    if not CIRCLES.exists():
        return []
    boxes = json.loads(CIRCLES.read_text())
    entry = boxes.get(path.name)
    if not entry:
        return []
    # Legacy single-oval records keep x/y/w/h on the root.
    if "circles" in entry:
        width = float(entry.get("width") or 0) or None
        height = float(entry.get("height") or 0) or None
        out = []
        for circle in entry["circles"]:
            item = dict(circle)
            item["width"] = width
            item["height"] = height
            out.append(item)
        return out
    return [entry]


def _paint_circle(image: Image.Image, box: dict) -> Image.Image:
    """One orange bad-spot oval; the workbook keeps the same shape movable."""
    import math

    from PIL import ImageDraw

    recorded_w = float(box.get("width") or 0) or image.width
    recorded_h = float(box.get("height") or 0) or image.height
    sx = image.width / recorded_w
    sy = image.height / recorded_h
    left = float(box["x"]) * sx
    top = float(box["y"]) * sy
    right = left + float(box["w"]) * sx
    bottom = top + float(box["h"]) * sy
    cx = (left + right) / 2.0
    cy = (top + bottom) / 2.0
    rx = max(2.0, (right - left) / 2.0)
    ry = max(2.0, (bottom - top) / 2.0)
    overlay = image.copy()
    draw = ImageDraw.Draw(overlay)
    steps = 280
    points = []
    for index in range(steps):
        angle = 2.0 * math.pi * index / steps
        points.append((cx + rx * math.cos(angle), cy + ry * math.sin(angle)))
    points.append(points[0])

    def stroke(width: int, fill: tuple[int, int, int], dash: float, gap: float) -> None:
        travel = 0.0
        drawing = True
        for start, end in zip(points, points[1:]):
            length = math.hypot(end[0] - start[0], end[1] - start[1])
            if drawing:
                draw.line([start, end], fill=fill, width=width)
            travel += length
            limit = dash if drawing else gap
            if travel >= limit:
                drawing = not drawing
                travel = 0.0

    dash, gap = (8, 7) if box.get("dotted") else (22, 14)
    stroke(7, (27, 27, 27), dash, gap)
    stroke(4, (255, 102, 0), dash, gap)
    return overlay


def _jpeg(path: Path, width: int = 1400) -> BytesIO:
    image = Image.open(path).convert("RGB")
    for box in _circle_boxes(path):
        image = _paint_circle(image, box)
    if image.width > width:
        height = round(image.height * width / image.width)
        image = image.resize((width, height), Image.Resampling.LANCZOS)
    buf = BytesIO()
    image.save(buf, format="JPEG", quality=80, optimize=True)
    buf.seek(0)
    return buf


def _prep_intro_rsrp_map(source: Path, dest: Path) -> Path:
    """Crop the outside legend and redraw it inside empty map space for slide 1."""
    from PIL import ImageDraw, ImageFont

    import numpy as np

    image = Image.open(source).convert("RGBA")
    arr = np.array(image)
    width, height = image.size
    # Right panel after the map is near-white; cut it off completely.
    crop_x = width
    for x in range(int(width * 0.55), width):
        if float(arr[:, x, :3].mean()) > 248 and float(arr[:, x:, :3].mean()) > 242:
            crop_x = max(int(width * 0.55), x - 4)
            break
    cropped = image.crop((0, 0, crop_x, height)).convert("RGB")
    draw = ImageDraw.Draw(cropped)
    try:
        title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
        body_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
    except OSError:
        title_font = ImageFont.load_default()
        body_font = title_font

    legend = [
        ((0, 128, 0), "−95 to 0"),
        ((0, 255, 0), "−110 to −95"),
        ((255, 255, 0), "−115 to −110"),
        ((255, 102, 102), "−120 to −115"),
        ((255, 0, 0), "below −120"),
    ]
    # Empty lower-left satellite patch — no drive route there.
    box_x, box_y = 150, int(height * 0.64)
    pad, swatch, row_h = 14, 22, 34
    box_w = 250
    box_h = pad * 2 + 32 + len(legend) * row_h
    draw.rectangle(
        (box_x, box_y, box_x + box_w, box_y + box_h),
        fill=(255, 255, 255),
        outline=(15, 41, 66),
        width=2,
    )
    draw.text((box_x + pad, box_y + pad), "RSRP (dBm)", fill=(15, 41, 66), font=title_font)
    y = box_y + pad + 34
    for color, label in legend:
        draw.rectangle((box_x + pad, y + 4, box_x + pad + swatch, y + 4 + swatch), fill=color, outline=(40, 40, 40))
        draw.text((box_x + pad + swatch + 10, y + 2), label, fill=(26, 26, 26), font=body_font)
        y += row_h

    dest.parent.mkdir(parents=True, exist_ok=True)
    cropped.save(dest, format="PNG", optimize=True)
    return dest


def _set_run(run, text: str, size: int, color: RGBColor, bold: bool = False) -> None:
    run.text = text
    run.font.name = "Calibri"
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.italic = False


def _box(slide, left, top, width, height, fill: RGBColor, line: RGBColor | None = None):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(1)
    # Drop the shadow that PowerPoint adds on new shapes.
    effect = shape._element.find(qn("a:effectLst"))
    if effect is not None:
        effect.getparent().remove(effect)
    return shape


def _text(slide, left, top, width, height, text: str, size: int, color: RGBColor,
          bold: bool = False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    shape = slide.shapes.add_textbox(left, top, width, height)
    frame = shape.text_frame
    frame.word_wrap = True
    frame.auto_size = None
    frame.margin_left = Emu(0)
    frame.margin_right = Emu(0)
    frame.margin_top = Emu(0)
    frame.margin_bottom = Emu(0)
    try:
        frame._txBody.bodyPr.set("anchor", {MSO_ANCHOR.TOP: "t", MSO_ANCHOR.MIDDLE: "ctr", MSO_ANCHOR.BOTTOM: "b"}[anchor])
    except Exception:
        pass
    lines = str(text).split("\n")
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    paragraph.space_before = Pt(0)
    paragraph.space_after = Pt(0)
    _set_run(paragraph.add_run(), lines[0], size, color, bold)
    for line in lines[1:]:
        paragraph = frame.add_paragraph()
        paragraph.alignment = align
        paragraph.space_before = Pt(3)
        paragraph.space_after = Pt(0)
        _set_run(paragraph.add_run(), line, size, color, bold)
    return shape


def _footer(slide, page: int, pages: int) -> None:
    _text(
        slide, Inches(0.20), Inches(7.18), Inches(3.4), Inches(0.24),
        "Bogura drive test",
        12, MUTED,
    )
    # Hyperlink back to Contents on every slide
    if _TOC_SLIDE is not None:
        back = _text(
            slide, Inches(5.4), Inches(7.18), Inches(2.4), Inches(0.24),
            "◂ Contents",
            12, LINK, True, align=PP_ALIGN.CENTER,
        )
        for paragraph in back.text_frame.paragraphs:
            for run in paragraph.runs:
                run.font.underline = True
        back.click_action.target_slide = _TOC_SLIDE
    _text(
        slide, Inches(11.4), Inches(7.18), Inches(1.5), Inches(0.24),
        f"{page}  /  {pages}", 12, MUTED, align=PP_ALIGN.RIGHT,
    )


def _section_backdrop(path: Path) -> Path:
    """Soft blue/peach swirl backdrop matching the section-divider template."""
    path = Path(path)
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    w, h = 1920, 1080
    img = Image.new("RGB", (w, h), (255, 255, 255))
    from PIL import ImageDraw

    draw = ImageDraw.Draw(img, "RGBA")
    cx, cy = w // 2, h // 2
    # Concentric soft arcs — light blue then peach
    for i, (color, width) in enumerate(
        (
            ((180, 210, 235, 70), 18),
            ((255, 210, 180, 55), 14),
            ((160, 200, 230, 60), 12),
            ((255, 200, 170, 45), 10),
            ((190, 220, 240, 50), 8),
        )
    ):
        for r in range(120 + i * 40, 900, 70):
            bbox = [cx - r, cy - r - 40, cx + r, cy + r + 40]
            start = 20 + i * 15
            end = start + 140
            draw.arc(bbox, start=start, end=end, fill=color, width=width)
            draw.arc(bbox, start=start + 180, end=end + 180, fill=color, width=width)
    img.save(path, optimize=True)
    return path


def _add_push_transition(slide) -> None:
    """Apply a Push transition (≈1s) like the template divider slide."""
    sld = slide._element
    # Remove any existing transition
    for child in list(sld):
        if child.tag.endswith("transition"):
            sld.remove(child)
    ns = "http://schemas.openxmlformats.org/presentationml/2006/main"
    tr = etree.Element(f"{{{ns}}}transition")
    tr.set("spd", "med")
    tr.set("advClick", "1")
    push = etree.SubElement(tr, f"{{{ns}}}push")
    push.set("dir", "l")
    # Insert after cSld
    cSld = None
    for child in sld:
        if child.tag.endswith("cSld"):
            cSld = child
            break
    if cSld is not None:
        idx = list(sld).index(cSld) + 1
        sld.insert(idx, tr)
    else:
        sld.append(tr)


def _section_divider(prs: Presentation, title: str, page: int, pages: int):
    """Centered section title card before a new content block."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _box(slide, 0, 0, prs.slide_width, prs.slide_height, WHITE)
    backdrop = _section_backdrop(PLOTS / "ppt_section_backdrop.png")
    slide.shapes.add_picture(str(backdrop), 0, 0, prs.slide_width, prs.slide_height)

    # Centered navy rounded title plate
    box_w, box_h = Inches(7.2), Inches(1.35)
    left = (prs.slide_width - box_w) // 2
    top = (prs.slide_height - box_h) // 2 - Inches(0.15)
    plate = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, box_w, box_h)
    plate.fill.solid()
    plate.fill.fore_color.rgb = NAVY
    plate.line.fill.background()
    try:
        plate.adjustments[0] = 0.12
    except Exception:
        pass
    tf = plate.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    try:
        tf._txBody.bodyPr.set("anchor", "ctr")
    except Exception:
        pass
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    _set_run(p.add_run(), title, 32, WHITE, True)

    _footer(slide, page, pages)
    _add_push_transition(slide)
    return slide


def _drive_stats() -> dict:
    """Active Mode campaign facts from the published Excel Cover sheet."""
    from openpyxl import load_workbook

    stats = {
        "mode": "Active (UE)",
        "campaign": "AUTO DATA",
        "operator": "Robi",
        "samples": 269_268,
        "route_km": 1835.1,
        "hours": 221.9,
        "start": datetime(2026, 5, 12, 8, 9, 40),
        "end": datetime(2026, 5, 21, 14, 4, 11),
        "cells": 2426,
        "files": 15,
        "span_ns_km": 183.0,
        "span_ew_km": 76.0,
        "area_km2": 13_900.0,
    }
    if not REPORT.exists():
        return stats
    wb = load_workbook(REPORT, read_only=True, data_only=True)
    try:
        cover = wb["Cover"]
        lookup = {}
        for row in range(76, 95):
            key = cover.cell(row, 1).value
            val = cover.cell(row, 2).value
            if key:
                lookup[str(key).strip()] = val
        stats["mode"] = str(lookup.get("Mode") or stats["mode"])
        stats["campaign"] = str(lookup.get("Campaign") or stats["campaign"])
        stats["operator"] = str(lookup.get("Operator") or stats["operator"])
        if lookup.get("Plotted samples") is not None:
            stats["samples"] = int(lookup["Plotted samples"])
        if lookup.get("Route length (km)") is not None:
            stats["route_km"] = float(lookup["Route length (km)"])
        if lookup.get("Duration (hours)") is not None:
            stats["hours"] = float(lookup["Duration (hours)"])
        if isinstance(lookup.get("Start time"), datetime):
            stats["start"] = lookup["Start time"]
        if isinstance(lookup.get("End time"), datetime):
            stats["end"] = lookup["End time"]
        if lookup.get("Unique Cell Ids") is not None:
            stats["cells"] = int(lookup["Unique Cell Ids"])
        if lookup.get("CSV files") is not None:
            stats["files"] = int(lookup["CSV files"])
    finally:
        wb.close()

    # Footprint from Active bad-spot centres (same campaign window as the maps).
    if DESCRIPTIONS.exists():
        lats, lons = [], []
        for item in json.loads(DESCRIPTIONS.read_text()):
            if item.get("mode") != "Active":
                continue
            if item.get("lat") is None or item.get("lon") is None:
                continue
            lats.append(float(item["lat"]))
            lons.append(float(item["lon"]))
        if lats:
            lat_min, lat_max = min(lats), max(lats)
            lon_min, lon_max = min(lons), max(lons)
            mid = (lat_min + lat_max) / 2.0
            ns = (lat_max - lat_min) * 111.32
            ew = (lon_max - lon_min) * 111.32 * math.cos(math.radians(mid))
            stats["span_ns_km"] = round(ns, 0)
            stats["span_ew_km"] = round(ew, 0)
            stats["area_km2"] = round(ns * ew, 0)
    return stats


def _metric_card(slide, left, top, width, height, label: str, value: str, accent: RGBColor) -> None:
    _box(slide, Inches(left), Inches(top), Inches(width), Inches(height), PAPER, LINE)
    _box(slide, Inches(left), Inches(top), Inches(0.08), Inches(height), accent)
    _text(slide, Inches(left + 0.18), Inches(top + 0.10), Inches(width - 0.28), Inches(0.22), label, 11, MUTED, True)
    _text(slide, Inches(left + 0.18), Inches(top + 0.34), Inches(width - 0.28), Inches(0.42), value, 20, NAVY, True)


def _intro(prs: Presentation, page: int, pages: int, stats: dict) -> None:
    """Opening slide: region + drive-test details + Active RSRP coverage."""
    rsrp = next(item for item in KPI_SLIDES if item["title"] == "RSRP")
    active_map = rsrp["active"]
    if not active_map.exists():
        raise SystemExit(f"Missing Active RSRP plot: {active_map}")
    intro_map = _prep_intro_rsrp_map(active_map, INTRO_RSRP_MAP)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _box(slide, 0, 0, prs.slide_width, prs.slide_height, WHITE)
    _heading(slide, "Bogura Drive Test")
    _text(
        slide, Inches(8.0), Inches(0.12), Inches(5.0), Inches(0.38),
        f"{stats['start']:%d %b} – {stats['end']:%d %b %Y}",
        16, WHITE, align=PP_ALIGN.RIGHT,
    )

    left_w = 5.85
    # Short Wikipedia summary (Bogura District) — not from the drive-test log.
    _text(slide, Inches(0.28), Inches(0.68), Inches(left_w), Inches(0.30), "About the region", 18, NAVY, True)
    _text(
        slide, Inches(0.28), Inches(0.98), Inches(left_w), Inches(0.86),
        "Bogura District (formerly Bogra), northern Bangladesh (Rajshahi Division): "
        "~2,899 km², 3.73 M people (2022). Industrial hub on the Karatoya; "
        "district since 1821 (Bogura spelling 2018).",
        15, INK,
    )

    _text(slide, Inches(0.28), Inches(1.90), Inches(left_w), Inches(0.30), "Drive test details", 18, NAVY, True)
    details = [
        ("Operator", str(stats["operator"])),
        ("Campaign", str(stats["campaign"])),
        ("Log files", f"{int(stats['files']):,}"),
        ("Unique Cell Ids", f"{int(stats['cells']):,}"),
        (
            "Window",
            f"{stats['start']:%d %b %H:%M} → {stats['end']:%d %b %H:%M}",
        ),
        (
            "Footprint span",
            f"~{int(stats['span_ns_km'])} km N–S × ~{int(stats['span_ew_km'])} km E–W",
        ),
        ("DT route covered", f"{stats['route_km']:,.1f} km"),
        ("Time on route", f"{stats['hours']:,.1f} h"),
    ]
    for index, (label, value) in enumerate(details):
        _stat(slide, 0.28, 2.22 + index * 0.30, left_w, label, value, label_size=15, value_size=16)

    summary_top = 4.70
    _text(slide, Inches(0.28), Inches(summary_top), Inches(left_w), Inches(0.28), "Active RSRP summary", 17, NAVY, True)
    top = summary_top + 0.30
    for label, value in rsrp["active_stats"]:
        _stat(slide, 0.28, top, 3.55, label, value, label_size=14, value_size=15)
        top += 0.295
    legend_left = 3.95
    _text(slide, Inches(legend_left), Inches(summary_top + 0.30), Inches(2.1), Inches(0.24), "Legend", 13, MUTED, True)
    legend_top = summary_top + 0.54
    for hex_color, label in rsrp["legend"]:
        red = int(hex_color[1:3], 16)
        green = int(hex_color[3:5], 16)
        blue = int(hex_color[5:7], 16)
        _box(slide, Inches(legend_left), Inches(legend_top + 0.02), Inches(0.20), Inches(0.18), RGBColor(red, green, blue), LINE)
        _text(slide, Inches(legend_left + 0.28), Inches(legend_top), Inches(1.8), Inches(0.24), label, 13, INK)
        legend_top += 0.255

    # Active RSRP map with legend drawn inside empty map space.
    map_left = 6.30
    map_top = 0.68
    _text(slide, Inches(map_left), Inches(map_top), Inches(6.7), Inches(0.30), "Active RSRP", 18, NAVY, True)
    with Image.open(intro_map) as source:
        aspect = source.width / max(source.height, 1)
    max_w, max_h = 6.70, 5.95
    height = max_h
    width = height * aspect
    if width > max_w:
        width = max_w
        height = width / aspect
    slide.shapes.add_picture(
        _jpeg(intro_map, width=1400),
        Inches(map_left), Inches(map_top + 0.30), Inches(width), Inches(height),
    )
    _footer(slide, page, pages)



def _heading(slide, title: str) -> None:
    _box(slide, 0, 0, Inches(13.333), Inches(0.62), NAVY)
    _text(slide, Inches(0.36), Inches(0.1), Inches(12.2), Inches(0.42), title, 26, WHITE, True)


def _stat(slide, left, top, width, label, value, label_size: int = 13, value_size: int = 14) -> None:
    label_w = min(2.50, max(2.10, width * 0.55))
    box_h = 0.30
    _text(slide, Inches(left), Inches(top), Inches(label_w), Inches(box_h), label, label_size, MUTED, True)
    _text(slide, Inches(left + label_w), Inches(top), Inches(width - label_w), Inches(box_h), value, value_size, INK)


def _share_bar(slide, left: float, top: float, width: float, height: float, parts: list[tuple[float, str]]) -> None:
    """Horizontal share chart. parts are (percent, hex colour)."""
    used = left
    for percent, hex_color in parts:
        span = width * percent / 100.0
        if span < 0.02:
            continue
        red = int(hex_color[1:3], 16)
        green = int(hex_color[3:5], 16)
        blue = int(hex_color[5:7], 16)
        _box(slide, Inches(used), Inches(top), Inches(span), Inches(height), RGBColor(red, green, blue))
        used += span


def _report(prs: Presentation, page: int, pages: int) -> None:
    """Executive Summary: Active histograms, band/RSRP tables, bad-spot action notes."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _box(slide, 0, 0, prs.slide_width, prs.slide_height, WHITE)
    _heading(slide, "Executive Summary")
    _text(
        slide, Inches(8.4), Inches(0.12), Inches(4.6), Inches(0.38),
        f"11–21 May 2026    ·    v{SUMMARY_VERSION}", 14, WHITE, align=PP_ALIGN.RIGHT,
    )

    # Active Mode histogram charts — moved up; no DT-route table / mode boilerplate.
    _text(
        slide, Inches(0.28), Inches(0.70), Inches(10), Inches(0.26),
        "Active Mode — RSRP / RSRQ / SINR", 16, NAVY, True,
    )
    # Band serving (strongest RSRP per location) — compact line under the section title.
    _text(
        slide, Inches(0.28), Inches(0.96), Inches(12.6), Inches(0.24),
        "Band serving (L1800 66%, L2100 31%, L2600/L900 ~1.6% each).",
        13, MUTED,
    )
    hist_notes = [
        (
            "RSRP",
            EXEC_HIST["RSRP"],
            "Median −98.4 dBm. Below −120: 1,062 samples (0.4%) — these drive the 97 Active bad spots. "
            "Peak sits in −110 to −95 (46.4%).",
        ),
        (
            "RSRQ",
            EXEC_HIST["RSRQ"],
            "Median −9.7 dB. ≤ −20 only 0.2%. 55.4% in −10 to 0; 43.2% in −17 to −10.",
        ),
        (
            "SINR",
            EXEC_HIST["SINR"],
            "Median 8.0 dB. ≤ 0: 13.4%.",
        ),
    ]
    chart_w = 4.10
    chart_h = 2.48
    gap = 0.16
    left0 = 0.28
    chart_top = 1.22
    for index, (_title, path, note) in enumerate(hist_notes):
        if not path.exists():
            raise SystemExit(f"Missing Active histogram: {path}")
        left = left0 + index * (chart_w + gap)
        slide.shapes.add_picture(
            _jpeg(path, width=900),
            Inches(left), Inches(chart_top), Inches(chart_w), Inches(chart_h),
        )
        _text(
            slide, Inches(left), Inches(chart_top + chart_h + 0.04),
            Inches(chart_w), Inches(0.68), note, 12, INK,
        )

    # Band mix + RSRP range + constructive bad-spot / solution note.
    table_top = 4.52
    _text(slide, Inches(0.28), Inches(table_top), Inches(4), Inches(0.24), "Active band mix", 13, NAVY, True)
    band_rows = [
        ("Band", "Samples", "Share"),
        ("L1800", "176,937", "65.7%"),
        ("L2100", "83,725", "31.1%"),
        ("L2600", "4,309", "1.6%"),
        ("L900", "4,297", "1.6%"),
    ]
    bw = [1.35, 1.30, 1.05]
    ty = table_top + 0.26
    for r_i, row in enumerate(band_rows):
        x = 0.28
        for value, width in zip(row, bw):
            fill = NAVY if r_i == 0 else (PAPER if r_i % 2 else WHITE)
            color = WHITE if r_i == 0 else INK
            _box(slide, Inches(x), Inches(ty), Inches(width), Inches(0.24), fill, LINE)
            _text(slide, Inches(x + 0.04), Inches(ty + 0.01), Inches(width - 0.06), Inches(0.22), value, 11, color, r_i == 0)
            x += width
        ty += 0.24

    _text(slide, Inches(4.35), Inches(table_top), Inches(4.2), Inches(0.24), "Active RSRP range (dBm)", 13, NAVY, True)
    range_rows = [
        ("Range", "Samples", "Share"),
        ("−95 to 0", "106,349", "39.5%"),
        ("−110 to −95", "126,584", "47.0%"),
        ("−115 to −110", "25,910", "9.6%"),
        ("−120 to −115", "9,363", "3.5%"),
        ("−150 to −120", "1,062", "0.4%"),
    ]
    rw = [1.50, 1.20, 0.95]
    ty = table_top + 0.26
    for r_i, row in enumerate(range_rows):
        x = 4.35
        for value, width in zip(row, rw):
            fill = NAVY if r_i == 0 else (PAPER if r_i % 2 else WHITE)
            color = WHITE if r_i == 0 else INK
            _box(slide, Inches(x), Inches(ty), Inches(width), Inches(0.24), fill, LINE)
            _text(slide, Inches(x + 0.04), Inches(ty + 0.01), Inches(width - 0.06), Inches(0.22), value, 11, color, r_i == 0)
            x += width
        ty += 0.24

    _text(slide, Inches(8.55), Inches(table_top), Inches(4.5), Inches(0.24), "Active Mode Bad Spot summary", 13, NAVY, True)
    active_rows = [item for item in json.loads(DESCRIPTIONS.read_text()) if item.get("mode") == "Active"]
    tune_n = sum(1 for item in active_rows if item.get("kind") == "tune")
    fourth_n = sum(1 for item in active_rows if item.get("kind") == "fourth")
    new_n = sum(1 for item in active_rows if item.get("kind") == "new")
    ep_n = sum(1 for item in active_rows if item.get("kind") == "ep")
    _text(
        slide, Inches(8.55), Inches(table_top + 0.28), Inches(4.5), Inches(2.20),
        f"{len(active_rows)} Active bad spots.\n"
        f"• {tune_n} tilt / azimuth tune on the nearest site that can cover the poor segment.\n"
        f"• {fourth_n} new 4th L900 sector, only where no nearby sector can be tilted or turned.\n"
        f"• {new_n} new 3-sector L900 sites where no host is inside 3 km."
        + (f"\n• {ep_n} on-site EP check." if ep_n else ""),
        13, INK,
    )
    _footer(slide, page, pages)


def _kpi(prs: Presentation, spec: dict, page: int, pages: int) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _heading(slide, spec["title"] + "  ·  plot and summary")
    _text(slide, Inches(0.36), Inches(0.66), Inches(12.6), Inches(0.42), spec["rule"], 14, MUTED)
    left = 0.28
    for path, caption in ((spec["active"], "Active"), (spec["idle"], "Idle")):
        with Image.open(path) as source:
            aspect = source.width / source.height
        height = 4.90
        width = height * aspect
        _text(slide, Inches(left), Inches(1.10), Inches(width), Inches(0.26), caption, 14, NAVY, True, PP_ALIGN.CENTER)
        slide.shapes.add_picture(_jpeg(path, width=900), Inches(left), Inches(1.38), Inches(width), Inches(height))
        left += width + 0.16
    panel = left
    panel_w = 13.05 - panel
    _text(slide, Inches(panel), Inches(1.10), Inches(panel_w), Inches(0.28), "ACTIVE", 13, NAVY, True)
    top = 1.40
    for label, value in spec["active_stats"]:
        _stat(slide, panel, top, panel_w, label, value)
        top += 0.30
    top += 0.10
    _text(slide, Inches(panel), Inches(top), Inches(panel_w), Inches(0.28), "IDLE", 13, NAVY, True)
    top += 0.30
    for label, value in spec["idle_stats"]:
        _stat(slide, panel, top, panel_w, label, value)
        top += 0.30
    top += 0.12
    _text(slide, Inches(panel), Inches(top), Inches(panel_w), Inches(0.26), "LEGEND", 13, NAVY, True)
    top += 0.30
    for hex_color, label in spec["legend"]:
        red = int(hex_color[1:3], 16)
        green = int(hex_color[3:5], 16)
        blue = int(hex_color[5:7], 16)
        _box(slide, Inches(panel), Inches(top + 0.04), Inches(0.22), Inches(0.18), RGBColor(red, green, blue), LINE)
        _text(slide, Inches(panel + 0.32), Inches(top), Inches(panel_w - 0.32), Inches(0.26), label, 13, INK)
        top += 0.28
    _footer(slide, page, pages)


def _group_count(groups: list[dict], mode: str, solution: str) -> tuple[int, int]:
    for group in groups:
        if group["mode"] == mode and group["solution"] == solution:
            return int(group["spots"]), len(group["items"])
    return 0, 0


def _overview_summary(prs: Presentation, page: int, pages: int, groups: list[dict]) -> object:
    """Overview summary: highlighted coverage finding, root cause, and notes."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _box(slide, 0, 0, prs.slide_width, prs.slide_height, WHITE)
    _heading(slide, "Overview Summary")
    _text(
        slide, Inches(8.6), Inches(0.12), Inches(4.4), Inches(0.38),
        "Active Mode coverage", 14, WHITE, align=PP_ALIGN.RIGHT,
    )

    azimuth = _group_count(groups, "Active", "Azimuth")[0]
    tilt = _group_count(groups, "Active", "Tilt")[0]
    fourth = _group_count(groups, "Active", "4th sector, L900")[0]
    new = _group_count(groups, "Active", "New 3-sector site")[0]
    spots = azimuth + tilt + fourth + new + _group_count(groups, "Active", "On site EP Check")[0]
    tune = azimuth + tilt

    _box(slide, Inches(0.36), Inches(0.78), Inches(3.35), Inches(1.42), NAVY)
    _text(slide, Inches(0.50), Inches(0.88), Inches(3.05), Inches(0.26), "Bad spots", 14, RGBColor(0xAE, 0xC6, 0xD6), True)
    _text(slide, Inches(0.50), Inches(1.14), Inches(3.05), Inches(0.58), str(spots), 40, WHITE, True)
    _text(slide, Inches(0.50), Inches(1.76), Inches(3.05), Inches(0.28), "RSRP below −120 dBm", 13, RGBColor(0xD6, 0xE4, 0xEE))

    _box(slide, Inches(3.90), Inches(0.78), Inches(9.05), Inches(1.42), RGBColor(0xFF, 0xF4, 0xCC), LINE)
    _text(slide, Inches(4.08), Inches(0.86), Inches(8.7), Inches(0.26), "Highlighted finding", 14, NAVY, True)
    _text(
        slide, Inches(4.08), Inches(1.16), Inches(8.7), Inches(0.90),
        "Active median RSRP is −98.4 dBm, and 47.0% of samples sit between −110 and −95 dBm. "
        "The coverage problem is the 1,062 samples below −120 dBm. Those stretches are the bad spots.",
        14, INK,
    )

    headers = ["Finding", "Reading", "Root cause"]
    widths = [2.70, 2.15, 7.75]
    left0 = 0.36
    top = 2.36
    row_h = 0.58
    x = left0
    for header, width in zip(headers, widths):
        _box(slide, Inches(x), Inches(top), Inches(width), Inches(0.36), NAVY)
        _text(slide, Inches(x + 0.08), Inches(top + 0.05), Inches(width - 0.12), Inches(0.26), header, 13, WHITE, True)
        x += width

    rows = [
        (
            "Coverage holes",
            f"{spots} bad spots",
            "A bad spot is a 50 m median RSRP below −120 dBm. The 1,062 samples below −120 dBm are these holes.",
            DROP_RED,
        ),
        (
            "Retune sector",
            f"{tune} spots",
            f"{azimuth} spots need the existing sector turned toward the hole. {tilt} spots need a tilt, with the azimuth left unchanged.",
            GOLD,
        ),
        (
            "Add 4th L900",
            f"{fourth} spots",
            "A host within about 3 km can cover the hole after a new L900 sector is added.",
            ORANGE,
        ),
        (
            "New site",
            f"{new} spots",
            "No nearby host can cover the hole, so a new 3-sector site is required.",
            PURPLE,
        ),
        (
            "Route quality",
            "RSRQ and SINR",
            "RSRQ median is −9.7 dB, and 0.2% of samples are at or below −20 dB. SINR median is 8.1 dB, and 13.1% are at or below 0 dB.",
            TEAL,
        ),
    ]
    for row_index, (finding, reading, cause, color) in enumerate(rows):
        y = top + 0.36 + row_index * row_h
        fill = PAPER if row_index % 2 == 0 else WHITE
        values = [finding, reading, cause]
        x = left0
        for col, (value, width) in enumerate(zip(values, widths)):
            _box(slide, Inches(x), Inches(y), Inches(width), Inches(row_h), fill, LINE)
            if col == 0:
                _box(slide, Inches(x), Inches(y), Inches(0.10), Inches(row_h), color)
            _text(
                slide,
                Inches(x + (0.18 if col == 0 else 0.08)),
                Inches(y + 0.06),
                Inches(width - 0.16),
                Inches(row_h - 0.08),
                value,
                12,
                INK,
                col == 0,
            )
            x += width

    note_top = top + 0.36 + len(rows) * row_h + 0.10
    _text(
        slide, Inches(0.36), Inches(note_top), Inches(12.6), Inches(0.72),
        f"Root cause note: the overview action follows the bad-spot cause. "
        f"{tune} spots are corrected on the existing sector, {fourth} spots need a 4th L900 sector, "
        f"and {new} spots need a new site. RSRQ is mostly clear of −20 dB. "
        "SINR at or below 0 dB is the quality note on the same Active route.",
        13, INK,
    )
    link = _text(
        slide, Inches(0.36), Inches(6.78), Inches(6.4), Inches(0.28),
        "Open Overview analysis", 14, LINK, True,
    )
    for paragraph in link.text_frame.paragraphs:
        for run in paragraph.runs:
            run.font.underline = True
    _footer(slide, page, pages)
    return slide


def _bad_summary(prs: Presentation, page: int, pages: int, groups: list[dict]) -> None:
    """Slide 2: bad-spot summary — counts, share, and short reading notes."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _box(slide, 0, 0, prs.slide_width, prs.slide_height, WHITE)
    _heading(slide, "Bad Spot Summary")
    _text(
        slide, Inches(9.2), Inches(0.12), Inches(3.8), Inches(0.38),
        "97 locked spots",
        14, WHITE, align=PP_ALIGN.RIGHT,
    )

    labels = [
        ("Azimuth", "Azimuth", "Existing sector turned toward the hole.", GOLD),
        ("Tilt (azimuth unchanged)", "Tilt", "Beam landing adjusted; azimuth stays.", GREEN),
        ("4th sector, L900", "4th sector, L900", "New L900 arm on a host within ~3 km.", ORANGE),
        ("New 3-sector site", "New 3-sector site", "No host can cover — build a new site.", PURPLE),
        ("On site EP Check", "On site EP Check", "Facing sector missing from the log.", TEAL),
    ]
    rows = []
    for label, key, meaning, color in labels:
        spots, shown = _group_count(groups, "Active", key)
        rows.append((label, spots, shown, meaning, color))
    total = sum(item[1] for item in rows) or 1

    # Hero total + composition bar.
    _box(slide, Inches(0.36), Inches(0.78), Inches(3.35), Inches(1.55), NAVY)
    _text(slide, Inches(0.50), Inches(0.90), Inches(3.0), Inches(0.28), "Bad spots", 14, RGBColor(0xAE, 0xC6, 0xD6), True)
    _text(slide, Inches(0.50), Inches(1.18), Inches(3.0), Inches(0.70), str(total), 48, WHITE, True)
    _text(
        slide, Inches(0.50), Inches(1.90), Inches(3.0), Inches(0.28),
        "Poor segment + blank", 13, RGBColor(0xD6, 0xE4, 0xEE),
    )

    _text(slide, Inches(3.95), Inches(0.78), Inches(8.9), Inches(0.28), "Solution mix", 15, NAVY, True)
    bar_left, bar_top, bar_w, bar_h = 3.95, 1.12, 8.90, 0.42
    _box(slide, Inches(bar_left), Inches(bar_top), Inches(bar_w), Inches(bar_h), PAPER, LINE)
    cursor = bar_left
    for label, spots, _shown, _meaning, color in rows:
        if spots <= 0:
            continue
        span = bar_w * (spots / total)
        _box(slide, Inches(cursor), Inches(bar_top), Inches(max(span, 0.02)), Inches(bar_h), color)
        cursor += span

    short = {
        "Azimuth": "Azimuth",
        "Tilt (azimuth unchanged)": "Tilt",
        "4th sector, L900": "4th L900",
        "New 3-sector site": "New site",
        "On site EP Check": "EP check",
    }
    legend_x = 3.95
    for label, spots, _shown, _meaning, color in rows:
        share = 100.0 * spots / total
        _box(slide, Inches(legend_x), Inches(1.70), Inches(0.16), Inches(0.16), color)
        _text(
            slide, Inches(legend_x + 0.22), Inches(1.66), Inches(1.55), Inches(0.26),
            f"{short.get(label, label)} {spots} ({share:.0f}%)", 12, INK,
        )
        legend_x += 1.78

    # Detail table.
    headers = ["Solution", "Spots", "Share", "Shown in deck", "What it means"]
    widths = [3.35, 1.15, 1.15, 1.55, 5.35]
    left0 = 0.36
    top = 2.20
    row_h = 0.48
    x = left0
    for header, width in zip(headers, widths):
        _box(slide, Inches(x), Inches(top), Inches(width), Inches(0.38), NAVY)
        _text(slide, Inches(x + 0.06), Inches(top + 0.06), Inches(width - 0.08), Inches(0.26), header, 13, WHITE, True, PP_ALIGN.CENTER if width < 3 else PP_ALIGN.LEFT)
        x += width

    for row_index, (label, spots, shown, meaning, color) in enumerate(rows):
        y = top + 0.38 + row_index * row_h
        share = f"{100.0 * spots / total:.0f}%"
        values = [label, str(spots), share, str(shown), meaning]
        x = left0
        fill = PAPER if row_index % 2 == 0 else WHITE
        for col, (value, width) in enumerate(zip(values, widths)):
            _box(slide, Inches(x), Inches(y), Inches(width), Inches(row_h), fill, LINE)
            if col == 0:
                _box(slide, Inches(x), Inches(y), Inches(0.10), Inches(row_h), color)
            _text(
                slide,
                Inches(x + (0.16 if col == 0 else 0.06)),
                Inches(y + 0.10),
                Inches(width - 0.12),
                Inches(0.30),
                value,
                14,
                INK,
                col == 0,
                PP_ALIGN.CENTER if col in (1, 2, 3) else PP_ALIGN.LEFT,
            )
            x += width

    y = top + 0.38 + len(rows) * row_h
    x = left0
    total_values = ["All bad spots", str(total), "100%", "", "Circled poor segments, including blanks."]
    for col, (value, width) in enumerate(zip(total_values, widths)):
        _box(slide, Inches(x), Inches(y), Inches(width), Inches(0.46), RGBColor(0xE8, 0xF0, 0xF6), LINE)
        if col == 0:
            _box(slide, Inches(x), Inches(y), Inches(0.10), Inches(0.46), NAVY)
        _text(
            slide,
            Inches(x + (0.16 if col == 0 else 0.06)),
            Inches(y + 0.10),
            Inches(width - 0.12),
            Inches(0.28),
            value,
            14,
            NAVY,
            True,
            PP_ALIGN.CENTER if col in (1, 2, 3) else PP_ALIGN.LEFT,
        )
        x += width

    tune = _group_count(groups, "Active", "Azimuth")[0] + _group_count(groups, "Active", "Tilt")[0]
    fourth = _group_count(groups, "Active", "4th sector, L900")[0]
    new = _group_count(groups, "Active", "New 3-sector site")[0]
    ep = _group_count(groups, "Active", "On site EP Check")[0]
    _text(
        slide, Inches(0.36), Inches(5.55), Inches(12.6), Inches(1.20),
        f"{tune} spots retune an existing sector (azimuth and/or tilt). "
        f"{fourth} spots add a 4th L900 on a nearby host. {new} spots need a new 3-sector site. "
        f"On-site EP check: {ep}.\n"
        "A group of 5 or fewer shows every spot; a larger group shows the first 5. "
        "Each example uses Serving Cells, Bad Spot Details, Root Cause Analysis, and Suggestions. "
        "Degrees on example slides are nearest whole degree (0.5 rounds up).",
        13, INK,
    )
    link = _text(
        slide, Inches(0.36), Inches(6.78), Inches(6.4), Inches(0.28),
        "Open Bad Spot analysis", 14, LINK, True,
    )
    for paragraph in link.text_frame.paragraphs:
        for run in paragraph.runs:
            run.font.underline = True
    _footer(slide, page, pages)


def _block_heights(blocks: tuple, panel_w: float, size: int) -> list[float]:
    """Height of each label-plus-body block, including wrapped lines."""
    chars = max(40, int(panel_w * 72 / (size * 0.50)))
    heights = []
    for _label, value in blocks:
        paragraphs = str(value).split("\n") or [""]
        lines = 0
        for paragraph in paragraphs:
            length = max(1, len(paragraph))
            lines += max(1, (length + chars - 1) // chars)
        body = (lines * size * 1.15 + max(0, len(paragraphs) - 1) * 3) / 72
        heights.append(0.20 + body + 0.04)
    return heights


def _example_blocks(group: dict, item: dict, record: dict[str, str]) -> tuple:
    sections = _description(group["mode"], item["n"])
    return (
        ("Serving Cells details", sections.get("serving") or record.get("E", "")),
        ("Bad Spot Details", sections.get("geography") or ""),
        ("Root Cause Analysis", sections.get("rca") or ""),
        ("Suggestions", sections.get("suggestions") or _whole_degrees(record.get("H", ""))),
    )


def _example_needs_continuation(group: dict, item: dict, record: dict[str, str]) -> bool:
    blocks = _example_blocks(group, item, record)
    heights = _block_heights(blocks, 5.95, 8)
    return sum(heights) > (7.05 - 0.90)


def _example(prs: Presentation, group: dict, item: dict, record: dict[str, str], ordinal: int, page: int, pages: int) -> int:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    color = SOLUTION_COLOR[group["solution"]]
    total = len(group["items"])
    _box(slide, 0, 0, prs.slide_width, Inches(0.56), NAVY)
    _box(slide, 0, 0, Inches(0.12), Inches(0.56), color)
    _text(
        slide, Inches(0.28), Inches(0.08), Inches(12.6), Inches(0.4),
        f"{group['solution']}    ·    {ordinal} of {total}    ·    {group['mode']} Bad Spot {item['n']}",
        20, WHITE, True,
    )
    picture = _map_path(group["mode"], item["n"])
    idle_picture = _idle_area_path(item["n"]) if group["mode"] == "Active" else None
    with Image.open(picture) as source:
        aspect = source.width / source.height
    idle_aspect = None
    if idle_picture is not None:
        with Image.open(idle_picture) as source:
            idle_aspect = source.width / source.height
    image = _jpeg(picture)
    change_count = len((_description(group["mode"], item["n"]).get("changes") or []))
    table_rows = 2 + min(4, change_count or 1)
    # Site cells keep full "New site lat, lon" text and wrap, so body rows need
    # more height than a single-line table.
    has_new_site = any(
        str(row.get("site") or "").startswith("New site")
        for row in (_description(group["mode"], item["n"]).get("changes") or [])
    )
    row_h = 0.42 if has_new_site else 0.30
    table_h = 0.26 * 2 + row_h * max(1, min(4, change_count or 1))
    max_w = 6.55
    note = _idle_note(item["n"]) if group["mode"] == "Active" else None
    # Reserve the idle note even when the idle picture is not in this deck.
    # Otherwise the change table is drawn on top of the note.
    note_h = 0.95 if note else 0.0
    if idle_aspect:
        # Side by side, the same width and the same geographic window.
        spare = 6.18 - table_h - note_h - 0.12
        gap = 0.08
        width = (max_w - gap) / 2.0
        idle_w = width
        height = width / aspect
        # Same rectangle as the active map. The idle picture's caption bar
        # makes its own aspect slightly taller, and the sheet shows one size.
        idle_h = height
        map_h = max(height, idle_h)
        if map_h > spare and map_h > 0:
            fitted = spare / map_h
            width *= fitted
            height *= fitted
            idle_w *= fitted
            idle_h *= fitted
    else:
        idle_h = 0.0
        max_h = min(4.70, 6.85 - 0.74 - table_h - note_h)
        width = max_w
        height = width / aspect
        if height > max_h:
            height = max_h
            width = height * aspect
    top = 0.64 if idle_aspect else 0.68
    slide.shapes.add_picture(image, Inches(0.16), Inches(top), Inches(width), Inches(height))
    if idle_picture is not None and idle_aspect:
        slide.shapes.add_picture(
            _jpeg(idle_picture), Inches(0.16 + width + 0.08), Inches(top), Inches(idle_w), Inches(idle_h),
        )
        top += max(height, idle_h) + 0.04
    else:
        top += height + 0.04
    if note:
        _text(slide, Inches(0.16), Inches(top), Inches(6.5), Inches(0.18), "Idle vs active", 11, color, True)
        _text(
            slide, Inches(0.16), Inches(top + 0.16), Inches(6.5), Inches(max(0.2, note_h - 0.16)),
            f"{note.get('coverage', '')}\n{note.get('serving', '')}",
            8, INK,
        )
        top += note_h
    _change_table(slide, group["mode"], item["n"], 0.16, top, 6.7, table_h)

    panel = 7.05
    panel_w = 5.95
    _text(
        slide, Inches(panel), Inches(0.62), Inches(panel_w), Inches(0.26),
        f"Proposed Solutions : {SOLUTION_LABEL[group['solution']]}", 13, color, True,
    )
    blocks = _example_blocks(group, item, record)
    # Long serving lists wrap inside the panel. Pick the largest body size that
    # still keeps all four blocks above the footer, so the slide shows the same
    # text as the Excel sheet. If the full suggestion still does not fit, it
    # continues on the next slide instead of being cut off.
    available = 7.05 - 0.90
    size = 10
    heights = _block_heights(blocks, panel_w, size)
    while size > 8 and sum(heights) > available:
        size -= 1
        heights = _block_heights(blocks, panel_w, size)
    overflow = sum(heights) > available
    shown = blocks[:3] if overflow else blocks
    shown_heights = _block_heights(shown, panel_w, size if not overflow else 9)
    if overflow:
        size = 9
        while size > 8 and sum(shown_heights) > available:
            size -= 1
            shown_heights = _block_heights(shown, panel_w, size)
    top = 0.90
    for (label, value), height in zip(shown, shown_heights):
        _text(slide, Inches(panel), Inches(top), Inches(panel_w), Inches(0.20), label, 11, color, True)
        _text(slide, Inches(panel), Inches(top + 0.20), Inches(panel_w), Inches(max(0.3, height - 0.20)), value, size, INK)
        top += height
    if overflow:
        _text(
            slide, Inches(panel), Inches(6.55), Inches(panel_w), Inches(0.28),
            "The full suggestion is on the next slide.", 11, MUTED,
        )
    _footer(slide, page, pages)
    if not overflow:
        return 1
    follow = prs.slides.add_slide(prs.slide_layouts[6])
    _box(follow, 0, 0, prs.slide_width, Inches(0.56), NAVY)
    _box(follow, 0, 0, Inches(0.12), Inches(0.56), color)
    _text(
        follow, Inches(0.28), Inches(0.08), Inches(12.6), Inches(0.4),
        f"{group['solution']}    ·    {ordinal} of {total}    ·    {group['mode']} Bad Spot {item['n']}    ·    suggestion",
        20, WHITE, True,
    )
    suggestion = blocks[3][1]
    _text(follow, Inches(0.40), Inches(0.78), Inches(12.5), Inches(0.32), "Suggestions", 16, color, True)
    _text(follow, Inches(0.40), Inches(1.18), Inches(12.5), Inches(5.70), suggestion, 14, INK)
    _footer(follow, page + 1, pages)
    return 2


def _change_table(slide, mode: str, number: int, left: float, top: float, width: float, height: float) -> None:
    """Existing versus New Plan for the azimuth and tilt rows on this spot."""
    record = _description(mode, number)
    changes = list(record.get("changes") or [])[:4]
    headers = ("Site", "Cell", "Sector", "H", "Az", "E", "M", "H", "Az", "E", "M")
    body = changes or [{"site": "No azimuth or tilt change", "cell": "", "sector": "", "height": None,
                        "azimuth": None, "et": None, "mt": None, "p_height": None, "p_azimuth": None,
                        "p_et": None, "p_mt": None}]
    rows = 2 + len(body)
    table_shape = slide.shapes.add_table(rows, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    table = table_shape.table
    # Header rows stay compact; body rows grow so wrapped Site text fits.
    head_share = 0.22
    body_share = max(0.0, 1.0 - 2 * head_share)
    body_each = body_share / max(1, len(body))
    for index, row in enumerate(table.rows):
        frac = head_share if index < 2 else body_each
        row.height = Inches(height * frac)
    # Wider Site column so "New site lat, lon" wraps cleanly.
    widths = (1.55, 1.05, 0.85, 0.34, 0.38, 0.30, 0.30, 0.34, 0.38, 0.30, 0.30)
    scale = width / sum(widths)
    for index, col_width in enumerate(widths):
        table.columns[index].width = Inches(col_width * scale)

    def write(cell, text, size, bold, fill, color, center=False, wrap=True):
        cell.text = ""
        cell.fill.solid()
        cell.fill.fore_color.rgb = fill
        frame = cell.text_frame
        frame.word_wrap = wrap
        frame.margin_left = Emu(10000)
        frame.margin_right = Emu(10000)
        frame.margin_top = Emu(2000)
        frame.margin_bottom = Emu(2000)
        paragraph = frame.paragraphs[0]
        paragraph.alignment = PP_ALIGN.CENTER if center else PP_ALIGN.LEFT
        _set_run(paragraph.add_run(), "" if text is None else str(text), size, color, bold)

    group = table.rows[0]
    for index in range(len(headers)):
        label = "Existing" if index == 3 else "New Plan" if index == 7 else ""
        write(group.cells[index], label, 9, True, NAVY, WHITE, True)
    # Merge the group labels. PowerPoint needs the cells spanned, not just the text.
    group.cells[3].merge(group.cells[6])
    group.cells[7].merge(group.cells[10])
    write(group.cells[3], "Existing", 9, True, NAVY, WHITE, True)
    write(group.cells[7], "New Plan", 9, True, NAVY, WHITE, True)
    for index, label in enumerate(headers):
        write(table.rows[1].cells[index], label, 8, True, PAPER, NAVY, True)
    keys = ("site", "cell", "sector", "height", "azimuth", "et", "mt", "p_height", "p_azimuth", "p_et", "p_mt")
    for row_index, item in enumerate(body):
        if item.get("site") == "No azimuth or tilt change":
            table.rows[row_index + 2].cells[0].merge(table.rows[row_index + 2].cells[10])
            write(table.rows[row_index + 2].cells[0], "No azimuth or tilt change", 9, False, WHITE, INK, False)
            continue
        for col_index, key in enumerate(keys):
            value = item.get(key)
            # Keep full "New site lat, lon" — wrap inside the Site cell.
            if isinstance(value, float):
                value = str(int(round(value))) if abs(value - round(value)) < 0.05 else f"{value:.1f}"
            write(
                table.rows[row_index + 2].cells[col_index],
                value or "",
                7 if key == "site" else 8,
                False,
                WHITE,
                INK,
                col_index >= 3,
                wrap=True,
            )


def _description(mode: str, number: int) -> dict:
    """The four blocks written beside the same bad spot in the Excel workbook."""
    if not DESCRIPTIONS.exists():
        return {}
    if not hasattr(_description, "rows"):
        rows = {}
        for item in json.loads(DESCRIPTIONS.read_text()):
            rows[(item["mode"], int(item["n"]))] = item
        _description.rows = rows
    return _description.rows.get((mode, number), {})


def _annex(prs: Presentation, page: int, pages: int) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _box(slide, 0, 0, prs.slide_width, prs.slide_height, NAVY)
    _box(slide, 0, 0, Inches(0.16), prs.slide_height, GOLD)
    _text(slide, Inches(0.7), Inches(2.15), Inches(12), Inches(0.9), "Annex", 60, WHITE, True)
    _text(
        slide, Inches(0.7), Inches(3.3), Inches(11.5), Inches(1.4),
        "The report ends on the previous slide. The slides after this one show what 12° off the red road means, "
        "what look-down means, the rounding rule, how a solution is chosen, how to read a map, and the check that every red sample inside the circle is included.",
        20, RGBColor(0xD6, 0xE4, 0xF0),
    )
    _text(slide, Inches(0.7), Inches(6.9), Inches(10), Inches(0.28), "Bogura drive test", 14, RGBColor(0xAE, 0xC6, 0xD6))
    _text(slide, Inches(11.2), Inches(6.9), Inches(1.6), Inches(0.28), f"{page}  /  {pages}", 14, RGBColor(0xAE, 0xC6, 0xD6), align=PP_ALIGN.RIGHT)


def _off_angle_png() -> BytesIO:
    """Idle Bad Spot 2: the angle at each site between the antenna and the red road."""
    import matplotlib

    matplotlib.use("Agg", force=False)
    import matplotlib.pyplot as plt
    from matplotlib.patches import Wedge

    sites = [
        {"name": "BOSDR07C", "dist": 0.80, "bearing": 346, "azimuth": 350, "off": 4, "note": "faces the road", "change": False},
        {"name": "BOSDR52A", "dist": 1.11, "bearing": 17, "azimuth": 355, "off": 22, "note": "outside the wedge", "change": False},
        {"name": "BOSDR76A", "dist": 1.94, "bearing": 46, "azimuth": 40, "off": 6, "note": "faces the road", "change": False},
    ]

    def from_road(dist: float, bearing: float) -> tuple[float, float]:
        back = math.radians((bearing + 180.0) % 360.0)
        return dist * math.sin(back), dist * math.cos(back)

    def step(azimuth: float, length: float) -> tuple[float, float]:
        rad = math.radians(azimuth % 360.0)
        return length * math.sin(rad), length * math.cos(rad)

    fig = plt.figure(figsize=(7.7, 6.28), dpi=160, facecolor="#f7f9fb")
    ax = fig.add_axes([0.02, 0.08, 0.96, 0.90])
    ax.set_facecolor("#f7f9fb")
    ax.set_aspect("equal")
    ax.set_xlim(-3.05, 1.85)
    ax.set_ylim(-2.85, 1.15)
    ax.axis("off")

    for site in sites:
        sx, sy = from_road(site["dist"], site["bearing"])
        reach = site["dist"] * 0.92
        ax.add_patch(Wedge(
            (sx, sy), reach,
            90 - (site["azimuth"] + 12),
            90 - (site["azimuth"] - 12),
            facecolor="#c5ddc0", edgecolor="#6fa36a", linewidth=0.7, alpha=0.72, zorder=2,
        ))
        ax.plot([sx, 0], [sy, 0], color="#8a8175", lw=1.2, ls=(0, (4, 3)), zorder=3)
        dx, dy = step(site["azimuth"], 0.58)
        ax.annotate(
            "", xy=(sx + dx, sy + dy), xytext=(sx, sy),
            arrowprops=dict(arrowstyle="-|>", color="#1f4e79", lw=2.3, mutation_scale=14), zorder=5,
        )
        if site["change"]:
            gx, gy = step(site["new_az"], 0.82)
            ax.annotate(
                "", xy=(sx + gx, sy + gy), xytext=(sx, sy),
                arrowprops=dict(arrowstyle="-|>", color="#c48a12", lw=2.3, mutation_scale=14), zorder=5,
            )
        delta = (site["bearing"] - site["azimuth"] + 180) % 360 - 180
        color = "#c0392b" if site["off"] > 12 else "#1e7a34"
        theta_az = 90 - site["azimuth"]
        theta_road = 90 - (site["azimuth"] + delta)
        ax.add_patch(Wedge(
            (sx, sy), 0.36, min(theta_az, theta_road), max(theta_az, theta_road),
            width=0.075, facecolor=color, edgecolor=color, zorder=6,
        ))
        mid = site["azimuth"] + delta / 2.0
        lx, ly = step(mid, 0.46)
        # A small gap sits on the antenna arrow, so the number sits beside the arc.
        side = 90 if delta >= 0 else -90
        ox, oy = step(mid + side, 0.28)
        ax.text(
            sx + lx + ox, sy + ly + oy, f"{site['off']}°", ha="center", va="center", fontsize=10,
            fontweight="bold", color=color, zorder=7,
            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec=color, lw=0.6),
        )
        ax.scatter([sx], [sy], s=32, color="#1d3557", zorder=8)

    labels = [
        ("BOSDR07C", 0.80, 346, (1.05, -0.35), "4°\nfaces the road\nnot in the log", "#1e7a34"),
        ("BOSDR52A", 1.11, 17, (-0.95, -2.15), "22°\noutside the wedge", "#c0392b"),
        ("BOSDR76A", 1.94, 46, (-2.55, -0.85), "6°\nfaces the road", "#1e7a34"),
    ]
    for name, dist, bearing, (tx, ty), note, color in labels:
        sx, sy = from_road(dist, bearing)
        ax.annotate(
            f"{name}\n{note}", xy=(sx, sy - 0.08), xytext=(tx, ty),
            fontsize=8, color="#1d3557", fontweight="bold", ha="center", va="center", zorder=9,
            bbox=dict(boxstyle="round,pad=0.28", fc="white", ec=color, lw=1.1),
            arrowprops=dict(arrowstyle="-", color=color, lw=0.7),
        )

    ax.plot([0, 0], [-0.14, 0.14], color="#c0392b", lw=6, solid_capstyle="round", zorder=6)
    ax.annotate(
        "red road\n(the bad samples)", xy=(0.02, 0.14), xytext=(0.42, 0.72),
        fontsize=9, color="#7b1e16", fontweight="bold", ha="left", va="center", zorder=9,
        arrowprops=dict(arrowstyle="-", color="#c0392b", lw=0.8),
    )
    ax.annotate(
        "", xy=(1.55, 0.95), xytext=(1.55, 0.55),
        arrowprops=dict(arrowstyle="-|>", color="#222", lw=1.3, mutation_scale=11),
    )
    ax.text(1.55, 1.02, "N", ha="center", va="bottom", fontsize=11, fontweight="bold", color="#222")
    ax.plot([-2.85, -1.85], [-2.62, -2.62], color="#222", lw=1.8)
    ax.plot([-2.85, -2.85], [-2.68, -2.56], color="#222", lw=1.2)
    ax.plot([-1.85, -1.85], [-2.68, -2.56], color="#222", lw=1.2)
    ax.text(-2.35, -2.74, "1 km", ha="center", va="top", fontsize=8, color="#222")
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=160, facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return buf


def _annex_off_angle(prs: Presentation, page: int, pages: int) -> None:
    """One annex slide: the 12° angle, drawn for Idle Bad Spot 2."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _heading(slide, "Annex  ·  12° off the red road")
    slide.shapes.add_picture(_off_angle_png(), Inches(0.18), Inches(0.72), Inches(7.7), Inches(6.28))
    left = 8.02
    width = 4.98
    cards = [
        (0.76, 1.52, "The angle",
         "Stand at the site. The blue arrow is where the antenna points. The dashed line is the direction from that site to the middle of the red road. The red road is the bad samples. The gap between the two lines is the angle."),
        (2.38, 1.42, "The green wedge",
         "The wedge is 12° to either side of the antenna. A dashed line inside it means the antenna already faces the red road. A dashed line outside it is the case where an azimuth would turn toward the red road."),
        (3.90, 2.95, "Idle Bad Spot 2",
         "BOSDR07C is the nearest sector, 0.8 km away. Azimuth 350°. The red road is at 346°. The gap is 4°, inside the wedge.\n\n"
         "The idle log does not decode BOSDR07C. The other sectors of BOSDR07 are on air. The solution is On site EP Check: confirm on site that the antenna is really at 350° and that the sector is radiating. The cell that serves the red road is BOSDR96L21C.\n\n"
         "BOSDR52A is 22° outside the wedge. BOSDR76A is 6° inside it. Those angles stay on this sketch. The spot is no longer a turn of BOSDR52A."),
    ]
    for top, height, title, body in cards:
        _box(slide, Inches(left), Inches(top), Inches(width), Inches(height), PAPER, LINE)
        _text(slide, Inches(left + 0.16), Inches(top + 0.08), Inches(width - 0.32), Inches(0.32), title, 15, NAVY, True)
        _text(slide, Inches(left + 0.16), Inches(top + 0.42), Inches(width - 0.32), Inches(height - 0.52), body, 12, INK)
    _footer(slide, page, pages)


def _lookdown_png() -> BytesIO:
    """Side view of look-down: height, distance, and the flat-ground angle."""
    import matplotlib

    matplotlib.use("Agg", force=False)
    import matplotlib.pyplot as plt
    from matplotlib.patches import Arc

    fig = plt.figure(figsize=(7.7, 6.28), dpi=160, facecolor="#f7f9fb")
    ax = fig.add_axes([0.06, 0.10, 0.90, 0.82])
    ax.set_facecolor("#f7f9fb")
    ax.set_xlim(-0.85, 6.55)
    ax.set_ylim(-1.15, 2.55)
    ax.axis("off")
    ax.plot([0.0, 6.15], [0.0, 0.0], color="#5c6b73", lw=1.6, zorder=2)
    ax.plot([0.0, 0.0], [0.0, 1.35], color="#1d3557", lw=4.0, solid_capstyle="butt", zorder=4)
    ax.plot([-0.16, 0.16], [1.35, 1.35], color="#1d3557", lw=3.0, solid_capstyle="butt", zorder=5)
    ax.scatter([0.0], [1.35], s=28, color="#1d3557", zorder=6)
    ax.annotate(
        "", xy=(-0.28, 1.28), xytext=(-0.28, 0.08),
        arrowprops=dict(arrowstyle="<->", color="#1d3557", lw=1.0), zorder=4,
    )
    ax.text(-0.38, 0.68, "28 m", ha="right", va="center", fontsize=11, color="#1d3557", fontweight="bold")
    ax.annotate(
        "", xy=(2.35, 1.35), xytext=(0.0, 1.35),
        arrowprops=dict(arrowstyle="-|>", color="#1f4e79", lw=2.2, mutation_scale=14), zorder=5,
    )
    ax.text(2.48, 1.52, "straight ahead", ha="left", va="center", fontsize=11, color="#1f4e79", fontweight="bold")
    ax.plot([0.0, 5.15], [1.35, 0.0], color="#8a8175", lw=1.5, ls=(0, (5, 3)), zorder=3)
    ax.add_patch(Arc((0.0, 1.35), 1.15, 1.15, angle=0, theta1=-16, theta2=0, color="#c0392b", lw=2.0, zorder=6))
    ax.annotate(
        "0.32°", xy=(0.62, 1.18), xytext=(1.05, 0.72),
        fontsize=12, color="#c0392b", fontweight="bold", ha="center", va="center",
        bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="#c0392b", lw=0.7),
        arrowprops=dict(arrowstyle="-", color="#c0392b", lw=0.7), zorder=8,
    )
    ax.plot([5.15, 5.15], [-0.08, 0.16], color="#c0392b", lw=7, solid_capstyle="round", zorder=5)
    ax.annotate(
        "bad spot", xy=(5.15, 0.12), xytext=(5.55, 0.62),
        fontsize=10, color="#7b1e16", fontweight="bold", ha="left", va="center",
        arrowprops=dict(arrowstyle="-", color="#c0392b", lw=0.8), zorder=8,
    )
    ax.annotate(
        "", xy=(5.15, -0.42), xytext=(0.0, -0.42),
        arrowprops=dict(arrowstyle="<->", color="#222", lw=1.1), zorder=4,
    )
    ax.text(2.55, -0.58, "about 5 km", ha="center", va="top", fontsize=11, color="#222", fontweight="bold")
    ax.text(
        3.05, -0.95, "Side view. The angle is drawn bigger than 0.32° so you can see it.",
        ha="center", va="top", fontsize=9, color="#5d6d7e",
    )
    ax.text(0.02, 2.28, "antenna", ha="left", va="bottom", fontsize=11, color="#1d3557", fontweight="bold")
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=160, facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return buf


def _annex_lookdown(prs: Presentation, page: int, pages: int) -> None:
    """One annex slide: look-down, in the same layout as the 12° slide."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _heading(slide, "Annex  ·  look-down")
    slide.shapes.add_picture(_lookdown_png(), Inches(0.18), Inches(0.72), Inches(7.7), Inches(6.28))
    left, width = 8.02, 4.98
    cards = [
        (0.76, 1.28, "What it means",
         "Look-down is how much the antenna has to look down to see the bad spot on the road."),
        (2.14, 1.85, "A person on a roof",
         "The bad spot is close to the building. The person looks down a lot.\n\nThe bad spot is far down the road. The person looks almost straight ahead."),
        (4.09, 2.55, "The formula",
         "look-down = tan⁻¹ (height ÷ distance)\n\nUse metres for both.\n28 m ÷ 5,000 m = 0.0056.\ntan⁻¹ (0.0056) = 0.32°.\nA small number means the spot is far. A bigger number means the spot is close."),
    ]
    for top, height, title, body in cards:
        _box(slide, Inches(left), Inches(top), Inches(width), Inches(height), PAPER, LINE)
        _text(slide, Inches(left + 0.16), Inches(top + 0.08), Inches(width - 0.32), Inches(0.30), title, 15, NAVY, True)
        _text(slide, Inches(left + 0.16), Inches(top + 0.40), Inches(width - 0.32), Inches(height - 0.50), body, 13, INK)
    _footer(slide, page, pages)


def _annex_rounding(prs: Presentation, page: int, pages: int) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _heading(slide, "Annex  ·  azimuth and tilt are whole degrees")
    rows = [
        ("What is rounded", "The proposed azimuth, E_tilt and M_tilt. The measured value in the dump is not changed."),
        ("Which way", "The nearest whole degree. 0.5 rounds up. 1.8° is shown as 2°. 0.9° is shown as 1°. 1.2° is shown as 1°."),
        ("A very small change", "If the nearest degree is the same as the degree it already has, the line says the tilt or azimuth stays."),
        ("Where it applies", "Every example in this deck, and the proposed value in the Excel workbook. The dump value is unchanged."),
        ("What does not move", "A 4th-sector azimuth and a new-site azimuth were already whole degrees. Downtilt of a far cell stays a step of 2°."),
    ]
    top = 0.95
    for label, body in rows:
        _box(slide, Inches(0.4), Inches(top), Inches(12.5), Inches(1.05), PAPER, LINE)
        _text(slide, Inches(0.58), Inches(top + 0.12), Inches(2.7), Inches(0.8), label, 15, NAVY, True, anchor=MSO_ANCHOR.MIDDLE)
        _text(slide, Inches(3.4), Inches(top + 0.14), Inches(9.2), Inches(0.78), body, 15, INK, anchor=MSO_ANCHOR.MIDDLE)
        top += 1.15
    _footer(slide, page, pages)


def _annex_rules(prs: Presentation, page: int, pages: int) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _heading(slide, "Annex  ·  how a solution is chosen")
    cards = [
        (GOLD, "Azimuth", "The solution comes from the nearest site. A sector inside 2.5 km is turned when it can cover the poor segment. A proposed azimuth is drawn as a blue dashed arm. A 4th sector is not used when that turn covers the spot."),
        (GREEN, "Tilt", "A nearby sector is tilted before a 4th sector is added. An overshooter, including a server on a layer other than L900, is downtilted by 1° only. Downtilt of a near sector that is not an overshooter stays within 2°."),
        (ORANGE, "4th sector", "Used only when no nearby sector can be tilted or turned onto the spot. The host is the nearest site inside 3 km. A farther site, or a site behind the nearest site, is not the host."),
        (PURPLE, "New site", "Used only when the nearest existing site is farther than 3 km. One L900 sector aims at the bad spot. The other two aim at the higher population around the site. The gap between any two sectors is at least 40°."),
        (TEAL, "On site EP Check", "Used when the nearest site already faces the red road, within 12°, and that sector is missing from the log while another sector of the same site is on air. The azimuth is not changed. The site is checked."),
    ]
    for index, (color, title, body) in enumerate(cards):
        col = index % 2
        row = index // 2
        left = 0.35 + col * 6.5
        top = 0.72 + row * 2.08
        _box(slide, Inches(left), Inches(top), Inches(6.25), Inches(1.96), PAPER, LINE)
        _box(slide, Inches(left), Inches(top), Inches(6.25), Inches(0.08), color)
        _text(slide, Inches(left + 0.18), Inches(top + 0.16), Inches(5.9), Inches(0.32), title, 16, NAVY, True)
        _text(slide, Inches(left + 0.18), Inches(top + 0.5), Inches(5.9), Inches(1.38), body, 13, INK)
    _footer(slide, page, pages)


def _annex_read(prs: Presentation, page: int, pages: int) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _heading(slide, "Annex  ·  how to read an example")
    items = [
        ("Red on the road", "The poor samples. The length beside the red is that red stretch, and it sits off the samples."),
        ("Orange circle", "The bad spot. A blank with no plot inside the circle is part of the same spot."),
        ("Yellow dashed line", "The cell that served the red samples. It starts at the end of that sector. It is not the proposed sector. The length is from the arm tip, so it is shorter than the site-centre distance."),
        ("Tilt on the dashed line", "When that cell is an overshooter, the line also carries the E_tilt change."),
        ("Orange arm", "A proposed 4th L900 sector, drawn from the existing site toward the spot. A turned sector keeps its current arm. The proposed azimuth is a blue dashed arm, labeled with the new degree and the size of the turn."),
        ("Purple arms", "A proposed new 3-sector site. Every arm is labeled with its azimuth."),
    ]
    for index, (title, body) in enumerate(items):
        col = index % 2
        row = index // 2
        left = 0.35 + col * 6.5
        top = 0.88 + row * 2.0
        _box(slide, Inches(left), Inches(top), Inches(6.25), Inches(1.85), PAPER, LINE)
        _text(slide, Inches(left + 0.22), Inches(top + 0.14), Inches(5.85), Inches(0.36), title, 16, NAVY, True)
        _text(slide, Inches(left + 0.22), Inches(top + 0.55), Inches(5.85), Inches(1.15), body, 14, INK)
    _footer(slide, page, pages)


def _annex_circle(prs: Presentation, page: int, pages: int) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _heading(slide, "Annex  ·  every red sample inside the circle")
    _text(
        slide, Inches(0.45), Inches(0.85), Inches(12.4), Inches(0.7),
        "Every red sample inside the orange circle is still checked. A far server, and a server on a layer other than L900, is an overshooter and is downtilted by 1° only, together with the nearest-site action.",
        16, INK,
    )
    rows = [
        ("Nearest site", "The suggestion is taken from the nearest site that can cover the poor segment. A farther site, and a site behind the nearest site, is not used while the nearest site can be tilted or turned."),
        ("Higher layer", "A serving cell on L1800, L2100, or L2600 is an overshooter. The serving line says so, and that cell is downtilted by 1° only."),
        ("Azimuth arm", "When the table proposes a new azimuth, the map keeps the dump arm and draws the proposed azimuth as a blue dashed arm, labeled with the new degree and the turn."),
        ("Impact", "When tilt or azimuth replaces a 4th sector, the suggestion states what the change does to the old bearing and to the poor segment."),
    ]
    top = 1.7
    for label, body in rows:
        _box(slide, Inches(0.45), Inches(top), Inches(12.4), Inches(1.15), PAPER, LINE)
        _text(slide, Inches(0.62), Inches(top + 0.14), Inches(2.8), Inches(0.85), label, 15, NAVY, True, anchor=MSO_ANCHOR.MIDDLE)
        _text(slide, Inches(3.5), Inches(top + 0.12), Inches(9.1), Inches(0.9), body, 14, INK, anchor=MSO_ANCHOR.MIDDLE)
        top += 1.25
    _footer(slide, page, pages)


def _annex_workbook(prs: Presentation, page: int, pages: int, groups: list[dict]) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _heading(slide, "Annex  ·  where the full set is")
    full = []
    partial = []
    for group in groups:
        name = f"{group['mode']} {SOLUTION_LABEL[group['solution']]}"
        shown = len(group["items"])
        if shown == group["spots"]:
            full.append(f"{name} ({shown})")
        else:
            partial.append(f"{name} shows {shown} of {group['spots']}")
    deck = "The examples above. "
    if full:
        deck += "Full sets: " + ", ".join(full) + ". "
    if partial:
        deck += "Samples: " + ", ".join(partial) + "."
    rows = [
        ("Excel v1.97 / PPT v2.00", "One Bad Spot sheet: Active Mode first, Scanner second. PPT Executive Summary: Active histograms + band/RSRP tables + Active bad-spot count and solution notes only."),
        ("This deck", deck),
        (f"Web v{EXCEL_VERSION}", "Feeder draws the idle feeder swaps. Click a site for the sectors. A three-sector rotation uses red, cyan and violet. A two-sector swap stays red and cyan, with the third arm yellow. Site names stay white with a dark edge. Active coverage layers refresh with --active-only; Idle stays as published."),
        ("RSRQ and SINR", "The coverage maps are in this deck. The workbook no longer has separate RSRQ or SINR bad-spot sheets. Poor RSRQ is at or below −20 dB. Poor SINR is at or below 0 dB."),
    ]
    top = 0.95
    for label, body in rows:
        _box(slide, Inches(0.4), Inches(top), Inches(12.5), Inches(1.35), PAPER, LINE)
        _text(slide, Inches(0.58), Inches(top + 0.18), Inches(2.5), Inches(1.0), label, 16, NAVY, True, anchor=MSO_ANCHOR.MIDDLE)
        _text(slide, Inches(3.2), Inches(top + 0.16), Inches(9.4), Inches(1.05), body, 15, INK, anchor=MSO_ANCHOR.MIDDLE)
        top += 1.48
    _footer(slide, page, pages)


def _feeder_payload() -> list[dict]:
    if not FEEDER_JSON.exists():
        raise SystemExit(f"Missing {FEEDER_JSON}")
    return json.loads(FEEDER_JSON.read_text())


def _feeder_overview(prs: Presentation, page: int, pages: int, payload: list[dict]):
    """First feeder slide: overview list of every swap / rotation."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _heading(slide, "Feeder swap  ·  overview")
    _text(
        slide, Inches(0.36), Inches(0.68), Inches(12.6), Inches(0.42),
        "Idle-mode feeder findings. Two sectors count when each is heard in the other's area. "
        "Three sectors count when that hearing goes around the site. Next slides: one map per site.",
        14, MUTED,
    )
    pairs = sum(1 for item in payload if item.get("kind") != "cycle")
    cycles = sum(1 for item in payload if item.get("kind") == "cycle")
    _text(
        slide, Inches(0.36), Inches(1.15), Inches(12.4), Inches(0.30),
        f"{len(payload)} sites   ·   {pairs} two-sector swaps   ·   {cycles} three-sector rotations",
        16, NAVY, True,
    )
    # Two-column cards
    left_x = [0.36, 6.85]
    top = 1.55
    col = 0
    for index, item in enumerate(payload, start=1):
        cycle = item.get("kind") == "cycle"
        x = left_x[col]
        _box(slide, Inches(x), Inches(top), Inches(6.1), Inches(0.78), PAPER, LINE)
        accent = RGBColor(0xD5, 0x00, 0xF9) if cycle else TEAL
        _box(slide, Inches(x), Inches(top), Inches(0.10), Inches(0.78), accent)
        label = "3-sector rotation" if cycle else "2-sector swap"
        _text(
            slide, Inches(x + 0.28), Inches(top + 0.08), Inches(5.6), Inches(0.28),
            f"{index}.  {item['site']}   ·   {label}",
            15, NAVY, True,
        )
        _text(
            slide, Inches(x + 0.28), Inches(top + 0.40), Inches(5.6), Inches(0.30),
            str(item.get("title") or ""),
            13, INK,
        )
        if col == 1:
            top += 0.92
            col = 0
        else:
            col = 1
    _footer(slide, page, pages)
    return slide


def _feeder_site_slide(prs: Presentation, item: dict, ordinal: int, total: int, page: int, pages: int):
    """One feeder-swap map per slide."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    cycle = item.get("kind") == "cycle"
    label = "3-sector rotation" if cycle else "2-sector swap"
    _heading(slide, f"Feeder swap  ·  {ordinal} of {total}  ·  {item['site']}")
    _text(
        slide, Inches(0.36), Inches(0.68), Inches(12.4), Inches(0.28),
        f"{label}   ·   {item.get('title') or ''}",
        14, MUTED,
    )
    image = FEEDER_DIR / f"{item['site']}.png"
    if not image.exists():
        raise SystemExit(f"Missing feeder map {image}")
    with Image.open(image) as im:
        aspect = im.width / im.height
    max_w, max_h = 12.5, 6.05
    width = max_w
    height = width / aspect
    if height > max_h:
        height = max_h
        width = height * aspect
    left = 0.40 + (max_w - width) / 2.0
    slide.shapes.add_picture(_jpeg(image, width=1400), Inches(left), Inches(1.05), Inches(width), Inches(height))
    _footer(slide, page, pages)
    return slide


def _feeder_section(prs: Presentation, page: int, pages: int) -> tuple[object, int]:
    payload = _feeder_payload()
    first = _feeder_overview(prs, page, pages, payload)
    page += 1
    for ordinal, item in enumerate(payload, start=1):
        _feeder_site_slide(prs, item, ordinal, len(payload), page, pages)
        page += 1
    return first, page


def _toc_blank(prs: Presentation, page: int, pages: int):
    """Opening contents slide — links filled after target slides exist."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _box(slide, 0, 0, prs.slide_width, prs.slide_height, WHITE)
    _heading(slide, "Contents")
    _text(
        slide, Inches(8.0), Inches(0.12), Inches(5.0), Inches(0.38),
        f"Bogura Drive Test Summary  ·  v{SUMMARY_VERSION}",
        14, WHITE, align=PP_ALIGN.RIGHT,
    )
    _text(
        slide, Inches(0.45), Inches(0.78), Inches(12.2), Inches(0.36),
        "Click a section to jump there.",
        16, MUTED,
    )
    _footer(slide, page, pages)
    return slide


def _finish_toc(slide, entries: list[tuple[str, str, object]]) -> None:
    """Fill TOC bullets and wire each title shape to its first section slide."""
    top = 1.18
    row_h = 0.62 if len(entries) >= 8 else (0.72 if len(entries) >= 7 else 0.86)
    title_size = 15 if len(entries) >= 8 else (16 if len(entries) >= 7 else 20)
    for index, (title, detail, target) in enumerate(entries, start=1):
        _box(slide, Inches(0.45), Inches(top), Inches(12.4), Inches(row_h), PAPER, LINE)
        _box(slide, Inches(0.45), Inches(top), Inches(0.10), Inches(row_h), NAVY)
        bullet = _text(
            slide, Inches(0.75), Inches(top + 0.04), Inches(11.8), Inches(0.30),
            f"{index}.  {title}",
            title_size, LINK, True,
        )
        for paragraph in bullet.text_frame.paragraphs:
            for run in paragraph.runs:
                run.font.underline = True
        if target is not None:
            bullet.click_action.target_slide = target
        _text(
            slide, Inches(0.95), Inches(top + 0.34), Inches(11.6), Inches(0.30),
            detail,
            12, MUTED,
        )
        top += row_h + 0.06


def _load_volte_findings() -> list[dict]:
    if not VOLTE_FINDINGS.exists():
        raise SystemExit(f"Missing {VOLTE_FINDINGS}")
    findings = json.loads(VOLTE_FINDINGS.read_text())
    if not findings:
        raise SystemExit("VoLTE Drop/Fail findings are empty")
    return findings


def _fit_panel_blocks(
    blocks: list[tuple[str, str]],
    panel_w: float,
    available: float,
    *,
    title_h: float = 0.20,
    gap: float = 0.08,
    size: int = 11,
    min_size: int = 8,
) -> tuple[list[tuple[str, str, float]], int]:
    """Shrink body text / truncate so Solution never overlaps Key L3 evidence."""

    def heights_for(size_pt: int, texts: list[str]) -> list[float]:
        out = []
        for text in texts:
            paragraphs = [p for p in str(text).split("\n") if p.strip()] or [""]
            lines = 0
            chars = max(28, int(panel_w * 11))
            for paragraph in paragraphs:
                lines += max(1, (len(paragraph) + chars - 1) // chars)
            body = (lines * size_pt * 1.18) / 72.0
            out.append(title_h + max(0.28, body))
        return out

    bodies = [str(value or "") for _, value in blocks]
    labels = [label for label, _ in blocks]
    use_size = size
    heights = heights_for(use_size, bodies)
    while use_size > min_size and sum(heights) + gap * (len(heights) - 1) > available:
        use_size -= 1
        heights = heights_for(use_size, bodies)

    # Still too tall: truncate longest blocks (usually Key L3 evidence) until it fits.
    budget = available - gap * (len(heights) - 1)
    for _ in range(80):
        if sum(heights) <= budget + 1e-6:
            break
        idx = max(range(len(heights)), key=lambda i: heights[i])
        if heights[idx] <= title_h + 0.32:
            break
        text = bodies[idx]
        parts = [p for p in text.split("\n") if p.strip()]
        if len(parts) > 1:
            bodies[idx] = "\n".join(parts[:-1]) + "\n…"
        elif len(text) > 48:
            bodies[idx] = text[: max(24, len(text) // 2)].rstrip() + "…"
        else:
            break
        heights = heights_for(use_size, bodies)

    # Final proportional squeeze if still over
    total = sum(heights) + gap * max(0, len(heights) - 1)
    if total > available and total > 0:
        scale = available / total
        heights = [max(title_h + 0.24, h * scale) for h in heights]

    fitted = [(labels[i], bodies[i], heights[i]) for i in range(len(blocks))]
    return fitted, use_size


def _l3_line_kind(line: str) -> str:
    """gsm | drop | normal — shared with Excel via analyze_volte_rca when available."""
    try:
        import analyze_volte_rca as rca

        return rca.classify_l3_line(line)
    except Exception:
        s = str(line or "")
        if any(
            k in s
            for k in (
                "measObjectGERAN",
                "GSM-MR",
                "measResultListGERAN",
                "eventB2",
                "SRVCC to GERAN",
                "GSM serving RXLEV",
            )
        ):
            return "gsm"
        low = s.lower()
        if any(k in low for k in ("bye", "cancel", "disconnect", "channel release", "connectionrelease", "reestablishmentreject")):
            return "drop"
        return "normal"


def _pick_l3_summary_lines(evidence: str, max_lines: int = 10) -> list[str]:
    """Keep Key L3 summary in time order. Reserve LTE cov + GSM cov + HO + drop."""
    lines = [ln.strip() for ln in str(evidence or "").split("\n") if ln.strip()]
    if len(lines) <= max_lines:
        return lines

    def _clock_key(ln: str) -> float:
        m = re.search(r"(\d{2}:\d{2}:\d{2}\.\d+)", ln)
        if not m:
            return 0.0
        hh, mm, rest = m.group(1).split(":")
        return int(hh) * 3600 + int(mm) * 60 + float(rest)

    def _take(pred, n: int, pool: list[str]) -> list[str]:
        hit = [ln for ln in pool if pred(ln)]
        if len(hit) <= n:
            return hit
        # earliest + mid + latest within the class
        if n == 1:
            return [hit[len(hit) // 2]]
        if n == 2:
            return [hit[0], hit[-1]]
        return [hit[0], hit[len(hit) // 2], hit[-1]][:n]

    # Reserved buckets so coverage is never squeezed out by HO/drop lines.
    chosen: list[str] = []
    chosen += _take(lambda ln: "LTE-MR" in ln, 3, lines)
    chosen += _take(lambda ln: "GSM serving RXLEV" in ln or "measResultListGERAN" in ln, 2, lines)
    chosen += _take(
        lambda ln: any(k in ln for k in ("MobilityFromEUTRA", "Handover Complete", "Handover Command")),
        4,
        lines,
    )
    chosen += _take(lambda ln: _l3_line_kind(ln) == "drop", 4, lines)
    seen = set(chosen)
    remain = max_lines - 1 - len(seen)
    if remain > 0:
        filler = [ln for ln in lines if ln not in seen]
        head_n = remain // 2
        tail_n = remain - head_n
        chosen.extend(filler[:head_n] + (filler[-tail_n:] if tail_n else []))
    picked = sorted(set(chosen), key=_clock_key)
    return picked[:max_lines]


def _l3_chars_per_row(width_in: float, size: int) -> int:
    """Conservative chars that fit one row at this width (no mid-word cut)."""
    return max(28, int(width_in * (96 / max(8, size))))


def _l3_wrap_chunks(text: str, width_in: float, size: int) -> list[str]:
    """Wrap one L3 message into complete rows. The chunks join back to the full text."""
    raw = " ".join(str(text or "").split())
    if not raw:
        return ["—"]
    chars = _l3_chars_per_row(width_in, size)
    if len(raw) <= chars:
        return [raw]
    chunks: list[str] = []
    start = 0
    while start < len(raw):
        if len(raw) - start <= chars:
            chunks.append(raw[start:])
            break
        window = raw[start : start + chars]
        sp = window.rfind(" ")
        if sp >= max(12, chars // 3):
            chunks.append(window[:sp])
            start += sp + 1
        else:
            chunks.append(window)
            start += chars
    return chunks


def _draw_colored_l3_lines(
    slide,
    lines: list[str],
    left: float,
    top: float,
    width: float,
    max_bottom: float,
    *,
    size: int = 9,
    line_h: float = 0.22,
    max_chars: int = 92,
) -> list[str]:
    """Draw complete L3 messages in order. Return messages that did not fit.

    Never cuts a message with an ellipsis. A message is drawn only when every
    wrapped row fits above max_bottom.
    """
    del max_chars  # kept so older callers still import; wrapping replaces truncation
    y = top
    pending = [ln for ln in lines if str(ln).strip()]
    while pending:
        chunks = _l3_wrap_chunks(pending[0], width, size)
        need = line_h * len(chunks)
        if y + need > max_bottom + 0.01:
            break
        ln = pending.pop(0)
        kind = _l3_line_kind(ln)
        if kind == "gsm":
            color, bold = GSM_INK, True
        elif kind == "drop":
            color, bold = DROP_RED, True
        else:
            color, bold = INK, False
        for chunk in chunks:
            shape = _text(
                slide, Inches(left), Inches(y), Inches(width), Inches(line_h - 0.02),
                chunk, size, color, bold,
            )
            try:
                shape.text_frame.word_wrap = False
            except Exception:
                pass
            y += line_h
    return pending


def _text_tight(slide, left, top, width, height, text: str, size: int, color: RGBColor,
                bold: bool = False, align=PP_ALIGN.LEFT):
    """Panel body text with zero paragraph gaps (prevents overflow past the shape)."""
    shape = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = shape.text_frame
    frame.word_wrap = True
    frame.auto_size = None
    frame.margin_left = Emu(0)
    frame.margin_right = Emu(0)
    frame.margin_top = Emu(0)
    frame.margin_bottom = Emu(0)
    try:
        frame._txBody.bodyPr.set("anchor", "t")
    except Exception:
        pass
    lines = str(text).split("\n") or [""]
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    paragraph.space_before = Pt(0)
    paragraph.space_after = Pt(0)
    _set_run(paragraph.add_run(), lines[0], size, color, bold)
    for line in lines[1:]:
        paragraph = frame.add_paragraph()
        paragraph.alignment = align
        paragraph.space_before = Pt(0)
        paragraph.space_after = Pt(0)
        _set_run(paragraph.add_run(), line, size, color, bold)
    return shape


def _clip_lines_to_height(text: str, width_in: float, height_in: float, *, size_pt: int = 9) -> str:
    """Keep only as many wrapped lines as fit inside height_in (inches).

    Conservative: underestimate chars/line and overestimate line height so PPT
    word-wrap never paints past the shape (visual spill = overlap).
    """
    # Empirically tight for Calibri-like PPT wrap in a ~5.2" panel
    chars = max(18, int(width_in * 6.2))
    line_h = (size_pt * 1.45) / 72.0
    max_lines = max(1, int((height_in - 0.04) / line_h))
    raw = [ln.strip() for ln in str(text or "").replace("\r", "").split("\n") if ln.strip()]
    if not raw:
        return "—"
    wrapped: list[str] = []
    for para in raw:
        if len(para) <= chars:
            wrapped.append(para)
        else:
            # Soft-wrap long bullets so height estimate matches PPT wrap
            start = 0
            while start < len(para):
                chunk = para[start : start + chars]
                if start + chars < len(para):
                    # break on space when possible
                    sp = chunk.rfind(" ")
                    if sp >= max(12, chars // 3):
                        chunk = chunk[:sp]
                        start += sp + 1
                    else:
                        start += chars
                else:
                    start = len(para)
                wrapped.append(chunk)
        if len(wrapped) >= max_lines:
            break
    truncated = len(wrapped) > max_lines or sum(len(p) for p in raw) > sum(len(p) for p in wrapped[:max_lines]) + 5
    wrapped = wrapped[:max_lines]
    if truncated and wrapped and not wrapped[-1].endswith("…"):
        wrapped[-1] = wrapped[-1][: max(8, len(wrapped[-1]) - 1)].rstrip() + "…"
    return "\n".join(wrapped)


def _clear_yes_tokens(text: str) -> str:
    """Rewrite bare YES RCA tokens into full readable sentences."""
    t = str(text or "")
    reps = (
        ("YES — HO to GSM completed", "HO to GSM completed"),
        ("YES — dropped AFTER call already on GSM", "Dropped AFTER call already on GSM"),
        ("YES — dropped AFTER HO to GSM", "Dropped AFTER HO to GSM"),
        ("YES — dropped AFTER", "Dropped AFTER"),
        ("HO to GSM YES", "HO to GSM completed"),
        ("YES dropped AFTER on GSM:", "Dropped AFTER call already on GSM via"),
        ("YES dropped AFTER on GSM", "Dropped AFTER call already on GSM"),
    )
    for a, b in reps:
        t = t.replace(a, b)
    return t


def _ppt_root_full(root: str) -> str:
    """Full Root cause for under-map band: clear bullets, no bare YES, no ellipsis shortening."""
    root = _clear_yes_tokens(root)
    lines: list[str] = []
    for ln in str(root or "").split("\n"):
        s = ln.strip().lstrip("• ").strip()
        if not s:
            continue
        if "|" in s and re.match(r"^[AB]:\s*", s):
            side, rest = s.split(":", 1)
            parts = [p.strip() for p in rest.split("|") if p.strip()]
            for i, part in enumerate(parts):
                part = part.replace("MobilityFromEUTRA then RR Handover Complete", "Handover Complete")
                if i == 0:
                    lines.append(f"• {side.strip()}: {part}")
                else:
                    lines.append(f"• {side.strip()}: {part}")
        else:
            s = s.replace("MobilityFromEUTRA then RR Handover Complete", "Handover Complete")
            lines.append(f"• {s}")
    return "\n".join(lines) if lines else "—"


def _solution_lines_full(solution: str) -> list[str]:
    """Numbered full Solution lines — never ellipsis-truncated."""
    raw = str(solution or "").replace("\r", "")
    # Flatten bullet + numbered mixtures into clauses
    chunks: list[str] = []
    for ln in raw.replace("•", "\n").split("\n"):
        ln = ln.strip()
        if not ln:
            continue
        # Split "1) ... 2) ..." glued on one line
        parts = re.split(r"(?=\d+\)\s*)", ln)
        for p in parts:
            p = re.sub(r"^\d+\)\s*", "", p.strip()).strip(" •")
            if p:
                chunks.append(p)
    if not chunks and raw.strip():
        chunks = [raw.strip()]
    return [f"{i}) {c}" for i, c in enumerate(chunks, 1)] if chunks else ["—"]


def _fit_lines_no_ellipsis(text: str, width_in: float, height_in: float, *, size_pt: int = 9) -> tuple[str, str]:
    """Return (fitted, remainder). Fits whole lines only — never adds … truncation."""
    chars = max(28, int(width_in * 10.8))
    line_h = (size_pt * 1.28) / 72.0
    max_lines = max(1, int((height_in - 0.02) / line_h))
    raw = [ln.strip() for ln in str(text or "").replace("\r", "").split("\n") if ln.strip()]
    if not raw:
        return "—", ""
    wrapped: list[str] = []
    src_idx = 0
    for i, para in enumerate(raw):
        pieces: list[str] = []
        if len(para) <= chars:
            pieces = [para]
        else:
            start = 0
            while start < len(para):
                chunk = para[start : start + chars]
                if start + chars < len(para):
                    sp = chunk.rfind(" ")
                    if sp >= max(12, chars // 3):
                        chunk = chunk[:sp]
                        start += sp + 1
                    else:
                        start += chars
                else:
                    start = len(para)
                pieces.append(chunk)
        if len(wrapped) + len(pieces) <= max_lines:
            wrapped.extend(pieces)
            src_idx = i + 1
        else:
            # Keep whole remaining paragraphs for the overflow slide
            break
    fitted = "\n".join(wrapped) if wrapped else ""
    remainder = "\n".join(raw[src_idx:])
    return fitted, remainder


def _clip_lines_to_height_wide(text: str, width_in: float, height_in: float, *, size_pt: int = 9) -> str:
    """Clip for wide under-map Root band (more chars/line than the right panel)."""
    chars = max(48, int(width_in * 11.5))
    line_h = (size_pt * 1.32) / 72.0
    max_lines = max(2, int((height_in - 0.04) / line_h))
    raw = [ln.strip() for ln in str(text or "").replace("\r", "").split("\n") if ln.strip()]
    if not raw:
        return "—"
    # Prefer story lines first
    def _prio(ln: str) -> int:
        low = ln.lower()
        if "ho to gsm" in low or "dropped after" in low:
            return 0
        if "triggered srvcc" in low or "→ srvcc" in low or "srvcc" in low:
            return 1
        if "rxlev" in low or "channel type" in low:
            return 2
        return 3

    ordered = sorted(raw, key=_prio)
    # But keep chronological-ish: trigger first, then A/B
    trigger = [ln for ln in raw if "triggered" in ln.lower() or (ln.startswith("•") and "srvcc" in ln.lower() and "ho to gsm" not in ln.lower())]
    sides = [ln for ln in raw if re.match(r"^•?\s*[AB]:", ln)]
    other = [ln for ln in raw if ln not in trigger and ln not in sides]
    ordered = trigger + sides + other
    wrapped: list[str] = []
    for para in ordered:
        if len(para) <= chars:
            wrapped.append(para)
        else:
            start = 0
            while start < len(para) and len(wrapped) < max_lines:
                chunk = para[start : start + chars]
                if start + chars < len(para):
                    sp = chunk.rfind(" ")
                    if sp >= max(20, chars // 3):
                        chunk = chunk[:sp]
                        start += sp + 1
                    else:
                        start += chars
                else:
                    start = len(para)
                wrapped.append(chunk)
        if len(wrapped) >= max_lines:
            break
    if len(ordered) > len(wrapped) and wrapped and not wrapped[-1].endswith("…"):
        wrapped[-1] = wrapped[-1][: max(12, len(wrapped[-1]) - 1)].rstrip() + "…"
    return "\n".join(wrapped[:max_lines])


def _clip_root_keep_story(root: str, width_in: float, height_in: float, *, size_pt: int = 9) -> str:
    """Clip Root cause but always keep LTE trigger + HO completed + drop-after-GSM lines."""
    raw = [ln for ln in str(root or "").split("\n") if ln.strip()]
    if not raw:
        return "—"

    def important(ln: str) -> bool:
        low = ln.lower()
        return any(
            k in low
            for k in (
                "triggered srvcc",
                "→ srvcc",
                "ho to gsm",
                "handover complete",
                "dropped after",
                "gsm coverage",
                "rxlev",
                "rxqual",
                "channel type not implemented",
                "re-establishment",
            )
        )

    must = [ln for ln in raw if important(ln)]
    rest = [ln for ln in raw if ln not in must]
    ordered = must + rest
    clipped = _clip_lines_to_height("\n".join(ordered), width_in, height_in, size_pt=size_pt)
    kept = clipped.split("\n")
    missing = [ln for ln in must if not any(ln[:36] in k for k in kept)]
    if missing:
        clipped = _clip_lines_to_height("\n".join(must + rest), width_in, height_in, size_pt=size_pt)
    return clipped


def _shape_box_inches(shape) -> tuple[float, float, float, float]:
    """Return (left, top, right, bottom) in inches for a shape."""
    left = float(shape.left) / 914400.0
    top = float(shape.top) / 914400.0
    width = float(shape.width) / 914400.0
    height = float(shape.height) / 914400.0
    return left, top, left + width, top + height


def _boxes_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float], pad: float = 0.02) -> bool:
    al, at, ar, ab = a
    bl, bt, br, bb = b
    return not (ar <= bl + pad or br <= al + pad or ab <= bt + pad or bb <= at + pad)


def _box_contains(outer: tuple[float, float, float, float], inner: tuple[float, float, float, float], tol: float = 0.03) -> bool:
    ol, ot, orr, ob = outer
    il, it, ir, ib = inner
    return ol <= il + tol and ot <= it + tol and orr + tol >= ir and ob + tol >= ib


def assert_drop_fail_panel_no_overlap(slide, *, panel_left: float = DROP_PANEL_LEFT - 0.05) -> None:
    """Fail build if right-panel content bands overlap (When / Solution / Key L3).

    Shapes fully inside another (e.g. Solution title inside the yellow box) are OK.
    """
    boxes: list[tuple[str, tuple[float, float, float, float]]] = []
    for shape in slide.shapes:
        try:
            left, top, right, bottom = _shape_box_inches(shape)
        except Exception:
            continue
        if right < panel_left:
            continue
        if bottom < 0.55 or top > 7.15:
            continue
        if (right - left) < 0.15 or (bottom - top) < 0.08:
            continue
        label = ""
        if getattr(shape, "has_text_frame", False):
            label = (shape.text_frame.text or "").strip().split("\n")[0][:40]
        boxes.append((label or str(getattr(shape, "shape_type", "shape")), (left, top, right, bottom)))
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i][1], boxes[j][1]
            if _box_contains(a, b) or _box_contains(b, a):
                continue
            if _boxes_overlap(a, b):
                raise SystemExit(
                    f"Drop/Fail panel overlap: '{boxes[i][0]}' overlaps '{boxes[j][0]}' "
                    f"({a} vs {b}). Fix layout before publishing."
                )


def _drop_fail_needs_full_text_slide(finding: dict) -> bool:
    """True when Solution or Root will not fit cleanly on the overview slide."""
    sol = "\n".join(_solution_lines_full(str(finding.get("solution") or "")))
    root = _ppt_root_full(str(finding.get("root_cause") or ""))
    # Overview budgets (must match _drop_fail_slide layout)
    _fitted_s, rem_s = _fit_lines_no_ellipsis(sol, DROP_PANEL_W - 0.20, 1.55, size_pt=9)
    _fitted_r, rem_r = _fit_lines_no_ellipsis(root, 7.15, 2.15, size_pt=9)
    return bool(rem_s.strip() or rem_r.strip() or len(sol) > 180 or len(root) > 420)


def _drop_fail_slide(
    prs: Presentation,
    finding: dict,
    ordinal: int,
    total: int,
    page: int,
    pages: int,
    *,
    part: int = 1,
    parts: int = 2,
):
    """Drop/Fail overview: Drop/fail UP; chart|map; FULL Root under map; FULL Solution (no …)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    status = str(finding.get("call_status") or "Call")
    accent = ORANGE if status.lower().startswith("drop") else DROP_RED
    _box(slide, 0, 0, prs.slide_width, Inches(0.56), NAVY)
    _box(slide, 0, 0, Inches(0.12), Inches(0.56), accent)
    sid = finding.get("session_id_a")
    _text(
        slide, Inches(0.28), Inches(0.08), Inches(12.6), Inches(0.40),
        f"Call Dropped / Failed Analysis    ·    {ordinal} of {total}    ·    {status}  ·  Session {sid}    ·    {part}/{parts} RCA",
        17, WHITE, True,
    )

    side_text = str(finding.get("drop_fail_label") or finding.get("drop_fail_side") or "")
    side_short = " ".join(str(side_text).split())

    # --- Drop / fail side UP (under title, above chart) ---
    _box(slide, Inches(0.20), Inches(0.60), Inches(7.35), Inches(0.42), PAPER, LINE)
    _text(slide, Inches(0.28), Inches(0.62), Inches(1.55), Inches(0.18), "Drop / fail side", 11, accent, True)
    _text_tight(slide, 0.28, 0.80, 7.15, 0.20, side_short or "—", 11, INK)

    # Chart|map shorter so Root band can hold the full HO / GSM story
    combo = Path(str(finding.get("combo_path") or ""))
    if not combo.exists():
        combo = Path(str(finding.get("plot_path") or ""))
    chart_top = 1.08
    chart_h = 3.35
    if combo.exists():
        slide.shapes.add_picture(
            _jpeg(combo, width=1500), Inches(0.20), Inches(chart_top), Inches(7.35), Inches(chart_h)
        )
    else:
        _text(slide, Inches(0.28), Inches(1.2), Inches(7.0), Inches(0.4), f"Missing plot: {combo}", 14, ORANGE)

    # --- Root cause under chart|map (clear bullets; remainder goes to full-text slide) ---
    root_top = chart_top + chart_h + 0.08
    root_box_h = 7.00 - root_top
    root_full = _ppt_root_full(str(finding.get("root_cause") or ""))
    contrib = str(finding.get("contributing") or "").strip()
    if contrib:
        c_lines = [ln.strip().lstrip("• ").strip() for ln in contrib.split("\n") if ln.strip()]
        extra = []
        for ln in c_lines[:5]:
            low = ln.lower()
            if any(k in low for k in ("ho completed", "gsm", "2g", "srvcc", "re-establishment", "rxlev", "rxqual", "after call", "dropped after")):
                extra.append(f"• {_clear_yes_tokens(ln)}")
        if extra:
            root_full = root_full + "\n" + "\n".join(extra)
    root_fit, root_rem = _fit_lines_no_ellipsis(root_full, 7.15, root_box_h - 0.30, size_pt=9)
    if root_rem.strip() and parts >= 3:
        root_show = (root_fit + "\n• Remaining root-cause lines are written in full on the last slide of this call.").strip()
    else:
        # Prefer showing full root; if somehow still over, full-text slide carries it
        root_show = root_full if not root_rem.strip() else root_fit
    _box(slide, Inches(0.20), Inches(root_top), Inches(7.35), Inches(root_box_h), PAPER, LINE)
    _text(slide, Inches(0.28), Inches(root_top + 0.04), Inches(7.15), Inches(0.20), "Root cause (detail)", 12, accent, True)
    _text_tight(slide, 0.28, root_top + 0.26, 7.15, root_box_h - 0.32, root_show or "—", 9, INK)

    # --- Right panel: When + FULL Solution + Key L3 summary ---
    panel = DROP_PANEL_LEFT
    panel_w = DROP_PANEL_W
    gap = 0.08
    when = str(finding.get("time") or "")
    cat = str(finding.get("primary_category") or "")
    evidence = str(finding.get("key_evidence") or "")
    sol_lines = _solution_lines_full(str(finding.get("solution") or ""))
    solution_full = "\n".join(sol_lines)

    y = DROP_PANEL_TOP
    when_title_h, when_body_h = 0.17, 0.36
    _text(slide, Inches(panel), Inches(y), Inches(panel_w), Inches(when_title_h), "When / category", 11, accent, True)
    _text_tight(slide, panel, y + when_title_h, panel_w, when_body_h, f"{when}\n{cat}", 10, INK)
    y += when_title_h + when_body_h + gap

    # Solution gets the big yellow band — full text, no char/line ellipsis
    sol_title_h = 0.17
    # Leave ~1.35" for Key L3 summary (full L3 is on the L3 slide)
    sol_body_h = max(1.35, min(1.85, DROP_PANEL_BOTTOM - y - 0.17 - 1.35 - gap - 0.06))
    solution_h = sol_title_h + sol_body_h + 0.06
    sol_fit, sol_rem = _fit_lines_no_ellipsis(solution_full, panel_w - 0.20, sol_body_h - 0.04, size_pt=9)
    if sol_rem.strip() and parts >= 3:
        sol_show = (sol_fit + "\nRemaining solution lines are written in full on the last slide of this call.").strip()
    else:
        sol_show = solution_full if not sol_rem.strip() else sol_fit

    _box(slide, Inches(panel), Inches(y), Inches(panel_w), Inches(solution_h), YELLOW, LINE)
    _text(
        slide, Inches(panel + 0.08), Inches(y + 0.02), Inches(panel_w - 0.12), Inches(sol_title_h),
        "Solution (full)", 11, accent, True,
    )
    _text_tight(
        slide, panel + 0.08, y + sol_title_h + 0.02, panel_w - 0.12, sol_body_h - 0.02,
        sol_show, 9, INK,
    )
    y += solution_h + gap

    l3_title_h = 0.17
    _text(
        slide, Inches(panel), Inches(y), Inches(panel_w), Inches(l3_title_h),
        "Key L3 evidence (summary)", 11, accent, True,
    )
    y += l3_title_h + 0.02
    l3_body_h = max(0.8, DROP_PANEL_BOTTOM - y)
    line_h = 0.175
    max_l3 = max(3, int((l3_body_h - 0.02) / line_h))
    ev_lines = _pick_l3_summary_lines(evidence, max_lines=max_l3)
    # Reserve one row for a complete continuation sentence when messages remain.
    remain = _draw_colored_l3_lines(
        slide, ev_lines, panel, y, panel_w - 0.08,
        max_bottom=min(DROP_PANEL_BOTTOM, y + l3_body_h) - 0.20,
        size=8, line_h=line_h,
    )
    if remain:
        _text(
            slide, Inches(panel), Inches(min(DROP_PANEL_BOTTOM, y + l3_body_h) - 0.18),
            Inches(panel_w), Inches(0.18),
            "Every remaining L3 message is written in full on the following slides.",
            8, MUTED,
        )

    _footer(slide, page, pages)
    assert_drop_fail_panel_no_overlap(slide)
    return slide


def _drop_fail_full_text_slide(
    prs: Presentation,
    finding: dict,
    ordinal: int,
    total: int,
    page: int,
    pages: int,
    *,
    part: int = 3,
    parts: int = 3,
):
    """Dedicated slide: complete Solution + complete Root (never truncated)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    status = str(finding.get("call_status") or "Call")
    accent = ORANGE if status.lower().startswith("drop") else DROP_RED
    _box(slide, 0, 0, prs.slide_width, Inches(0.56), NAVY)
    _box(slide, 0, 0, Inches(0.12), Inches(0.56), accent)
    sid = finding.get("session_id_a")
    _text(
        slide, Inches(0.28), Inches(0.08), Inches(12.6), Inches(0.40),
        f"Full RCA text    ·    {ordinal} of {total}    ·    {status}  ·  Session {sid}    ·    {part}/{parts}",
        17, WHITE, True,
    )

    sol = "\n".join(_solution_lines_full(str(finding.get("solution") or "")))
    root = _ppt_root_full(str(finding.get("root_cause") or ""))
    # Only append contributing lines that add new facts (avoid duplicate / overflow)
    contrib = _clear_yes_tokens(str(finding.get("contributing") or "").strip())
    if contrib:
        root_l = root.lower()
        extras = []
        for ln in contrib.split("\n"):
            body = ln.strip().lstrip("• ").strip()
            if not body:
                continue
            key = body[:48].lower()
            if key and key not in root_l and not any(key[:28] in r for r in root_l.split("\n")):
                extras.append(f"• {body}")
        if extras:
            root = root + "\n" + "\n".join(extras)

    # Solution band sized to content; Root gets the rest of the slide
    sol_lines_est = max(4, len(sol.split("\n")) * 2)
    sol_body_h = min(2.10, max(1.15, sol_lines_est * 0.22))
    sol_box_h = sol_body_h + 0.42
    _box(slide, Inches(0.22), Inches(0.64), Inches(12.9), Inches(sol_box_h), YELLOW, LINE)
    _text(
        slide, Inches(0.32), Inches(0.70), Inches(12.6), Inches(0.24),
        "Solution (complete — not shortened)", 13, accent, True,
    )
    _text_tight(slide, 0.32, 1.00, 12.6, sol_body_h, sol, 12, INK)

    root_top = 0.64 + sol_box_h + 0.10
    root_box_h = 7.00 - root_top
    _box(slide, Inches(0.22), Inches(root_top), Inches(12.9), Inches(root_box_h), PAPER, LINE)
    _text(
        slide, Inches(0.32), Inches(root_top + 0.06), Inches(12.6), Inches(0.24),
        "Root cause (complete — not shortened)", 13, accent, True,
    )
    # Prefer 11pt; drop to 9pt if needed so nothing is clipped mid-sentence
    root_h = root_box_h - 0.36
    fit11, rem11 = _fit_lines_no_ellipsis(root, 12.6, root_h, size_pt=11)
    if rem11.strip():
        fit9, rem9 = _fit_lines_no_ellipsis(root, 12.6, root_h, size_pt=9)
        if rem9.strip():
            # Last resort: two columns at 9pt
            lines = [ln for ln in root.split("\n") if ln.strip()]
            mid = (len(lines) + 1) // 2
            left, right = "\n".join(lines[:mid]), "\n".join(lines[mid:])
            _text_tight(slide, 0.32, root_top + 0.34, 6.2, root_h, left, 9, INK)
            _text_tight(slide, 6.70, root_top + 0.34, 6.2, root_h, right, 9, INK)
        else:
            _text_tight(slide, 0.32, root_top + 0.34, 12.6, root_h, root, 9, INK)
    else:
        _text_tight(slide, 0.32, root_top + 0.34, 12.6, root_h, root, 11, INK)

    _footer(slide, page, pages)
    return slide


def _clock_sort_key(ln: str) -> float:
    m = re.search(r"(\d{2}:\d{2}:\d{2}\.\d+)", ln)
    if not m:
        return 0.0
    hh, mm, rest = m.group(1).split(":")
    return int(hh) * 3600 + int(mm) * 60 + float(rest)


def _finding_l3_lines(finding: dict) -> list[str]:
    """Every L3 message for this call, time order, nothing dropped."""
    detail = str(finding.get("detailed_l3_evidence") or finding.get("key_evidence") or "")
    lines = [ln.strip() for ln in detail.split("\n") if ln.strip()]
    blob = "\n".join(lines)
    for side, key in (("A", "gsm_events_a"), ("B", "gsm_events_b")):
        for e in finding.get(key) or []:
            text = str(e).strip()
            if text and text not in blob:
                lines.append(f"• [{side}] {text}")
                blob += "\n" + text
    lines.sort(key=_clock_sort_key)
    return lines


# Side-by-side L3: 6pt fits the longest message on one row in a half-slide column.
L3_AB_FONT = 6
L3_AB_LINE_H = 0.145
L3_AB_TOP = 1.52
L3_AB_BOTTOM = 7.02
L3_AB_LEFT = 0.16
L3_AB_COL_W = 6.45


def _l3_side(line: str) -> str:
    body = str(line or "").strip().lstrip("• ").strip()
    if body.startswith("[A]"):
        return "A"
    if body.startswith("[B]"):
        return "B"
    return ""


def _l3_display(line: str) -> str:
    """Message text without the party tag (the column header already says A or B)."""
    body = str(line or "").strip().lstrip("• ").strip()
    for prefix in ("[A] ", "[B] "):
        if body.startswith(prefix):
            return body[len(prefix):]
    return body


def _ab_timeline(lines: list[str]) -> list[tuple[str, str]]:
    """One row per message, time order. ('A'|'B', full message)."""
    ordered = sorted([ln for ln in lines if str(ln).strip()], key=_clock_sort_key)
    rows: list[tuple[str, str]] = []
    for ln in ordered:
        side = _l3_side(ln) or "A"
        rows.append((side, _l3_display(ln)))
    return rows


def _l3_rows_per_page() -> int:
    return max(8, int((L3_AB_BOTTOM - L3_AB_TOP) / L3_AB_LINE_H))


def _chunk_l3_pages(finding_or_lines) -> list[list[tuple[str, str]]]:
    """Pages of time-ordered A/B rows. Accepts a finding dict or a line list."""
    if isinstance(finding_or_lines, dict):
        lines = _finding_l3_lines(finding_or_lines)
    else:
        lines = list(finding_or_lines or [])
    rows = _ab_timeline(lines)
    if not rows:
        return [[]]
    n = _l3_rows_per_page()
    return [rows[i : i + n] for i in range(0, len(rows), n)]


def _drop_fail_l3_page_count(finding: dict) -> int:
    return len(_chunk_l3_pages(finding))


def _l3_observation(finding: dict) -> str:
    """Short note above the A|B columns: what this call shows, in full sentences."""
    root = _ppt_root_full(str(finding.get("root_cause") or ""))
    bullets = [ln.lstrip("• ").strip() for ln in root.split("\n") if ln.strip()]
    # First trigger sentence, then one HO / drop sentence per side if present.
    picked: list[str] = []
    for ln in bullets:
        low = ln.lower()
        if not picked and ("srvcc" in low or "coverage" in low or "failed" in low or "rf" in low):
            picked.append(ln)
            continue
        if "dropped after" in low or "ho to gsm completed" in low:
            picked.append(ln)
        if len(picked) >= 3:
            break
    if not picked and bullets:
        picked = bullets[:2]
    story = " ".join(picked)
    guide = (
        "A party is the left column and B party is the right column, both in time order. "
        "A blank line on one side means that party had no message at that time. "
        "The red box marks where the call dropped or failed."
    )
    return f"{story}\n{guide}" if story else guide


def _drop_mark_window(finding: dict) -> tuple[float, float] | None:
    """Time span that contains the call drop/fail clear (from the first-clear label)."""
    times = [
        _clock_sort_key(t)
        for t in re.findall(r"\d{2}:\d{2}:\d{2}\.\d+", str(finding.get("drop_fail_label") or ""))
    ]
    if not times:
        return None
    return min(times) - 1.0, max(times) + 4.0


def _is_call_drop_line(text: str, window: tuple[float, float] | None) -> bool:
    """True for the clear itself (Disconnect, Channel Release, SIP BYE/CANCEL, RRC release)."""
    if _l3_line_kind(text) != "drop":
        return False
    if window is None:
        return True
    return window[0] <= _clock_sort_key(text) <= window[1]


def _drop_fail_l3_detail_slide(
    prs: Presentation,
    finding: dict,
    ordinal: int,
    total: int,
    page: int,
    pages: int,
    *,
    rows: list[tuple[str, str]],
    l3_idx: int,
    l3_n: int,
    part: int = 2,
    parts: int = 2,
):
    """A party | B party, same time order. Small font so each message fits on one row."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    status = str(finding.get("call_status") or "Call")
    accent = ORANGE if status.lower().startswith("drop") else DROP_RED
    _box(slide, 0, 0, prs.slide_width, Inches(0.50), NAVY)
    _box(slide, 0, 0, Inches(0.12), Inches(0.50), accent)
    sid = finding.get("session_id_a")
    _text(
        slide, Inches(0.24), Inches(0.06), Inches(12.8), Inches(0.38),
        f"Detail L3    ·    {ordinal} of {total}    ·    {status}  ·  Session {sid}"
        f"    ·    A | B time order    ·    L3 {l3_idx}/{l3_n}    ·    {part}/{parts}",
        15, WHITE, True,
    )

    note = _l3_observation(finding) if l3_idx == 1 else (
        "Continued in time order. A party stays on the left, B party on the right. "
        "The red box marks where the call dropped or failed."
    )
    _box(slide, Inches(0.16), Inches(0.56), Inches(13.02), Inches(0.62), YELLOW, LINE)
    _text_tight(slide, 0.26, 0.58, 12.82, 0.56, note, 10, INK)

    # Column headers
    _box(slide, Inches(L3_AB_LEFT), Inches(1.24), Inches(L3_AB_COL_W), Inches(0.24), NAVY, LINE)
    _text(slide, Inches(L3_AB_LEFT + 0.08), Inches(1.26), Inches(L3_AB_COL_W - 0.12), Inches(0.20), "A party", 11, WHITE, True)
    right = L3_AB_LEFT + L3_AB_COL_W + 0.10
    _box(slide, Inches(right), Inches(1.24), Inches(L3_AB_COL_W), Inches(0.24), NAVY, LINE)
    _text(slide, Inches(right + 0.08), Inches(1.26), Inches(L3_AB_COL_W - 0.12), Inches(0.20), "B party", 11, WHITE, True)

    drop_window = _drop_mark_window(finding)
    y = L3_AB_TOP
    if not rows:
        _text(slide, Inches(0.28), Inches(y), Inches(12), Inches(0.3), "No Layer 3 messages were captured for this call.", 12, MUTED)
    for side, text in rows:
        if y + L3_AB_LINE_H > L3_AB_BOTTOM + 0.01:
            raise SystemExit(
                f"L3 A|B page overflow for session {sid} ({l3_idx}/{l3_n}). "
                "Add another slide instead of cutting the message."
            )
        kind = _l3_line_kind(text)
        is_drop = _is_call_drop_line(text, drop_window)
        if is_drop:
            color, bold = DROP_RED, True
        elif kind == "gsm":
            color, bold = GSM_INK, True
        else:
            color, bold = INK, False
        x = L3_AB_LEFT if side == "A" else right
        if is_drop:
            mark = _box(
                slide, Inches(x + 0.02), Inches(y), Inches(L3_AB_COL_W - 0.04), Inches(L3_AB_LINE_H - 0.01),
                RGBColor(0xFD, 0xED, 0xEC), DROP_RED,
            )
            mark.line.width = Pt(1.5)
        shape = _text(
            slide, Inches(x + 0.04), Inches(y), Inches(L3_AB_COL_W - 0.08), Inches(L3_AB_LINE_H),
            text, L3_AB_FONT, color, bold,
        )
        try:
            shape.text_frame.word_wrap = False
        except Exception:
            pass
        y += L3_AB_LINE_H

    _footer(slide, page, pages)
    return slide


def _l3_section_summary() -> list[tuple]:
    from collections import Counter, OrderedDict
    from openpyxl import load_workbook

    if not L3_REPORT.exists():
        raise SystemExit(f"Missing {L3_REPORT}")
    wb = load_workbook(L3_REPORT, data_only=True)
    ws = wb["Comparison"]
    by_sec: OrderedDict[str, Counter] = OrderedDict()
    for row in list(ws.iter_rows(values_only=True))[1:]:
        if not row or not row[0]:
            continue
        sec = str(row[0])
        status = str(row[5] or "").strip()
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
    rows = [("Section", "Parameters", "Different", "Robi only", "GP only", "Same")]
    totals = Counter()
    for sec, c in by_sec.items():
        rows.append((sec, c["Parameters"], c["Different"], c["Robi only"], c["GP only"], c["Same"]))
        for key in ("Parameters", "Different", "Robi only", "GP only", "Same"):
            totals[key] += c[key]
    rows.append(("Total", totals["Parameters"], totals["Different"], totals["Robi only"], totals["GP only"], totals["Same"]))
    return rows


def _l3_data_slide(prs: Presentation, page: int, pages: int):
    """Layer 3 message analysis for Data — Robi vs GP parameter summary."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _heading(slide, "L3 Parameter Benchmark Vs competitor")
    _text(
        slide, Inches(0.36), Inches(0.68), Inches(12.4), Inches(0.40),
        "Robi vs Grameenphone dominant L3 settings (Bogura Active). Full Differences table is in Excel · L3 parameter report.",
        14, MUTED,
    )
    summary = _l3_section_summary()
    headers = summary[0]
    body = summary[1:]
    col_w = [2.6, 1.35, 1.35, 1.35, 1.2, 1.2]
    left0 = 0.40
    top = 1.20
    row_h = 0.28
    x = left0
    for width, head in zip(col_w, headers):
        _box(slide, Inches(x), Inches(top), Inches(width), Inches(row_h), YELLOW, LINE)
        _text(slide, Inches(x + 0.04), Inches(top + 0.02), Inches(width - 0.08), Inches(row_h - 0.04), str(head), 12, NAVY, True)
        x += width
    top += row_h
    for i, row in enumerate(body):
        x = left0
        fill = PAPER if i % 2 == 0 else WHITE
        if row[0] == "Total":
            fill = RGBColor(0xE8, 0xF0, 0xF8)
        for col_i, (width, value) in enumerate(zip(col_w, row)):
            _box(slide, Inches(x), Inches(top), Inches(width), Inches(row_h), fill, LINE)
            color = NAVY
            if row[0] != "Total" and col_i in (2, 3, 4) and isinstance(value, int) and value > 0:
                color = ORANGE
            _text(
                slide, Inches(x + 0.04), Inches(top + 0.02), Inches(width - 0.08), Inches(row_h - 0.04),
                str(value), 11, color, row[0] == "Total",
            )
            x += width
        top += row_h

    notes = (
        "Main gaps: Idle mode (s-NonIntraSearch 54 vs 10 dB; t300 1000 vs 200 ms). "
        "Connected A3 matches; Event A4 differs (Robi −124 dBm sparse vs GP −116 dBm). "
        "Frame: TDD sa2; ssp7 (Robi) vs ssp5 (GP)."
    )
    _text(slide, Inches(0.40), Inches(top + 0.20), Inches(12.2), Inches(0.70), notes, 14, INK)
    _footer(slide, page, pages)
    return slide


def _l3_volte_slides(prs: Presentation, page: int, pages: int) -> tuple[object, int]:
    """Layer 3 VoLTE call analysis — scorecard + Robi vs Best (BL) ladders."""
    first = None

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    first = slide
    _heading(slide, "VoLTE Call Flow Analysis Vs competitor")
    _text(
        slide, Inches(0.36), Inches(0.68), Inches(12.4), Inches(0.36),
        "Target: Robi vs Best. For VoLTE setup, Best = Banglalink (BL).",
        15, MUTED,
    )
    scorecard = [
        ("Scenario", "Robi", "Best (BL)", "Robi − BL", "Verdict"),
        ("UE-B idle, paged", "2.49 s", "2.29 s", "+0.19 s", "BL slightly ahead"),
        ("UE-B connected, not paged", "3.05 s", "0.76 s", "+2.29 s", "BL best — large gap"),
        ("Median CST (on-net)", "2.87 s", "0.84 s", "+2.03 s", "BL best"),
        ("Gap 1: INVITE → UE-B (conn.)", "2.02 s", "0.34 s", "+1.68 s", "IMS/core before page"),
        ("Gap 2: late QCI-1 A / 183", "0.72 s", "0.09 s", "+0.62 s", "Bearer starts late"),
    ]
    col_w = [3.4, 1.5, 1.6, 1.6, 3.4]
    left0, top, row_h = 0.40, 1.15, 0.34
    for i, row in enumerate(scorecard):
        x = left0
        for width, value in zip(col_w, row):
            fill = NAVY if i == 0 else (PAPER if i % 2 == 0 else WHITE)
            color = WHITE if i == 0 else (ORANGE if i > 0 and width == col_w[3] and str(value).startswith("+") else INK)
            _box(slide, Inches(x), Inches(top), Inches(width), Inches(row_h), fill, LINE)
            _text(
                slide, Inches(x + 0.06), Inches(top + 0.04), Inches(width - 0.10), Inches(row_h - 0.06),
                str(value), 13, color, i == 0 or (i > 0 and width == col_w[0]),
            )
            x += width
        top += row_h
    suggestions = (
        "Suggestions: (1) Bring caller QCI-1 under ~200 ms (Rx/Gx: P-CSCF → PCRF → PGW). "
        "(2) Shorten INVITE → paging for idle called UE. "
        "(3) Match BL: start A bearer right after INVITE. "
        "(4) Do not tune ring/answer delay — already similar across operators."
    )
    _box(slide, Inches(0.40), Inches(top + 0.25), Inches(12.4), Inches(1.15), YELLOW, LINE)
    _text(slide, Inches(0.55), Inches(top + 0.35), Inches(12.1), Inches(0.28), "Suggestion to improve VoLTE CST", 16, NAVY, True)
    _text(slide, Inches(0.55), Inches(top + 0.70), Inches(12.1), Inches(0.55), suggestions, 13, INK)
    _footer(slide, page, pages)
    page += 1

    for title, path in (
        ("Volte Call Flow  ·  UE-B idle, paged  ·  Robi vs Best (BL)", FLOW_IDLE),
        ("Volte Call Flow  ·  UE-B connected  ·  Robi vs Best (BL)", FLOW_CONN),
    ):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        _heading(slide, title)
        if not path.exists():
            raise SystemExit(f"Missing PPT flow image {path} — build output/plots/ppt_volte_flow first")
        with Image.open(path) as im:
            aspect = im.width / im.height
        # Fill almost the full content area so ladders stay readable.
        max_w, max_h = 12.7, 6.30
        width = max_w
        height = width / aspect
        if height > max_h:
            height = max_h
            width = height * aspect
        left = (13.333 - width) / 2.0
        top = 0.62 + (6.40 - height) / 2.0
        slide.shapes.add_picture(_jpeg(path, width=2000), Inches(left), Inches(top), Inches(width), Inches(height))
        _footer(slide, page, pages)
        page += 1

    return first, page


KPI_SLIDES = [
    {
        "title": "RSRP",
        "rule": "Idle is the best server per sweep. Active keeps the strongest RSRP at each location. A bad spot is a 50 m median below −120 dBm.",
        "idle": PLOTS / "excel_route_rsrp.png",
        "active": PLOTS / "excel_route_rsrp_active.png",
        "idle_stats": [("Median", "−78.8 dBm"), ("−95 to 0", "90.2%"), ("−110 to −95", "9.0%"), ("Below −120", "0.2%, 142"), ("Bad spots", "26")],
        "active_stats": [("Median", "−98.4 dBm"), ("−95 to 0", "39.5%"), ("−110 to −95", "47.0%"), ("Below −120", "0.4%, 1,062"), ("Bad spots", "97")],
        "legend": [("#008000", "−95 to 0"), ("#00FF00", "−110 to −95"), ("#FFFF00", "−115 to −110"), ("#FF6666", "−120 to −115"), ("#FF0000", "below −120")],
    },
    {
        "title": "RSRQ",
        "rule": "RSRQ comes from the same row as the plotted RSRP. Poor is at or below −20 dB. The red colour on the map is the wider bin, −30 to −17.",
        "idle": PLOTS / "excel_route_rsrq.png",
        "active": PLOTS / "excel_route_rsrq_active.png",
        "idle_stats": [("Median", "−11.8 dB"), ("−10 to 0", "4.0%"), ("−17 to −10", "92.8%"), ("−30 to −17", "3.2%"), ("At or below −20", "1.7%")],
        "active_stats": [("Median", "−9.7 dB"), ("−10 to 0", "55.4%"), ("−17 to −10", "43.2%"), ("−30 to −17", "1.4%"), ("At or below −20", "0.2%")],
        "legend": [("#00FF00", "−10 to 0"), ("#FFFF00", "−17 to −10"), ("#FF0000", "−30 to −17")],
    },
    {
        "title": "SINR",
        "rule": "SINR comes from the same row as the plotted RSRP. Idle has a value on 60,874 samples. Active has a value on 277,699. Poor is at or below 0 dB.",
        "idle": PLOTS / "excel_route_sinr.png",
        "active": PLOTS / "excel_route_sinr_active.png",
        "idle_stats": [("Median", "9.9 dB"), ("15 and above", "27.4%"), ("5 to 15", "45.2%"), ("0 to 5", "17.5%"), ("At or below 0", "10.0%")],
        "active_stats": [("Median", "8.1 dB"), ("15 and above", "20.8%"), ("5 to 15", "44.7%"), ("0 to 5", "21.8%"), ("At or below 0", "13.1%")],
        "legend": [("#0070C0", "15 and above"), ("#00B050", "10 to 15"), ("#00B0F0", "5 to 10"), ("#FFFF00", "0 to 5"), ("#FF6600", "−5 to 0"), ("#FF0000", "below −5")],
    },
]


def _render_exec_hists() -> None:
    """Active Mode Executive histograms: same map-legend colours as Excel Cover.

    Bars are green / yellow / red (and SINR blues) by the coverage-map bins, with
    a legend on each chart. Do not replace these with a single navy fill.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd

    from merge_and_analyze import (
        ACTIVE_MERGED,
        MAP_RSRP_COLORS,
        MAP_RSRP_LABELS,
        MAP_RSRQ_COLORS,
        MAP_RSRQ_LABELS,
        MAP_SINR_COLORS,
        MAP_SINR_LABELS,
        load_active_merged,
        rsrp_map_class,
        rsrq_map_class,
        select_active_report,
        sinr_map_class,
        strongest_location,
        style_axes,
    )

    EXEC_HIST_DIR.mkdir(parents=True, exist_ok=True)
    if not ACTIVE_MERGED.exists():
        missing = [name for name, path in EXEC_HIST.items() if not path.exists()]
        if missing:
            raise SystemExit(f"Missing {ACTIVE_MERGED} and histogram(s) {missing}")
        print(f"Reusing existing Active histograms under {EXEC_HIST_DIR.relative_to(ROOT)}")
        return
    plotted = strongest_location(select_active_report(load_active_merged()))
    if plotted is None or plotted.empty:
        raise SystemExit("No Active Robi M-PCell rows for Executive histograms")

    specs = [
        (
            "RSRP",
            plotted["RSRP"],
            rsrp_map_class,
            MAP_RSRP_LABELS,
            MAP_RSRP_COLORS,
            np.arange(-140, -48, 2),
            "Active RSRP",
            "RSRP (dBm)",
            "RSRP",
            (-140, -50),
        ),
        (
            "RSRQ",
            plotted["RSRQ"],
            rsrq_map_class,
            MAP_RSRQ_LABELS,
            MAP_RSRQ_COLORS,
            np.arange(-24, -2.5, 0.5),
            "Active RSRQ",
            "RSRQ (dB)",
            "RSRQ",
            (-24, -3),
        ),
        (
            "SINR",
            plotted["SINR"],
            sinr_map_class,
            MAP_SINR_LABELS,
            MAP_SINR_COLORS,
            np.arange(-15, 31, 1),
            "Active SINR",
            "SINR (dB)",
            "SINR",
            (-15, 30),
        ),
    ]
    # Readable legend on the small PPT cards (Cover charts use the same bins).
    def _one(ax, values, classifier, labels, colors, bins, title, xlabel, legend_title, xlim):
        v = pd.to_numeric(values, errors="coerce")
        cls = classifier(v)
        bottom = np.zeros(len(bins) - 1)
        widths = np.diff(bins)
        for lab, color in zip(labels, colors):
            counts, _ = np.histogram(v[cls == lab].dropna(), bins=bins)
            ax.bar(
                bins[:-1],
                counts,
                width=widths,
                align="edge",
                bottom=bottom,
                color=color,
                edgecolor="none",
                label=lab,
            )
            bottom += counts
        ax.legend(title=legend_title, fontsize=8, title_fontsize=9, loc="upper right", framealpha=0.92)
        style_axes(ax, title, xlabel, "Samples")
        ax.set_xlim(*xlim)
        ax.grid(False)
        ax.set_facecolor("white")
        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)

    for name, values, classifier, labels, colors, bins, title, xlabel, legend_title, xlim in specs:
        fig, ax = plt.subplots(figsize=(5.4, 3.0), dpi=160)
        _one(ax, values, classifier, labels, colors, bins, title, xlabel, legend_title, xlim)
        fig.tight_layout(pad=0.35)
        out = EXEC_HIST[name]
        fig.savefig(out, dpi=160, facecolor="white")
        plt.close(fig)
        print(f"Wrote {out.relative_to(ROOT)}")

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 3.6), dpi=160)
    for ax, (_name, values, classifier, labels, colors, bins, title, xlabel, legend_title, xlim) in zip(axes, specs):
        _one(ax, values, classifier, labels, colors, bins, title, xlabel, legend_title, xlim)
    fig.suptitle("Active Mode — RSRP / RSRQ / SINR histograms", fontsize=12, fontweight="bold", y=1.02)
    fig.tight_layout()
    combined = EXEC_HIST_DIR / "active_kpi_histograms.png"
    fig.savefig(combined, dpi=160, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print(f"Wrote {combined.relative_to(ROOT)}")


def _load_cst_findings() -> list[dict]:
    if not CST_FINDINGS.exists():
        raise SystemExit(f"Missing {CST_FINDINGS}. Run build_cst_rca.py first.")
    findings = json.loads(CST_FINDINGS.read_text())
    chosen = [f for f in findings if f.get("ppt")]
    chosen.sort(key=lambda f: f.get("ppt_order", 0))
    if len(chosen) != 15:
        raise SystemExit(f"Expected 15 VoLTE CST ANALYSIS slides, found {len(chosen)}")
    return chosen


def _cst_summary_slide(prs: Presentation, page: int, pages: int, chosen: list[dict], heading: str = "VoLTE CST ANALYSIS") -> None:
    import publish_cst_analysis as cstmod

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _heading(slide, heading)
    _text(
        slide, Inches(0.36), Inches(0.62), Inches(12.6), Inches(0.32),
        "A-party completed calls. VoLTE and SRVCC together. SRVCC starts on VoLTE.",
        14, MUTED,
    )
    summary = cstmod._summary_rows(cstmod._completed_a(cstmod._load()))
    headers = ["Operator", "Calls", "VoLTE", "SRVCC", "Median", "Average", "≥ 5 s", "Share", "Longest"]
    col_w = [2.1, 1.15, 1.15, 1.1, 1.15, 1.2, 1.05, 1.0, 1.2]
    top = 1.05
    x = 0.40
    for width, head in zip(col_w, headers):
        _box(slide, Inches(x), Inches(top), Inches(width), Inches(0.32), NAVY, LINE)
        _text(slide, Inches(x + 0.04), Inches(top + 0.04), Inches(width - 0.08), Inches(0.24), head, 11, WHITE, True)
        x += width
    top += 0.32
    for item in summary:
        values = [
            item["operator"], f"{item['n']:,}", f"{item['volte']:,}", f"{item['srvcc']:,}",
            f"{item['median']:.3f} s", f"{item['mean']:.3f} s", f"{item['slow']}",
            f"{item['share'] * 100:.1f}%", f"{item['longest']:.3f} s",
        ]
        x = 0.40
        fill = RGBColor(0xFD, 0xED, 0xEC) if item["operator"] == "Robi" else PAPER
        for width, value in zip(col_w, values):
            _box(slide, Inches(x), Inches(top), Inches(width), Inches(0.30), fill, LINE)
            _text(slide, Inches(x + 0.04), Inches(top + 0.03), Inches(width - 0.08), Inches(0.24), value, 12, INK, item["operator"] == "Robi")
            x += width
        top += 0.30
    counts: dict[str, int] = {}
    all_findings = json.loads(CST_FINDINGS.read_text())
    for finding in all_findings:
        counts[finding["title"]] = counts.get(finding["title"], 0) + 1
    top += 0.16
    _text(slide, Inches(0.40), Inches(top), Inches(12.2), Inches(0.28), "All 51 Robi calls of 5 seconds or more", 16, NAVY, True)
    top += 0.32
    for title, n in counts.items():
        _text(slide, Inches(0.50), Inches(top), Inches(10.5), Inches(0.26), title, 13, INK)
        _text(slide, Inches(11.2), Inches(top), Inches(1.4), Inches(0.26), str(n), 13, NAVY, True)
        top += 0.28
    delays = [f["timing"]["a_to_b"] for f in all_findings if f.get("timing", {}).get("a_to_b") is not None]
    b_csts = [f["timing"]["b_cst"] for f in all_findings if f.get("timing", {}).get("b_cst") is not None]
    delays_sorted = sorted(delays)
    b_sorted = sorted(b_csts)
    note = (
        f"On {len(delays)} paired calls, the median wait from A start to B start is "
        f"{delays_sorted[len(delays_sorted)//2]:.3f} s, and the median B setup after it starts is "
        f"{b_sorted[len(b_sorted)//2]:.3f} s. "
        "Layer 3 details are not available for the A party and B party analysis. "
        "They will be added later, after the Layer 3 details are received. "
        "The next slides show 15 calls from the shortest setup to the longest: "
        "the 5 longest setups from 5 s to 10 s, all 5 setups from 10 s to 15 s, "
        "and the 5 longest setups of 15 s and above."
    )
    _text(slide, Inches(0.40), Inches(6.15), Inches(12.4), Inches(0.95), note, 13, INK)
    _footer(slide, page, pages)


def _load_csfb_findings() -> list[dict]:
    if not CSFB_FINDINGS.exists():
        raise SystemExit(f"Missing {CSFB_FINDINGS}. Run build_csfb_rca.py first.")
    findings = json.loads(CSFB_FINDINGS.read_text())
    findings = sorted(findings, key=lambda item: (float(item["cst"]), item["time"]))
    if len(findings) != 8:
        raise SystemExit(f"Expected 8 CSFB CST calls over 8 s, found {len(findings)}")
    for finding in findings:
        finding["ppt_heading"] = "CSFB CST ANALYSIS"
        finding["ppt_group"] = "over 8 s"
    return findings


def _csfb_summary_slide(prs: Presentation, page: int, pages: int, findings: list[dict]) -> None:
    import build_csfb_rca as csfbmod

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _heading(slide, "CSFB CST ANALYSIS")
    _text(
        slide, Inches(0.36), Inches(0.62), Inches(12.6), Inches(0.32),
        "A-party CSFB calls with setup over 8 seconds. Call Mode CSFB only.",
        14, MUTED,
    )
    summary = csfbmod.summary_rows(csfbmod.load_csfb())
    headers = ["Operator", "Calls", "Median", "Average", "> 8 s", "Share", "Longest"]
    col_w = [2.3, 1.3, 1.5, 1.5, 1.3, 1.3, 1.6]
    top = 1.05
    x = 0.40
    for width, head in zip(col_w, headers):
        _box(slide, Inches(x), Inches(top), Inches(width), Inches(0.32), NAVY, LINE)
        _text(slide, Inches(x + 0.04), Inches(top + 0.04), Inches(width - 0.08), Inches(0.24), head, 11, WHITE, True)
        x += width
    top += 0.32
    for item in summary:
        values = [
            item["operator"],
            f"{item['n']:,}",
            "—" if item["median"] is None else f"{item['median']:.3f} s",
            "—" if item["mean"] is None else f"{item['mean']:.3f} s",
            str(item["slow"]),
            f"{item['share'] * 100:.1f}%",
            "—" if item["longest"] is None else f"{item['longest']:.3f} s",
        ]
        x = 0.40
        fill = RGBColor(0xFD, 0xED, 0xEC) if item["operator"] == "Robi" else PAPER
        for width, value in zip(col_w, values):
            _box(slide, Inches(x), Inches(top), Inches(width), Inches(0.30), fill, LINE)
            _text(slide, Inches(x + 0.04), Inches(top + 0.03), Inches(width - 0.08), Inches(0.24), value, 12, INK, item["operator"] == "Robi")
            x += width
        top += 0.30
    counts: dict[str, int] = {}
    for finding in findings:
        counts[finding["title"]] = counts.get(finding["title"], 0) + 1
    top += 0.16
    _text(slide, Inches(0.40), Inches(top), Inches(12.2), Inches(0.28), "All 8 Robi CSFB calls over 8 seconds", 16, NAVY, True)
    top += 0.32
    for title, n in counts.items():
        _text(slide, Inches(0.50), Inches(top), Inches(10.5), Inches(0.26), title, 13, INK)
        _text(slide, Inches(11.2), Inches(top), Inches(1.4), Inches(0.26), str(n), 13, NAVY, True)
        top += 0.28
    note = (
        "The summary counts completed A-party CSFB calls. "
        "The 8 call slides include every Robi A-party CSFB setup over 8 seconds, including the System Release. "
        "Layer 3 details are not available for these CSFB sessions. "
        "They will be added later, after the CSFB Layer 3 details are received. "
        "The next slides show all 8 calls from the shortest setup to the longest."
    )
    _text(slide, Inches(0.40), Inches(6.15), Inches(12.4), Inches(0.95), note, 13, INK)
    _footer(slide, page, pages)


def _csfb_front_summary_slide(prs: Presentation, page: int, pages: int, findings: list[dict]) -> object:
    counts: dict[str, int] = {}
    for finding in findings:
        counts[finding["title"]] = counts.get(finding["title"], 0) + 1
    colors = [DROP_RED, ORANGE, GOLD, TEAL, PURPLE, GREEN, NAVY]
    rows = []
    mix = []
    total = len(findings) or 1
    for index, (title, count) in enumerate(counts.items()):
        color = colors[index % len(colors)]
        rows.append((
            [title, str(count), f"{100 * count / total:.0f}%", "This cause is written on the call slides."],
            color,
        ))
        mix.append((title[:16], count, color))
    longest = max(float(item["cst"]) for item in findings)
    return _highlight_summary(
        prs, page, pages,
        title="CSFB CST Summary",
        corner="Calls over 8 s",
        hero_label="Calls over 8 s",
        hero_value=str(len(findings)),
        hero_note=f"Longest setup {longest:.3f} s",
        mix_title="Cause mix",
        mix=mix,
        headers=["Cause", "Calls", "Share", "What it means"],
        widths=[3.70, 1.15, 1.15, 6.55],
        rows=rows,
        total_row=["All long CSFB setups", str(len(findings)), "100%", "The deck shows every Robi CSFB setup over 8 seconds."],
        note=(
            "These are Robi A-party CSFB calls with setup over 8 seconds. "
            "Layer 3 details are not available for these CSFB sessions. "
            "They will be added later, after the CSFB Layer 3 details are received. "
            "Each call slide shows the call flow, the coverage chart and map, the reason, and the solution."
        ),
        link_text="Open CSFB CST analysis",
    )


def _cst_overview_slide(prs, finding: dict, ordinal: int, total: int, page: int, pages: int) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _box(slide, 0, 0, prs.slide_width, Inches(0.52), NAVY)
    _box(slide, 0, 0, Inches(0.12), Inches(0.52), DROP_RED)
    _text(
        slide, Inches(0.28), Inches(0.06), Inches(12.6), Inches(0.40),
        f"{finding.get('ppt_heading', 'VoLTE CST ANALYSIS')}    ·    {finding.get('ppt_group', '')}    ·    {ordinal} of {total}    ·    {finding['cst']:.3f} s    ·    1/4",
        16, WHITE, True,
    )
    _box(slide, Inches(0.18), Inches(0.58), Inches(7.40), Inches(0.42), PAPER, LINE)
    _text(slide, Inches(0.26), Inches(0.60), Inches(7.2), Inches(0.18), "Cause", 11, DROP_RED, True)
    _text_tight(slide, 0.26, 0.76, 7.2, 0.22, finding["title"], 12, INK)
    combo = Path(finding["combo"])
    if combo.exists():
        slide.shapes.add_picture(_jpeg(combo, width=1500), Inches(0.18), Inches(1.06), Inches(7.40), Inches(3.15))
    root_top = 4.28
    root_h = 2.55
    timing = finding.get("timing", {})
    short_reason = " ".join(
        part for part in (timing.get("sentence", ""), finding["coverage"]["sentence"]) if part
    )
    root_fit, root_rem = _fit_lines_no_ellipsis(short_reason, 7.15, root_h - 0.32, size_pt=10)
    root_show = root_fit if not root_rem.strip() else (
        root_fit + "\nThe full reason is written on the last slide of this call."
    ).strip()
    _box(slide, Inches(0.18), Inches(root_top), Inches(7.40), Inches(root_h), PAPER, LINE)
    _text(slide, Inches(0.26), Inches(root_top + 0.02), Inches(7.2), Inches(0.20), "Reason", 12, DROP_RED, True)
    _text_tight(slide, 0.26, root_top + 0.24, 7.15, root_h - 0.30, root_show, 10, INK)

    panel, panel_w = DROP_PANEL_LEFT, DROP_PANEL_W
    y = 0.58
    _text(slide, Inches(panel), Inches(y), Inches(panel_w), Inches(0.18), "When / call", 11, DROP_RED, True)
    _text_tight(
        slide, panel, y + 0.18, panel_w, 0.55,
        f"{finding['time']}\n{finding['mode']}, called side {finding['bside']}\nSession {finding['session']}",
        11, INK,
    )
    y = 1.40
    sol_h = 2.15
    short_solution = finding["solution"].split(". ")[0].rstrip(".") + "."
    sol_fit, sol_rem = _fit_lines_no_ellipsis(short_solution, panel_w - 0.16, sol_h - 0.28, size_pt=11)
    sol_show = (sol_fit + "\nThe full solution is written on the last slide of this call.").strip()
    _box(slide, Inches(panel), Inches(y), Inches(panel_w), Inches(sol_h), YELLOW, LINE)
    _text(slide, Inches(panel + 0.08), Inches(y + 0.04), Inches(panel_w - 0.12), Inches(0.20), "Solution", 12, DROP_RED, True)
    _text_tight(slide, panel + 0.08, y + 0.26, panel_w - 0.16, sol_h - 0.32, sol_show, 11, INK)
    y = 3.65
    _text(slide, Inches(panel), Inches(y), Inches(panel_w), Inches(0.20), "Key evidence", 12, DROP_RED, True)
    evidence_lines = finding["evidence"][:3]
    evidence = "\n".join(f"• {line}" for line in evidence_lines)
    ev_fit, ev_rem = _fit_lines_no_ellipsis(evidence, panel_w - 0.08, 2.70, size_pt=10)
    ev_show = ev_fit if not ev_rem.strip() else (
        ev_fit + "\nThe full evidence is on the last slide of this call."
    ).strip()
    _text_tight(slide, panel, y + 0.22, panel_w, 3.05, ev_show, 10, INK)
    _footer(slide, page, pages)
    assert_drop_fail_panel_no_overlap(slide)


def _cst_flow_slide(prs, finding: dict, ordinal: int, total: int, page: int, pages: int) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    label = finding.get("ppt_heading", "VoLTE CST")
    _heading(slide, f"{label} call flow    ·    {ordinal} of {total}    ·    {finding['cst']:.3f} s    ·    2/4")
    path = Path(finding["ladder"])
    if not path.exists():
        raise SystemExit(f"Missing call flow {path}")
    with Image.open(path) as im:
        aspect = im.width / im.height
    max_w, max_h = 12.6, 6.15
    width = max_w
    height = width / aspect
    if height > max_h:
        height = max_h
        width = height * aspect
    left = (13.333 - width) / 2
    slide.shapes.add_picture(_jpeg(path, width=1800), Inches(left), Inches(0.70), Inches(width), Inches(height))
    _footer(slide, page, pages)


def _cst_detail_slide(prs, finding: dict, ordinal: int, total: int, page: int, pages: int) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    label = finding.get("ppt_heading", "VoLTE CST")
    _heading(slide, f"{label} evidence    ·    {ordinal} of {total}    ·    {finding['cst']:.3f} s    ·    3/4")
    _text(
        slide, Inches(0.36), Inches(0.58), Inches(12.5), Inches(0.36),
        "A party is on the left and B party is on the right, in one time order. The red row is the A-party alert.",
        13, MUTED,
    )
    top = 1.00
    _box(slide, Inches(0.30), Inches(top), Inches(6.30), Inches(0.32), NAVY)
    _box(slide, Inches(6.70), Inches(top), Inches(6.30), Inches(0.32), NAVY)
    _text(slide, Inches(0.40), Inches(top + 0.02), Inches(6.0), Inches(0.28), "A party", 14, WHITE, True)
    _text(slide, Inches(6.80), Inches(top + 0.02), Inches(6.0), Inches(0.28), "B party", 14, WHITE, True)
    top += 0.36
    for event in finding["events"]:
        height = 0.52
        fill = RGBColor(0xFD, 0xED, 0xEC) if event["red"] else PAPER
        line = DROP_RED if event["red"] else LINE
        _box(slide, Inches(0.30), Inches(top), Inches(6.30), Inches(height), fill, line)
        _box(slide, Inches(6.70), Inches(top), Inches(6.30), Inches(height), fill, line)
        if event.get("a"):
            _text_tight(slide, 0.40, top + 0.04, 6.05, height - 0.08, event["a"], 11, DROP_RED if event["red"] else INK)
        if event.get("b"):
            _text_tight(slide, 6.80, top + 0.04, 6.05, height - 0.08, event["b"], 11, INK)
        top += height + 0.06
    timing = finding.get("timing", {}).get("sentence", "")
    _text_tight(slide, 0.36, top, 12.5, 0.70, timing, 12, INK)
    _footer(slide, page, pages)


def _cst_close_slide(prs, finding: dict, ordinal: int, total: int, page: int, pages: int) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    label = finding.get("ppt_heading", "VoLTE CST")
    _heading(slide, f"{label} reason    ·    {ordinal} of {total}    ·    {finding['cst']:.3f} s    ·    4/4")
    _text(slide, Inches(0.36), Inches(0.58), Inches(12.5), Inches(0.22), "Reason", 13, DROP_RED, True)
    _text_tight(slide, 0.36, 0.80, 12.5, 2.15, finding["reason"], 11, INK)
    _text(slide, Inches(0.36), Inches(3.00), Inches(12.5), Inches(0.22), "Solution", 13, DROP_RED, True)
    _text_tight(slide, 0.36, 3.22, 12.5, 1.55, finding["solution"], 11, INK)
    _text(slide, Inches(0.36), Inches(4.82), Inches(12.5), Inches(0.22), "Key evidence", 13, DROP_RED, True)
    evidence = "\n".join(finding["evidence"])
    _text_tight(slide, 0.36, 5.04, 12.5, 1.95, evidence, 10, INK)
    _footer(slide, page, pages)


def _link_label(slide, text: str, top: float = 6.72) -> None:
    link = _text(slide, Inches(0.40), Inches(top), Inches(8.5), Inches(0.30), text, 15, LINK, True)
    for paragraph in link.text_frame.paragraphs:
        for run in paragraph.runs:
            run.font.underline = True


def _highlight_summary(
    prs: Presentation,
    page: int,
    pages: int,
    *,
    title: str,
    corner: str,
    hero_label: str,
    hero_value: str,
    hero_note: str,
    mix_title: str,
    mix: list[tuple[str, int, RGBColor]],
    legend: list[str] | None = None,
    headers: list[str],
    widths: list[float],
    rows: list[tuple[list[str], RGBColor]],
    total_row: list[str] | None,
    note: str,
    link_text: str,
) -> object:
    """One highlighted summary slide, in the same layout as Bad Spot Summary."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _box(slide, 0, 0, prs.slide_width, prs.slide_height, WHITE)
    _heading(slide, title)
    _text(slide, Inches(8.4), Inches(0.12), Inches(4.6), Inches(0.38), corner, 14, WHITE, align=PP_ALIGN.RIGHT)

    _box(slide, Inches(0.36), Inches(0.74), Inches(3.35), Inches(1.42), NAVY)
    _text(slide, Inches(0.50), Inches(0.82), Inches(3.05), Inches(0.24), hero_label, 13, RGBColor(0xAE, 0xC6, 0xD6), True)
    value_size = 36 if len(hero_value) <= 6 else 22
    _text(slide, Inches(0.50), Inches(1.06), Inches(3.05), Inches(0.58), hero_value, value_size, WHITE, True)
    _text(slide, Inches(0.50), Inches(1.68), Inches(3.05), Inches(0.36), hero_note, 12, RGBColor(0xD6, 0xE4, 0xEE))

    _text(slide, Inches(3.95), Inches(0.74), Inches(8.9), Inches(0.26), mix_title, 14, NAVY, True)
    mix_total = sum(count for _label, count, _color in mix) or 1
    bar_left, bar_top, bar_w, bar_h = 3.95, 1.04, 8.90, 0.36
    _box(slide, Inches(bar_left), Inches(bar_top), Inches(bar_w), Inches(bar_h), PAPER, LINE)
    cursor = bar_left
    for _label, count, color in mix:
        if count <= 0:
            continue
        span = bar_w * (count / mix_total)
        _box(slide, Inches(cursor), Inches(bar_top), Inches(max(span, 0.02)), Inches(bar_h), color)
        cursor += span
    legend_x = 3.95
    legend_y = 1.48
    for index, (label, count, color) in enumerate(mix):
        share = 100.0 * count / mix_total
        caption = legend[index] if legend else f"{label} {count} ({share:.0f}%)"
        _box(slide, Inches(legend_x), Inches(legend_y + 0.04), Inches(0.14), Inches(0.14), color)
        _text(
            slide, Inches(legend_x + 0.18), Inches(legend_y), Inches(2.05), Inches(0.24),
            caption, 11, INK,
        )
        legend_x += 2.20
        if legend_x > 11.4:
            legend_x = 3.95
            legend_y += 0.26

    table_top = 2.08 if legend_y < 1.70 else 2.28
    row_h = 0.40 if len(rows) >= 6 else 0.44
    left0 = 0.36
    x = left0
    for header, width in zip(headers, widths):
        _box(slide, Inches(x), Inches(table_top), Inches(width), Inches(0.34), NAVY)
        _text(slide, Inches(x + 0.06), Inches(table_top + 0.04), Inches(width - 0.10), Inches(0.26), header, 12, WHITE, True)
        x += width
    for row_index, (values, color) in enumerate(rows):
        y = table_top + 0.34 + row_index * row_h
        fill = PAPER if row_index % 2 == 0 else WHITE
        x = left0
        for col, (value, width) in enumerate(zip(values, widths)):
            _box(slide, Inches(x), Inches(y), Inches(width), Inches(row_h), fill, LINE)
            if col == 0:
                _box(slide, Inches(x), Inches(y), Inches(0.10), Inches(row_h), color)
            _text(
                slide,
                Inches(x + (0.16 if col == 0 else 0.06)),
                Inches(y + 0.06),
                Inches(width - 0.12),
                Inches(row_h - 0.08),
                value,
                12,
                INK,
                col == 0,
            )
            x += width
    y = table_top + 0.34 + len(rows) * row_h
    if total_row:
        x = left0
        for col, (value, width) in enumerate(zip(total_row, widths)):
            _box(slide, Inches(x), Inches(y), Inches(width), Inches(0.40), RGBColor(0xE8, 0xF0, 0xF6), LINE)
            if col == 0:
                _box(slide, Inches(x), Inches(y), Inches(0.10), Inches(0.40), NAVY)
            _text(
                slide,
                Inches(x + (0.16 if col == 0 else 0.06)),
                Inches(y + 0.06),
                Inches(width - 0.12),
                Inches(0.28),
                value,
                12,
                NAVY,
                True,
            )
            x += width
        y += 0.46
    else:
        y += 0.08
    note_h = max(0.70, 6.62 - y)
    _text(slide, Inches(0.36), Inches(y), Inches(12.6), Inches(note_h), note, 13, INK)
    _link_label(slide, link_text)
    _footer(slide, page, pages)
    return slide


def _feeder_summary_slide(prs: Presentation, page: int, pages: int) -> object:
    payload = _feeder_payload()
    pairs = [item for item in payload if item.get("kind") != "cycle"]
    cycles = [item for item in payload if item.get("kind") == "cycle"]
    pair_sites = ", ".join(item["site"] for item in pairs)
    cycle_sites = ", ".join(item["site"] for item in cycles)
    return _highlight_summary(
        prs, page, pages,
        title="Feeder Swap Summary",
        corner=f"{len(payload)} Idle sites",
        hero_label="Sites",
        hero_value=str(len(payload)),
        hero_note="Idle mode feeder findings",
        mix_title="Finding mix",
        mix=[
            ("Swap", len(pairs), TEAL),
            ("Rotation", len(cycles), PURPLE),
        ],
        headers=["Finding", "Sites", "Share", "What it means"],
        widths=[3.15, 1.20, 1.20, 7.00],
        rows=[
            (
                ["Two-sector swap", str(len(pairs)), f"{100 * len(pairs) / len(payload):.0f}%",
                 f"{pair_sites}."],
                TEAL,
            ),
            (
                ["Three-sector rotation", str(len(cycles)), f"{100 * len(cycles) / len(payload):.0f}%",
                 f"{cycle_sites}. Hearing goes around the site."],
                PURPLE,
            ),
        ],
        total_row=["All sites", str(len(payload)), "100%", "The deck shows one map for each site."],
        note=(
            "A two-sector swap is counted when each sector is heard in the other sector's area. "
            "A three-sector rotation is counted when that hearing goes around the site. "
            f"{len(pairs)} sites are two-sector swaps and {len(cycles)} site is a three-sector rotation."
        ),
        link_text="Open Feeder Swap analysis",
    )


def _drop_summary_slide(prs: Presentation, page: int, pages: int, findings: list[dict]) -> object:
    dropped = sum(1 for item in findings if str(item.get("call_status", "")).lower().startswith("drop"))
    failed = len(findings) - dropped
    order = [
        ("Handover / SRVCC under bad RF", "Poor LTE coverage triggered SRVCC, and the call then dropped or failed.", DROP_RED),
        ("Handover / SRVCC interworking", "SRVCC completed, and the clear reason was a channel-type mismatch.", ORANGE),
        ("Radio link failure / no proper HO", "The radio link failed and re-establishment did not protect the call.", GOLD),
        ("IMS / service + coverage", "The A party never held a stable VoLTE setup.", PURPLE),
        ("Bad coverage", "The call failed under severe LTE coverage and quality.", TEAL),
    ]
    counts = {name: 0 for name, _meaning, _color in order}
    for item in findings:
        name = str(item.get("primary_category") or "")
        if name in counts:
            counts[name] += 1
    rows = []
    mix = []
    for name, meaning, color in order:
        count = counts[name]
        share = f"{100 * count / len(findings):.0f}%" if findings else "0%"
        rows.append(([name, str(count), share, meaning], color))
        short = {
            "Handover / SRVCC under bad RF": "SRVCC RF",
            "Handover / SRVCC interworking": "Interwork",
            "Radio link failure / no proper HO": "Link fail",
            "IMS / service + coverage": "IMS",
            "Bad coverage": "Coverage",
        }[name]
        mix.append((short, count, color))
    srvcc = counts["Handover / SRVCC under bad RF"] + counts["Handover / SRVCC interworking"]
    return _highlight_summary(
        prs, page, pages,
        title="Call Drop and Fail Summary",
        corner=f"{len(findings)} calls",
        hero_label="Calls",
        hero_value=str(len(findings)),
        hero_note=f"{dropped} dropped · {failed} failed",
        mix_title="Cause mix",
        mix=mix,
        headers=["Cause", "Calls", "Share", "What it means"],
        widths=[3.55, 1.15, 1.15, 6.70],
        rows=rows,
        total_row=["All calls", str(len(findings)), "100%", "Each call has the root cause, the solution, and the A and B Layer 3."],
        note=(
            f"{srvcc} of {len(findings)} calls went through SRVCC after poor LTE coverage. "
            f"{dropped} calls dropped and {failed} calls failed. "
            "Each call slide shows the drop or fail side, the coverage chart and map, the full root cause, "
            "the solution, and the A party and B party Layer 3 messages in one time order."
        ),
        link_text="Open Call Drop and Fail analysis",
    )


def _l3_data_summary_slide(prs: Presentation, page: int, pages: int) -> object:
    summary = _l3_section_summary()
    total = summary[-1]
    params, different, robi_only, gp_only, same = total[1], total[2], total[3], total[4], total[5]
    gap_sections = [row for row in summary[1:-1] if row[2] or row[3] or row[4]]
    gap_sections.sort(key=lambda row: (row[2] + row[3] + row[4]), reverse=True)
    top_gaps = gap_sections[:2]
    gap_text = " and ".join(
        f"{row[0]} ({row[2] + row[3] + row[4]} gaps)" for row in top_gaps
    )
    return _highlight_summary(
        prs, page, pages,
        title="Layer 3 Data Summary",
        corner="Robi against Grameenphone",
        hero_label="Parameters",
        hero_value=str(params),
        hero_note="Idle, mobility, frame, and related",
        mix_title="Comparison mix",
        mix=[
            ("Same", same, GREEN),
            ("Different", different, ORANGE),
            ("Robi only", robi_only, GOLD),
            ("GP only", gp_only, TEAL),
        ],
        headers=["Reading", "Count", "Share", "What it means"],
        widths=[2.40, 1.20, 1.20, 7.75],
        rows=[
            (["Same", str(same), f"{100 * same / params:.0f}%", "Robi and Grameenphone use the same setting."], GREEN),
            (["Different", str(different), f"{100 * different / params:.0f}%", "Both logs have the parameter, and the values differ."], ORANGE),
            (["Robi only", str(robi_only), f"{100 * robi_only / params:.0f}%", "The parameter is present in the Robi log only."], GOLD),
            (["GP only", str(gp_only), f"{100 * gp_only / params:.0f}%", "The parameter is present in the Grameenphone log only."], TEAL),
        ],
        total_row=["All parameters", str(params), "100%", f"The largest gaps are in {gap_text}."],
        note=(
            "Main gaps: Idle mode s-NonIntraSearch is 54 dB on Robi and 10 dB on Grameenphone, "
            "and t300 is 1000 ms on Robi and 200 ms on Grameenphone. "
            "Connected A3 matches. Event A4 differs: Robi −124 dBm, Grameenphone −116 dBm. "
            "Frame structure is TDD sa2, with ssp7 on Robi and ssp5 on Grameenphone."
        ),
        link_text="Open Layer 3 Data analysis",
    )


def _l3_volte_summary_slide(prs: Presentation, page: int, pages: int) -> object:
    return _highlight_summary(
        prs, page, pages,
        title="Layer 3 VoLTE Summary",
        corner="Robi against Banglalink",
        hero_label="Median CST",
        hero_value="2.87 s",
        hero_note="Banglalink median is 0.84 s",
        mix_title="Where the setup time goes",
        mix=[
            ("Robi", 287, ORANGE),
            ("Banglalink", 84, GREEN),
        ],
        legend=["Robi 2.87 s", "Banglalink 0.84 s"],
        headers=["Scenario", "Robi", "Best (BL)", "What it means"],
        widths=[3.70, 1.30, 1.40, 6.15],
        rows=[
            (["UE-B idle, paged", "2.49 s", "2.29 s", "Banglalink is slightly ahead, by 0.19 s."], TEAL),
            (["UE-B connected, not paged", "3.05 s", "0.76 s", "Banglalink is faster by 2.29 s. This is the large gap."], ORANGE),
            (["Median CST, on-net", "2.87 s", "0.84 s", "Robi call setup is 2.03 s slower than Banglalink."], DROP_RED),
            (["INVITE to UE-B, connected", "2.02 s", "0.34 s", "The IMS path before the page takes 1.68 s longer on Robi."], GOLD),
            (["Late QCI-1 and 183", "0.72 s", "0.09 s", "The dedicated bearer starts 0.62 s later on Robi."], PURPLE),
        ],
        total_row=None,
        note=(
            "Bring the caller QCI-1 bearer up within about 200 ms. "
            "Shorten INVITE to paging for an idle called phone. "
            "Start the A-party bearer right after INVITE, as Banglalink does. "
            "Ring and answer delay is already similar, so that part does not need a retune."
        ),
        link_text="Open Layer 3 VoLTE analysis",
    )


def _cst_front_summary_slide(prs: Presentation, page: int, pages: int, cst_all: list[dict], bands: dict[str, int]) -> object:
    counts: dict[str, int] = {}
    for finding in cst_all:
        counts[finding["title"]] = counts.get(finding["title"], 0) + 1
    colors = [DROP_RED, ORANGE, GOLD, TEAL, PURPLE, GREEN, NAVY]
    meanings = {
        "Called phone not on VoLTE": "The called phone was not on VoLTE when the setup ran long.",
        "Robi path only, coverage good": "Coverage was usable, and the delay stayed on the Robi path.",
        "Move to GSM during setup": "The phone moved to GSM while the call was still setting up.",
        "Weak coverage during setup": "Weak coverage stretched the setup.",
        "Poor coverage during setup": "Poor coverage stretched the setup.",
        "Shared slow point": "Both parties waited at the same slow point.",
        "Other phones not in the file": "The other phones were not in the Layer 3 file.",
    }
    rows = []
    mix = []
    total = len(cst_all) or 1
    for index, (title, count) in enumerate(counts.items()):
        color = colors[index % len(colors)]
        rows.append((
            [title, str(count), f"{100 * count / total:.0f}%", meanings.get(title, "This cause is written on the call slides.")],
            color,
        ))
        short = {
            "Called phone not on VoLTE": "Not on VoLTE",
            "Robi path only, coverage good": "Robi path",
            "Move to GSM during setup": "Move to GSM",
            "Weak coverage during setup": "Weak coverage",
            "Poor coverage during setup": "Poor coverage",
            "Shared slow point": "Shared slow",
            "Other phones not in the file": "Phones missing",
        }.get(title, title[:14])
        mix.append((short, count, color))
    longest = max(float(item["cst"]) for item in cst_all)
    return _highlight_summary(
        prs, page, pages,
        title="VoLTE CST Summary",
        corner="Calls of 5 s or more",
        hero_label="Calls of 5 s or more",
        hero_value=str(len(cst_all)),
        hero_note=f"Longest setup {longest:.3f} s",
        mix_title="Cause mix",
        mix=mix,
        headers=["Cause", "Calls", "Share", "What it means"],
        widths=[3.70, 1.15, 1.15, 6.55],
        rows=rows,
        total_row=["All slow setups", str(len(cst_all)), "100%", "The deck shows 15 of these calls, shortest to longest."],
        note=(
            f"{bands['5 to 10 s']} calls are 5 s to 10 s, {bands['10 to 15 s']} calls are 10 s to 15 s, "
            f"and {bands['15 s and above']} calls are 15 s and above. "
            "Layer 3 details are not available for the A party and B party analysis. "
            "They will be added later, after the Layer 3 details are received. "
            "The deck shows the 5 longest setups from 5 s to 10 s, all 5 setups from 10 s to 15 s, "
            "and the 5 longest setups of 15 s and above."
        ),
        link_text="Open VoLTE CST analysis",
    )


def _wire_link(slide, label: str, target) -> None:
    for shape in slide.shapes:
        if shape.has_text_frame and label in (shape.text_frame.text or ""):
            shape.click_action.target_slide = target
            return
    raise SystemExit(f"Missing link {label}")


def build() -> Path:
    if not REPORT.exists():
        raise SystemExit(f"Missing {REPORT.name}")
    _render_exec_hists()
    rows = _cover_rows()
    groups = _example_groups(rows)
    # Keep only groups whose maps are on disk (Idle zoom PNGs are gitignored).
    kept = []
    skipped = []
    for group in groups:
        items = [item for item in group["items"] if _map_path(group["mode"], item["n"]).exists()]
        if not items:
            skipped.append(f"{group['mode']} {group['solution']}")
            continue
        kept.append({**group, "items": items})
    if skipped:
        print("Skipping example groups without maps: " + ", ".join(skipped))
    groups = kept
    missing = []
    for group in groups:
        for item in group["items"]:
            if (group["mode"], item["n"]) not in rows:
                missing.append(f"{group['mode']} {item['n']}")
    for spec in KPI_SLIDES:
        for key in ("idle", "active"):
            if not spec[key].exists():
                missing.append(spec[key].name)
    for name, path in EXEC_HIST.items():
        if not path.exists():
            missing.append(f"exec hist {name}: {path.name}")
    if not ROUTE_PLOT.exists():
        missing.append(ROUTE_PLOT.name)
    if missing:
        raise SystemExit("Missing example data: " + ", ".join(missing))

    global _TOC_SLIDE
    example_count = 0
    for group in groups:
        for item in group["items"]:
            example_count += 2 if _example_needs_continuation(group, item, rows[(group["mode"], item["n"])]) else 1
    kpi_rest = [spec for spec in KPI_SLIDES if spec["title"] != "RSRP"]
    findings = _load_volte_findings()
    # Overview + as many full L3 pages as the messages need + one full-text RCA slide.
    l3_counts = [_drop_fail_l3_page_count(f) for f in findings]
    drop_slides = sum(1 + n + 1 for n in l3_counts)
    feeder_n = len(_feeder_payload())
    cst_chosen = _load_cst_findings()
    cst_slides = 1 + len(cst_chosen) * 4
    csfb_chosen = _load_csfb_findings()
    csfb_slides = 1 + len(csfb_chosen) * 4
    section_dividers = 9  # Overview, Bad Spot, Feeder, Call Drop/Fail, L3 Data, L3 Volte, VoLTE CST, CSFB CST, Annex
    summary_slides = 6  # Feeder, Drop/Fail, L3 Data, L3 VoLTE, VoLTE CST, CSFB CST, placed after the bad-spot summary
    # TOC + section cards + Overview + bad-spot examples + feeder + adaptive drop/fail + L3 data + L3 volte(3) + VoLTE CST + annex
    pages = (
        1
        + section_dividers
        + 1 + 1 + 1 + len(kpi_rest)
        + summary_slides
        + example_count
        + 1 + feeder_n
        + drop_slides
        + 1
        + 3
        + cst_slides
        + csfb_slides
        + 1 + 7
    )
    stats = _drive_stats()
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = f"Bogura Drive Test Summary v{SUMMARY_VERSION}"
    prs.core_properties.subject = (
        "Contents, section cards, Overview, Active bad spots, feeder, Call Drop/Fail, L3 Data & VoLTE"
    )
    page = 1
    toc_slide = _toc_blank(prs, page, pages)
    _TOC_SLIDE = toc_slide
    page += 1

    overview_card = _section_divider(prs, "Overview", page, pages)
    page += 1
    _intro(prs, page, pages, stats)
    page += 1
    _bad_summary(prs, page, pages, groups)
    bad_summary_slide = prs.slides[-1]
    page += 1
    findings_for_summary = findings
    cst_all = json.loads(CST_FINDINGS.read_text())
    cst_bands = {"5 to 10 s": 0, "10 to 15 s": 0, "15 s and above": 0}
    for item in cst_all:
        cst = float(item["cst"])
        if cst < 10:
            cst_bands["5 to 10 s"] += 1
        elif cst < 15:
            cst_bands["10 to 15 s"] += 1
        else:
            cst_bands["15 s and above"] += 1
    feeder_summary = _feeder_summary_slide(prs, page, pages)
    page += 1
    drop_summary = _drop_summary_slide(prs, page, pages, findings_for_summary)
    page += 1
    l3_data_summary = _l3_data_summary_slide(prs, page, pages)
    page += 1
    l3_volte_summary = _l3_volte_summary_slide(prs, page, pages)
    page += 1
    cst_front_summary = _cst_front_summary_slide(prs, page, pages, cst_all, cst_bands)
    page += 1
    csfb_front_summary = _csfb_front_summary_slide(prs, page, pages, csfb_chosen)
    page += 1
    _report(prs, page, pages)
    page += 1
    for spec in kpi_rest:
        _kpi(prs, spec, page, pages)
        page += 1

    badspot_card = _section_divider(prs, "Bad Spot Analysis", page, pages)
    page += 1
    for group in groups:
        for ordinal, item in enumerate(group["items"], start=1):
            page += _example(prs, group, item, rows[(group["mode"], item["n"])], ordinal, page, pages)

    feeder_card = _section_divider(prs, "Feeder Swap", page, pages)
    page += 1
    _feeder_first, page = _feeder_section(prs, page, pages)

    drop_card = _section_divider(prs, "Call Dropped and Failed Analysis", page, pages)
    page += 1
    for ordinal, finding in enumerate(findings, start=1):
        l3_pages = _chunk_l3_pages(finding)
        parts = 1 + len(l3_pages) + 1
        _drop_fail_slide(
            prs, finding, ordinal, len(findings), page, pages, part=1, parts=parts,
        )
        page += 1
        for l3_idx, chunk in enumerate(l3_pages, start=1):
            _drop_fail_l3_detail_slide(
                prs, finding, ordinal, len(findings), page, pages,
                rows=chunk, l3_idx=l3_idx, l3_n=len(l3_pages),
                part=1 + l3_idx, parts=parts,
            )
            page += 1
        _drop_fail_full_text_slide(
            prs, finding, ordinal, len(findings), page, pages, part=parts, parts=parts,
        )
        page += 1

    l3_data_card = _section_divider(prs, "L3 Parameter Benchmark Vs competitor", page, pages)
    page += 1
    _l3_data_slide(prs, page, pages)
    page += 1

    l3_volte_card = _section_divider(prs, "VoLTE Call Flow Analysis Vs competitor", page, pages)
    page += 1
    _l3_volte_first, page = _l3_volte_slides(prs, page, pages)

    cst_card = _section_divider(prs, "VoLTE CST ANALYSIS", page, pages)
    page += 1
    _cst_summary_slide(prs, page, pages, cst_chosen)
    page += 1
    for ordinal, finding in enumerate(cst_chosen, start=1):
        _cst_overview_slide(prs, finding, ordinal, len(cst_chosen), page, pages)
        page += 1
        _cst_flow_slide(prs, finding, ordinal, len(cst_chosen), page, pages)
        page += 1
        _cst_detail_slide(prs, finding, ordinal, len(cst_chosen), page, pages)
        page += 1
        _cst_close_slide(prs, finding, ordinal, len(cst_chosen), page, pages)
        page += 1

    csfb_card = _section_divider(prs, "CSFB CST ANALYSIS", page, pages)
    page += 1
    _csfb_summary_slide(prs, page, pages, csfb_chosen)
    page += 1
    for ordinal, finding in enumerate(csfb_chosen, start=1):
        _cst_overview_slide(prs, finding, ordinal, len(csfb_chosen), page, pages)
        page += 1
        _cst_flow_slide(prs, finding, ordinal, len(csfb_chosen), page, pages)
        page += 1
        _cst_detail_slide(prs, finding, ordinal, len(csfb_chosen), page, pages)
        page += 1
        _cst_close_slide(prs, finding, ordinal, len(csfb_chosen), page, pages)
        page += 1

    annex_card = _section_divider(prs, "Annex", page, pages)
    page += 1
    _annex(prs, page, pages)
    page += 1
    _annex_off_angle(prs, page, pages)
    page += 1
    _annex_lookdown(prs, page, pages)
    page += 1
    _annex_rounding(prs, page, pages)
    page += 1
    _annex_rules(prs, page, pages)
    page += 1
    _annex_read(prs, page, pages)
    page += 1
    _annex_circle(prs, page, pages)
    page += 1
    _annex_workbook(prs, page, pages, groups)
    page += 1
    if page - 1 != pages:
        raise SystemExit(f"Page count {page - 1} does not match {pages}")

    # Contents jumps to each section card (divider), not the first content slide.
    _finish_toc(
        toc_slide,
        [
            (
                "Overview",
                "Campaign intro, bad-spot summary, executive KPIs, RSRQ and SINR.",
                overview_card,
            ),
            (
                "Bad Spot analysis",
                "Active top examples — Azimuth → Tilt → 4th sector → New sites.",
                badspot_card,
            ),
            (
                "Feeder swap",
                f"Overview, then one map per site ({feeder_n} sites).",
                feeder_card,
            ),
            (
                "Call Dropped and Failed Analysis",
                f"Every Dropped/Failed VoLTE call — RCA + detail L3/GSM ({len(findings)} calls, 2 slides each).",
                drop_card,
            ),
            (
                "L3 Parameter Benchmark Vs competitor",
                "Robi vs GP L3 parameter Summary (Idle / Mobility / Frame / …).",
                l3_data_card,
            ),
            (
                "VoLTE Call Flow Analysis Vs competitor",
                "Robi vs Best (BL) CST scorecard, suggestions, and call-flow ladders.",
                l3_volte_card,
            ),
            (
                "VoLTE CST ANALYSIS",
                "Summary against the other operators, then 15 Robi setups from 5 seconds upward.",
                cst_card,
            ),
            (
                "CSFB CST ANALYSIS",
                "Summary against the other operators, then every Robi CSFB setup over 8 seconds.",
                csfb_card,
            ),
        ],
    )
    _wire_link(bad_summary_slide, "Open Bad Spot analysis", badspot_card)
    _wire_link(feeder_summary, "Open Feeder Swap analysis", feeder_card)
    _wire_link(drop_summary, "Open Call Drop and Fail analysis", drop_card)
    _wire_link(l3_data_summary, "Open Layer 3 Data analysis", l3_data_card)
    _wire_link(l3_volte_summary, "Open Layer 3 VoLTE analysis", l3_volte_card)
    _wire_link(cst_front_summary, "Open VoLTE CST analysis", cst_card)
    _wire_link(csfb_front_summary, "Open CSFB CST analysis", csfb_card)
    # Re-stamp Contents back-links now that every slide exists (covers early slides
    # that were built before _TOC_SLIDE was fully wired into click targets).
    for slide in prs.slides:
        # Skip re-adding if already present; _footer already linked when _TOC_SLIDE set.
        # TOC itself needs no back link.
        if slide is toc_slide:
            continue
        has_back = False
        for shape in slide.shapes:
            if shape.has_text_frame and "◂ Contents" in (shape.text_frame.text or ""):
                has_back = True
                try:
                    shape.click_action.target_slide = toc_slide
                except Exception:
                    pass
                break
        if not has_back:
            back = _text(
                slide, Inches(5.4), Inches(7.18), Inches(2.4), Inches(0.24),
                "◂ Contents", 12, LINK, True, align=PP_ALIGN.CENTER,
            )
            for paragraph in back.text_frame.paragraphs:
                for run in paragraph.runs:
                    run.font.underline = True
            back.click_action.target_slide = toc_slide

    OUTPUT.mkdir(parents=True, exist_ok=True)
    prs.save(DEST)
    import shutil

    shutil.copy2(DEST, LATEST_PPT)
    print(f"Wrote {DEST} ({DEST.stat().st_size / 1e6:.1f} MB, {len(groups)} groups, {pages} slides)")
    return DEST


if __name__ == "__main__":
    build()
