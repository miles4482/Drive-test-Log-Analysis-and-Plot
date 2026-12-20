#!/usr/bin/env python3
"""VoLTE call Drop/Fail RCA from Excel Session Id + Layer 3 A/B logs.

Matches each row in ``Call dropped & failed_Bogra.xlsx`` to
``{Session Id A}_{A|B}.txt`` Layer 3 dumps, builds RSRP time-series plots,
and classifies root cause (A/B side, coverage, quality, SRVCC/HO, IMS, other).
"""
from __future__ import annotations

import json
import math
import re
import zipfile
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "volte_rca"
EXCEL = DATA / "Call dropped & failed_Bogra.xlsx"
ACTIVE_XLSB = ROOT / "Data_active_session ID_Bogra.xlsb"
ACTIVE_CACHE = ROOT / "output" / "volte_rca_active_near_calls.csv.gz"
L3_ZIPS = {
    "Dropped": DATA / "Layer 3_dropped calls_Bogra.zip",
    "Failed": DATA / "Layer 3_failed calls_Bogra.zip",
}
L3_EXTRACT = {
    "Dropped": DATA / "l3_dropped",
    "Failed": DATA / "l3_failed",
}
L3_DIRS = {
    "Dropped": DATA / "l3_dropped" / "dropped calls_layer3",
    "Failed": DATA / "l3_failed" / "failed calls_layer3",
}
OUT_DIR = ROOT / "output" / "plots" / "volte_rca"
JSON_OUT = ROOT / "output" / "volte_rca_findings.json"


def ensure_l3_extracted() -> None:
    for kind, zpath in L3_ZIPS.items():
        target = L3_DIRS[kind]
        if target.exists() and any(target.glob("*_A.txt")):
            continue
        if not zpath.exists():
            raise SystemExit(f"Missing Layer 3 zip: {zpath}")
        dest = L3_EXTRACT[kind]
        dest.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zpath) as zf:
            zf.extractall(dest)
        print(f"Extracted {zpath.name} -> {dest}", flush=True)

HDR = re.compile(
    r"^(\d{2}:\d{2}:\d{2}\.\d+)\s+([UD])\s+(\S+)\s+(.+?)\s+"
    r"(LTE|VoIP|GSM|UMTS|WCDMA)\s+([AB])\s+(\d+)\s+(\S+)\s*$",
    re.M,
)
PCELL_MR = re.compile(
    r"measResultPCell\s*\n\s*rsrpResult\s*:\s*(\d+)\s*\n\s*rsrqResult\s*:\s*(\d+)",
)
CAUSE = re.compile(r"(?:releaseCause|Cause|cause)\s*[:=]\s*([^\n]{0,140})", re.I)
SIP_TEXT = re.compile(r'(?:text|Reason|Warning)\s*=\s*"?([^"\n;]{0,100})', re.I)

EVENT_TOKENS = (
    "MobilityFromEUTRA",
    "Handover",
    "ConnectionRelease",
    "Reestablishment",
    "BYE",
    "CANCEL",
    "INVITE",
    "SRVCC",
    "Channel Release",
    "Disconnect",
    "Immediate Assignment",
    "SecurityMode",
)

# GSM / GERAN measurement evidence (inter-RAT before SRVCC)
GERAN_ARFCN = re.compile(
    r"(?:startingARFCN|arfcn|ARFCN_ValueGERAN\s*\[[0-9]+\])\s*:\s*(\d+)",
    re.I,
)
GERAN_BAND = re.compile(r"bandIndicator\s*:\s*(\S+)", re.I)
GERAN_RSSI = re.compile(r"\brssi\s*:\s*(\d+)", re.I)
GERAN_B2_T1 = re.compile(r"threshold_RSRP\s*:\s*(\d+)", re.I)
GERAN_B2_T2 = re.compile(r"b2_Threshold2GERAN\s*:\s*(\d+)", re.I)
GERAN_TTT = re.compile(r"timeToTrigger\s*:\s*(\S+)", re.I)
TARGET_RAT = re.compile(r"targetRAT_Type\s*:\s*(\S+)", re.I)
PCELL_ONLY = re.compile(
    r"measResultPCell\s*\n\s*rsrpResult\s*:\s*(\d+)\s*\n\s*rsrqResult\s*:\s*(\d+)",
)
GSM_RXLEV_FULL = re.compile(
    r"RXLEV-FULL-SERVING-CELL\s*:\s*([^\n]+)",
    re.I,
)
GSM_RXLEV_SUB = re.compile(
    r"RXLEV-SUB-SERVING-CELL\s*:\s*([^\n]+)",
    re.I,
)
GSM_RXQUAL_FULL = re.compile(
    r"RXQUAL-FULL\s*SERVING-CELL\s*:\s*(\d+)",
    re.I,
)
GSM_RXQUAL_SUB = re.compile(
    r"RXQUAL-SUB\s*SERVING-CELL\s*:\s*(\d+)",
    re.I,
)
GSM_RXLEV_DBM = re.compile(r"(-?\d+)\s*dBm", re.I)


@dataclass
class SideTrace:
    side: str
    path: str
    matched: bool
    rsrp: list[tuple[str, float]] = field(default_factory=list)
    rsrq: list[tuple[str, float]] = field(default_factory=list)
    events: list[str] = field(default_factory=list)
    gsm_events: list[str] = field(default_factory=list)
    lte_cov_events: list[str] = field(default_factory=list)
    gsm_cov_events: list[str] = field(default_factory=list)
    gsm_rxlev: list[tuple[str, float, int | None]] = field(default_factory=list)
    flags: dict[str, bool] = field(default_factory=dict)


@dataclass
class CallRCA:
    index: int
    call_status: str
    time: str
    session_id_a: int
    session_id_b: int
    l3_match: str
    drop_fail_side: str
    primary_category: str
    root_cause: str
    contributing: str
    key_evidence: str
    solution: str
    call_mode_a: str
    call_mode_b: str
    start_rsrp_a: float | None
    start_rsrp_b: float | None
    start_rsrq_a: float | None
    start_rsrq_b: float | None
    start_sinr_a: float | None
    start_sinr_b: float | None
    min_rsrp_a: float | None
    min_rsrp_b: float | None
    min_rsrq_a: float | None
    min_rsrq_b: float | None
    avg_mos: float | None
    min_mos: float | None
    cell_a: str
    cell_b: str
    carrier_a: str
    carrier_b: str
    lat: float | None
    lon: float | None
    internal_a: str
    internal_b: str
    plot_path: str
    map_path: str = ""
    combo_path: str = ""
    drop_fail_clock: str = ""
    drop_fail_label: str = ""
    drop_fail_side_mark: str = ""
    detailed_l3_evidence: str = ""
    flags: dict[str, bool] = field(default_factory=dict)


def compose_chart_map(chart_path: Path, map_path: Path, out: Path, *, height: int = 420) -> Path:
    """One PNG: L3 chart | Active map. Avoids Excel dual-image overlap."""
    from PIL import Image as PILImage

    out.parent.mkdir(parents=True, exist_ok=True)
    parts: list = []
    for src in (chart_path, map_path):
        if not src.exists():
            continue
        im = PILImage.open(src).convert("RGB")
        scale = height / max(1, im.height)
        parts.append(im.resize((max(1, int(im.width * scale)), height), PILImage.Resampling.LANCZOS))
    if not parts:
        # empty placeholder
        PILImage.new("RGB", (800, height), (255, 255, 255)).save(out)
        return out
    gap = 10
    width = sum(p.width for p in parts) + gap * (len(parts) - 1)
    canvas = PILImage.new("RGB", (width, height), (255, 255, 255))
    x = 0
    for i, p in enumerate(parts):
        canvas.paste(p, (x, 0))
        x += p.width + (gap if i < len(parts) - 1 else 0)
    canvas.save(out, optimize=True)
    return out


# Events that mark the Drop / Fail instant (first match wins by priority score).
_CLEAR_PATTERNS: list[tuple[int, re.Pattern[str]]] = [
    (10, re.compile(r"IMS SIP BYE|SIP BYE", re.I)),
    (20, re.compile(r"IMS SIP CANCEL|SIP CANCEL", re.I)),
    (30, re.compile(r"ReestablishmentReject|otherFailure", re.I)),
    (40, re.compile(r"\bDisconnect\b", re.I)),
    (50, re.compile(r"Channel Release", re.I)),
    (60, re.compile(r"RRCConnectionRelease|ConnectionRelease", re.I)),
    (70, re.compile(r"Call re-establishment", re.I)),
]


def _side_clear_candidates(tr: SideTrace, side: str) -> list[tuple[int, str, str, str]]:
    candidates: list[tuple[int, str, str, str]] = []
    for ev in tr.events:
        for score, pat in _CLEAR_PATTERNS:
            if pat.search(ev):
                clock = ev.split()[0]
                short = ev.split(None, 3)[-1] if len(ev.split()) > 3 else ev
                short = re.sub(r"\s+", " ", short)[:70]
                candidates.append((score, clock, side, short))
                break
    return candidates


def _best_clear_per_side(tr: SideTrace, side: str) -> tuple[str, str] | None:
    """Best clear event on one side: (clock, short_event). Prefer score then time."""
    cands = _side_clear_candidates(tr, side)
    if not cands:
        return None
    cands.sort(key=lambda x: (x[0], _t_to_sec(x[1])))
    _score, clock, _side, short = cands[0]
    return clock, short


def find_first_clear(
    a: SideTrace, b: SideTrace, status: str
) -> tuple[str, str, str, str]:
    """Who cleared first in wall-clock time.

    Returns (first_clock, first_side, label, sequence_text).
    sequence_text is a short A/B order summary for the Excel sheet.
    """
    per: list[tuple[str, str, str]] = []  # clock, side, short
    for side, tr in (("A", a), ("B", b)):
        hit = _best_clear_per_side(tr, side)
        if hit:
            per.append((hit[0], side, hit[1]))
    if not per:
        return "", "", f"Call {status} (time unknown)", "Clear time unknown"
    per.sort(key=lambda x: _t_to_sec(x[0]))
    first_clock, first_side, first_short = per[0]
    if len(per) == 1:
        seq = f"First clear: {first_side} @ {first_clock} — only this side has a clear event"
        label = f"First {status}: {first_side} @ {first_clock}"
    else:
        second_clock, second_side, _ = per[1]
        delta_ms = int(round((_t_to_sec(second_clock) - _t_to_sec(first_clock)) * 1000))
        seq = (
            f"First clear: {first_side} @ {first_clock}\n"
            f"Then: {second_side} @ {second_clock} (+{delta_ms} ms)\n"
            f"Order: {first_side} → {second_side}"
        )
        label = f"First {status}: {first_side} @ {first_clock} → then {second_side} @ {second_clock}"
    return first_clock, first_side, label, seq


def find_drop_fail_mark(
    a: SideTrace, b: SideTrace, status: str
) -> tuple[str, str, str]:
    """Return (first_clock, label, first_side) — who dropped/failed first by time."""
    clock, side, label, _seq = find_first_clear(a, b, status)
    return clock, label, side


def find_side_drop_clock(tr: SideTrace, side: str, fallback_clock: str) -> str:
    """Prefer this side's own clear event; else the shared fallback clock."""
    hit = _best_clear_per_side(tr, side)
    if not hit:
        return fallback_clock
    return hit[0]


def _gsm_rxlev_dbm(rssi_idx: int) -> int:
    """Map GERAN measResult rssi (0..63 RXLEV index) to approx dBm."""
    return -110 + int(rssi_idx)


def build_chrono_evidence(
    a: SideTrace, b: SideTrace, limit: int = 16, *, include_gsm: bool = True
) -> str:
    """Key L3 events from A and B merged in time order (one sequence).

    Includes LTE PCell coverage reports, GERAN meas-config / GSM-MR /
    MobilityFromEUTRA→GERAN, and post-SRVCC GSM serving RXLEV/RXQUAL so the
    timeline shows why LTE→2G happened and why the GSM leg later released.
    """
    keys = (
        "MobilityFromEUTRA",
        "Handover",
        "BYE",
        "CANCEL",
        "Disconnect",
        "Reestablishment",
        "Channel Release",
        "ConnectionRelease",
        "Not Found",
        "Busy",
        "INVITE",
        "Call re-establishment",
        # GSM / inter-RAT measurement trail
        "measObjectGERAN",
        "eventB2",
        "GSM-MR",
        "measResultListGERAN",
        "targetRAT geran",
        "targetRAT_Type geran",
        # LTE + post-SRVCC GSM coverage
        "LTE-MR",
        "measResultPCell",
        "GSM serving RXLEV",
    )
    rows: list[tuple[float, str]] = []
    for label, tr in (("A", a), ("B", b)):
        pool = list(tr.events)
        if include_gsm:
            pool.extend(tr.gsm_events)
            pool.extend(tr.gsm_cov_events)
        pool.extend(tr.lte_cov_events)
        for e in pool:
            if any(k in e for k in keys):
                clock = e.split()[0]
                rows.append((_t_to_sec(clock), f"[{label}] {e}"))
    rows.sort(key=lambda x: x[0])
    # Deduplicate identical lines (A/B can mirror the same clock+text)
    dedup: list[tuple[float, str]] = []
    seen_line: set[str] = set()
    for sec, text in rows:
        if text in seen_line:
            continue
        seen_line.add(text)
        dedup.append((sec, text))
    rows = dedup

    def _must_keep(t: str) -> bool:
        """Core story lines: coverage, SRVCC/HO, GSM RF, drop clear."""
        return classify_l3_line(t) in ("gsm", "drop") or any(
            k in t
            for k in (
                "MobilityFromEUTRA",
                "targetRAT",
                "Handover Complete",
                "Handover Command",
                "BYE",
                "CANCEL",
                "Disconnect",
                "Channel Release",
                "ConnectionRelease",
                "LTE-MR",
                "GSM serving RXLEV",
                "Call re-establishment",
            )
        )

    # Trim long lists WITHOUT breaking time order (earliest first).
    if len(rows) <= limit:
        picked = [t for _, t in rows]
    else:
        must = [r for r in rows if _must_keep(r[1])]
        rest = [r for r in rows if not _must_keep(r[1])]
        # Prefer first INVITE from rest as context
        invite = [r for r in rest if "INVITE" in r[1]][:2]
        rest = [r for r in rest if r not in invite]
        budget = max(0, limit - len(must) - len(invite))
        head_n = min(len(rest), budget // 2)
        tail_n = min(len(rest) - head_n, budget - head_n)
        selected = invite + rest[:head_n] + must + (rest[-tail_n:] if tail_n else [])
        seen: set[str] = set()
        merged: list[tuple[float, str]] = []
        for sec, t in sorted(selected, key=lambda x: x[0]):
            if t in seen:
                continue
            seen.add(t)
            merged.append((sec, t))
        if len(merged) > limit:
            # Never drop must-keep; shrink rest only
            must2 = [r for r in merged if _must_keep(r[1])]
            rest2 = [r for r in merged if not _must_keep(r[1])]
            if len(must2) >= limit:
                # Too many must lines: keep drop + HO/SRVCC + balanced LTE/GSM coverage
                prio = []
                for r in must2:
                    t = r[1]
                    if classify_l3_line(t) == "drop" or any(
                        k in t
                        for k in (
                            "MobilityFromEUTRA",
                            "Handover Complete",
                            "Handover Command",
                            "Call re-establishment",
                        )
                    ):
                        prio.append(r)
                cov = [r for r in must2 if r not in prio]

                def _pick_cov(rows_in: list[tuple[float, str]], needle: str, n: int) -> list:
                    hit = [r for r in rows_in if needle in r[1]]
                    if len(hit) <= n:
                        return hit
                    if n == 1:
                        return [min(hit, key=lambda x: (
                            # prefer poorest RSRP/RXLEV if present
                            0 if "RSRP -12" in x[1] or "RXLEV -1" in x[1] else 1,
                            x[0],
                        ))]
                    return [hit[0]] + hit[len(hit)//2:len(hit)//2+1] + [hit[-1]]

                cov_keep = (
                    _pick_cov(cov, "LTE-MR", 4)
                    + _pick_cov(cov, "measObjectGERAN", 2)
                    + _pick_cov(cov, "measResultListGERAN", 3)
                    + _pick_cov(cov, "GSM serving RXLEV", 4)
                )
                # fill any remaining coverage slots chronologically
                remain = limit - len(prio)
                selected = prio + cov_keep
                selected.sort(key=lambda x: x[0])
                seen2: set[str] = set()
                uniq: list[tuple[float, str]] = []
                for sec, t in selected:
                    if t in seen2:
                        continue
                    seen2.add(t)
                    uniq.append((sec, t))
                if len(uniq) < limit:
                    for r in cov:
                        if r[1] in seen2:
                            continue
                        uniq.append(r)
                        seen2.add(r[1])
                        if len(uniq) >= limit:
                            break
                    uniq.sort(key=lambda x: x[0])
                merged = uniq[:limit]
            else:
                budget = limit - len(must2)
                hn = budget // 2
                tn = budget - hn
                selected = rest2[:hn] + must2 + (rest2[-tn:] if tn else [])
                selected.sort(key=lambda x: x[0])
                seen2: set[str] = set()
                uniq: list[tuple[float, str]] = []
                for sec, t in selected:
                    if t in seen2:
                        continue
                    seen2.add(t)
                    uniq.append((sec, t))
                merged = uniq[:limit]
        picked = [t for _, t in merged]
    return "\n".join(f"• {p}" for p in picked) if picked else "• See L3 A/B files"


def build_detailed_l3_evidence(a: SideTrace, b: SideTrace, limit: int = 36) -> str:
    """Longer L3 timeline for PPT detail slide / Excel detail block (incl. GSM)."""
    return build_chrono_evidence(a, b, limit=limit, include_gsm=True)


def classify_l3_line(line: str) -> str:
    """Classify one Key L3 evidence line for colouring.

    Returns:
      - ``gsm``  — 2G/GERAN measure (non-red colour; no box)
      - ``drop`` — call drop/fail clear event (red)
      - ``normal`` — other signalling
    """
    s = str(line or "")
    low = s.lower()
    if any(
        k in s
        for k in (
            "measObjectGERAN",
            "GSM-MR",
            "measResultListGERAN",
            "eventB2",
            "targetRAT geran",
            "SRVCC to GERAN",
            "GSM serving RXLEV",
        )
    ) or "measobjectgeran" in low or "gsm-mr" in low or "gsm serving rxlev" in low:
        return "gsm"
    # Drop / Fail clear markers (not the SRVCC command itself)
    drop_keys = (
        "SIP BYE",
        "IMS SIP BYE",
        "SIP CANCEL",
        "IMS SIP CANCEL",
        "Disconnect",
        "Channel Release",
        "RRCConnectionRelease",
        "ConnectionRelease",
        "ReestablishmentReject",
        "otherFailure",
        "Call re-establishment",
        "Busy Here",
        "Not Found",
        "Service Unavailable",
    )
    if any(k.lower() in low for k in drop_keys):
        return "drop"
    # Explicit drop/fail label lines from sheet text
    if re.search(r"\b(call\s+)?(dropped|failed)\b", low) and "analysis" not in low:
        return "drop"
    return "normal"


def as_bullets(text: str, split_evidence: bool = False) -> str:
    """Turn multi-point text into a clear bullet list for Excel wrap cells."""
    if text is None:
        return ""
    raw = str(text).strip()
    if not raw:
        return ""
    if "\n• " in raw or raw.startswith("• "):
        return raw
    parts: list[str] = []
    if split_evidence and " | " in raw:
        parts = [p.strip() for p in raw.split(" | ") if p.strip()]
    elif len(re.findall(r"(?:^|[;\n])\s*\d{1,2}\)\s", raw)) >= 2:
        # Numbered list "1) … 2) …" only (start / after ; or newline) — never timestamps.
        parts = [p.strip() for p in re.split(r"(?=(?:^|[;\n])\s*\d{1,2}\)\s)", raw) if p.strip()]
        parts = [re.sub(r"^(?:[;\n]\s*)?\d{1,2}\)\s*", "", p).strip() for p in parts if p.strip()]
    elif " ; " in raw or "; " in raw:
        parts = [p.strip(" ;") for p in re.split(r";\s*", raw) if p.strip(" ;")]
    elif ". " in raw and len(raw) > 80:
        # Sentence split only — never inside hh:mm:ss.ms timestamps.
        parts = [
            p.strip()
            for p in re.split(r"(?<=[a-zA-Z)])\.\s+(?=[A-Z])", raw)
            if p.strip()
        ]
        if len(parts) <= 1:
            parts = [raw]
    else:
        parts = [raw]
    if len(parts) <= 1:
        return parts[0] if parts else raw
    return "\n".join(f"• {p}" for p in parts)


def _num(v):
    if v is None or v == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _t_to_sec(t: str) -> float:
    hh, mm, rest = t.split(":")
    return int(hh) * 3600 + int(mm) * 60 + float(rest)


def _min_metric(series: list[tuple[str, float]]) -> float | None:
    if not series:
        return None
    return min(v for _, v in series)


def _summarize_geran_mr(block: str, pcell_rsrp: float | None) -> str:
    """One-line summary of a MeasurementReport that carries GERAN neighbours."""
    arfcns = GERAN_ARFCN.findall(block)
    bands = GERAN_BAND.findall(block)
    rssis = [int(x) for x in GERAN_RSSI.findall(block)]
    band = bands[0].split("(")[0] if bands else "GERAN"
    arfcn = arfcns[-1] if arfcns else "?"
    if rssis:
        best = max(rssis)
        rssi_txt = f"GSM RSSI idx {best} (~{_gsm_rxlev_dbm(best)} dBm)"
    else:
        rssi_txt = "GSM neighbour reported"
    pcell = f", LTE PCell RSRP {pcell_rsrp:.0f} dBm" if pcell_rsrp is not None else ""
    return f"GSM-MR measResultListGERAN ARFCN {arfcn} {band} {rssi_txt}{pcell}"


def _parse_gsm_rxlev_line(raw: str) -> tuple[str, float | None]:
    """Return (display span, mid dBm) from an RXLEV-FULL/SUB text field."""
    txt = re.sub(r"\s+", " ", str(raw or "")).strip()
    nums = [int(x) for x in GSM_RXLEV_DBM.findall(txt)]
    if not nums:
        return txt[:40], None
    mid = sum(nums) / len(nums)
    if len(nums) >= 2:
        return f"{nums[0]}..{nums[1]} dBm", float(mid)
    return f"{nums[0]} dBm", float(nums[0])


def _sample_lte_cov_events(trace: SideTrace) -> None:
    """Keep a few LTE-MR coverage points in time order (start / thresholds / min / end)."""
    if not trace.rsrp:
        return
    series = list(trace.rsrp)
    # Deduplicate identical consecutive clocks
    uniq: list[tuple[str, float]] = []
    for t, v in series:
        if uniq and uniq[-1][0] == t and abs(uniq[-1][1] - v) < 0.1:
            continue
        uniq.append((t, v))
    picks: list[tuple[str, float]] = []
    if uniq:
        picks.append(uniq[0])
    crossed = {-110: False, -115: False, -120: False}
    for t, v in uniq:
        for thr in (-110, -115, -120):
            if not crossed[thr] and v <= thr:
                picks.append((t, v))
                crossed[thr] = True
    # Absolute min
    t_min, v_min = min(uniq, key=lambda x: x[1])
    picks.append((t_min, v_min))
    # Last sample before end
    if len(uniq) > 1:
        picks.append(uniq[-1])
    # Unique by clock, time order, cap
    seen: set[str] = set()
    out: list[tuple[str, float]] = []
    for t, v in sorted(picks, key=lambda x: _t_to_sec(x[0])):
        key = f"{t}:{v:.0f}"
        if key in seen:
            continue
        seen.add(key)
        out.append((t, v))
    # Cap to ~6 LTE coverage lines per side (keep time order)
    if len(out) > 6:
        mid = out[1:-1]
        step = max(1, len(mid) // 4) if mid else 1
        mid_keep = mid[::step][:4]
        out = [out[0]] + mid_keep + [out[-1]]
        # unique by clock
        seen2: set[str] = set()
        uniq_out: list[tuple[str, float]] = []
        for t, v in out:
            if t in seen2:
                continue
            seen2.add(t)
            uniq_out.append((t, v))
        out = uniq_out
    rsrq_by_t = {t: q for t, q in trace.rsrq}
    for t, v in out:
        q = rsrq_by_t.get(t)
        qtxt = f" RSRQ {q:.1f} dB" if q is not None else ""
        trace.lte_cov_events.append(
            f"{t} U LTE-RRC LTE-MR measResultPCell RSRP {v:.0f} dBm{qtxt}"
        )


def _sample_gsm_cov_events(trace: SideTrace) -> None:
    """Sample post-SRVCC GSM serving RXLEV/RXQUAL into the evidence timeline."""
    if not trace.gsm_rxlev:
        return
    series = list(trace.gsm_rxlev)
    picks: list[tuple[str, float, int | None]] = []
    picks.append(series[0])
    t_min, v_min, q_min = min(series, key=lambda x: x[1])
    picks.append((t_min, v_min, q_min))
    # Crossing -95 / -100
    for thr in (-95.0, -100.0):
        for t, v, q in series:
            if v <= thr:
                picks.append((t, v, q))
                break
    if len(series) > 1:
        picks.append(series[-1])
    seen: set[str] = set()
    ordered: list[tuple[str, float, int | None]] = []
    for t, v, q in sorted(picks, key=lambda x: _t_to_sec(x[0])):
        key = f"{t}:{v:.0f}"
        if key in seen:
            continue
        seen.add(key)
        ordered.append((t, v, q))
    if len(ordered) > 5:
        mid = ordered[1:-1][:3]
        ordered = [ordered[0]] + mid + [ordered[-1]]
        seen2: set[str] = set()
        uniq_o: list[tuple[str, float, int | None]] = []
        for t, v, q in ordered:
            if t in seen2:
                continue
            seen2.add(t)
            uniq_o.append((t, v, q))
        ordered = uniq_o
    for t, v, q in ordered:
        qtxt = f" RXQUAL {q}" if q is not None else ""
        poor = ""
        if (q is not None and q >= 6) or v <= -100:
            poor = " (poor GSM)"
        elif v <= -95:
            poor = " (weak GSM)"
        trace.gsm_cov_events.append(
            f"{t} U RR GSM-MR GSM serving RXLEV {v:.0f} dBm{qtxt}{poor}"
        )
        # Also keep on gsm_events so Excel A/B GSM lists show coverage
        trace.gsm_events.append(
            f"{t} U RR GSM-MR GSM serving RXLEV {v:.0f} dBm{qtxt}{poor}"
        )


def _srvcc_ho_outcome(tr: SideTrace) -> str:
    """Did LTE→GSM HO complete on this side?"""
    events = list(tr.events) + list(tr.gsm_events)
    mob = next((e for e in events if "MobilityFromEUTRA" in e or "SRVCC to GERAN" in e), None)
    ho_cmd = next((e for e in events if "Handover Command" in e), None)
    ho_cmp = next((e for e in events if "Handover Complete" in e), None)
    if mob and ho_cmp:
        return (
            f"HO to GSM completed "
            f"(MobilityFromEUTRA then RR Handover Complete @ {ho_cmp.split()[0]})"
        )
    if mob and ho_cmd and not ho_cmp:
        return "PARTIAL — MobilityFromEUTRA / Handover Command seen, but no Handover Complete"
    if mob:
        return "SRVCC commanded (MobilityFromEUTRA) — Handover Complete not clearly seen in L3"
    return ""


def _post_srvcc_gsm_story(a: SideTrace, b: SideTrace) -> str:
    """Explain LTE→GSM HO outcome and why the call dropped after landing on 2G.

    Returns a multi-bullet string (lines already starting with side labels).
    """
    parts: list[str] = []
    for label, tr in (("A", a), ("B", b)):
        ho = _srvcc_ho_outcome(tr)
        if not tr.gsm_rxlev and not any(
            k in e for e in tr.events for k in ("Channel Release", "Disconnect", "Call re-establishment", "Handover Complete")
        ):
            if ho:
                parts.append(f"{label}: {ho}")
            continue
        landed = bool(tr.gsm_rxlev) or any("Handover Complete" in e for e in tr.events)
        # One clear bullet per fact (no pipe + bare YES tokens — readable in Excel/PPT).
        if ho:
            parts.append(f"{label}: {ho}")
        if tr.gsm_rxlev:
            first_t, first_v, first_q = tr.gsm_rxlev[0]
            last_t, last_v, last_q = tr.gsm_rxlev[-1]
            worst_t, worst_v, worst_q = min(tr.gsm_rxlev, key=lambda x: x[1])
            reest = any("Call re-establishment" in e for e in tr.events)
            ch_rel = any("Channel Release" in e for e in tr.events)
            disc = any("Disconnect" in e for e in tr.events)
            rf = (
                f"{label}: on 2G serving RXLEV start {first_v:.0f} dBm@{first_t} → "
                f"worst {worst_v:.0f} dBm@{worst_t}"
                + (f" RXQUAL {worst_q}" if worst_q is not None else "")
                + f" → last {last_v:.0f} dBm@{last_t}"
            )
            if (worst_q is not None and worst_q >= 6) or worst_v <= -100:
                rf += " (GSM coverage/quality poor)"
            elif worst_v <= -95:
                rf += " (GSM coverage weak)"
            else:
                rf += " (GSM RF not the main failure)"
            parts.append(rf)
            if landed and (reest or ch_rel or disc):
                parts.append(
                    f"{label}: Dropped AFTER call already on GSM"
                    + (" via Call re-establishment then clear" if reest else " via Channel Release / Disconnect")
                )
        elif landed:
            reest = any("Call re-establishment" in e for e in tr.events)
            parts.append(
                f"{label}: Dropped AFTER HO to GSM"
                + (" (Call re-establishment then Channel Release)" if reest else " (GSM clear)")
            )
    if not parts:
        for label, tr in (("A", a), ("B", b)):
            if any("Call re-establishment" in e for e in tr.events):
                parts.append(
                    f"{label}: after SRVCC, Call re-establishment then Channel Release "
                    "(GSM radio failure / re-establish failed — check 2G target quality)"
                )
            elif any("Channel type not implemented" in e for e in tr.events):
                parts.append(
                    f"{label}: IMS clear 'Channel type not implemented' after SRVCC "
                    "(CS/IMS interworking — not purely GSM RF)"
                )
    return "\n• ".join(parts)


def _summarize_geran_config(block: str) -> str | None:
    """Detect measObjectGERAN + eventB2 in RRCConnectionReconfiguration."""
    if "measObjectGERAN" not in block and "measobjectgeran" not in block.lower():
        return None
    arfcns = GERAN_ARFCN.findall(block)
    bands = GERAN_BAND.findall(block)
    band = bands[0].split("(")[0] if bands else "GERAN"
    start = arfcns[0] if arfcns else "?"
    n_arfcn = max(1, len(arfcns))
    t1 = GERAN_B2_T1.search(block)
    t2 = GERAN_B2_T2.search(block)
    ttt = GERAN_TTT.search(block)
    parts = [f"measObjectGERAN {band} startARFCN {start} (+{n_arfcn - 1} ARFCNs)"]
    if t1 or t2:
        t1_dbm = (int(t1.group(1)) - 140) if t1 else None
        t2_idx = int(t2.group(1)) if t2 else None
        b2 = "eventB2"
        if t1_dbm is not None:
            b2 += f" LTE RSRP thr {t1_dbm} dBm"
        if t2_idx is not None:
            b2 += f" / GSM thr idx {t2_idx} (~{_gsm_rxlev_dbm(t2_idx)} dBm)"
        if ttt:
            b2 += f" TTT {ttt.group(1)}"
        parts.append(b2)
    return " | ".join(parts)


def parse_l3(path: Path, side: str) -> SideTrace:
    trace = SideTrace(side=side, path=str(path), matched=path.exists())
    if not path.exists():
        return trace
    text = path.read_text(errors="ignore")
    blocks = re.split(r"(?m)^(?=\d{2}:\d{2}:\d{2}\.\d+\s+[UD]\s+)", text)
    for block in blocks:
        hm = HDR.match(block)
        if hm is None:
            continue
        t, direction, layer, name = hm.group(1), hm.group(2), hm.group(3), hm.group(4).strip()
        tech = (hm.group(5) or "").upper()
        # Post-SRVCC GSM serving Measurement Report (RXLEV / RXQUAL)
        if tech == "GSM" and "Measurement Report" in name:
            rx_full = GSM_RXLEV_FULL.search(block)
            if rx_full:
                _span, mid = _parse_gsm_rxlev_line(rx_full.group(1))
                q_m = GSM_RXQUAL_FULL.search(block) or GSM_RXQUAL_SUB.search(block)
                q_val = int(q_m.group(1)) if q_m else None
                if mid is not None:
                    trace.gsm_rxlev.append((t, float(mid), q_val))
            continue
        if "MeasurementReport" in name:
            pcell_rsrp = None
            m = PCELL_MR.search(block)
            if m:
                pcell_rsrp = float(int(m.group(1)) - 140)
                rsrq = (int(m.group(2)) - 40) / 2.0
                trace.rsrp.append((t, pcell_rsrp))
                trace.rsrq.append((t, float(rsrq)))
            # GSM neighbour MeasurementReport (UE was measuring 2G)
            if "measResultListGERAN" in block or "measResultListGeran" in block:
                summary = _summarize_geran_mr(block, pcell_rsrp)
                line = f"{t} {direction} {layer} {summary}"
                trace.gsm_events.append(line)
                trace.events.append(line)
            continue
        # Network configures GERAN measurement when LTE worsens (pre-SRVCC)
        if "RRCConnectionReconfiguration" in name and "measObjectGERAN" in block:
            cfg = _summarize_geran_config(block)
            if cfg:
                line = f"{t} {direction} {layer} {cfg}"
                trace.gsm_events.append(line)
                trace.events.append(line)
        if not any(tok in name for tok in EVENT_TOKENS):
            continue
        cause = ""
        cm = CAUSE.search(block)
        if cm:
            cause = " :: " + re.sub(r"\s+", " ", cm.group(1)).strip()[:110]
        else:
            sm = SIP_TEXT.search(block)
            if sm:
                cause = " :: " + sm.group(1).strip()[:110]
        if "MobilityFromEUTRA" in name:
            tr = TARGET_RAT.search(block)
            if tr:
                rat = tr.group(1).split("(")[0]
                cause = (cause + f" :: targetRAT {rat}").strip()
                if "geran" in rat.lower():
                    gsm_line = f"{t} {direction} {layer} {name} → SRVCC to GERAN/2G"
                    trace.gsm_events.append(gsm_line)
        trace.events.append(f"{t} {direction} {layer} {name}{cause}")

    _sample_lte_cov_events(trace)
    _sample_gsm_cov_events(trace)

    joined = "\n".join(trace.events).lower()
    gsm_joined = "\n".join(trace.gsm_events).lower()
    raw_lower = text.lower()
    compact = raw_lower.replace(" ", "")
    poor_gsm = False
    if trace.gsm_rxlev:
        worst_v = min(v for _, v, _ in trace.gsm_rxlev)
        worst_q = max((q for _, _, q in trace.gsm_rxlev if q is not None), default=None)
        poor_gsm = worst_v <= -100 or (worst_q is not None and worst_q >= 6)
    trace.flags = {
        "srvcc_or_mobility": "mobilityfromeutra" in joined or "srvcc" in joined,
        "handover": "handover" in joined,
        "reestablishment": "reestablishment" in joined,
        "reest_reject": "rrcconnectionreestablishmentreject" in compact,
        "rlf_other_failure": "otherfailure" in compact,
        "sip_bye": "sip bye" in joined or "ims sip bye" in joined,
        "sip_cancel": "sip cancel" in joined or "ims sip cancel" in joined,
        "channel_type": "channel type not implemented" in raw_lower,
        "service_unavailable": "service unavailable" in raw_lower,
        "busy_here": "busy here" in raw_lower,
        "timer_expiry": "timer expiry" in raw_lower or "recovery on timer" in raw_lower,
        "disconnect": "disconnect" in joined,
        "connection_release": "rrcconnectionrelease" in compact,
        "invite_fail": "failure" in joined and "invite" in joined,
        "not_found_404": "not found" in joined or "sip;cause=404" in raw_lower,
        "gsm_measured": bool(trace.gsm_events)
        or "measresultlistgeran" in compact
        or "measobjectgeran" in compact,
        "gsm_call_reest": "call re-establishment" in joined,
        "gsm_rf_poor": poor_gsm,
        "gsm_cov_seen": bool(trace.gsm_rxlev),
        "lte_cov_seen": bool(trace.lte_cov_events),
    }
    return trace


def classify(row: dict, a: SideTrace, b: SideTrace):
    status = row["Call Status"]
    ia = (row.get("Internal Status A") or "").lower()
    ib = (row.get("Internal Status B") or "").lower()
    flags = {
        **{f"a_{k}": v for k, v in a.flags.items()},
        **{f"b_{k}": v for k, v in b.flags.items()},
        "excel_silence": "silence" in ia or "silence" in ib,
        "excel_low_rsrq": "low rsrq" in ia or "low rsrq" in ib,
        "excel_low_sinr": "low sinr" in ia or "low sinr" in ib,
        "excel_no_service_b": "no service" in ib or "re-establishment" in ib,
        "excel_timer": "timer expiry" in ia or "timer expiry" in ib,
    }
    min_a = _min_metric(a.rsrp)
    min_b = _min_metric(b.rsrp)
    min_q_a = _min_metric(a.rsrq)
    min_q_b = _min_metric(b.rsrq)
    start_a = _num(row.get("Start RSRP RSCP RxLev A"))
    start_b = _num(row.get("Start RSRP RSCP RxLev B"))
    bad_cov_a = (min_a is not None and min_a < -120) or (start_a is not None and start_a < -120)
    bad_cov_b = (min_b is not None and min_b < -120) or (start_b is not None and start_b < -120)
    bad_cov = bad_cov_a or bad_cov_b
    bad_q = (
        (min_q_a is not None and min_q_a <= -14)
        or (min_q_b is not None and min_q_b <= -14)
        or flags["excel_low_rsrq"]
        or flags["excel_low_sinr"]
    )
    srvcc = a.flags.get("srvcc_or_mobility") or b.flags.get("srvcc_or_mobility")
    channel_type = a.flags.get("channel_type") or b.flags.get("channel_type")
    reest_fail = a.flags.get("reest_reject") or a.flags.get("rlf_other_failure")
    svc_unavail = (
        a.flags.get("service_unavailable")
        or b.flags.get("service_unavailable")
        or "service unavailable" in ia
        or "service unavailable" in ib
        or "call/transaction does not exist" in ia
        or "call/transaction does not exist" in ib
    )

    side = "Both sides / ambiguous"
    if flags["excel_no_service_b"]:
        side = "B (called) — No Service / re-establishment"
    if "destination out of order" in ia:
        side = "B (called) failed; A saw far-end clear"
    if a.flags.get("sip_bye") and channel_type and b.flags.get("srvcc_or_mobility"):
        side = "B SRVCC then IMS BYE on A"
    if reest_fail:
        side = "A (calling) — radio link / reestablishment"
    if a.flags.get("sip_cancel") and status == "Failed" and bad_cov:
        side = "Both — A cancelled under poor RF"
    if flags["excel_silence"] and "not correctly connected" in ia:
        side = "B setup/media; A impacted (silence)"
    if svc_unavail and bad_cov_a and not bad_cov_b:
        side = "A (calling) — coverage + IMS"

    # Chronological evidence is built in run() via build_chrono_evidence().
    evidence = build_chrono_evidence(a, b, limit=26, include_gsm=True)
    gsm_measured = a.flags.get("gsm_measured") or b.flags.get("gsm_measured")
    gsm_story = _post_srvcc_gsm_story(a, b)
    gsm_rf_poor = a.flags.get("gsm_rf_poor") or b.flags.get("gsm_rf_poor")
    gsm_reest = a.flags.get("gsm_call_reest") or b.flags.get("gsm_call_reest")
    min_a_txt = f"{min_a:.0f} dBm" if min_a is not None else "n/a"
    min_b_txt = f"{min_b:.0f} dBm" if min_b is not None else "n/a"

    if channel_type and srvcc:
        category = "Handover / SRVCC interworking"
        root_lines = [
            f"LTE coverage went poor (A min RSRP {min_a_txt}, B min RSRP {min_b_txt}) → SRVCC (MobilityFromEUTRA → GSM).",
        ]
        if gsm_story:
            root_lines.extend(
                [ln.lstrip("• ").strip() for ln in gsm_story.split("\n") if ln.strip()]
            )
        root_lines.append(
            "After the call was already on GSM, IMS cleared with "
            "SIP reason 'Channel type not implemented' — CS/IMS interworking mismatch (not only RF)."
        )
        root = "\n• ".join(root_lines)
        if not root.startswith("• "):
            root = "• " + root
        contrib = []
        if bad_cov:
            contrib.append("Degrading LTE coverage pushed SRVCC")
        if gsm_measured:
            contrib.append("2G/GSM was measured (measObjectGERAN + GSM-MR) before SRVCC")
        if any("Handover Complete" in e for e in (a.events + b.events)):
            contrib.append("LTE→GSM HO completed (Handover Complete in L3)")
        if gsm_rf_poor:
            contrib.append("Post-HO GSM RXLEV/RXQUAL also poor")
        if bad_q:
            contrib.append("Poor RSRQ/SINR")
        if flags["excel_no_service_b"]:
            contrib.append("B side No Service / re-establishment")
        contrib.append("IMS 'Channel type not implemented' after call already on GSM")
        contributing = "; ".join(contrib) or "SRVCC codec/channel-type mapping"
        solution = (
            "1) Audit SRVCC target BSC/MSC channel-type and AMR/codec mapping (Robi Bogura). "
            "2) Fix IMS↔CS interworking so SRVCC does not end with 'Channel type not implemented'. "
            "3) Retune A2/A5 SRVCC thresholds so HO is not late under RSRP < −120 dBm. "
            "4) Validate 2G target RXLEV/RXQUAL after SRVCC; fix poor GSM cells on the route."
        )
        side = "B SRVCC then IMS BYE on A"
    elif reest_fail:
        category = "Radio link failure / no proper HO"
        root = (
            "A-side RRC Reestablishment (otherFailure) rejected; VoLTE then SIP BYE. "
            "Handover did not protect the call — RLF with poor RSRQ (quality)."
        )
        contributing = "Poor RSRQ; possible missing neighbour / late HO; media silence"
        side = "A (calling) — radio link / reestablishment"
        solution = (
            "1) Neighbour list + A3/A5 HO audit on serving PCI/ECI. "
            "2) Improve dominance / cut interference (RSRQ). "
            "3) Review T310/N310 and reestablishment configuration. "
            "4) Confirm VoLTE QCI1 robustness in mobility."
        )
    elif bad_cov and a.flags.get("sip_cancel") and not svc_unavail:
        category = "Bad coverage"
        root = (
            "Failed under severe LTE coverage/quality (RSRP < −120 dBm, low RSRQ/SINR). "
            "Calling party sent SIP CANCEL before stable VoLTE setup."
        )
        contributing = "Low RSRP; low RSRQ/SINR; possible missing HO"
        side = (
            "Both (RF-limited setup)"
            if bad_cov_a and bad_cov_b
            else ("A (calling) — bad coverage" if bad_cov_a else "B (called) — bad coverage")
        )
        solution = (
            "1) Coverage fill-in at fail lat/lon. "
            "2) Ensure HO neighbours toward stronger cells. "
            "3) Retest VoLTE setup after RF fix."
        )
    elif svc_unavail or (
        a.flags.get("connection_release") and (a.flags.get("sip_cancel") or b.flags.get("busy_here"))
    ):
        category = "IMS / service + coverage"
        if bad_cov_a and start_b is not None and start_b > -100:
            side = "A (calling) — coverage + IMS"
            root = (
                "A-side RF much worse than B at start. RRCConnectionRelease then SIP CANCEL / "
                "Service Unavailable — VoLTE never stable on A; B showed Busy/Unavailable."
            )
            contributing = "Severe A coverage/quality; IMS timeout; B Busy Here"
        else:
            root = (
                "IMS signalling failed (Service Unavailable / transaction missing or CANCEL "
                "after RRC release) before stable VoLTE media."
            )
            contributing = "Coverage and/or IMS (P-CSCF) reachability"
        solution = (
            "1) Fix A-side coverage hole at fail coordinate (site/RET/power). "
            "2) IMS trace for 503/481 and A registration. "
            "3) Align SIP INVITE timers with RRC. 4) Retest after RF+IMS fixes."
        )
    elif srvcc and (bad_cov or bad_q or flags["excel_timer"] or flags["excel_silence"]):
        category = "Handover / SRVCC under bad RF"
        root_lines = []
        if gsm_measured:
            root_lines.append(
                f"Poor LTE coverage (A min RSRP {min_a_txt}, B min RSRP {min_b_txt}) triggered SRVCC: "
                "GERAN measurement (event B2) → GSM-MR → MobilityFromEUTRA → 2G."
            )
        else:
            root_lines.append(
                f"SRVCC/HO while LTE already poor (A min RSRP {min_a_txt}, B min RSRP {min_b_txt})."
            )
        if gsm_story:
            root_lines.extend(
                [ln.lstrip("• ").strip() for ln in gsm_story.split("\n") if ln.strip()]
            )
        elif gsm_reest:
            root_lines.append(
                "After GSM HO: Call re-establishment then Channel Release "
                "(GSM radio failure / re-establish failed — check 2G target coverage)."
            )
        else:
            root_lines.append(
                "After GSM HO: Channel Release / CC Disconnect "
                "(timer, clearing, or silence — verify 2G RF and media)."
            )
        root = "\n• ".join(root_lines)
        if not root.startswith("• "):
            root = "• " + root
        contrib = []
        if bad_cov:
            contrib.append(f"Bad LTE coverage (RSRP A {min_a_txt} / B {min_b_txt})")
        if gsm_measured:
            contrib.append("2G measured before SRVCC (measObjectGERAN / GSM-MR in L3)")
        ho_ok = any("Handover Complete" in e for e in (a.events + b.events))
        if ho_ok:
            contrib.append("LTE→GSM HO completed (Handover Complete in L3)")
        if gsm_rf_poor:
            contrib.append("Post-HO GSM RXLEV/RXQUAL poor → drop after call already on 2G")
        elif a.flags.get("gsm_cov_seen") or b.flags.get("gsm_cov_seen"):
            contrib.append("Post-HO GSM RXLEV in L3 — drop after call already on 2G")
        if gsm_reest:
            contrib.append("GSM Call re-establishment before Channel Release")
        if bad_q:
            contrib.append("Quality (low RSRQ/SINR)")
        if flags["excel_timer"]:
            contrib.append("Recovery on timer expiry")
        if flags["excel_silence"]:
            contrib.append("Silence / media not connected")
        if sum(1 for e in a.events if "Handover Command" in e) >= 2:
            contrib.append("Call dragged across multiple GSM HOs")
        contributing = "; ".join(contrib) or "SRVCC under weak RF"
        if flags["excel_no_service_b"] or (bad_cov_b and not bad_cov_a):
            side = "B (called) — SRVCC under bad RF"
        elif bad_cov_a and not bad_cov_b:
            side = "A (calling) — SRVCC under bad RF"
        else:
            side = "Both sides — SRVCC under bad RF"
        solution = (
            "1) Improve LTE coverage on route cells (avoid late SRVCC under RSRP < −120 dBm). "
            "2) Start SRVCC earlier (threshold/margin) while RF still usable. "
            "3) Fix weak/poor 2G target cells (RXLEV/RXQUAL) so the GSM leg survives after SRVCC. "
            "4) For silence/timer: check MGW/IMS media anchoring on SRVCC."
        )
    elif bad_cov and (a.flags.get("sip_cancel") or status == "Failed"):
        category = "Bad coverage"
        root = (
            "Failed under severe LTE coverage/quality (RSRP < −120 dBm, low RSRQ/SINR). "
            "SIP CANCEL or clear before stable VoLTE setup."
        )
        contributing = "Low RSRP; low RSRQ/SINR; possible missing HO"
        if bad_cov_a and bad_cov_b:
            side = "Both — RF-limited setup"
        elif bad_cov_a:
            side = "A (calling) — bad coverage"
        else:
            side = "B (called) — bad coverage"
        solution = (
            "1) Coverage fill-in at fail lat/lon. "
            "2) Ensure HO neighbours toward stronger cells. "
            "3) Retest VoLTE setup after RF fix."
        )
    elif bad_q:
        category = "Quality issues"
        root = "Drop/Fail driven mainly by poor RSRQ/SINR (interference/quality)."
        contributing = "Low RSRQ/SINR; possible overshoot / pilot pollution"
        solution = (
            "1) Interference clean-up and dominance. "
            "2) PCI/mod-3 and overshoot control. "
            "3) Re-drive after optimisation."
        )
    else:
        category = "Other / signalling"
        root = f"{status}: signalling clear (Disconnect/BYE/Release). See Internal Status + L3."
        contributing = "See Internal Status A/B and L3 evidence"
        solution = (
            "1) Deep-dive L3 evidence on A and B. "
            "2) Correlate IMS/core CDR for Session Id. "
            "3) Apply RF or parameter fix matching dominant flag."
        )

    return side, category, root, contributing, evidence, flags, solution


def _excel_serial_to_dt(value) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    try:
        return datetime(1899, 12, 30) + timedelta(days=float(value))
    except (TypeError, ValueError):
        return None


def _parse_call_start(value) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    text = str(value).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def _call_window(call: CallRCA) -> tuple[datetime, datetime]:
    start = _parse_call_start(call.time) or datetime(2026, 5, 1)
    if call.drop_fail_clock:
        hh, mm, ss = call.drop_fail_clock.split(":")
        end = start.replace(
            hour=int(hh), minute=int(mm), second=int(float(ss)), microsecond=int((float(ss) % 1) * 1e6)
        )
        if end < start - timedelta(hours=12):
            end = end + timedelta(days=1)
        if end < start:
            end = start + timedelta(minutes=3)
    else:
        end = start + timedelta(minutes=3)
    # Before call start and after drop/fail, as requested
    return start - timedelta(minutes=2), end + timedelta(minutes=1)


def _km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    return math.hypot((lat1 - lat2) * 111.32, (lon1 - lon2) * 111.32 * math.cos(math.radians(lat1)))


def _active_sheets(path: Path):
    """Yield each Active sheet as rows of cell values. Reads .xlsb, .xlsx, .xls, and .csv."""
    suffix = path.suffix.lower()
    if suffix == ".csv":
        import csv

        with path.open(newline="", encoding="utf-8", errors="replace") as handle:
            yield (list(row) for row in csv.reader(handle))
        return
    if suffix == ".xlsb":
        import pyxlsb

        with pyxlsb.open_workbook(str(path)) as wb:
            for sheet_name in wb.sheets:
                with wb.get_sheet(sheet_name) as sheet:
                    yield ([c.v for c in row] for row in sheet.rows())
        return
    if suffix == ".xls":
        import pandas as pd

        book = pd.ExcelFile(path, engine="xlrd")
        for sheet_name in book.sheet_names:
            frame = pd.read_excel(book, sheet_name=sheet_name, header=None)
            yield ([None if pd.isna(value) else value for value in row] for row in frame.itertuples(index=False, name=None))
        return
    if suffix != ".xlsx":
        raise SystemExit(f"Active log must be .xlsb, .xlsx, .xls, or .csv: {path.name}")
    import openpyxl

    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            yield (list(row) for row in ws.iter_rows(values_only=True))
    finally:
        wb.close()


def extract_active_near_calls(calls: list[CallRCA], radius_km: float = 3.5) -> pd.DataFrame:
    """One pass over Active xlsb: Robi M-PCell samples near each call, before start→after drop."""
    if not ACTIVE_XLSB.exists():
        raise SystemExit(f"Missing Active log: {ACTIVE_XLSB}")
    windows = []
    for call in calls:
        if call.lat is None or call.lon is None:
            continue
        t0, t1 = _call_window(call)
        windows.append(
            {
                "call_index": call.index,
                "lat": float(call.lat),
                "lon": float(call.lon),
                "t0": t0,
                "t1": t1,
            }
        )
    if not windows:
        return pd.DataFrame()

    # Reuse cache when it covers all call indexes
    if ACTIVE_CACHE.exists():
        cached = pd.read_csv(ACTIVE_CACHE, parse_dates=["Time"])
        if set(cached.get("call_index", pd.Series(dtype=int)).unique()) >= {w["call_index"] for w in windows}:
            print(f"Using cached active samples {ACTIVE_CACHE}", flush=True)
            return cached

    print(f"Extracting Active Robi M-PCell near {len(windows)} VoLTE calls from {ACTIVE_XLSB.name}…", flush=True)
    rows: list[dict] = []
    for sheet_rows in _active_sheets(ACTIVE_XLSB):
        idx = None
        for i, vals in enumerate(sheet_rows):
            if i == 0:
                idx = {str(h).strip(): j for j, h in enumerate(vals) if h is not None}
                width = len(vals)
                continue
            if idx is None:
                continue
            if len(vals) < width:
                vals = list(vals) + [None] * (width - len(vals))
            if vals[idx["Operator"]] != "Robi" or vals[idx["Type"]] != "M-PCell":
                continue
            lat, lon = vals[idx["Latitude"]], vals[idx["Longitude"]]
            if lat is None or lon is None:
                continue
            dt = _excel_serial_to_dt(vals[idx["Time"]])
            if dt is None:
                continue
            for w in windows:
                if not (w["t0"] <= dt <= w["t1"]):
                    continue
                if _km(w["lat"], w["lon"], float(lat), float(lon)) > radius_km:
                    continue
                sinr_at = idx.get("SINR")
                earfcn_at = idx.get("DL EARFCN")
                rows.append(
                    {
                        "call_index": w["call_index"],
                        "Time": dt,
                        "RSRP": vals[idx["RSRP"]],
                        "RSRQ": vals[idx["RSRQ"]],
                        "SINR": vals[sinr_at] if sinr_at is not None else None,
                        "Latitude": float(lat),
                        "Longitude": float(lon),
                        "Cell Id": vals[idx["Cell Id"]],
                        "DL EARFCN": vals[earfcn_at] if earfcn_at is not None else None,
                        "Operator": "Robi",
                        "Type": "M-PCell",
                    }
                )
    df = pd.DataFrame(rows)
    ACTIVE_CACHE.parent.mkdir(parents=True, exist_ok=True)
    if not df.empty:
        df.to_csv(ACTIVE_CACHE, index=False, compression="gzip")
    print(f"Active near-call samples: {len(df)} → {ACTIVE_CACHE}", flush=True)
    return df


def _drop_datetime(call: CallRCA) -> datetime | None:
    start = _parse_call_start(call.time)
    if start is None or not call.drop_fail_clock:
        return None
    hh, mm, ss = call.drop_fail_clock.split(":")
    end = start.replace(
        hour=int(hh),
        minute=int(mm),
        second=int(float(ss)),
        microsecond=int((float(ss) % 1) * 1e6),
    )
    if end < start - timedelta(hours=12):
        end = end + timedelta(days=1)
    if end < start:
        end = start + timedelta(minutes=3)
    return end


def _nearest_sample_point(
    samples: pd.DataFrame, when: datetime | None
) -> tuple[float, float] | None:
    if when is None or samples is None or samples.empty or "Time" not in samples.columns:
        return None
    work = samples.dropna(subset=["Latitude", "Longitude", "Time"]).copy()
    if work.empty:
        return None
    work["_t"] = pd.to_datetime(work["Time"], errors="coerce")
    work = work.dropna(subset=["_t"])
    if work.empty:
        return None
    target = pd.Timestamp(when)
    work["_dt"] = (work["_t"] - target).abs()
    row = work.loc[work["_dt"].idxmin()]
    return float(row["Latitude"]), float(row["Longitude"])


def _call_start_drop_points(
    call: CallRCA, samples: pd.DataFrame
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Separate map points: call start vs drop/fail (must not share one marker)."""
    fallback = (float(call.lat), float(call.lon))
    start_t = _parse_call_start(call.time)
    drop_t = _drop_datetime(call)

    work = pd.DataFrame()
    if samples is not None and not samples.empty:
        work = samples.dropna(subset=["Latitude", "Longitude"]).copy()
        if "Time" in work.columns:
            work["_t"] = pd.to_datetime(work["Time"], errors="coerce")
            work = work.dropna(subset=["_t"]).sort_values("_t")

    start_pt = _nearest_sample_point(work, start_t) if not work.empty else None
    drop_pt = _nearest_sample_point(work, drop_t) if not work.empty else None

    if start_pt is None and not work.empty:
        row = work.iloc[0]
        start_pt = (float(row["Latitude"]), float(row["Longitude"]))
    if drop_pt is None and not work.empty:
        # Prefer sample near Excel event lat/lon, else last sample in window
        if call.lat is not None and call.lon is not None:
            work["_d"] = work.apply(
                lambda r: _km(float(call.lat), float(call.lon), float(r["Latitude"]), float(r["Longitude"])),
                axis=1,
            )
            near = work.nsmallest(1, "_d").iloc[0]
            drop_pt = (float(near["Latitude"]), float(near["Longitude"]))
        else:
            row = work.iloc[-1]
            drop_pt = (float(row["Latitude"]), float(row["Longitude"]))

    if start_pt is None:
        start_pt = fallback
    if drop_pt is None:
        drop_pt = fallback

    # If still essentially one point, pull start from earliest and drop from latest sample
    if _km(start_pt[0], start_pt[1], drop_pt[0], drop_pt[1]) < 0.04 and len(work) >= 2:
        first = work.iloc[0]
        last = work.iloc[-1]
        start_pt = (float(first["Latitude"]), float(first["Longitude"]))
        drop_pt = (float(last["Latitude"]), float(last["Longitude"]))
    return start_pt, drop_pt


def _add_lower_right_scale(ax) -> None:
    """Scale bar in the lower right, clear of the RSRP legend and the sector names."""
    import merge_and_analyze as maa

    xlim = ax.get_xlim()
    ylim = ax.get_ylim()
    if xlim[1] <= xlim[0] or ylim[1] <= ylim[0]:
        return
    lat_mid = (ylim[0] + ylim[1]) / 2.0
    span_km = (xlim[1] - xlim[0]) * maa._km_per_deg_lon(lat_mid)
    raw = span_km / 5.0
    km = 0.2
    for choice in (0.2, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 40.0):
        if choice <= raw * 1.35:
            km = choice
    lat = ylim[0] + 0.08 * (ylim[1] - ylim[0])
    width = km / maa._km_per_deg_lon(lat)
    lon1 = xlim[1] - 0.045 * (xlim[1] - xlim[0])
    lon0 = lon1 - width
    tick = 0.012 * (ylim[1] - ylim[0])
    ax.plot([lon0, lon1], [lat, lat], color="white", lw=5.5, solid_capstyle="butt", zorder=40, clip_on=True)
    ax.plot([lon0, lon1], [lat, lat], color="#1B1B1B", lw=2.2, solid_capstyle="butt", zorder=41, clip_on=True)
    ax.plot([lon0, lon0], [lat - tick, lat + tick], color="#1B1B1B", lw=1.3, zorder=41, clip_on=True)
    ax.plot([lon1, lon1], [lat - tick, lat + tick], color="#1B1B1B", lw=1.3, zorder=41, clip_on=True)
    label = f"{km:g} km" if km >= 1 else f"{int(round(km * 1000))} m"
    ax.text(
        (lon0 + lon1) / 2.0,
        lat + tick,
        label,
        ha="center",
        va="bottom",
        fontsize=8,
        color="#F7FEFF",
        fontweight="bold",
        zorder=42,
        clip_on=True,
        path_effects=maa._LABEL_STROKE,
    )


def _serving_cells_on_samples(samples: pd.DataFrame) -> list[dict]:
    """One entry per serving sector in these samples, with the sample nearest the route."""
    import merge_and_analyze as maa

    if samples is None or samples.empty or "Cell Id" not in samples.columns:
        return []
    work = samples.dropna(subset=["Longitude", "Latitude", "Cell Id"]).copy()
    if work.empty:
        return []
    grouped: dict[tuple, dict] = {}
    cells = pd.to_numeric(work["Cell Id"], errors="coerce")
    ears = (
        pd.to_numeric(work["DL EARFCN"], errors="coerce")
        if "DL EARFCN" in work.columns
        else pd.Series(np.nan, index=work.index)
    )
    for idx, eci in cells.items():
        if pd.isna(eci):
            continue
        ear = ears.loc[idx]
        cell = maa._resolve_serving_cell(int(eci), None if pd.isna(ear) else int(ear))
        if cell is None:
            continue
        key = (
            str(cell.get("sector") or "").strip(),
            cell.get("layer"),
            round(float(cell["lat"]), 4),
            round(float(cell["lon"]), 4),
        )
        row = work.loc[idx]
        item = grouped.get(key)
        point = {
            "lat": float(row["Latitude"]),
            "lon": float(row["Longitude"]),
        }
        if item is None:
            grouped[key] = {"cell": cell, "points": [point]}
        else:
            item["points"].append(point)
    return list(grouped.values())


def _draw_serving_distances(ax, samples: pd.DataFrame, near_lat: float, near_lon: float, avoid: list[tuple[float, float]]) -> None:
    """Yellow dash from each serving sector arm to its samples, with the length on the line.

    Same placement as the bad-spot serving lines: metres, written beside the dash.
    """
    import merge_and_analyze as maa
    from matplotlib.collections import LineCollection

    segments = []
    labeled = []
    for item in _serving_cells_on_samples(samples):
        cell = item["cell"]
        points = item["points"]
        end = min(points, key=lambda p: _km(near_lat, near_lon, p["lat"], p["lon"]))
        site_lat = float(cell["lat"])
        site_lon = float(cell["lon"])
        if float(maa._equirect_km(site_lat, site_lon, end["lat"], end["lon"])) < 0.03:
            continue
        arm = maa._view_arm_deg(ax, site_lat)
        lat0, lon0 = site_lat, site_lon
        az = cell.get("azimuth")
        if az is not None and not (isinstance(az, float) and math.isnan(az)):
            rad = math.radians(float(az) % 360.0)
            lon0 = site_lon + arm * math.sin(rad)
            lat0 = site_lat + arm * math.cos(rad)
        dist_m = float(maa._equirect_km(lat0, lon0, end["lat"], end["lon"])) * 1000.0
        segments.append([(lon0, lat0), (end["lon"], end["lat"])])
        labeled.append(
            {
                "lon0": lon0,
                "lat0": lat0,
                "lon1": end["lon"],
                "lat1": end["lat"],
                "dist_m": dist_m,
                "sector": str(cell.get("sector") or "").strip(),
                "site_lat": site_lat,
                "site_lon": site_lon,
            }
        )
    if segments:
        ax.add_collection(
            LineCollection(
                segments,
                colors="#F5C400",
                linewidths=1.15,
                linestyles=(0, (6, 3.5)),
                capstyle="butt",
                zorder=23,
                alpha=0.95,
            )
        )
        placed = list(avoid)
        placed.extend((item["site_lon"], item["site_lat"]) for item in labeled)
    for item in labeled:
        if item["dist_m"] < 80:
            continue
        mx, my = maa._label_on_segment(
            ax,
            item["lon1"],
            item["lat1"],
            item["lon0"],
            item["lat0"],
            fracs=(0.38, 0.50, 0.28, 0.62),
            pixels=36,
            avoid=placed,
        )
        text = f"{item['dist_m']:,.0f} m"
        sector = item["sector"]
        if sector and sector.lower() != "nan" and not maa._inside_axes(ax, item["site_lon"], item["site_lat"], margin=0.0):
            text = f"{sector}\n{text}"
        maa._ink(ax, mx, my, text, 8, "#F7FEFF")
        placed.append((mx, my))


def plot_volte_rsrp_map(
    call: CallRCA,
    samples: pd.DataFrame,
    out: Path,
    serving_distances: bool = False,
) -> Path:
    """Bad-spot-style RSRP map: route samples, nearest sites, serving-cell distances."""
    import merge_and_analyze as maa

    out.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.2, 7.0))
    title = (
        f"RSRP map — Session A {call.session_id_a}\n"
        f"Before call start → after {call.call_status.lower()}"
    )
    if samples is None or samples.empty or call.lat is None or call.lon is None:
        ax.text(0.5, 0.5, "No Active RF samples near this call", ha="center", va="center")
        ax.set_axis_off()
        fig.suptitle(title, fontsize=10, fontweight="bold")
        fig.savefig(out, dpi=140, facecolor="white", bbox_inches="tight")
        plt.close(fig)
        return out

    geo = samples.dropna(subset=["Longitude", "Latitude", "RSRP"]).copy()
    # Rename for maa helpers that expect eci/earfcn-style usage via Cell Id
    if "eci" not in geo.columns and "Cell Id" in geo.columns:
        geo["eci"] = pd.to_numeric(geo["Cell Id"], errors="coerce")
    if "earfcn" not in geo.columns and "DL EARFCN" in geo.columns:
        geo["earfcn"] = pd.to_numeric(geo["DL EARFCN"], errors="coerce")

    start_pt, drop_pt = _call_start_drop_points(call, geo)
    lat0, lon0 = drop_pt  # spider / nearest sites centered on drop/fail
    # Window covers both start and drop
    mid_lat = (start_pt[0] + drop_pt[0]) / 2.0
    mid_lon = (start_pt[1] + drop_pt[1]) / 2.0
    span_km = max(2.2, _km(start_pt[0], start_pt[1], drop_pt[0], drop_pt[1]) + 1.2)
    dlat = span_km / 111.32
    dlon = span_km / (111.32 * max(0.2, math.cos(math.radians(mid_lat))))
    extent = (mid_lon - dlon, mid_lon + dlon, mid_lat - dlat, mid_lat + dlat)
    if serving_distances:
        # Keep each serving site in the frame so its dash and metre label can be read.
        for item in _serving_cells_on_samples(geo):
            cell = item["cell"]
            site_lat = float(cell["lat"])
            site_lon = float(cell["lon"])
            if _km(lat0, lon0, site_lat, site_lon) > 5.0:
                continue
            pad_lat = 0.95 / 111.32
            pad_lon = 0.95 / (111.32 * max(0.2, math.cos(math.radians(site_lat))))
            extent = (
                min(extent[0], site_lon - pad_lon),
                max(extent[1], site_lon + pad_lon),
                min(extent[2], site_lat - pad_lat),
                max(extent[3], site_lat + pad_lat),
            )
        # Leave the lower band clear for the legend and the scale bar.
        height = extent[3] - extent[2]
        extent = (extent[0], extent[1], extent[2] - 0.16 * height, extent[3] + 0.08 * height)
    local = geo[
        geo["Longitude"].between(extent[0], extent[1])
        & geo["Latitude"].between(extent[2], extent[3])
    ].copy()
    if local.empty:
        local = geo.copy()

    class_series = maa.rsrp_map_class(local["RSRP"])
    maa._draw_coverage_points(
        ax,
        local,
        class_series,
        maa.MAP_RSRP_LABELS,
        maa.MAP_RSRP_COLORS,
        max_points=6000,
        poor_on_top=True,
        bin_m=maa.MAP_BIN_M,
        column="RSRP",
        route_casing=True,
    )
    ax.set_xlim(extent[0], extent[1])
    ax.set_ylim(extent[2], extent[3])
    ax.set_aspect("equal", adjustable="box")
    fig.tight_layout()
    fig.canvas.draw()
    try:
        maa._add_basemap(ax)
    except Exception:
        pass

    spot = pd.Series(
        {
            "lat": lat0,
            "lon": lon0,
            "kind": "consecutive",
            "length_m": 200.0,
            "area_km2": 0.2,
        }
    )
    try:
        # CST maps draw their own serving dashes, including cells that are not poor.
        maa.draw_bad_spot_sector_pies(ax, spot, local, "RSRP", serving=not serving_distances)
    except Exception as exc:
        print(f"  sector pies skipped for {call.session_id_a}: {exc}", flush=True)
    if serving_distances:
        try:
            avoid = []
            for plat, plon in (start_pt, drop_pt):
                for dlat in (-0.0012, 0.0, 0.0012):
                    for dlon in (-0.0012, 0.0, 0.0012):
                        avoid.append((plon + dlon, plat + dlat))
            _draw_serving_distances(ax, local, lat0, lon0, avoid)
        except Exception as exc:
            print(f"  serving distances skipped for {call.session_id_a}: {exc}", flush=True)

    # Separate Call Start vs Call Dropped/Failed markers (snap: not one point)
    ax.scatter(
        [start_pt[1]],
        [start_pt[0]],
        s=110,
        c="#FFFFFF",
        marker="o",
        zorder=40,
        edgecolors="#1B4F72",
        linewidths=1.6,
    )
    ax.scatter([start_pt[1]], [start_pt[0]], s=42, c="#2874A6", marker="o", zorder=41)
    ax.annotate(
        "Call Start",
        xy=(start_pt[1], start_pt[0]),
        xytext=(-18, 16),
        textcoords="offset points",
        fontsize=8,
        fontweight="bold",
        color="#1B4F72",
        bbox=dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor="#1B4F72", alpha=0.92),
        zorder=43,
    )
    ax.scatter(
        [drop_pt[1]],
        [drop_pt[0]],
        s=120,
        c="#FFFFFF",
        marker="o",
        zorder=40,
        edgecolors="#922B21",
        linewidths=1.6,
    )
    ax.scatter([drop_pt[1]], [drop_pt[0]], s=48, c="#C0392B", marker="X", zorder=41)
    ax.annotate(
        f"Call {call.call_status}",
        xy=(drop_pt[1], drop_pt[0]),
        xytext=(12, -18),
        textcoords="offset points",
        fontsize=8,
        fontweight="bold",
        color="#922B21",
        bbox=dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor="#C0392B", alpha=0.92),
        zorder=43,
    )
    # Thin guide between start and drop when they differ
    if _km(start_pt[0], start_pt[1], drop_pt[0], drop_pt[1]) >= 0.04:
        ax.annotate(
            "",
            xy=(drop_pt[1], drop_pt[0]),
            xytext=(start_pt[1], start_pt[0]),
            arrowprops=dict(arrowstyle="->", color="#5D6D7E", lw=1.1, ls=(0, (3, 2))),
            zorder=39,
        )
    # Nearest-site distance labels (from drop/fail point)
    try:
        sectors = maa.load_site_sectors()
        if not sectors.empty:
            sites = (
                sectors.groupby("SiteName", as_index=False)
                .agg(lat=("lat", "median"), lon=("lon", "median"))
                .dropna()
            )
            sites["dist_km"] = sites.apply(
                lambda r: _km(lat0, lon0, float(r["lat"]), float(r["lon"])), axis=1
            )
            near = sites.nsmallest(4, "dist_km")
            for _, site in near.iterrows():
                if float(site["dist_km"]) > 8:
                    continue
                # CST maps draw the dash from the serving sector, with metres on that line.
                # Sector names are already on the arms, so the site box is left off those maps.
                if serving_distances:
                    continue
                ax.plot(
                    [lon0, site["lon"]],
                    [lat0, site["lat"]],
                    color="#F5C400",
                    lw=1.0,
                    ls=(0, (4, 3)),
                    alpha=0.85,
                    zorder=22,
                )
                ax.annotate(
                    f"{site['SiteName']}\n{site['dist_km']:.2f} km",
                    xy=(site["lon"], site["lat"]),
                    xytext=(6, -8),
                    textcoords="offset points",
                    fontsize=7,
                    color="#F7FEFF",
                    bbox=dict(boxstyle="round,pad=0.15", facecolor="#1B4F72", edgecolor="white", alpha=0.8),
                    zorder=42,
                )
    except Exception as exc:
        print(f"  nearest-site labels skipped: {exc}", flush=True)

    if serving_distances:
        _add_lower_right_scale(ax)
    else:
        maa.add_map_scale_bar(ax, boxed=False)
    maa.hide_map_axes(ax)
    ax.set_title(title, fontsize=10, fontweight="bold")
    # Compact RSRP legend
    from matplotlib.lines import Line2D

    handles = [
        Line2D([0], [0], marker="o", color="w", markerfacecolor=c, markersize=7, label=lab)
        for lab, c in zip(maa.MAP_RSRP_LABELS, maa.MAP_RSRP_COLORS)
    ]
    ax.legend(handles=handles, loc="lower left", fontsize=7, framealpha=0.9, title="RSRP")
    fig.savefig(out, dpi=140, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    return out


def plot_call(call: CallRCA, a: SideTrace, b: SideTrace, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 1, figsize=(10.5, 6.8), sharex=False)
    mark_note = f" | {call.drop_fail_label}" if call.drop_fail_label else ""
    fig.suptitle(
        f"VoLTE {call.call_status} — Session A {call.session_id_a}\n"
        f"{call.time} | {call.primary_category}{mark_note}",
        fontsize=11,
        fontweight="bold",
    )
    for ax, tr, color, label in (
        (axes[0], a, "#C0392B", "A (calling)"),
        (axes[1], b, "#2471A3", "B (called)"),
    ):
        if tr.rsrp:
            t0 = _t_to_sec(tr.rsrp[0][0])
            xs = [_t_to_sec(t) - t0 for t, _ in tr.rsrp]
            ys = [v for _, v in tr.rsrp]
            ax.plot(xs, ys, color=color, lw=1.8, marker="o", ms=2.5, label=f"RSRP {label}")
            ax.axhline(-110, color="#F39C12", ls="--", lw=0.9, label="−110 dBm")
            ax.axhline(-120, color="#E74C3C", ls="--", lw=0.9, label="−120 dBm (poor)")
            side_clock = find_side_drop_clock(tr, tr.side, call.drop_fail_clock)
            if side_clock:
                x_mark = _t_to_sec(side_clock) - t0
                # Clamp into the plotted window so the Drop/Fail point is always visible
                if xs:
                    if x_mark < xs[0]:
                        x_mark = xs[0]
                        side_clock = tr.rsrp[0][0]
                    elif x_mark > xs[-1] + 2:
                        # Prefer last MR if clear is after the RF series ends
                        x_mark = xs[-1]
                    nearest = min(range(len(xs)), key=lambda i: abs(xs[i] - x_mark))
                    y_mark = ys[nearest]
                    ax.axvline(
                        x_mark,
                        color="#6C3483",
                        ls="-.",
                        lw=1.6,
                        label=f"Call {call.call_status}",
                    )
                    ax.scatter(
                        [x_mark],
                        [y_mark],
                        s=120,
                        marker="X",
                        color="#6C3483",
                        zorder=5,
                        edgecolors="white",
                        linewidths=0.8,
                    )
                    ax.annotate(
                        f"Call {call.call_status}\n{side_clock}\nLTE RSRP {y_mark:.0f} dBm",
                        xy=(x_mark, y_mark),
                        xytext=(8, 18),
                        textcoords="offset points",
                        fontsize=8,
                        fontweight="bold",
                        color="#6C3483",
                        arrowprops=dict(arrowstyle="->", color="#6C3483", lw=1.0),
                        bbox=dict(
                            boxstyle="round,pad=0.25",
                            facecolor="#F5EEF8",
                            edgecolor="#6C3483",
                            alpha=0.95,
                        ),
                    )
        else:
            ax.text(
                0.5,
                0.5,
                "No MeasurementReport RSRP in L3",
                ha="center",
                va="center",
                transform=ax.transAxes,
                color="#7F8C8D",
            )
        ax.set_ylabel("RSRP (dBm)")
        ax.set_xlabel("Seconds from first MR")
        ax.grid(True, alpha=0.35)
        ax.legend(loc="best", fontsize=8)
        ax.set_title(f"Side {tr.side}  min RSRP={_min_metric(tr.rsrp)}", fontsize=9)
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    fig.savefig(out, dpi=140, facecolor="white")
    plt.close(fig)
    return out


def load_excel_rows() -> list[dict]:
    wb = openpyxl.load_workbook(EXCEL, data_only=True)
    ws = wb[wb.sheetnames[0]]
    headers = [c.value for c in ws[1]]
    rows = []
    for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=1):
        if row[0] is None:
            continue
        d = {headers[j]: row[j] for j in range(len(headers))}
        d["_index"] = i
        rows.append(d)
    return rows


def run() -> list[dict]:
    ensure_l3_extracted()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = load_excel_rows()
    built: list[tuple[CallRCA, SideTrace, SideTrace]] = []
    for row in rows:
        status = str(row["Call Status"])
        sid_a = int(row["Session Id A"])
        sid_b = int(row["Session Id B"])
        folder = L3_DIRS[status]
        a = parse_l3(folder / f"{sid_a}_A.txt", "A")
        b = parse_l3(folder / f"{sid_a}_B.txt", "B")
        if not b.matched:
            b = parse_l3(folder / f"{sid_b}_B.txt", "B")
        match = (
            "A+B"
            if a.matched and b.matched
            else ("A only" if a.matched else ("B only" if b.matched else "NONE"))
        )
        rca_side, category, root, contrib, evidence, flags, solution = classify(row, a, b)
        drop_clock, drop_label, drop_side = find_drop_fail_mark(a, b, status)
        _c, _s, _lab, first_seq = find_first_clear(a, b, status)
        if drop_side and rca_side:
            side_text = (
                f"First drop/fail: {drop_side} side\n"
                f"{first_seq}\n"
                f"RCA focus: {rca_side}"
            )
        else:
            side_text = first_seq or rca_side
        call = CallRCA(
            index=int(row["_index"]),
            call_status=status,
            time=str(row.get("Time") or ""),
            session_id_a=sid_a,
            session_id_b=sid_b,
            l3_match=match,
            drop_fail_side=side_text,
            primary_category=category,
            root_cause=as_bullets(root),
            contributing=as_bullets(contrib),
            key_evidence=evidence if evidence.startswith("•") else as_bullets(evidence, split_evidence=True),
            detailed_l3_evidence=build_detailed_l3_evidence(a, b, limit=42),
            solution=as_bullets(solution),
            call_mode_a=str(row.get("Call Mode A") or ""),
            call_mode_b=str(row.get("Call Mode B") or ""),
            start_rsrp_a=_num(row.get("Start RSRP RSCP RxLev A")),
            start_rsrp_b=_num(row.get("Start RSRP RSCP RxLev B")),
            start_rsrq_a=_num(row.get("Start RSRQ EcNo A")),
            start_rsrq_b=_num(row.get("Start RSRQ EcNo B")),
            start_sinr_a=_num(row.get("Start SINR A")),
            start_sinr_b=_num(row.get("Start SINR B")),
            min_rsrp_a=_min_metric(a.rsrp),
            min_rsrp_b=_min_metric(b.rsrp),
            min_rsrq_a=_min_metric(a.rsrq),
            min_rsrq_b=_min_metric(b.rsrq),
            avg_mos=_num(row.get("Avg LQ MOS")),
            min_mos=_num(row.get("Min LQ MOS")),
            cell_a=str(row.get("Start Cell Id A") or ""),
            cell_b=str(row.get("Start Cell Id B") or ""),
            carrier_a=str(row.get("Start Carrier A") or ""),
            carrier_b=str(row.get("Start Carrier B") or ""),
            lat=_num(row.get("Latitude A")),
            lon=_num(row.get("Longitude A")),
            internal_a=as_bullets(str(row.get("Internal Status A") or ""), split_evidence=False),
            internal_b=as_bullets(str(row.get("Internal Status B") or ""), split_evidence=False),
            plot_path="",
            map_path="",
            combo_path="",
            drop_fail_clock=drop_clock,
            drop_fail_label=drop_label,
            drop_fail_side_mark=drop_side,
            flags=flags,
        )
        if ", " in str(row.get("Internal Status A") or ""):
            call.internal_a = as_bullets(
                str(row.get("Internal Status A") or "").replace(", ", "; ")
            )
        if ", " in str(row.get("Internal Status B") or ""):
            call.internal_b = as_bullets(
                str(row.get("Internal Status B") or "").replace(", ", "; ")
            )
        built.append((call, a, b))
        print(
            f"[{call.index}] {status} {sid_a} match={match} first={drop_side} | {category}",
            flush=True,
        )

    active = extract_active_near_calls([c for c, _, _ in built])
    findings: list[dict] = []
    for call, a, b in built:
        plot = OUT_DIR / f"rsrp_{call.call_status.lower()}_{call.session_id_a}.png"
        plot_call(call, a, b, plot)
        call.plot_path = str(plot)
        map_path = OUT_DIR / f"rsrp_map_{call.call_status.lower()}_{call.session_id_a}.png"
        samp = (
            active[active["call_index"] == call.index]
            if active is not None and not active.empty
            else pd.DataFrame()
        )
        plot_volte_rsrp_map(call, samp, map_path)
        call.map_path = str(map_path)
        combo = OUT_DIR / f"rsrp_combo_{call.call_status.lower()}_{call.session_id_a}.png"
        compose_chart_map(plot, map_path, combo, height=420)
        call.combo_path = str(combo)
        print(
            f"  map samples={len(samp)} → {map_path.name} + combo",
            flush=True,
        )
        d = asdict(call)
        d["events_a_tail"] = a.events[-15:]
        d["events_b_tail"] = b.events[-15:]
        d["gsm_events_a"] = a.gsm_events
        d["gsm_events_b"] = b.gsm_events
        d["lte_cov_events_a"] = a.lte_cov_events
        d["lte_cov_events_b"] = b.lte_cov_events
        d["gsm_cov_events_a"] = a.gsm_cov_events
        d["gsm_cov_events_b"] = b.gsm_cov_events
        if not d.get("detailed_l3_evidence"):
            d["detailed_l3_evidence"] = build_detailed_l3_evidence(a, b, limit=42)
        findings.append(d)

    JSON_OUT.write_text(json.dumps(findings, indent=2, default=str))
    print(f"Wrote {JSON_OUT} and {len(findings)} chart|map combos under {OUT_DIR}", flush=True)
    return findings


if __name__ == "__main__":
    run()
