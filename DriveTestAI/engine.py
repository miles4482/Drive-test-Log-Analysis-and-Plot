#!/usr/bin/env python3
"""Adaptive drive-test runner.

Point it at a data root. It finds the logs in the folders below and writes
Excel, PowerPoint, and a web page. The RCA text is written from the Layer 3
and RF evidence in those files. Nothing is limited to one campaign name.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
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
        "hint": "Idle log in .sqz, .csv, .xlsb, .xlsx, .xls, or a .rar / .zip / .7z of those files",
    },
    {
        "key": "active",
        "label": "Active Mode Log File",
        "folder": "Active Mode Log File",
        "aliases": ("active mode log file", "active", "active mode", "active log"),
        "hint": "Active log in .sqz, .csv, .xlsb, .xlsx, .xls, or a .rar / .zip / .7z of those files",
    },
    {
        "key": "data_l3",
        "label": "Layer 3_Data",
        "folder": "Layer 3/Layer 3_Data",
        "leaf": "Layer 3_Data",
        "aliases": (
            "layer 3/layer 3 data",
            "layer 3 data",
            "layer 3_data",
            "data l3",
            "l3/data l3",
            "l3/data_l3",
            "l3/datal3",
        ),
        "hint": "Data Layer 3 as .txt, .xml, .csv, .log, or a .rar / .zip / .7z of those files",
    },
    {
        "key": "voice_l3",
        "label": "Layer 3_voice",
        "folder": "Layer 3/Layer 3_voice",
        "leaf": "Layer 3_voice",
        "aliases": (
            "layer 3/layer 3 voice",
            "layer 3 voice",
            "layer 3_voice",
            "voice l3",
            "l3/voice l3",
            "l3/voice_l3",
            "l3/voicel3",
        ),
        "hint": "Voice Layer 3 as .txt, .xml, .csv, .log, or a .rar / .zip / .7z, named {session}_A and {session}_B",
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
        "hint": "Drop and fail call list in .xlsx, .xlsb, .xls, .csv, or an archive of that file",
    },
    {
        "key": "cst",
        "label": "CST",
        "folder": "CST",
        "aliases": ("cst", "call setup time", "call setup", "cst log"),
        "hint": "CST log in .xlsx, .xlsb, .xls, .csv, or an archive of that file",
    },
    {
        "key": "dump",
        "label": "System Dump",
        "folder": "System Dump",
        "aliases": ("system dump", "systemdump", "site dump", "cell dump", "site database"),
        "hint": "System dump in .xlsb, .xlsx, .xls, .csv, or an archive of that file",
    },
)

LAYOUT = {task["key"]: (task["folder"],) for task in TASKS}

LOG_SUFFIXES = {".xlsb", ".xlsx", ".xls", ".csv", ".txt", ".xml", ".log", ".zip", ".7z", ".rar", ".sqz"}
ARCHIVE_SUFFIXES = {".zip", ".rar", ".7z"}
TABLE_SUFFIXES = {".xlsb", ".xlsx", ".xls", ".csv"}
TEXT_SUFFIXES = {".txt", ".xml", ".csv", ".log"}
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


def _file_head(path: Path) -> bytes:
    try:
        with path.open("rb") as handle:
            return handle.read(8)
    except OSError:
        return b""


def _zip_names(path: Path) -> list[str]:
    try:
        with zipfile.ZipFile(path) as archive:
            return [name.replace("\\", "/") for name in archive.namelist()]
    except (zipfile.BadZipFile, OSError):
        return []


def _office_zip(path: Path) -> bool:
    """Excel .xlsx and .xlsb files are zip packages. They are workbooks, not archives to unpack."""
    names = _zip_names(path)
    return any(name.startswith("xl/") for name in names)


def workbook_kind(path: Path) -> str:
    """Return .csv, .xlsx, .xlsb, or .xls when this file is a table the tool can read."""
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return ".csv"
    if suffix in {".xlsx", ".xlsm"}:
        return ".xlsx"
    if suffix in {".xlsb", ".xls"}:
        return suffix
    head = _file_head(path)
    if head.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        return ".xls"
    if head.startswith(b"PK") and _office_zip(path):
        names = _zip_names(path)
        if "xl/workbook.bin" in names:
            return ".xlsb"
        return ".xlsx"
    return ""


def _sniff_archive(path: Path) -> str:
    """Return .rar, .zip, or .7z when the file header says so."""
    head = _file_head(path)
    if head.startswith(b"Rar!\x1a\x07"):
        return ".rar"
    if head.startswith(b"PK"):
        if _office_zip(path):
            return ""
        return ".zip"
    if head.startswith(b"7z\xbc\xaf\x27\x1c"):
        return ".7z"
    return ""


def _archive_suffix(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in ARCHIVE_SUFFIXES:
        return suffix
    # A named workbook or Layer 3 text file stays that file, even though Excel starts with PK.
    if suffix in TABLE_SUFFIXES or suffix in TEXT_SUFFIXES or suffix == ".xlsm":
        return ""
    if workbook_kind(path):
        return ""
    return _sniff_archive(path)


def list_logs(folder: Path | None) -> list[Path]:
    if folder is None or not folder.exists():
        return []
    files = []
    for path in folder.rglob("*"):
        if not path.is_file() or path.name.startswith("."):
            continue
        files.append(path)
    return sorted(files, key=lambda p: p.name.lower())


def _looks_like_voice(files: list[Path]) -> bool:
    for path in files:
        name = path.name.lower()
        if name.endswith("_a.txt") or name.endswith("_b.txt"):
            return True
    return False


def _workbook_headers(path: Path) -> list[str]:
    try:
        frame, _sheet = read_table(path)
        return [str(col).strip() for col in frame.columns]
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
        if "EUtranCellId" in headers and "Azimuth" in headers and ({"Site", "SiteName"} & headers):
            return "dump"
    return ""


def _task_folder(root: Path, task: dict) -> Path | None:
    """Prefer the Layer 3 subfolder, and still accept the older folder name."""
    leaf = task.get("leaf")
    if leaf:
        candidates = [root / "Layer 3" / leaf, root / leaf]
        if task["key"] == "voice_l3":
            candidates.append(root / "Layer 3_Voice")
            candidates.append(root / "Layer 3" / "Layer 3_Voice")
        existing = [path for path in candidates if path.is_dir()]
        with_files = [path for path in existing if list_logs(path)]
        if with_files:
            return with_files[0]
        if existing:
            return existing[0]
    return find_child(root, task["aliases"] + (task["folder"], leaf or task["folder"]))


def discover(root: Path) -> dict:
    """Find the known task folders, then keep any extra folder for a later task."""
    root = Path(root)
    found = {}
    claimed: set[Path] = set()
    layer3 = root / "Layer 3"
    if layer3.is_dir():
        claimed.add(layer3.resolve())
    for task in TASKS:
        folder = _task_folder(root, task)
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


def _tool_dirs() -> list[Path]:
    here = Path(__file__).resolve().parent
    dirs = [
        here,
        here / "vendor",
        here.parent,
        here.parent / "vendor",
        here.parent.parent,
        here.parent.parent / "vendor",
    ]
    if getattr(sys, "frozen", False):
        dirs.append(Path(sys.executable).resolve().parent)
    return dirs


def _find_program(names: tuple[str, ...]) -> str | None:
    usable = names if sys.platform == "win32" else tuple(
        name for name in names if not name.lower().endswith(".exe")
    )
    for folder in _tool_dirs():
        for name in usable:
            candidate = folder / name
            if candidate.is_file():
                return str(candidate)
    for name in usable:
        found = shutil.which(name)
        if found:
            return found
    if sys.platform == "win32":
        extras = [
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "WinRAR" / "UnRAR.exe",
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "WinRAR" / "Rar.exe",
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "7-Zip" / "7z.exe",
            Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "WinRAR" / "UnRAR.exe",
            Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "7-Zip" / "7z.exe",
        ]
        for candidate in extras:
            if candidate.is_file() and candidate.name.lower() in {name.lower() for name in names}:
                return str(candidate)
    return None


def _run_extractor(cmd: list[str]) -> None:
    kwargs: dict = {"check": True, "stdout": subprocess.PIPE, "stderr": subprocess.PIPE}
    if sys.platform == "win32":
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    subprocess.run(cmd, **kwargs)


def _extract_archive(archive: Path, dest: Path) -> None:
    """Extract zip, rar, or 7z into dest."""
    dest.mkdir(parents=True, exist_ok=True)
    suffix = _archive_suffix(archive)
    errors: list[str] = []
    if suffix == ".zip":
        try:
            with zipfile.ZipFile(archive) as zf:
                zf.extractall(dest)
            return
        except zipfile.BadZipFile as exc:
            errors.append(str(exc))
    if suffix == ".rar":
        unrar = _find_program(("UnRAR.exe", "unrar.exe", "unrar", "rar"))
        if unrar:
            quiet = ["-idq"] if "unrar" in Path(unrar).name.lower() else []
            try:
                _run_extractor([unrar, "x", "-o+", "-y", *quiet, str(archive), str(dest) + os.sep])
                return
            except (subprocess.CalledProcessError, OSError) as exc:
                detail = getattr(exc, "stderr", b"") or b""
                errors.append(detail.decode("utf-8", "replace").strip() or str(exc))
    seven = _find_program(("7z.exe", "7z", "7za"))
    if seven and suffix in ARCHIVE_SUFFIXES:
        try:
            _run_extractor([seven, "x", "-y", f"-o{dest}", str(archive)])
            return
        except (subprocess.CalledProcessError, OSError) as exc:
            errors.append(str(exc))
    detail = f" ({errors[-1]})" if errors else ""
    raise SystemExit(
        f"Cannot open {archive.name}. Install WinRAR or 7-Zip on this PC, then generate the report again.{detail}"
    )


def resolve_log_workbook(
    files: list[Path],
    dest: Path,
    log=None,
    suffixes: tuple[str, ...] = (".xlsb", ".xlsx", ".xls", ".csv"),
) -> Path | None:
    """Return the Excel log, opening a rar, zip, or 7z when that is what the folder holds."""
    direct = _pick(files, suffixes)
    if direct is not None:
        return direct
    archives = [path for path in files if _archive_suffix(path)]
    if not archives:
        return None
    archive = max(archives, key=lambda path: path.stat().st_size)
    if dest.exists():
        shutil.rmtree(dest)
    _log(log, f"Opening archive {archive.name}")
    _extract_archive(archive, dest)
    extracted = [
        path for path in dest.rglob("*")
        if path.is_file() and path.suffix.lower() in set(suffixes)
    ]
    picked = _pick(extracted, suffixes)
    if picked is None:
        _log(log, f"{archive.name} has no Excel log inside.")
        return None
    _log(log, f"Log inside {archive.name}: {picked.name}")
    return picked


def read_table(path: Path, sheet: str | None = None):
    """Read one sheet from csv, xlsb, xlsx, or xls."""
    import pandas as pd

    suffix = workbook_kind(path) or path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path), path.name
    if suffix == ".xlsb":
        from pyxlsb import open_workbook

        rows: list[list] = []
        cols: list[str] = []
        with open_workbook(str(path)) as wb:
            sheet_name = sheet if sheet and sheet in wb.sheets else wb.sheets[0]
            book_sheet = wb.get_sheet(sheet_name)
            for i, row in enumerate(book_sheet.rows()):
                vals = [c.v for c in row]
                if i == 0:
                    cols = [str(v).strip() if v is not None else "" for v in vals]
                    continue
                if len(vals) < len(cols):
                    vals = vals + [None] * (len(cols) - len(vals))
                rows.append(vals[: len(cols)])
        return pd.DataFrame(rows, columns=cols), sheet_name
    engine = "xlrd" if suffix == ".xls" else None
    book = pd.ExcelFile(path, engine=engine)
    sheet_name = sheet if sheet and sheet in book.sheet_names else book.sheet_names[0]
    return pd.read_excel(book, sheet_name=sheet_name), sheet_name


def collect_folder_files(files: list[Path], dest: Path, log=None) -> list[Path]:
    """Return the folder files, with every rar, zip, 7z, and readable sqz unpacked."""
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True, exist_ok=True)
    collected: list[Path] = []
    for src in files:
        kind = _archive_suffix(src)
        if not kind and src.suffix.lower() == ".sqz":
            kind = _sniff_archive(src) or ".sqz"
        if kind in ARCHIVE_SUFFIXES or (src.suffix.lower() == ".sqz" and _sniff_archive(src)):
            unpacked = dest / src.stem
            _log(log, f"Opening archive {src.name}")
            try:
                _extract_archive(src, unpacked)
            except SystemExit as exc:
                _log(log, str(exc))
                continue
            extracted = [path for path in unpacked.rglob("*") if path.is_file()]
            _log(log, f"{src.name}: {len(extracted)} files inside")
            collected.extend(extracted)
            continue
        if src.suffix.lower() == ".sqz":
            _log(log, f"{src.name}: .sqz log found. The samples are read from a csv or Excel export in the same folder.")
            collected.append(src)
            continue
        table_kind = workbook_kind(src)
        if table_kind and src.suffix.lower() not in TABLE_SUFFIXES:
            named = dest / f"{src.name}{table_kind}"
            shutil.copy2(src, named)
            _log(log, f"{src.name}: workbook with no Excel extension, read as {named.name}")
            collected.append(named)
            continue
        collected.append(src)
    return collected


def table_files(files: list[Path]) -> list[Path]:
    return [path for path in files if workbook_kind(path)]


def pick_table(files: list[Path], required: tuple[str, ...]) -> Path | None:
    """Pick the table that has the required columns. Prefer the largest match."""
    hits = []
    for path in table_files(files):
        headers = set(_workbook_headers(path))
        if set(required) <= headers:
            hits.append(path)
    if hits:
        return max(hits, key=lambda path: path.stat().st_size)
    tables = table_files(files)
    if not tables:
        return None
    return max(tables, key=lambda path: path.stat().st_size)


def as_xlsx(path: Path, dest: Path) -> Path:
    """Give the drop/fail reader an xlsx, converting csv, xlsb, or xls when needed."""
    if path.suffix.lower() == ".xlsx":
        return path
    frame, _sheet = read_table(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    frame.to_excel(dest, index=False)
    return dest


def summarize_tables(files: list[Path]) -> dict:
    """Count rows in every table, so each csv or workbook in the folder is read."""
    rows = 0
    robi = 0
    read = []
    operators: dict[str, int] = {}
    for path in table_files(files):
        try:
            if workbook_kind(path) == ".csv":
                import csv

                with path.open(newline="", encoding="utf-8", errors="replace") as handle:
                    reader = csv.DictReader(handle)
                    count = 0
                    for row in reader:
                        count += 1
                        name = str(row.get("Operator") or "").strip()
                        if name:
                            operators[name] = operators.get(name, 0) + 1
                            if name == "Robi":
                                robi += 1
                rows += count
                read.append(f"{path.name}: {count} rows")
                continue
            frame, _sheet = read_table(path)
        except Exception as exc:
            read.append(f"{path.name}: could not read ({exc})")
            continue
        rows += int(len(frame))
        read.append(f"{path.name}: {len(frame)} rows")
        if "Operator" in frame.columns:
            counts = frame["Operator"].astype(str).str.strip().value_counts()
            for name, count in counts.items():
                operators[str(name)] = operators.get(str(name), 0) + int(count)
            robi += int(counts.get("Robi", 0))
    return {"files": len(table_files(files)), "rows": rows, "robi": robi, "operators": operators, "read": read}


def prepare_active(files: list[Path], dest: Path, log=None) -> Path | None:
    """Open every Active file. One workbook is used as it is. Several tables are combined."""
    import pandas as pd

    tables = table_files(files)
    if not tables:
        return None
    for path in tables:
        _log(log, f"Active file read: {path.name}")
    workbooks = [path for path in tables if workbook_kind(path) in {".xlsb", ".xlsx", ".xls"}]
    if len(tables) == 1:
        return tables[0]
    frames = []
    for path in tables:
        try:
            frame, _sheet = read_table(path)
        except Exception:
            continue
        frames.append(frame)
    if not frames:
        return workbooks[0] if workbooks else None
    combined = dest / "active_combined.csv"
    pd.concat(frames, ignore_index=True).to_csv(combined, index=False)
    _log(log, f"Active tables combined: {len(frames)} files → {combined.name}")
    return combined


def _pick(files: list[Path], suffixes: tuple[str, ...]) -> Path | None:
    for suffix in suffixes:
        hits = [p for p in files if (workbook_kind(p) or p.suffix.lower()) == suffix]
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
        suffix = _archive_suffix(src) or src.suffix.lower()
        if suffix in ARCHIVE_SUFFIXES:
            unpacked = dest / f"_{src.stem}"
            _extract_archive(src, unpacked)
            for text in unpacked.rglob("*"):
                if not text.is_file() or text.suffix.lower() not in TEXT_SUFFIXES:
                    continue
                target = dest / (text.stem + ".txt")
                if target.exists():
                    continue
                shutil.copy2(text, target)
            continue
        if suffix not in TEXT_SUFFIXES:
            continue
        if suffix == ".txt":
            _place_text(src, dest)
            continue
        target = dest / (src.stem + ".txt")
        if not target.exists():
            shutil.copy2(src, target)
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
        exports = [p for p in item["files"] if workbook_kind(p)]
        archives = [p for p in item["files"] if _archive_suffix(p)]
        if sqz and not exports and not archives and task["key"] in {"idle", "active"}:
            lines.append("  .sqz log found. The samples are read from a csv or Excel export in this same folder.")
        if archives:
            lines.append("  Archive found. The tool opens it and reads every file inside.")
        shown = item["files"][:40]
        for path in shown:
            lines.append(f"  {path.name} ({path.stat().st_size} bytes)")
        extra = len(item["files"]) - len(shown)
        if extra > 0:
            lines.append(f"  {extra} more files")
    for item in found.get("extra") or []:
        lines.append(f"Later task: {item['folder']} ({len(item['files'])} files)")
        for path in item["files"][:20]:
            lines.append(f"  {path.name} ({path.stat().st_size} bytes)")
        note = item.get("read_note")
        if note:
            lines.append(f"  {note}")
    return lines


def cst_summary(path: Path) -> dict:
    """Read the CST workbook and count the completed A-party setups."""
    import pandas as pd

    df, sheet = read_table(path, "CST Raw")
    df = df.rename(columns={c: str(c).strip() for c in df.columns})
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


def _dump_frame(path: Path):
    return read_table(path, "4G")


def dump_summary(path: Path) -> dict:
    """Read the cell system dump and count sites, cells, and bands."""
    frame, sheet = _dump_frame(path)
    frame = frame.rename(columns={c: str(c).strip() for c in frame.columns})
    site_col = "Site" if "Site" in frame.columns else "SiteName" if "SiteName" in frame.columns else ""
    if not site_col or "EUtranCellId" not in frame.columns:
        raise SystemExit(f"{path.name} is not a system dump. It needs Site and EUtranCellId.")
    cells = frame[frame["EUtranCellId"].notna() & frame[site_col].notna()]
    bands = []
    if "Band" in cells.columns:
        counts = cells["Band"].astype(str).str.strip().value_counts()
        bands = [(str(name), int(count)) for name, count in counts.items() if name and name != "nan"]
    return {
        "file": path.name,
        "sheet": sheet,
        "cells": int(len(cells)),
        "sites": int(cells[site_col].astype(str).str.strip().nunique()),
        "bands": bands,
    }


def _check_call_list(excel: Path) -> None:
    headers = _workbook_headers(excel)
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


def _write_excel(findings: list[dict], dest: Path, inventory: list[str], cst: dict | None = None, dump: dict | None = None, l3: dict | None = None) -> Path:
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
    if dump:
        ds = wb.create_sheet("System Dump", 1)
        ds["A1"] = "System Dump"
        ds["A1"].font = Font(bold=True, size=14)
        rows = [
            ("File", dump["file"]),
            ("Sheet", dump["sheet"]),
            ("Sites", dump["sites"]),
            ("Cells", dump["cells"]),
        ]
        for band, count in dump["bands"]:
            rows.append((f"Cells on {band}", count))
        for i, (label, value) in enumerate(rows, start=3):
            ds.cell(i, 1, label)
            ds.cell(i, 2, value)
        ds.column_dimensions["A"].width = 32
        ds.column_dimensions["B"].width = 42
    if l3:
        ls = wb.create_sheet("Layer 3", 1)
        ls["A1"] = "Layer 3"
        ls["A1"].font = Font(bold=True, size=14)
        line = 3
        for key, title in (("data", "Layer 3_Data"), ("voice", "Layer 3_voice")):
            block = l3.get(key)
            ls.cell(line, 1, title)
            if not block:
                ls.cell(line, 2, "No Layer 3 text in this folder yet.")
                line += 2
                continue
            ls.cell(line, 2, f"{block['files']} files, {block['messages']} messages, {block['sessions']} sessions")
            line += 1
            for name, count in block["top"]:
                ls.cell(line, 1, name)
                ls.cell(line, 2, count)
                line += 1
            line += 1
        cst_l3 = l3.get("cst")
        if cst_l3:
            ls.cell(line, 1, "CST calls of 5 s or more")
            ls.cell(line, 2, f"{cst_l3['with_l3']} of {cst_l3['slow']} have Layer 3 in Layer 3_voice")
            line += 2
            ls.cell(line, 1, "Session")
            ls.cell(line, 2, "CST (s)")
            ls.cell(line, 3, "Layer 3")
            line += 1
            for row in cst_l3["rows"]:
                ls.cell(line, 1, row["session"])
                ls.cell(line, 2, row["cst"])
                ls.cell(line, 3, row["note"])
                line += 1
        ls.column_dimensions["A"].width = 42
        ls.column_dimensions["B"].width = 18
        ls.column_dimensions["C"].width = 88
    wb.save(dest)
    return dest


def _write_ppt(findings: list[dict], dest: Path, inventory: list[str], cst: dict | None = None, dump: dict | None = None, l3: dict | None = None) -> Path:
    from pptx import Presentation
    from pptx.util import Inches

    import build_summary_ppt as ppt

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "Drive Test AI — Drop and Fail"
    chunks = [ppt._chunk_l3_pages(f) for f in findings]
    pages = 2 + (1 if cst else 0) + (1 if dump else 0) + (1 if l3 else 0) + sum(1 + len(c) + 1 for c in chunks)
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
    if dump:
        dump_slide = prs.slides.add_slide(prs.slide_layouts[6])
        ppt._box(dump_slide, 0, 0, prs.slide_width, Inches(0.7), ppt.NAVY)
        ppt._text(dump_slide, Inches(0.4), Inches(0.15), Inches(12), Inches(0.4), "System Dump", 22, ppt.WHITE, True)
        band_lines = "\n".join(f"{band}: {count} cells" for band, count in dump["bands"])
        ppt._text(
            dump_slide, Inches(0.4), Inches(1.1), Inches(12.2), Inches(5.2),
            f"File: {dump['file']}\n"
            f"Sites: {dump['sites']}\n"
            f"Cells: {dump['cells']}\n"
            f"{band_lines}",
            18, ppt.NAVY,
        )
    if l3:
        l3_slide = prs.slides.add_slide(prs.slide_layouts[6])
        ppt._box(l3_slide, 0, 0, prs.slide_width, Inches(0.7), ppt.NAVY)
        ppt._text(l3_slide, Inches(0.4), Inches(0.15), Inches(12), Inches(0.4), "Layer 3", 22, ppt.WHITE, True)
        lines = []
        for key, title in (("data", "Layer 3_Data"), ("voice", "Layer 3_voice")):
            block = l3.get(key)
            if block:
                lines.append(f"{title}: {block['files']} files, {block['messages']} messages, {block['sessions']} sessions")
            else:
                lines.append(f"{title}: no Layer 3 text yet")
        cst_l3 = l3.get("cst")
        if cst_l3:
            lines.append(f"CST calls of 5 s or more with Layer 3: {cst_l3['with_l3']} of {cst_l3['slow']}")
            for row in cst_l3["rows"][:6]:
                lines.append(f"{row['cst']:.3f} s  session {row['session']}: {row['note']}")
        ppt._text(l3_slide, Inches(0.4), Inches(1.0), Inches(12.4), Inches(5.8), "\n".join(lines), 16, ppt.NAVY)
    page = 3 + (1 if cst else 0) + (1 if dump else 0) + (1 if l3 else 0)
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


def _write_web(findings: list[dict], dest: Path, inventory: list[str], cst: dict | None = None, dump: dict | None = None, l3: dict | None = None) -> Path:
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
    if dump:
        bands = ", ".join(f"{band} {count}" for band, count in dump["bands"])
        files += (
            f"\n\nSystem Dump {dump['file']}: {dump['sites']} sites, {dump['cells']} cells"
            + (f", {bands}." if bands else ".")
        )
    if l3:
        for key, title in (("data", "Layer 3_Data"), ("voice", "Layer 3_voice")):
            block = l3.get(key)
            if block:
                files += f"\n{title}: {block['files']} files, {block['messages']} messages, {block['sessions']} sessions."
            else:
                files += f"\n{title}: no Layer 3 text yet."
        cst_l3 = l3.get("cst")
        if cst_l3:
            files += f"\nCST Layer 3: {cst_l3['with_l3']} of {cst_l3['slow']} calls of 5 s or more have a file in Layer 3_voice."
    html = html.replace("/*__FILES__*/", files)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")
    return dest


L3_HDR = None


def _l3_header():
    global L3_HDR
    if L3_HDR is None:
        import re

        L3_HDR = re.compile(
            r"^(\d{2}:\d{2}:\d{2}\.\d+)\s+([UD])\s+(\S+)\s+(.+?)\s+"
            r"(LTE|UMTS|GSM|VoIP)\s+(\S+)\s+(\S+)\s+(\S+)\s*$"
        )
    return L3_HDR


def _l3_messages(path: Path) -> list[dict]:
    rows = []
    header = _l3_header()
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return rows
    for line in text.splitlines():
        match = header.match(line.rstrip())
        if not match:
            continue
        time, direction, layer, name, tech, side, session, operator = match.groups()
        rows.append({
            "time": time,
            "dir": direction,
            "layer": layer,
            "name": name.strip(),
            "tech": tech,
            "side": side,
            "session": str(session),
            "operator": operator,
            "file": path.name,
        })
    return rows


def _seconds(stamp: str) -> float | None:
    try:
        hour, minute, rest = stamp.split(":")
        return int(hour) * 3600 + int(minute) * 60 + float(rest)
    except ValueError:
        return None


def scan_layer3(files: list[Path], kind: str) -> dict:
    """Read every Layer 3 text, xml, csv, log, and archive in one of the two Layer 3 folders."""
    import tempfile

    messages = []
    sessions = set()
    names: dict[str, int] = {}
    operators: dict[str, int] = {}
    text_files = 0
    with tempfile.TemporaryDirectory() as tmp:
        flat = _flatten_voice(files, Path(tmp))
        for path in sorted(flat.glob("*.txt")):
            text_files += 1
            for row in _l3_messages(path):
                messages.append(row)
                sessions.add(row["session"])
                names[row["name"]] = names.get(row["name"], 0) + 1
                operators[row["operator"]] = operators.get(row["operator"], 0) + 1
    top = sorted(names.items(), key=lambda item: (-item[1], item[0]))[:8]
    return {
        "kind": kind,
        "files": text_files,
        "messages": len(messages),
        "sessions": len(sessions),
        "operators": operators,
        "top": top,
        "rows": messages,
    }


def cst_l3_lookup(cst_path: Path, voice_files: list[Path]) -> dict:
    """Match slow CST calls to Layer 3 files in Layer 3_voice and read INVITE to 180."""
    import pandas as pd
    import tempfile

    df, sheet = read_table(cst_path, "CST Raw")
    df = df.rename(columns={c: str(c).strip() for c in df.columns})
    cst_col = "CST (S)" if "CST (S)" in df.columns else "CST"
    work = df.copy()
    if {"Call Mode", "Status", "Side"} <= set(work.columns):
        work = work[
            work["Call Mode"].isin(["VoLTE", "SRVCC"])
            & work["Status"].eq("Completed")
            & work["Side"].eq("A")
        ]
    if "Home Operator" in work.columns:
        work = work[work["Home Operator"].astype(str).str.strip().eq("Robi")]
    work = work[pd.to_numeric(work[cst_col], errors="coerce") >= 5]
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        flat = _flatten_voice(voice_files, Path(tmp))
        by_session: dict[str, list[Path]] = {}
        for path in flat.glob("*.txt"):
            session = path.name.split("_")[0]
            by_session.setdefault(session, []).append(path)
        for _, call in work.iterrows():
            session = str(call.get("Raw Session Id") or "").split(".")[0]
            cst_s = float(call[cst_col])
            paths = sorted(by_session.get(session) or [], key=lambda path: (0 if path.name.lower().endswith("_a.txt") else 1, path.name.lower()))
            invite = None
            ringing = None
            note = "No Layer 3 file for this session in Layer 3_voice."
            if paths:
                stamps = []
                for path in paths:
                    if path.name.lower().endswith("_b.txt") and any(item.name.lower().endswith("_a.txt") for item in paths):
                        continue
                    stamps.extend(_l3_messages(path))
                for row in stamps:
                    name = row["name"].upper()
                    if invite is None and "INVITE" in name and "REQUEST" in name:
                        invite = row["time"]
                    if invite and ringing is None and "RINGING" in name:
                        ringing = row["time"]
                if invite and ringing:
                    start = _seconds(invite)
                    end = _seconds(ringing)
                    gap = None if start is None or end is None else round(end - start, 3)
                    note = (
                        f"Layer 3 found. INVITE at {invite}, 180 Ringing at {ringing}"
                        + (f", setup {gap:.3f} s." if gap is not None else ".")
                    )
                elif invite:
                    note = f"Layer 3 found. INVITE at {invite}. 180 Ringing was not in the file."
                else:
                    note = "Layer 3 file found, and it has no SIP INVITE."
            rows.append({
                "session": session,
                "cst": round(cst_s, 3),
                "files": len(paths),
                "note": note,
            })
    found_n = sum(1 for row in rows if row["files"])
    return {"slow": len(rows), "with_l3": found_n, "rows": rows}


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

    drops = collect_folder_files(found["drops"]["files"], out / "_drops_extract", log)
    voice = collect_folder_files(found["voice_l3"]["files"], out / "_voice_extract", log)
    data_files = collect_folder_files(found["data_l3"]["files"], out / "_data_extract", log)
    excel_src = pick_table(drops, ("Call Status", "Session Id A", "Session Id B"))
    excel = as_xlsx(excel_src, out / "_drops_extract" / "call_list.xlsx") if excel_src else None
    voice_txt = [p for p in voice if p.suffix.lower() in TEXT_SUFFIXES or p.suffix.lower() == ".txt"]
    data_txt = [p for p in data_files if p.suffix.lower() in TEXT_SUFFIXES or p.suffix.lower() == ".txt"]
    if found["drops"]["files"] and excel is None:
        raise SystemExit(
            "Call Drop and Failed has a file, and no call-list workbook could be read from it. "
            "The report was not written."
        )
    if found["voice_l3"]["files"] and not voice_txt:
        raise SystemExit(
            "Layer 3_voice has a file, and no Layer 3 text could be read from it. "
            "The report was not written."
        )
    _log(log, "Checking Layer 3_Data and Layer 3_voice for every activity…")
    data_l3 = scan_layer3(data_txt, "data") if data_txt else None
    voice_l3 = scan_layer3(voice_txt, "voice") if voice_txt else None
    if data_l3:
        _log(log, f"Layer 3_Data: {data_l3['files']} files · {data_l3['messages']} messages · {data_l3['sessions']} sessions")
    else:
        _log(log, "Layer 3_Data has no Layer 3 text yet.")
    if voice_l3:
        _log(log, f"Layer 3_voice: {voice_l3['files']} files · {voice_l3['messages']} messages · {voice_l3['sessions']} sessions")
    else:
        _log(log, "Layer 3_voice has no Layer 3 text yet.")
    findings: list[dict] = []
    if excel is not None and voice_txt:
        _check_call_list(excel)
        voice_dir = _flatten_voice(voice_txt, out / "_voice_l3")
        active_files = collect_folder_files(found["active"]["files"], out / "_active_extract", log)
        active = prepare_active(active_files, out / "_active_extract", log)
        _log(log, f"Call list: {excel.name}")
        _log(log, f"Voice L3 files: {len(voice_txt)}")
        if active is None:
            _log(log, "Active log: not provided — maps will have no route samples")
        else:
            _log(log, f"Active log: {active.name}")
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
            _log(log, "Layer 3_voice has no {session}_A.txt files yet. Drop and fail analysis waits for those files.")

    cst_files = collect_folder_files(found["cst"]["files"], out / "_cst_extract", log)
    cst_file = pick_table(cst_files, ("CST (S)",)) or pick_table(cst_files, ("CST",))
    cst = None
    if cst_file is not None:
        cst = cst_summary(cst_file)
        _log(
            log,
            f"CST: {cst['file']} · {cst['calls']} completed A-party calls · "
            f"median {cst['median']:.3f} s · {cst['slow']} calls of 5 s or more · longest {cst['longest']:.3f} s",
        )
    elif found["cst"]["files"]:
        raise SystemExit("CST folder has a file, and no workbook could be read from it. The report was not written.")
    else:
        _log(log, "CST folder has no workbook yet.")

    cst_l3 = None
    if cst_file is not None:
        cst_l3 = cst_l3_lookup(cst_file, voice_txt)
        _log(
            log,
            f"CST Layer 3: {cst_l3['with_l3']} of {cst_l3['slow']} calls of 5 s or more have a file in Layer 3_voice.",
        )
        for row in cst_l3["rows"][:8]:
            _log(log, f"  CST {row['cst']:.3f} s · session {row['session']} · {row['note']}")

    dump_files = collect_folder_files(found["dump"]["files"], out / "_dump_extract", log)
    dump_file = pick_table(dump_files, ("EUtranCellId",))
    dump = None
    if dump_file is not None:
        _log(log, f"Reading system dump {dump_file.name}…")
        dump = dump_summary(dump_file)
        band_text = ", ".join(f"{band} {count}" for band, count in dump["bands"])
        _log(
            log,
            f"System Dump: {dump['file']} · {dump['sites']} sites · {dump['cells']} cells"
            + (f" · {band_text}" if band_text else ""),
        )
    elif found["dump"]["files"]:
        raise SystemExit("System Dump folder has a file, and no workbook could be read from it. The report was not written.")
    else:
        _log(log, "System Dump folder has no workbook yet.")

    idle_files = collect_folder_files(found["idle"]["files"], out / "_idle_extract", log)
    idle = summarize_tables(idle_files) if table_files(idle_files) else None
    if idle:
        _log(log, f"Idle: {idle['files']} tables · {idle['rows']} rows · Robi {idle['robi']}")
        for line in idle["read"][:8]:
            _log(log, f"  {line}")
    elif found["idle"]["files"]:
        _log(log, "Idle folder has a file, and no csv or Excel samples were found inside it.")
    else:
        _log(log, "Idle folder has no log yet.")

    for item in found.get("extra") or []:
        extra_files = collect_folder_files(item["files"], out / "_later_extract" / item["folder"].name, log)
        tables = summarize_tables(extra_files) if table_files(extra_files) else None
        texts = [path for path in extra_files if path.suffix.lower() in TEXT_SUFFIXES]
        bits = []
        if tables:
            bits.append(f"{tables['files']} tables, {tables['rows']} rows")
        if texts:
            bits.append(f"{len(texts)} text files")
        item["read_note"] = "Read: " + (", ".join(bits) if bits else "no table or text log in this folder")
        _log(log, f"Later task {item['folder'].name}: {item['read_note']}")

    idle_n = len(found["idle"]["files"])
    active_n = len(found["active"]["files"])
    data_n = len(found["data_l3"]["files"])
    _log(log, f"Idle files: {idle_n}. Active files: {active_n}. Data L3 files: {data_n}.")
    voice_n = len(voice_txt)
    if not findings and cst is None and dump is None and idle_n == 0 and active_n == 0 and data_n == 0 and voice_n == 0:
        raise SystemExit("No task folder has a file yet. Put the logs in the folders, then generate the report.")

    inventory = _inventory_lines(found)
    l3 = {"data": data_l3, "voice": voice_l3, "cst": cst_l3}
    excel_path = _write_excel(findings, out / "DriveTest_Report.xlsx", inventory, cst, dump, l3)
    _log(log, f"Excel: {excel_path}")
    ppt_path = _write_ppt(findings, out / "DriveTest_Summary.pptx", inventory, cst, dump, l3)
    _log(log, f"PPT: {ppt_path}")
    web_path = _write_web(findings, out / "DriveTest_Web.html", inventory, cst, dump, l3)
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
