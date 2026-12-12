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

# Folder names the user keeps on disk. Matching is case-insensitive.
LAYOUT = {
    "idle": ("idle",),
    "active": ("active",),
    "data_l3": ("L3/Data L3", "L3/Data_L3", "L3/DataL3"),
    "voice_l3": ("L3/Voice L3", "L3/Voice_L3", "L3/VoiceL3"),
    "drops": (
        "Drop and failed call",
        "Dropped and failed call",
        "Drop and fail",
        "Drop_and_failed_call",
    ),
}

LOG_SUFFIXES = {".xlsb", ".xlsx", ".xls", ".csv", ".txt", ".xml", ".zip", ".7z"}


def _log(cb, text: str) -> None:
    print(text, flush=True)
    if cb:
        cb(text)


def find_child(root: Path, candidates: tuple[str, ...]) -> Path | None:
    """Return the first existing folder, ignoring case and extra spaces."""
    if not root.exists():
        return None
    wanted = {c.replace("\\", "/").lower() for c in candidates}
    for path in [root, *root.rglob("*")]:
        if not path.is_dir():
            continue
        rel = path.relative_to(root).as_posix().lower()
        if rel in wanted:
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


def discover(root: Path) -> dict:
    found = {}
    for key, names in LAYOUT.items():
        folder = find_child(root, names)
        found[key] = {"folder": folder, "files": list_logs(folder)}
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
    labels = {
        "idle": "Idle",
        "active": "Active",
        "data_l3": "Data L3",
        "voice_l3": "Voice L3",
        "drops": "Drop and failed call",
    }
    lines = ["The tool read these folders and files."]
    for key, label in labels.items():
        item = found[key]
        folder = item["folder"]
        lines.append(f"{label}: {folder if folder else 'folder not found'}")
        shown = item["files"][:40]
        for path in shown:
            lines.append(f"  {path.name} ({path.stat().st_size} bytes)")
        extra = len(item["files"]) - len(shown)
        if extra > 0:
            lines.append(f"  {extra} more files")
    return lines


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


def _write_excel(findings: list[dict], dest: Path, inventory: list[str]) -> Path:
    import publish_report_v241 as pub

    pub.TMP_SHEET = dest.parent / "_rca_sheet.xlsx"
    sheet = pub.build_rca_workbook(findings)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(sheet, dest)
    import openpyxl
    from openpyxl.styles import Font

    wb = openpyxl.load_workbook(dest)
    ws = wb.create_sheet("Files read", 0)
    ws["A1"] = "Files the tool read"
    ws["A1"].font = Font(bold=True, size=14)
    for i, line in enumerate(inventory, start=3):
        ws.cell(i, 1, line)
    ws.column_dimensions["A"].width = 88
    wb.save(dest)
    return dest


def _write_ppt(findings: list[dict], dest: Path, inventory: list[str]) -> Path:
    from pptx import Presentation
    from pptx.util import Inches

    import build_summary_ppt as ppt

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "Drive Test AI — Drop and Fail"
    chunks = [ppt._chunk_l3_pages(f) for f in findings]
    pages = 2 + sum(1 + len(c) + 1 for c in chunks)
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
    page = 3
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


def _write_web(findings: list[dict], dest: Path, inventory: list[str]) -> Path:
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
    html = html.replace("/*__FILES__*/", "\n".join(inventory))
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")
    return dest


def run_campaign(
    root: Path,
    log=None,
    api_key: str = "",
    base_url: str = "",
    model: str = "",
) -> dict:
    """Read the data root and write output/Excel, output/PPT, output/Web."""
    root = Path(root)
    out = root / "output"
    out.mkdir(parents=True, exist_ok=True)
    found = discover(root)
    _log(log, f"Data root: {root}")
    for key, item in found.items():
        folder = item["folder"]
        _log(log, f"  {key}: {folder or 'MISSING'} ({len(item['files'])} files)")

    drops = found["drops"]["files"]
    voice = found["voice_l3"]["files"]
    excel = _pick(drops, (".xlsx", ".xls"))
    if excel is None:
        raise SystemExit("Put the call drop/fail workbook (.xlsx) in 'Drop and failed call'.")
    _check_call_list(excel)
    voice_txt = [p for p in voice if p.suffix.lower() in {".txt", ".zip"}]
    if not voice_txt:
        raise SystemExit("Put the voice Layer 3 text files in 'L3/Voice L3'. Names are {session}_A.txt and {session}_B.txt.")

    voice_dir = _flatten_voice(voice_txt, out / "_voice_l3")
    active = _pick(found["active"]["files"], (".xlsb", ".xlsx"))
    _log(log, f"Call list: {excel.name}")
    _log(log, f"Voice L3 files: {len(voice_txt)}")
    _log(log, f"Active log: {active.name if active else 'not provided — maps will have no route samples'}")
    idle_n = len(found["idle"]["files"])
    data_n = len(found["data_l3"]["files"])
    _log(log, f"Idle files: {idle_n}. Data L3 files: {data_n}.")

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

    inventory = _inventory_lines(found)
    excel_path = _write_excel(findings, out / "DriveTest_Report.xlsx", inventory)
    _log(log, f"Excel: {excel_path}")
    ppt_path = _write_ppt(findings, out / "DriveTest_Summary.pptx", inventory)
    _log(log, f"PPT: {ppt_path}")
    web_path = _write_web(findings, out / "DriveTest_Web.html", inventory)
    _log(log, f"Web: {web_path}")
    _log(log, "Done.")
    return {"excel": excel_path, "ppt": ppt_path, "web": web_path, "findings": len(findings)}


def create_folders(root: Path) -> None:
    root = Path(root)
    for names in LAYOUT.values():
        (root / names[0]).mkdir(parents=True, exist_ok=True)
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
