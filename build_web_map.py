#!/usr/bin/env python3
"""Build the interactive RSRP / RSRQ coverage page.

The page follows the RSRP and RSRQ sheets: Idle and Active, all-band and
L900 / L1800 / L2100 / L2600, on the same 50 m bins. Each plotted spot keeps
the Cell ID and the Cell Name from System DUMP.xlsb.

Idle Cell ID is the Sector Id. Cell Name is the dump EUtranCellId whose
eNBId and cellId match the idle eNB-Id and Sector Id.

Active Cell ID is Cell Id mod 256, and eNBId is Cell Id divided by 256
rounded down. Cell Name is the dump EUtranCellId for that pair.
"""
from __future__ import annotations

import json
import math
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from merge_and_analyze import (
    ACTIVE_MERGED,
    select_active_report,
    MAP_BIN_M,
    MERGED_CSV,
    REPORT_LAYERS,
    SITE_DB_PATH,
    _bin_steps,
    best_server,
    earfcn_to_layer,
    filter_by_layer,
    load_active_merged,
    load_merged_csv,
    strongest_fix,
    strongest_location,
)

ROOT = Path(__file__).resolve().parent
WEB_DIR = ROOT / "web"
DATA_JS = WEB_DIR / "coverage_data.js"


def load_cell_directory(path: Path = SITE_DB_PATH) -> tuple[pd.DataFrame, pd.DataFrame]:
    """EUtranCellId names keyed by eNB, cell, and EARFCN."""
    from pyxlsb import open_workbook

    rows: list[list] = []
    cols: list[str] = []
    with open_workbook(str(path)) as wb:
        sheet_name = "4G" if "4G" in wb.sheets else wb.sheets[0]
        sheet = wb.get_sheet(sheet_name)
        for i, row in enumerate(sheet.rows()):
            vals = [c.v for c in row]
            if i == 0:
                cols = [str(v).strip() if v is not None else "" for v in vals]
                continue
            rows.append(vals)
    dump = pd.DataFrame(rows, columns=cols)
    missing = [c for c in ("eNBId", "cellId", "EARFCN", "EUtranCellId") if c not in dump.columns]
    if missing:
        raise SystemExit(f"System dump is missing columns: {missing}")
    dump["eNBId"] = pd.to_numeric(dump["eNBId"], errors="coerce")
    dump["cellId"] = pd.to_numeric(dump["cellId"], errors="coerce")
    dump["EARFCN"] = pd.to_numeric(dump["EARFCN"], errors="coerce")
    dump["EUtranCellId"] = dump["EUtranCellId"].astype("string").str.strip()
    dump = dump.dropna(subset=["eNBId", "cellId", "EUtranCellId"])
    dump = dump[dump["EUtranCellId"].ne("") & dump["EUtranCellId"].ne("<NA>")]
    dump["eNBId"] = dump["eNBId"].astype(np.int64)
    dump["cellId"] = dump["cellId"].astype(np.int64)
    exact = (
        dump.dropna(subset=["EARFCN"])
        .assign(EARFCN=lambda frame: frame["EARFCN"].round().astype(np.int64))
        .drop_duplicates(["eNBId", "cellId", "EARFCN"], keep="first")
        [["eNBId", "cellId", "EARFCN", "EUtranCellId"]]
    )
    pair = (
        dump.groupby(["eNBId", "cellId"], sort=False)["EUtranCellId"]
        .agg(lambda series: series.iloc[0] if series.nunique() == 1 else "")
        .reset_index()
        .rename(columns={"EUtranCellId": "pair_name"})
    )
    pair = pair[pair["pair_name"].ne("")]
    return exact, pair


def _as_int(series: pd.Series) -> pd.Series:
    num = pd.to_numeric(series, errors="coerce")
    return num.round().astype("Int64")


def attach_identity(df: pd.DataFrame, mode: str, exact: pd.DataFrame, pair: pd.DataFrame) -> pd.DataFrame:
    """Add the Cell ID and Cell Name used by the click popup."""
    work = df.copy()
    if mode == "idle":
        enb = _as_int(work["eNB-Id"]) if "eNB-Id" in work.columns else pd.Series(pd.NA, index=work.index, dtype="Int64")
        cell = _as_int(work["Sector Id"]) if "Sector Id" in work.columns else pd.Series(pd.NA, index=work.index, dtype="Int64")
        full = pd.to_numeric(work["Cell Id"], errors="coerce")
        missing = cell.isna() & full.notna()
        if missing.any():
            enb = enb.mask(missing, (full // 256).round().astype("Int64"))
            cell = cell.mask(missing, (full % 256).round().astype("Int64"))
    else:
        full = pd.to_numeric(work["Cell Id"], errors="coerce")
        enb = (full // 256).round().astype("Int64")
        cell = (full % 256).round().astype("Int64")
    work["cell_id"] = cell
    work["_enb"] = enb
    earfcn = pd.to_numeric(work.get("DL EARFCN"), errors="coerce").round().astype("Int64")
    work["_earfcn"] = earfcn
    keyed = work.merge(exact, left_on=["_enb", "cell_id", "_earfcn"], right_on=["eNBId", "cellId", "EARFCN"], how="left")
    keyed = keyed.merge(pair, left_on=["_enb", "cell_id"], right_on=["eNBId", "cellId"], how="left", suffixes=("", "_pair"))
    if len(keyed) != len(work):
        raise RuntimeError(f"Cell name lookup changed the row count ({len(work)} -> {len(keyed)})")
    name = keyed["EUtranCellId"].astype("string")
    name = name.mask(name.isna() | name.eq("") | name.eq("<NA>"), keyed["pair_name"].astype("string"))
    cleaned = name.fillna("").astype(str)
    cleaned = cleaned.where(~cleaned.isin(["<NA>", "nan", "None"]), "")
    work["cell_name"] = cleaned.to_numpy()
    return work


def bin_track(df: pd.DataFrame) -> pd.DataFrame:
    """One spot per 50 m bin: median colour, cell from the sample nearest that median."""
    work = df.dropna(subset=["Longitude", "Latitude"]).copy().reset_index(drop=True)
    work["RSRP"] = pd.to_numeric(work["RSRP"], errors="coerce")
    work["RSRQ"] = pd.to_numeric(work["RSRQ"], errors="coerce")
    work = work[work["RSRP"].notna() | work["RSRQ"].notna()]
    if work.empty:
        return work
    lat = work["Latitude"]
    lon = work["Longitude"]
    dlat, dlon = _bin_steps(lat, MAP_BIN_M)
    work["_bin"] = list(zip(np.floor(lat / dlat).astype(np.int64), np.floor(lon / dlon).astype(np.int64)))
    med = work.groupby("_bin", sort=False)[["RSRP", "RSRQ"]].median()
    work["_med"] = work["_bin"].map(med["RSRP"])
    work["_dist"] = (work["RSRP"] - work["_med"]).abs()
    work["_dist"] = work["_dist"].fillna(1e9)
    rep_idx = work.groupby("_bin", sort=False)["_dist"].idxmin()
    rep = work.loc[rep_idx, ["_bin", "cell_id", "cell_name"]].set_index("_bin")
    pos = work.groupby("_bin", sort=False)[["Latitude", "Longitude"]].mean()
    out = pos.join(med).join(rep)
    out = out.reset_index(drop=True)
    return out


def _records(frame: pd.DataFrame, names: dict[str, int]) -> dict:
    if frame.empty:
        return {"lon": [], "lat": [], "rsrp": [], "rsrq": [], "cell": [], "name": []}
    cell = pd.to_numeric(frame["cell_id"], errors="coerce")
    name_ids = []
    for value in frame["cell_name"].astype(str):
        if value in ("", "nan", "<NA>"):
            name_ids.append(0)
            continue
        if value not in names:
            names[value] = len(names)
        name_ids.append(names[value])
    def series_or_null(col: str, digits: int) -> list:
        num = pd.to_numeric(frame[col], errors="coerce").round(digits)
        return [None if pd.isna(v) else float(v) for v in num]

    cells = [None if pd.isna(v) else int(v) for v in cell]
    return {
        "lon": series_or_null("Longitude", 5),
        "lat": series_or_null("Latitude", 5),
        "rsrp": series_or_null("RSRP", 1),
        "rsrq": series_or_null("RSRQ", 1),
        "cell": cells,
        "name": name_ids,
    }


def _load_coverage_payload() -> dict:
    if not DATA_JS.exists():
        raise SystemExit(f"Missing {DATA_JS.name}; run a full web build first")
    text = DATA_JS.read_text().strip()
    if not text.startswith("const COVERAGE = ") or not text.endswith(";"):
        raise SystemExit(f"{DATA_JS.name} is not a coverage page")
    return json.loads(text[len("const COVERAGE = "):-1])


def _names_dict_from_payload(payload: dict) -> dict[str, int]:
    """Keep existing Idle name indices stable when only Active is rebuilt."""
    names: dict[str, int] = {"": 0}
    for index, value in enumerate(payload.get("names") or [""]):
        if index == 0:
            continue
        if value and value not in names:
            names[value] = index
    return names


def _write_coverage_payload(payload: dict) -> None:
    WEB_DIR.mkdir(parents=True, exist_ok=True)
    text = "const COVERAGE = " + json.dumps(payload, separators=(",", ":")) + ";\n"
    DATA_JS.write_text(text)
    print(f"Wrote {DATA_JS} ({DATA_JS.stat().st_size / 1e6:.1f} MB)", flush=True)


def build_active_only() -> None:
    """Refresh Active coverage sets only. Idle maps, feeder, and site pies stay as published.

    Standing rule: when Active Mode logs change, bump the web version and call this
    path so Idle layers are not regenerated.
    """
    if not ACTIVE_MERGED.exists():
        raise SystemExit("Merged Active drive log is missing.")
    if not SITE_DB_PATH.exists():
        raise SystemExit(f"Missing {SITE_DB_PATH.name}")
    payload = _load_coverage_payload()
    idle_keys = [key for key in payload.get("sets", {}) if key.startswith("idle|")]
    if not idle_keys:
        raise SystemExit("Existing coverage has no Idle sets to preserve")
    print("Loading system dump", flush=True)
    exact, pair = load_cell_directory()
    print(f"  names by EARFCN {len(exact):,}  unique pairs {len(pair):,}", flush=True)
    print("Loading Active drive log only", flush=True)
    active = select_active_report(load_active_merged())
    active_all = strongest_location(active)
    print(f"Active plotted {len(active_all):,} (Idle sets left unchanged)", flush=True)

    tracks: dict[str, pd.DataFrame] = {"active|all": active_all}
    for layer in REPORT_LAYERS:
        tracks[f"active|{layer}"] = filter_by_layer(active_all, layer)

    names = _names_dict_from_payload(payload)
    for key, frame in tracks.items():
        print(f"Binning {key} ({len(frame):,} rows)", flush=True)
        identified = attach_identity(frame, "active", exact, pair)
        binned = bin_track(identified)
        named = int((binned["cell_name"].astype(str).str.len() > 0).sum()) if not binned.empty else 0
        print(f"  {len(binned):,} spots, {named:,} with a Cell Name", flush=True)
        payload["sets"][key] = _records(binned, names)

    ordered = [""] * len(names)
    for value, index in names.items():
        ordered[index] = value
    payload["names"] = ordered
    _write_coverage_payload(payload)
    # Cell RF params must cover any new Active names; site pies stay dump-based.
    add_cell_params()
    package_web()


def build() -> None:
    if not MERGED_CSV.exists() or not ACTIVE_MERGED.exists():
        raise SystemExit("Merged drive logs are missing.")
    if not SITE_DB_PATH.exists():
        raise SystemExit(f"Missing {SITE_DB_PATH.name}")
    print("Loading system dump", flush=True)
    exact, pair = load_cell_directory()
    print(f"  names by EARFCN {len(exact):,}  unique pairs {len(pair):,}", flush=True)
    print("Loading drive logs", flush=True)
    idle = load_merged_csv()
    active = select_active_report(load_active_merged())
    idle_base = strongest_fix(idle)
    idle_all = best_server(idle_base)
    active_all = strongest_location(active)
    print(f"Idle best server {len(idle_all):,}  Active plotted {len(active_all):,}", flush=True)

    tracks: dict[str, pd.DataFrame] = {
        "idle|all": idle_all,
        "active|all": active_all,
    }
    for layer in REPORT_LAYERS:
        tracks[f"idle|{layer}"] = best_server(filter_by_layer(idle_base, layer))
        tracks[f"active|{layer}"] = filter_by_layer(active_all, layer)

    names: dict[str, int] = {"": 0}
    sets = {}
    for key, frame in tracks.items():
        mode = "idle" if key.startswith("idle") else "active"
        print(f"Binning {key} ({len(frame):,} rows)", flush=True)
        identified = attach_identity(frame, mode, exact, pair)
        binned = bin_track(identified)
        named = int((binned["cell_name"].astype(str).str.len() > 0).sum()) if not binned.empty else 0
        print(f"  {len(binned):,} spots, {named:,} with a Cell Name", flush=True)
        sets[key] = _records(binned, names)

    # names dict was filled in first-seen order starting at 1; index 0 stays blank.
    ordered = [""] * len(names)
    for value, index in names.items():
        ordered[index] = value
    payload = {"names": ordered, "sets": sets}
    _write_coverage_payload(payload)
    add_cell_params()
    add_site_pies()
    package_web()


RF_COLUMNS = (
    "Azimuth", "Height", "E_tilt", "M_tilt", "RS Power(dBm)",
    "dlChannelBandwidth", "noOfTxAntennas", "noOfRxAntennas",
)
RF_DIGITS = (1, 1, 1, 1, 2, 0, 0, 0)


def _rf_number(value, digits: int):
    number = pd.to_numeric(pd.Series([value]), errors="coerce").iloc[0]
    if pd.isna(number):
        return None
    return round(float(number), digits)


def add_cell_params() -> int:
    """Azimuth, height, tilts and RS power for each CellName, from the system dump."""
    from pyxlsb import open_workbook

    lookup: dict[str, list] = {}
    with open_workbook(str(SITE_DB_PATH)) as wb:
        sheet_name = "4G" if "4G" in wb.sheets else wb.sheets[0]
        sheet = wb.get_sheet(sheet_name)
        index: dict[str, int] = {}
        for i, row in enumerate(sheet.rows()):
            vals = [c.v for c in row]
            if i == 0:
                cols = [str(v).strip() if v is not None else "" for v in vals]
                missing = [name for name in ("EUtranCellId",) + RF_COLUMNS if name not in cols]
                if missing:
                    raise SystemExit(f"System dump is missing columns: {missing}")
                index = {name: cols.index(name) for name in ("EUtranCellId",) + RF_COLUMNS}
                continue
            raw_name = vals[index["EUtranCellId"]]
            if raw_name is None:
                continue
            name = str(raw_name).strip()
            if not name or name in lookup:
                continue
            lookup[name] = [
                _rf_number(vals[index[col]], digits)
                for col, digits in zip(RF_COLUMNS, RF_DIGITS)
            ]
    text = DATA_JS.read_text().strip()
    if not text.startswith("const COVERAGE = "):
        raise SystemExit(f"{DATA_JS.name} is not a coverage page")
    payload = json.loads(text[len("const COVERAGE = "):-1])
    cells: list = []
    filled = 0
    for name in payload["names"]:
        if not name:
            cells.append(None)
            continue
        row = lookup.get(name)
        cells.append(row)
        if row is not None:
            filled += 1
    payload["cells"] = cells
    DATA_JS.write_text("const COVERAGE = " + json.dumps(payload, separators=(",", ":")) + ";\n")
    print(f"Cell parameters {filled:,} of {len(payload['names']) - 1:,} names", flush=True)
    return filled


_SECTOR_CELLS: dict[tuple[str, str], list] | None = None


def _grab(value, digits: int):
    if value is None:
        return None
    try:
        if math.isnan(value):
            return None
    except TypeError:
        return None
    if digits == 0:
        return int(value)
    return float(value)


def _sector_cell_index() -> dict[tuple[str, str], list]:
    """Cell parameters for each site and sector, from the system dump."""
    global _SECTOR_CELLS
    if _SECTOR_CELLS is not None:
        return _SECTOR_CELLS
    from merge_and_analyze import _SITE_CELLS

    buckets: dict[tuple[str, str], list] = {}
    frame = _SITE_CELLS
    if frame is None or frame.empty:
        _SECTOR_CELLS = buckets
        return buckets
    work = frame.loc[:, [
        "SiteName", "Sector", "EUtranCellId", "cellId",
        "Azimuth", "Height", "E_tilt", "M_tilt", "RS Power(dBm)",
        "dlChannelBandwidth", "noOfTxAntennas", "noOfRxAntennas",
    ]].copy()
    for col in ("SiteName", "Sector", "EUtranCellId"):
        work[col] = work[col].map(lambda value: "" if value is None else str(value).strip())
    work = work[
        work["SiteName"].ne("")
        & work["Sector"].ne("")
        & work["EUtranCellId"].ne("")
        & work["EUtranCellId"].str.lower().ne("nan")
    ]
    work = work.drop_duplicates(["SiteName", "Sector", "EUtranCellId"], keep="first")
    work = work.rename(columns={
        "SiteName": "site",
        "Sector": "sector",
        "EUtranCellId": "name",
        "cellId": "cid",
        "Azimuth": "az",
        "Height": "ht",
        "E_tilt": "et",
        "M_tilt": "mt",
        "RS Power(dBm)": "pwr",
        "dlChannelBandwidth": "bw",
        "noOfTxAntennas": "tx",
        "noOfRxAntennas": "rx",
    })
    for col, digits in (
        ("cid", 0), ("az", 1), ("ht", 1), ("et", 1), ("mt", 1),
        ("pwr", 2), ("bw", 0), ("tx", 0), ("rx", 0),
    ):
        work[col] = pd.to_numeric(work[col], errors="coerce").round(digits)
    for row in work.itertuples(index=False):
        key = (row.site, row.sector)
        buckets.setdefault(key, []).append([
            row.name,
            _grab(row.cid, 0),
            _grab(row.az, 1),
            _grab(row.ht, 1),
            _grab(row.et, 1),
            _grab(row.mt, 1),
            _grab(row.pwr, 2),
            _grab(row.bw, 0),
            _grab(row.tx, 0),
            _grab(row.rx, 0),
        ])
    for rows in buckets.values():
        rows.sort(key=lambda item: item[0])
    _SECTOR_CELLS = buckets
    return buckets


def _cells_for_sector(site: str, sector: str) -> list:
    return _sector_cell_index().get((site, sector), [])


def add_site_pies(radius_km: float = 3.0) -> int:
    """Every site in the system dump, one centre and every sector arm.

    The page draws a site only while its centre is inside the chart. radius_km
    is unused; it remains so older calls keep working.
    """
    from merge_and_analyze import load_site_sectors

    del radius_km
    text = DATA_JS.read_text().strip()
    if not text.startswith("const COVERAGE = "):
        raise SystemExit(f"{DATA_JS.name} is not a coverage page")
    payload = json.loads(text[len("const COVERAGE = "):-1])
    sectors = load_site_sectors()
    sites: list[list] = []
    for _site, part in sectors.groupby("SiteName", sort=False):
        part = part.drop_duplicates(subset=["Sector"]).dropna(subset=["azimuth"])
        if part.empty:
            continue
        arms = []
        site_name = str(_site).strip()
        if site_name.lower() == "nan":
            site_name = ""
        for _, row in part.iterrows():
            name = str(row["Sector"]).strip()
            if not name or name.lower() == "nan":
                continue
            arms.append([
                name,
                round(float(row["azimuth"]) % 360.0, 1),
                _cells_for_sector(site_name, name),
            ])
        if not arms:
            continue
        sites.append([
            round(float(part["lat"].median()), 5),
            round(float(part["lon"].median()), 5),
            site_name,
            arms,
        ])
    payload["sites"] = sites
    DATA_JS.write_text("const COVERAGE = " + json.dumps(payload, separators=(",", ":")) + ";\n")
    print(f"Site pies {len(sites):,} from the system dump", flush=True)
    return len(sites)


def _web_version(html_text: str) -> str:
    match = re.search(r"<h1>Bogura coverage v(\d+(?:\.\d+)+)</h1>", html_text)
    if not match:
        raise SystemExit("web/index.html has no Bogura coverage version")
    return match.group(1)


def write_volte_drops() -> Path:
    """Drop/Fail cards for the web page: full RCA and A|B L3, same rules as the PPT."""
    from build_summary_ppt import (
        _ab_timeline,
        _drop_mark_window,
        _finding_l3_lines,
        _is_call_drop_line,
        _l3_observation,
        _ppt_root_full,
        _solution_lines_full,
    )

    findings = json.loads((ROOT / "output" / "volte_rca_findings.json").read_text())
    cards = []
    for finding in findings:
        window = _drop_mark_window(finding)
        rows = []
        for side, text in _ab_timeline(_finding_l3_lines(finding)):
            rows.append({
                "side": side,
                "text": text,
                "drop": bool(_is_call_drop_line(text, window)),
            })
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
    dest = WEB_DIR / "volte_drops.js"
    dest.write_text("const VOLTE_DROPS = " + json.dumps(cards, ensure_ascii=False) + ";\n")
    print(f"Wrote {dest} ({len(cards)} Drop/Fail calls)", flush=True)
    return dest


def package_web() -> Path:
    """One download named with the version in the page title."""
    OUTPUT_DIR = ROOT / "output"
    html_text = (WEB_DIR / "index.html").read_text()
    version = _web_version(html_text)
    marker = f"v{version}"
    if marker not in html_text:
        raise SystemExit(f"web/index.html is not labelled {marker}")
    if not DATA_JS.exists():
        raise SystemExit(f"Missing {DATA_JS.name}; build the coverage data first")
    page = html_text.replace(
        '<script src="coverage_data.js"></script>',
        "<script>\n" + DATA_JS.read_text() + "</script>",
    )
    descriptions = WEB_DIR / "bad_spot_descriptions.js"
    if descriptions.exists():
        page = page.replace(
            '<script src="bad_spot_descriptions.js"></script>',
            "<script>\n" + descriptions.read_text() + "</script>",
        )
    feeder = WEB_DIR / "feeder_swaps.js"
    if feeder.exists():
        page = page.replace(
            '<script src="feeder_swaps.js"></script>',
            "<script>\n" + feeder.read_text() + "</script>",
        )
    drops = WEB_DIR / "volte_drops.js"
    if drops.exists():
        page = page.replace(
            '<script src="volte_drops.js"></script>',
            "<script>\n" + drops.read_text() + "</script>",
        )
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    dest = OUTPUT_DIR / f"Bogura_DriveTest_Web_v{version}.zip"
    inner = f"Bogura_DriveTest_Web_v{version}.html"
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(inner, page)
    print(f"Wrote {dest} ({dest.stat().st_size / 1e6:.1f} MB) containing {inner}", flush=True)
    return dest


if __name__ == "__main__":
    if "--package" in sys.argv:
        write_volte_drops()
        add_cell_params()
        add_site_pies()
        package_web()
    elif "--drops" in sys.argv:
        write_volte_drops()
        package_web()
    elif "--active-only" in sys.argv:
        build_active_only()
    else:
        build()
