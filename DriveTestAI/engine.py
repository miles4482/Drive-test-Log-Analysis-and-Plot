#!/usr/bin/env python3
"""Adaptive drive-test runner.

Point it at a data root. It finds the logs in the folders below and writes
Excel, PowerPoint, and a web page. The RCA text is written from the Layer 3
and RF evidence in those files. Nothing is limited to one campaign name.
"""
from __future__ import annotations

import json
import shutil
import sys
import traceback
import zipfile
from pathlib import Path

if getattr(sys, "frozen", False):
    ROOT = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
else:
    ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Canonical folder names created inside DriveTestReport. Older names still match.
TASKS = (
    {
        "key": "idle",
        "label": "Idle Mode Log File",
        "folder": "Idle Mode Log File",
        "aliases": ("idle mode log file", "idle", "idle mode", "idle log"),
        "hint": "Idle .sqz log, or the Excel export of that log",
    },
    {
        "key": "active",
        "label": "Active Mode Log File",
        "folder": "Active Mode Log File",
        "aliases": ("active mode log file", "active", "active mode", "active log"),
        "hint": "Active .sqz log, or the Excel export of that log",
    },
    {
        "key": "data_l3",
        "label": "Layer 3_Data",
        "folder": "Layer 3_Data",
        "aliases": ("layer 3 data", "layer 3_data", "data l3", "l3/data l3", "l3/data_l3", "l3/datal3"),
        "hint": "Data Layer 3 messages",
    },
    {
        "key": "voice_l3",
        "label": "Layer 3_Voice",
        "folder": "Layer 3_Voice",
        "aliases": ("layer 3 voice", "layer 3_voice", "voice l3", "l3/voice l3", "l3/voice_l3", "l3/voicel3"),
        "hint": "Voice Layer 3, named {session}_A.txt and {session}_B.txt",
    },
    {
        "key": "drops",
        "label": "Call Drop and Failed",
        "folder": "Call Drop and Failed",
        "aliases": (
            "call drop and failed",
            "drop and failed call",
            "dropped and failed call",
            "drop and fail",
            "drop and failed",
        ),
        "hint": "Drop and fail workbook or voice log",
    },
    {
        "key": "cst",
        "label": "CST",
        "folder": "CST",
        "aliases": ("cst", "call setup time", "call setup", "cst log"),
        "hint": "Call setup time workbook or log",
    },
)

LAYOUT = {task["key"]: (task["folder"],) for task in TASKS}

LOG_SUFFIXES = {".xlsb", ".xlsx", ".xls", ".csv", ".txt", ".xml", ".zip", ".7z", ".sqz"}
SKIP_FOLDERS = {"output", "ai_config.json"}


def _log(cb, text: str) -> None:
    print(text, flush=True)
    if cb:
        cb(text)


def _norm(name: str) -> str:
    text = name.replace("\\", "/").replace("_", " ").replace("-", " ").lower()
    return " ".join(text.split())


def find_child(root: Path, candidates: tuple[str, ...]) -> Path | None:
    """Return the first existing folder, ignoring case, spaces, and underscores."""
    if not root.exists():
        return None
    wanted = {_norm(c) for c in candidates}
    for path in [root, *root.rglob("*")]:
        if not path.is_dir():
            continue
        rel = _norm(path.relative_to(root).as_posix())
        if rel in wanted or path.name and _norm(path.name) in wanted:
            return path
    return None


def list_logs(folder: Path | None) -> list[Path]:
    if folder is None or not folder.exists():
        return []
    files = [
        p for p in folder.rglob("*")
        if p.is_file() and p.suffix.lower() in LOG_SUFFIXES and not p.name.startswith(".")
    ]
    return sorted(files, key=lambda p: p.name.lower())


def _looks_like_voice(files: list[Path]) -> bool:
    for path in files:
        name = path.name.lower()
        if name.endswith("_a.txt") or name.endswith("_b.txt"):
            return True
    return False


def _workbook_headers(path: Path) -> list[str]:
    if path.suffix.lower() not in {".xlsx", ".xls"}:
        return []
    try:
        import openpyxl

        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb[wb.sheetnames[0]]
        headers = [str(c.value).strip() for c in next(ws.iter_rows(min_row=1, max_row=1)) if c.value]
        wb.close()
        return headers
    except Exception:
        return []


def _guess_task(files: list[Path]) -> str:
    """Classify an unfamiliar folder from the files inside it."""
    if _looks_like_voice(files):
        return "voice_l3"
    for path in files:
        headers = set(_workbook_headers(path))
        if {"Call Status", "Session Id A", "Session Id B"} <= headers:
            return "drops"
        if "CST (S)" in headers or "CST" in headers:
            return "cst"
    return ""


def discover(root: Path) -> dict:
    """Find the known task folders, then keep any extra folder for a later task."""
    root = Path(root)
    found = {}
    claimed: set[Path] = set()
    for task in TASKS:
        folder = find_child(root, task["aliases"] + (task["folder"],))
        files = list_logs(folder)
        found[task["key"]] = {
            "label": task["label"],
            "hint": task["hint"],
            "folder": folder,
            "files": files,
        }
        if folder is not None:
            claimed.add(folder.resolve())

    extras = []
    if root.exists():
        for child in sorted(root.iterdir(), key=lambda p: p.name.lower()):
            if not child.is_dir() or child.name.startswith(".") or child.name.lower() in SKIP_FOLDERS:
                continue
            if child.resolve() in claimed:
                continue
            files = list_logs(child)
            guess = _guess_task(files)
            if guess and found[guess]["folder"] is None:
                task = next(item for item in TASKS if item["key"] == guess)
                found[guess] = {
                    "label": task["label"],
                    "hint": task["hint"],
                    "folder": child,
                    "files": files,
                }
                claimed.add(child.resolve())
                continue
            extras.append({"folder": child, "files": files, "guess": guess})
    found["extra"] = extras
    return found


def _pick(files: list[Path], suffixes: tuple[str, ...]) -> Path | None:
    for suffix in suffixes:
        hits = [p for p in files if p.suffix.lower() == suffix]
        if hits:
            return max(hits, key=lambda p: p.stat().st_size)
    return None


def _place_text(src: Path, dest_dir: Path) -> None:
    target = dest_dir / src.name
    if target.exists():
        return
    try:
        target.symlink_to(src)
    except OSError:
        shutil.copy2(src, target)


def _flatten_voice(files: list[Path], dest: Path) -> Path:
    """One folder of {session}_A.txt and {session}_B.txt for the RCA reader.

    Text files are copied as they are named. Zip files are opened and every
    text file inside is copied out, so a zipped Layer 3 export still works.
    """
    dest.mkdir(parents=True, exist_ok=True)
    for old in dest.glob("*.txt"):
        old.unlink()
    for src in files:
        suffix = src.suffix.lower()
        if suffix == ".zip":
            with zipfile.ZipFile(src) as zf:
                for name in zf.namelist():
                    if not name.lower().endswith(".txt") or name.endswith("/"):
                        continue
                    target = dest / Path(name).name
                    if target.exists():
                        continue
                    target.write_bytes(zf.read(name))
            continue
        if suffix != ".txt":
            continue
        _place_text(src, dest)
    return dest


def _configure_rca(excel: Path, voice_dir: Path, active: Path | None, out_dir: Path):
    import analyze_volte_rca as rca

    rca.EXCEL = excel
    # Any call status in the workbook reads the same voice folder.
    rca.L3_DIRS = _VoiceDirs(voice_dir)
    rca.ACTIVE_CACHE = out_dir / "volte_rca_active_near_calls.csv.gz"
    rca.L3_ZIPS = {}
    rca.ensure_l3_extracted = lambda: None
    rca.OUT_DIR = out_dir / "plots" / "volte_rca"
    rca.JSON_OUT = out_dir / "volte_rca_findings.json"
    rca.OUT_DIR.mkdir(parents=True, exist_ok=True)
    if active is not None:
        rca.ACTIVE_XLSB = active
    else:
        import pandas as pd

        rca.extract_active_near_calls = lambda calls, radius_km=3.5: pd.DataFrame()
    return rca


class _VoiceDirs(dict):
    def __init__(self, folder: Path):
        super().__init__()
        self._folder = folder

    def __getitem__(self, key):
        return self._folder


def _inventory_lines(found: dict) -> list[str]:
    lines = ["The tool read these folders and files."]
    for task in TASKS:
        item = found[task["key"]]
        folder = item["folder"]
        lines.append(f"{task['label']}: {folder if folder else 'folder not found'}")
        sqz = [p for p in item["files"] if p.suffix.lower() == ".sqz"]
        exports = [p for p in item["files"] if p.suffix.lower() in {".xlsb", ".xlsx", ".xls", ".csv"}]
        if sqz and not exports and task["key"] in {"idle", "active"}:
            lines.append("  .sqz log found. Put the Excel export in this same folder so the tool can read the samples.")
        shown = item["files"][:40]
        for path in shown:
            lines.append(f"  {path.name} ({path.stat().st_size} bytes)")
        extra = len(item["files"]) - len(shown)
        if extra > 0:
            lines.append(f"  {extra} more files")
    for item in found.get("extra") or []:
        lines.append(f"Later task: {item['folder']} ({len(item['files'])} files)")
    return lines


def cst_summary(path: Path) -> dict:
    """Read the CST workbook and count the completed A-party setups."""
    import pandas as pd

    book = pd.ExcelFile(path)
    sheet = "CST Raw" if "CST Raw" in book.sheet_names else book.sheet_names[0]
    df = pd.read_excel(path, sheet_name=sheet)
    cst_col = "CST (S)" if "CST (S)" in df.columns else "CST"
    if cst_col not in df.columns:
        raise SystemExit(f"{path.name} has no CST column.")
    work = df.copy()
    if {"Call Mode", "Status", "Side"} <= set(work.columns):
        work = work[
            work["Call Mode"].isin(["VoLTE", "SRVCC"])
            & work["Status"].eq("Completed")
            & work["Side"].eq("A")
        ]
    if "Home Operator" in work.columns:
        work = work[work["Home Operator"].astype(str).str.strip().eq("Robi")]
    values = pd.to_numeric(work[cst_col], errors="coerce").dropna()
    slow = values[values >= 5]
    return {
        "file": path.name,
        "sheet": sheet,
        "calls": int(len(values)),
        "median": float(values.median()) if len(values) else 0.0,
        "slow": int(len(slow)),
        "longest": float(values.max()) if len(values) else 0.0,
    }


def _check_call_list(excel: Path) -> None:
    import openpyxl

    wb = openpyxl.load_workbook(excel, read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]
    headers = [c.value for c in next(ws.iter_rows(min_row=1, max_row=1))]
    wb.close()
    need = ["Call Status", "Session Id A", "Session Id B"]
    missing = [name for name in need if name not in headers]
    if missing:
        raise SystemExit(
            "The drop/fail workbook needs columns "
            + ", ".join(need)
            + ". Missing: "
            + ", ".join(missing)
            + "."
        )


def _write_excel(findings: list[dict], dest: Path, inventory: list[str], cst: dict | None = None) -> Path:
    import openpyxl
    from openpyxl.styles import Font

    dest.parent.mkdir(parents=True, exist_ok=True)
    if findings:
        import publish_report_v241 as pub

        pub.TMP_SHEET = dest.parent / "_rca_sheet.xlsx"
        sheet = pub.build_rca_workbook(findings)
        shutil.copy2(sheet, dest)
        wb = openpyxl.load_workbook(dest)
    else:
        wb = openpyxl.Workbook()
        wb.active.title = "Summary"
        wb.active["A1"] = "Drive Test AI"
        wb.active["A1"].font = Font(bold=True, size=14)
        wb.active["A3"] = "Drop and fail analysis was not run, because the call list or the voice Layer 3 files are not in the folders yet."
    ws = wb.create_sheet("Files read", 0)
    ws["A1"] = "Files the tool read"
    ws["A1"].font = Font(bold=True, size=14)
    for i, line in enumerate(inventory, start=3):
        ws.cell(i, 1, line)
    ws.column_dimensions["A"].width = 88
    if cst:
        cs = wb.create_sheet("CST", 1)
        cs["A1"] = "CST"
        cs["A1"].font = Font(bold=True, size=14)
        rows = [
            ("File", cst["file"]),
            ("Sheet", cst["sheet"]),
            ("Completed A-party calls", cst["calls"]),
            ("Median CST (s)", round(cst["median"], 3)),
            ("Calls of 5 s or more", cst["slow"]),
            ("Longest CST (s)", round(cst["longest"], 3)),
        ]
        for i, (label, value) in enumerate(rows, start=3):
            cs.cell(i, 1, label)
            cs.cell(i, 2, value)
        cs.column_dimensions["A"].width = 32
        cs.column_dimensions["B"].width = 42
    wb.save(dest)
    return dest


def _write_ppt(findings: list[dict], dest: Path, inventory: list[str], cst: dict | None = None) -> Path:
    from pptx import Presentation
    from pptx.util import Inches

    import build_summary_ppt as ppt

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "Drive Test AI — Drop and Fail"
    chunks = [ppt._chunk_l3_pages(f) for f in findings]
    pages = 2 + (1 if cst else 0) + sum(1 + len(c) + 1 for c in chunks)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    ppt._box(slide, 0, 0, prs.slide_width, Inches(7.5), ppt.NAVY)
    ppt._text(
        slide, Inches(0.6), Inches(2.4), Inches(12), Inches(0.8),
        "Drive Test AI", 36, ppt.WHITE, True,
    )
    ppt._text(
        slide, Inches(0.6), Inches(3.3), Inches(12), Inches(1.2),
        f"{len(findings)} call drop / fail. Excel, PowerPoint, and the web page are written from the logs in your folders.",
        18, ppt.WHITE,
    )
    inv = prs.slides.add_slide(prs.slide_layouts[6])
    ppt._box(inv, 0, 0, prs.slide_width, Inches(0.7), ppt.NAVY)
    ppt._text(inv, Inches(0.4), Inches(0.15), Inches(12), Inches(0.4), "Files read", 22, ppt.WHITE, True)
    ppt._text(
        inv, Inches(0.4), Inches(0.9), Inches(12.4), Inches(6.2),
        "\n".join(inventory[:48]), 12, ppt.NAVY,
    )
    if cst:
        cst_slide = prs.slides.add_slide(prs.slide_layouts[6])
        ppt._box(cst_slide, 0, 0, prs.slide_width, Inches(0.7), ppt.NAVY)
        ppt._text(cst_slide, Inches(0.4), Inches(0.15), Inches(12), Inches(0.4), "CST", 22, ppt.WHITE, True)
        ppt._text(
            cst_slide, Inches(0.4), Inches(1.1), Inches(12.2), Inches(4.5),
            f"File: {cst['file']}\n"
            f"Completed A-party calls: {cst['calls']}\n"
            f"Median CST: {cst['median']:.3f} s\n"
            f"Calls of 5 s or more: {cst['slow']}\n"
            f"Longest CST: {cst['longest']:.3f} s",
            18, ppt.NAVY,
        )
    page = 3 + (1 if cst else 0)
    for ordinal, (finding, l3_pages) in enumerate(zip(findings, chunks), start=1):
        parts = 1 + len(l3_pages) + 1
        ppt._drop_fail_slide(prs, finding, ordinal, len(findings), page, pages, part=1, parts=parts)
        page += 1
        for l3_idx, chunk in enumerate(l3_pages, start=1):
            ppt._drop_fail_l3_detail_slide(
                prs, finding, ordinal, len(findings), page, pages,
                rows=chunk, l3_idx=l3_idx, l3_n=len(l3_pages),
                part=1 + l3_idx, parts=parts,
            )
            page += 1
        ppt._drop_fail_full_text_slide(
            prs, finding, ordinal, len(findings), page, pages, part=parts, parts=parts,
        )
        page += 1
    dest.parent.mkdir(parents=True, exist_ok=True)
    prs.save(dest)
    return dest


def _write_web(findings: list[dict], dest: Path, inventory: list[str], cst: dict | None = None) -> Path:
    from build_summary_ppt import (
        _ab_timeline,
        _drop_mark_window,
        _finding_l3_lines,
        _is_call_drop_line,
        _l3_observation,
        _ppt_root_full,
        _solution_lines_full,
    )

    cards = []
    for finding in findings:
        window = _drop_mark_window(finding)
        rows = [
            {"side": side, "text": text, "drop": bool(_is_call_drop_line(text, window))}
            for side, text in _ab_timeline(_finding_l3_lines(finding))
        ]
        cards.append({
            "session": str(finding.get("session_id_a") or ""),
            "status": finding.get("call_status") or "",
            "time": finding.get("time") or "",
            "category": finding.get("primary_category") or "",
            "label": finding.get("drop_fail_label") or "",
            "lat": finding.get("lat"),
            "lon": finding.get("lon"),
            "note": _l3_observation(finding),
            "root": _ppt_root_full(str(finding.get("root_cause") or "")),
            "solution": "\n".join(_solution_lines_full(str(finding.get("solution") or ""))),
            "rows": rows,
        })
    html = _WEB_HTML.replace("/*__DATA__*/", json.dumps(cards, ensure_ascii=False))
    files = "\n".join(inventory)
    if cst:
        files += (
            f"\n\nCST {cst['file']}: {cst['calls']} completed A-party calls, "
            f"median {cst['median']:.3f} s, {cst['slow']} calls of 5 s or more, "
            f"longest {cst['longest']:.3f} s."
        )
    html = html.replace("/*__FILES__*/", files)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")
    return dest


def run_campaign(
    root: Path,
    log=None,
    api_key: str = "",
    base_url: str = "",
    model: str = "",
    include: set[str] | None = None,
    out_dir: Path | None = None,
) -> dict:
    """Read the data root and write Excel, PowerPoint, and the web page."""
    root = Path(root)
    out = Path(out_dir) if out_dir else root / "output"
    out.mkdir(parents=True, exist_ok=True)
    found = discover(root)
    if include is not None:
        for task in TASKS:
            if task["key"] not in include:
                found[task["key"]] = {**found[task["key"]], "files": [], "folder": found[task["key"]]["folder"]}
                _log(log, f"  {task['label']}: left out of this run")
    _log(log, f"Data root: {root}")
    for task in TASKS:
        item = found[task["key"]]
        folder = item["folder"]
        _log(log, f"  {task['label']}: {folder or 'MISSING'} ({len(item['files'])} files)")
    for item in found.get("extra") or []:
        _log(log, f"  Later task: {item['folder']} ({len(item['files'])} files)")

    drops = found["drops"]["files"]
    voice = found["voice_l3"]["files"]
    excel = _pick(drops, (".xlsx", ".xls"))
    voice_txt = [p for p in voice if p.suffix.lower() in {".txt", ".zip"}]
    findings: list[dict] = []
    if excel is not None and voice_txt:
        _check_call_list(excel)
        voice_dir = _flatten_voice(voice_txt, out / "_voice_l3")
        active = _pick(found["active"]["files"], (".xlsb", ".xlsx", ".csv"))
        _log(log, f"Call list: {excel.name}")
        _log(log, f"Voice L3 files: {len(voice_txt)}")
        _log(log, f"Active log: {active.name if active else 'not provided — maps will have no route samples'}")
        rca = _configure_rca(excel, voice_dir, active, out)
        _log(log, "Reading calls and Layer 3, then writing the root cause from the evidence…")
        findings = rca.run()
        _log(log, f"Analysed {len(findings)} calls.")
        if api_key.strip():
            from DriveTestAI.ai_narrate import rewrite_with_cloud

            _log(log, "Sending that evidence to the cloud model you configured…")
            rewrite_with_cloud(
                findings,
                api_key=api_key.strip(),
                base_url=(base_url or "https://api.openai.com/v1").strip(),
                model=(model or "gpt-4o-mini").strip(),
                log=lambda line: _log(log, line),
            )
        else:
            _log(log, "Root cause is written from the Layer 3 and RF evidence on this PC.")
    else:
        if excel is None:
            _log(log, "Call Drop and Failed has no workbook yet. Drop and fail analysis waits for that file.")
        if not voice_txt:
            _log(log, "Layer 3_Voice has no {session}_A.txt files yet. Drop and fail analysis waits for those files.")

    cst_file = _pick(found["cst"]["files"], (".xlsx", ".xls"))
    cst = None
    if cst_file is not None:
        cst = cst_summary(cst_file)
        _log(
            log,
            f"CST: {cst['file']} · {cst['calls']} completed A-party calls · "
            f"median {cst['median']:.3f} s · {cst['slow']} calls of 5 s or more · longest {cst['longest']:.3f} s",
        )
    else:
        _log(log, "CST folder has no workbook yet.")

    idle_n = len(found["idle"]["files"])
    active_n = len(found["active"]["files"])
    data_n = len(found["data_l3"]["files"])
    _log(log, f"Idle files: {idle_n}. Active files: {active_n}. Data L3 files: {data_n}.")
    if not findings and cst is None and idle_n == 0 and active_n == 0 and data_n == 0:
        raise SystemExit("No task folder has a file yet. Put the logs in the folders, then generate the report.")

    inventory = _inventory_lines(found)
    excel_path = _write_excel(findings, out / "DriveTest_Report.xlsx", inventory, cst)
    _log(log, f"Excel: {excel_path}")
    ppt_path = _write_ppt(findings, out / "DriveTest_Summary.pptx", inventory, cst)
    _log(log, f"PPT: {ppt_path}")
    web_path = _write_web(findings, out / "DriveTest_Web.html", inventory, cst)
    _log(log, f"Web: {web_path}")
    _log(log, "Done.")
    return {"excel": excel_path, "ppt": ppt_path, "web": web_path, "findings": len(findings)}


def create_folders(root: Path) -> None:
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    for task in TASKS:
        (root / task["folder"]).mkdir(parents=True, exist_ok=True)
    (root / "output").mkdir(parents=True, exist_ok=True)


_WEB_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Drive Test AI — Drop and Fail</title>
<style>
  body { margin: 0; font-family: "Segoe UI", Calibri, sans-serif; color: #1a1a1a; }
  header { background: #1b4f72; color: #fff; padding: 10px 14px; display: flex; gap: 12px; align-items: center; }
  header h1 { font-size: 16px; margin: 0; }
  select { font: inherit; padding: 4px 8px; }
  main { padding: 12px 16px 24px; max-width: 1100px; }
  .note { background: #f4d03f; padding: 8px 10px; white-space: pre-wrap; }
  .block { white-space: pre-wrap; line-height: 1.35; }
  pre { white-space: pre-wrap; background: #eef2f5; padding: 8px 10px; font-size: 12px; }
  #l3 { display: grid; grid-template-columns: 1fr 1fr; border: 1px solid #1b4f72; }
  .h { background: #1b4f72; color: #fff; padding: 4px 6px; font-weight: 700; }
  .line { padding: 1px 4px; font-size: 12px; border-bottom: 1px solid #eef2f5; min-height: 1.2em; }
  .drop { background: #fdedec; color: #c0392b; font-weight: 700; outline: 2px solid #c0392b; outline-offset: -2px; }
  .gsm { color: #0b5f78; font-weight: 650; }
</style>
</head>
<body>
<header>
  <h1>Drive Test AI</h1>
  <select id="pick"></select>
</header>
<main>
  <pre id="files">/*__FILES__*/</pre>
  <div id="body"></div>
</main>
<script>
const VOLTE_DROPS = /*__DATA__*/;
function esc(t){return String(t||"").replace(/&/g,"&amp;").replace(/</g,"&lt;");}
function render(card){
  let l3 = '<div id="l3"><div class="h">A party</div><div class="h">B party</div>';
  (card.rows||[]).forEach(function(row){
    const cls = row.drop ? "line drop" : (/GSM|GERAN|eventB2|RXLEV/i.test(row.text) ? "line gsm" : "line");
    const cell = '<div class="'+cls+'">'+esc(row.text)+'</div>';
    const blank = '<div class="line"></div>';
    l3 += row.side === "B" ? blank + cell : cell + blank;
  });
  l3 += "</div>";
  document.getElementById("body").innerHTML =
    "<p><b>"+esc(card.status)+"</b> · Session "+esc(card.session)+"<br>"+
    esc(card.time)+"<br>"+esc(card.category)+"<br>"+esc(card.label)+"</p>"+
    '<p class="note">'+esc(card.note)+"</p>"+
    '<h2>Root cause</h2><p class="block">'+esc(card.root)+"</p>"+
    '<h2>Solution</h2><p class="block">'+esc(card.solution)+"</p>"+
    "<h2>L3 in time order</h2>"+l3;
}
const pick = document.getElementById("pick");
VOLTE_DROPS.forEach(function(card, i){
  const o = document.createElement("option");
  o.value = String(i);
  o.textContent = (i+1)+". "+card.status+" · "+card.session;
  pick.appendChild(o);
});
pick.onchange = function(){ render(VOLTE_DROPS[Number(pick.value)||0]); };
if (VOLTE_DROPS.length) render(VOLTE_DROPS[0]);
</script>
</body>
</html>
"""


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python engine.py <data-root>")
    try:
        run_campaign(Path(sys.argv[1]))
    except Exception:
        traceback.print_exc()
        raise
