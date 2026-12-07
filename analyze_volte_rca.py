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


@dataclass
class SideTrace:
    side: str
    path: str
    matched: bool
    rsrp: list[tuple[str, float]] = field(default_factory=list)
    rsrq: list[tuple[str, float]] = field(default_factory=list)
    events: list[str] = field(default_factory=list)
    gsm_events: list[str] = field(default_factory=list)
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

    When include_gsm is True, GERAN meas-config / GSM MeasurementReport /
    MobilityFromEUTRA→GERAN lines are kept in the same timeline (answers:
    yes, 2G was measured when LTE coverage went poor before SRVCC).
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
    )
    rows: list[tuple[float, str]] = []
    for label, tr in (("A", a), ("B", b)):
        pool = list(tr.events)
        if include_gsm:
            pool.extend(tr.gsm_events)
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
    # Trim long lists WITHOUT breaking time order (earliest first).
    if len(rows) <= limit:
        picked = [t for _, t in rows]
    else:
        important = {
            t
            for _, t in rows
            if classify_l3_line(t) in ("gsm", "drop")
            or any(
                k in t
                for k in (
                    "MobilityFromEUTRA",
                    "targetRAT",
                    "BYE",
                    "CANCEL",
                    "Disconnect",
                    "Channel Release",
                    "ConnectionRelease",
                    "INVITE",
                )
            )
        }
        head = rows[:3]
        tail = rows[-(limit - 3) :]
        mid = [r for r in rows if r[1] in important]
        seen: set[str] = set()
        merged: list[tuple[float, str]] = []
        for sec, t in sorted(head + mid + tail, key=lambda x: x[0]):
            if t in seen:
                continue
            seen.add(t)
            merged.append((sec, t))
        if len(merged) > limit:
            # Keep chronological: first few + all important still in list + last few
            must = [r for r in merged if r[1] in important]
            rest = [r for r in merged if r[1] not in important]
            budget = max(0, limit - len(must))
            head_n = budget // 2
            tail_n = budget - head_n
            selected = rest[:head_n] + must + (rest[-tail_n:] if tail_n else [])
            selected.sort(key=lambda x: x[0])
            # If still too many, keep earliest + latest (never drop the end clears)
            if len(selected) > limit:
                hn = max(3, limit // 3)
                tn = limit - hn
                selected = selected[:hn] + selected[-tn:]
                # unique, time order
                seen2: set[str] = set()
                uniq: list[tuple[float, str]] = []
                for sec, t in selected:
                    if t in seen2:
                        continue
                    seen2.add(t)
                    uniq.append((sec, t))
                uniq.sort(key=lambda x: x[0])
                selected = uniq[:limit]
            merged = selected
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
        )
    ) or "measobjectgeran" in low or "gsm-mr" in low:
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
    elif re.search(r"\d+\)\s", raw):
        parts = [p.strip() for p in re.split(r"(?=\d+\)\s)", raw) if p.strip()]
        parts = [re.sub(r"^\d+\)\s*", "", p).strip() for p in parts if p.strip()]
    elif " ; " in raw or "; " in raw:
        parts = [p.strip(" ;") for p in re.split(r";\s*", raw) if p.strip(" ;")]
    elif ". " in raw and len(raw) > 80:
        parts = [p.strip() for p in re.split(r"(?<=\.)\s+", raw) if p.strip()]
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

    joined = "\n".join(trace.events).lower()
    gsm_joined = "\n".join(trace.gsm_events).lower()
    raw_lower = text.lower()
    compact = raw_lower.replace(" ", "")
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
    evidence = build_chrono_evidence(a, b, limit=20, include_gsm=True)
    gsm_measured = a.flags.get("gsm_measured") or b.flags.get("gsm_measured")

    if channel_type and srvcc:
        category = "Handover / SRVCC interworking"
        root = (
            "Call lost during/after SRVCC (MobilityFromEUTRA → GSM). IMS cleared with "
            "SIP reason 'Channel type not implemented' — CS/IMS interworking mismatch "
            "after SRVCC, often with GSM call re-establishment on B."
        )
        contrib = []
        if bad_cov:
            contrib.append("Degrading LTE coverage pushed SRVCC")
        if gsm_measured:
            contrib.append("2G/GSM was measured (measObjectGERAN + GSM-MR) before SRVCC")
        if bad_q:
            contrib.append("Poor RSRQ/SINR")
        if flags["excel_no_service_b"]:
            contrib.append("B side No Service / re-establishment")
        contributing = "; ".join(contrib) or "SRVCC codec/channel-type mapping"
        solution = (
            "1) Audit SRVCC target BSC/MSC channel-type and AMR/codec mapping (Robi Bogura). "
            "2) Fix IMS↔CS interworking so SRVCC does not end with 'Channel type not implemented'. "
            "3) Retune A2/A5 SRVCC thresholds so HO is not late under RSRP < −120 dBm. "
            "4) Verify SRVCC success and CS re-establishment on target 2G cells."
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
        root = (
            "Poor LTE coverage triggered SRVCC: network configured GERAN measurement "
            "(eventB2), UE reported GSM neighbours, then MobilityFromEUTRA → 2G. "
            "Drop/Fail soon after GSM release / CC Disconnect (timer, clearing, or silence)."
            if gsm_measured
            else (
                "SRVCC/HO while LTE RSRP/RSRQ already poor; Drop/Fail soon after "
                "MobilityFromEUTRA / GSM release / CC Disconnect (timer, clearing, or silence)."
            )
        )
        contrib = []
        if bad_cov:
            contrib.append("Bad coverage (RSRP < −120 dBm)")
        if gsm_measured:
            contrib.append("2G measured before SRVCC (measObjectGERAN / GSM-MR in L3)")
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
            "1) Improve LTE coverage on route cells. "
            "2) Start SRVCC earlier (threshold/margin) while RF still usable. "
            "3) Validate 2G target quality after SRVCC. "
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

    import pyxlsb

    print(f"Extracting Active Robi M-PCell near {len(windows)} VoLTE calls from xlsb…", flush=True)
    rows: list[dict] = []
    with pyxlsb.open_workbook(str(ACTIVE_XLSB)) as wb:
        for sheet_name in wb.sheets:
            with wb.get_sheet(sheet_name) as sheet:
                idx = None
                for i, row in enumerate(sheet.rows()):
                    vals = [c.v for c in row]
                    if i == 0:
                        idx = {h: j for j, h in enumerate(vals)}
                        continue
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
                        rows.append(
                            {
                                "call_index": w["call_index"],
                                "Time": dt,
                                "RSRP": vals[idx["RSRP"]],
                                "RSRQ": vals[idx["RSRQ"]],
                                "SINR": vals[idx.get("SINR")],
                                "Latitude": float(lat),
                                "Longitude": float(lon),
                                "Cell Id": vals[idx["Cell Id"]],
                                "DL EARFCN": vals[idx.get("DL EARFCN")],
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


def plot_volte_rsrp_map(call: CallRCA, samples: pd.DataFrame, out: Path) -> Path:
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
        maa.draw_bad_spot_sector_pies(ax, spot, local, "RSRP", serving=True)
    except Exception as exc:
        print(f"  sector pies skipped for {call.session_id_a}: {exc}", flush=True)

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
                        f"Call {call.call_status}\n{side_clock}",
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
            detailed_l3_evidence=build_detailed_l3_evidence(a, b, limit=36),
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
        if not d.get("detailed_l3_evidence"):
            d["detailed_l3_evidence"] = build_detailed_l3_evidence(a, b, limit=36)
        findings.append(d)

    JSON_OUT.write_text(json.dumps(findings, indent=2, default=str))
    print(f"Wrote {JSON_OUT} and {len(findings)} chart|map combos under {OUT_DIR}", flush=True)
    return findings


if __name__ == "__main__":
    run()
