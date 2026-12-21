#!/usr/bin/env python3
"""Publish Excel v2.50 by renaming the CST Analysis sheet to VoLTE CST ANALYSIS.

Starts from v2.47 and rewrites only the sheet tab, banner, print header, and
workbook description. Every other part is copied byte for byte.
"""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = ROOT / "output" / "Bogura_DriveTest_Report_v2.47.xlsx"
DEST = ROOT / "output" / "Bogura_DriveTest_Report_v2.50.xlsx"
LATEST = ROOT / "output" / "Bogura_DriveTest_Report.xlsx"

OLD_NAME = "CST Analysis"
NEW_NAME = "VoLTE CST ANALYSIS"
REPLACEMENTS = {
    "xl/workbook.xml": [
        (f'name="{OLD_NAME}"', f'name="{NEW_NAME}"'),
    ],
    "xl/worksheets/sheet19.xml": [
        (f"{OLD_NAME}  &#183;  every Robi setup of 5 seconds or more", f"{NEW_NAME}  &#183;  every Robi setup of 5 seconds or more"),
        (f"{OLD_NAME}  &#183;  Excel v2.47", f"{NEW_NAME}  &#183;  Excel v2.50"),
    ],
    "docProps/core.xml": [
        (f"{OLD_NAME} splits every Robi setup", f"{NEW_NAME} splits every Robi setup"),
    ],
}


def main() -> None:
    if not BASE.exists():
        raise SystemExit(f"Missing {BASE}")
    tmp = DEST.with_suffix(".xlsx.tmp")
    with zipfile.ZipFile(BASE) as src, zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as dest:
        for info in src.infolist():
            data = src.read(info.filename)
            edits = REPLACEMENTS.get(info.filename)
            if edits:
                text = data.decode("utf-8")
                for old, new in edits:
                    count = text.count(old)
                    if count != 1:
                        raise SystemExit(f"{info.filename}: expected 1 occurrence of {old!r}, found {count}")
                    text = text.replace(old, new, 1)
                if OLD_NAME in text:
                    raise SystemExit(f"{info.filename} still contains {OLD_NAME!r}")
                data = text.encode("utf-8")
            dest.writestr(info, data)
    tmp.replace(DEST)
    shutil.copyfile(DEST, LATEST)
    print("wrote", DEST, DEST.stat().st_size)


if __name__ == "__main__":
    main()
