#!/usr/bin/env python3
"""Coverage and call-flow evidence for Robi setups of 5 seconds or more.

Reads the call-setup workbook and the Active Robi log. Writes one finding
per call under output/cst_rca/, including a ladder, an RSRP chart, and a map.
"""

from __future__ import annotations

import json
import math
import random
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

import publish_cst_analysis as cst
from analyze_volte_rca import compose_chart_map, plot_volte_rsrp_map

ROOT = Path(__file__).resolve().parent
ACTIVE = ROOT / "Data_active_session ID_Bogra.xlsb"
OUT = ROOT / "output" / "cst_rca"
EPOCH = datetime(1899, 12, 30)


def _serial(value: datetime) -> float:
    return (value - EPOCH).total_seconds() / 86400.0


def _from_serial(value: float) -> datetime:
    return EPOCH + timedelta(days=float(value))


def _km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    return math.hypot((lat1 - lat2) * 111.32, (lon1 - lon2) * 111.32 * math.cos(math.radians(lat1)))


def _party(row) -> dict | None:
    if row is None:
        return None
    return {
        "time": cst._fmt_time(row["Time"]),
        "cst": round(float(row["CST (S)"]), 3),
        "mode": str(row["Call Mode"]),
        "status": str(row["Status"]),
        "session": str(row["Raw Session Id"]),
    }


def _extract(calls: list[dict]) -> dict[int, pd.DataFrame]:
    import pyxlsb

    windows = []
    for i, call in enumerate(calls):
        start = pd.Timestamp(call["row"]["Time"]).to_pydatetime()
        alert = start + timedelta(seconds=float(call["row"]["CST (S)"]))
        windows.append(
            {
                "i": i,
                "t0": _serial(start - timedelta(seconds=90)),
                "t1": _serial(alert + timedelta(seconds=60)),
                "lat": float(call["row"]["Latitude"]),
                "lon": float(call["row"]["Longitude"]),
            }
        )
    lo = min(w["t0"] for w in windows)
    hi = max(w["t1"] for w in windows)
    rows: list[dict] = []
    with pyxlsb.open_workbook(str(ACTIVE)) as wb:
        for sheet_name in wb.sheets:
            kept = 0
            with wb.get_sheet(sheet_name) as sheet:
                idx = None
                for n, row in enumerate(sheet.rows()):
                    vals = [c.v for c in row]
                    if n == 0:
                        idx = {h: j for j, h in enumerate(vals)}
                        continue
                    if vals[idx["Operator"]] != "Robi" or vals[idx["Type"]] != "M-PCell":
                        continue
                    raw_t = vals[idx["Time"]]
                    if not isinstance(raw_t, (int, float)) or raw_t < lo or raw_t > hi:
                        continue
                    lat, lon = vals[idx["Latitude"]], vals[idx["Longitude"]]
                    if lat is None or lon is None:
                        continue
                    lat_f, lon_f = float(lat), float(lon)
                    for w in windows:
                        if not (w["t0"] <= raw_t <= w["t1"]):
                            continue
                        if _km(w["lat"], w["lon"], lat_f, lon_f) > 2.0:
                            continue
                        rows.append(
                            {
                                "call_index": w["i"],
                                "Time": _from_serial(raw_t),
                                "RSRP": vals[idx["RSRP"]],
                                "RSRQ": vals[idx["RSRQ"]],
                                "SINR": vals[idx["SINR"]],
                                "Latitude": lat_f,
                                "Longitude": lon_f,
                                "Cell Id": vals[idx["Cell Id"]],
                                "DL EARFCN": vals[idx["DL EARFCN"]],
                            }
                        )
                        kept += 1
            print(f"  {sheet_name}: {kept} samples", flush=True)
    df = pd.DataFrame(rows)
    grouped = {i: g.drop(columns=["call_index"]) for i, g in df.groupby("call_index")} if not df.empty else {}
    print(f"RF samples {len(df)} on {len(grouped)} of {len(calls)} calls", flush=True)
    return grouped


def _coverage(samples: pd.DataFrame, start: datetime, alert: datetime) -> dict:
    empty = {
        "n": 0,
        "median_rsrp": None,
        "min_rsrp": None,
        "median_rsrq": None,
        "median_sinr": None,
        "poor_share": None,
        "cell": "",
        "klass": "no_rf",
        "sentence": "No Robi serving-cell sample falls within 2 km and 90 seconds of this setup.",
    }
    if samples is None or samples.empty:
        return empty
    work = samples.dropna(subset=["RSRP", "Time"]).copy()
    work["Time"] = pd.to_datetime(work["Time"])
    during = work[(work["Time"] >= start - timedelta(seconds=20)) & (work["Time"] <= alert + timedelta(seconds=15))]
    use = during if len(during) >= 3 else work
    if use.empty:
        return empty
    rsrp = pd.to_numeric(use["RSRP"], errors="coerce").dropna()
    if rsrp.empty:
        return empty
    rsrq = pd.to_numeric(use["RSRQ"], errors="coerce").dropna()
    sinr = pd.to_numeric(use["SINR"], errors="coerce").dropna()
    poor_share = float((rsrp < -120).mean())
    median = float(rsrp.median())
    cell = ""
    if "Cell Id" in use.columns and use["Cell Id"].notna().any():
        raw_cell = use["Cell Id"].mode().iloc[0]
        cell = str(int(raw_cell)) if isinstance(raw_cell, float) and raw_cell == int(raw_cell) else str(raw_cell)
    if median < -120 or poor_share >= 0.25:
        klass = "poor"
    elif median < -110 or (len(sinr) and float(sinr.median()) <= 0):
        klass = "weak"
    else:
        klass = "good"
    sinr_bit = f" SINR median {float(sinr.median()):.1f} dB." if len(sinr) else ""
    rsrq_bit = f" RSRQ median {float(rsrq.median()):.1f} dB." if len(rsrq) else ""
    cell_bit = f" Serving cell {cell}." if cell else ""
    if klass == "poor":
        lead = "Coverage during this setup is poor."
    elif klass == "weak":
        lead = "Coverage during this setup is weak."
    else:
        lead = "Coverage during this setup is good."
    sentence = (
        f"{lead} Robi RSRP median {median:.1f} dBm, minimum {float(rsrp.min()):.1f} dBm, "
        f"{int(round(poor_share * 100))} percent of samples below −120 dBm, from {len(rsrp)} samples."
        f"{rsrq_bit}{sinr_bit}{cell_bit}"
    )
    return {
        "n": int(len(rsrp)),
        "median_rsrp": round(median, 1),
        "min_rsrp": round(float(rsrp.min()), 1),
        "median_rsrq": None if rsrq.empty else round(float(rsrq.median()), 1),
        "median_sinr": None if sinr.empty else round(float(sinr.median()), 1),
        "poor_share": round(poor_share, 3),
        "cell": cell,
        "klass": klass,
        "sentence": sentence,
    }


def _timing(call: dict) -> dict:
    """Split the A-party setup into the wait before B starts and the B setup."""
    row = call["row"]
    cst_s = float(row["CST (S)"])
    b = call["b"]
    session = str(row["Raw Session Id"])
    l3 = (
        f"Voice Layer 3 for session {session} at this call time is not in the uploaded files. "
        "The uploaded voice Layer 3 matches other Robi calls, and none of those windows contain this session. "
        "The SIP step that waited cannot be named from the files in the repo."
    )
    if b is None:
        sentence = (
            f"A party setup is {cst_s:.3f} s. No Robi B-party row starts between this dial and "
            "4 seconds after the alert, so the wait cannot be split into an A side and a B side."
        )
        return {
            "a_to_b": None,
            "b_cst": None,
            "sentence": sentence,
            "l3": l3,
        }
    delay = (pd.Timestamp(b["Time"]) - pd.Timestamp(row["Time"])).total_seconds()
    b_cst = float(b["CST (S)"])
    sentence = (
        f"A party setup is {cst_s:.3f} s. B party starts {delay:.3f} s after the dial, "
        f"and the B party then sets up in {b_cst:.3f} s. "
        f"The long part is the {delay:.3f} s before the B party starts. "
        f"Once the B party starts, its own setup is the normal short time."
    )
    return {
        "a_to_b": round(delay, 3),
        "b_cst": round(b_cst, 3),
        "sentence": sentence,
        "l3": l3,
    }


def _texts(call: dict, cov: dict) -> tuple[str, str, str, str, list[str]]:
    """Return cause key, title, reason, solution, key evidence lines."""
    base = call["cause"]
    if cov["klass"] == "poor":
        cause = "poor_coverage"
    elif cov["klass"] == "weak" and base in ("robi_path", "shared_slow", "no_pair"):
        cause = "weak_coverage"
    else:
        cause = base
    titles = {
        "poor_coverage": "Poor coverage during setup",
        "weak_coverage": "Weak coverage during setup",
        "move_to_gsm": "Move to GSM during setup",
        "called_not_volte": "Called phone not on VoLTE",
        "robi_path": "Robi path only, coverage good",
        "shared_slow": "Shared slow point",
        "no_pair": "Other phones not in the file",
    }
    title = titles[cause]
    timing = _timing(call)
    mode_bit = cst._reason(call["row"], call["gp"], call["bl"], call["b"], base)
    reason = f"{timing['sentence']} {cov['sentence']} {mode_bit} {timing['l3']}"
    wait = (
        f"B party starts {timing['a_to_b']:.3f} s after the dial."
        if timing["a_to_b"] is not None
        else "No B-party row is in this setup window."
    )
    if cause == "poor_coverage":
        solution = (
            "Treat this point as a coverage problem first. Check the Robi serving cell at this location "
            "for a sample below −120 dBm, and check tilt, azimuth, and a missing neighbour. "
            + wait
            + " "
            + cst._solution(call["row"], call["gp"], call["bl"], base)
            + " "
            + timing["l3"]
        )
    elif cause == "weak_coverage":
        solution = (
            "Coverage is weak through this setup, so check the serving cell and the voice bearer together. "
            + wait
            + " "
            + cst._solution(call["row"], call["gp"], call["bl"], base)
            + " "
            + timing["l3"]
        )
    else:
        solution = wait + " " + cst._solution(call["row"], call["gp"], call["bl"], base)
        if cov["klass"] == "good":
            solution = (
                "Coverage is good through this setup, so a new site is not the first action. " + solution
            )
        solution = solution + " " + timing["l3"]
    gp = call["gp"]
    bl = call["bl"]
    evidence = [
        timing["sentence"],
        cov["sentence"],
        cst._party_sentence("Grameenphone", call["gp"]),
        cst._party_sentence("Banglalink", call["bl"]),
        cst._b_sentence(call["b"]),
        timing["l3"],
    ]
    if gp is not None and bl is not None and float(gp["CST (S)"]) < 5 and float(bl["CST (S)"]) < 5 and cov["klass"] == "good":
        evidence.append(
            "Grameenphone and Banglalink both finish in under 5 seconds on good Robi coverage, "
            "so the long wait is on the Robi call path before the alert."
        )
    return cause, title, reason, solution, evidence


def _ladder(call: dict, cov: dict, title: str, out: Path) -> None:
    row = call["row"]
    cst_s = float(row["CST (S)"])
    b = call["b"]
    bl = call["bl"]
    compare = bl if bl is not None else call["gp"]
    compare_name = "Banglalink" if bl is not None else "Grameenphone"
    compare_s = float(compare["CST (S)"]) if compare is not None else None
    span = max(cst_s, compare_s or 0) + 1.5

    fig, ax = plt.subplots(figsize=(11.2, 5.0))
    ax.set_xlim(0, 12)
    ax.set_ylim(span + 0.6, -1.35)
    ax.axis("off")
    fig.suptitle(
        f"Call flow  ·  Robi setup {cst_s:.3f} s  ·  {title}\n"
        f"{cst._fmt_time(row['Time'])}  ·  {row['Call Mode']}, called side {row['Call Mode B Side']}",
        fontsize=11,
        fontweight="bold",
        color="#1F4E79",
    )

    def column(x, name, events, color, stem: str):
        events = sorted(events, key=lambda item: item[0])
        ax.plot([x, x], [0, events[-1][0]], color=stem, lw=5, zorder=1, solid_capstyle="round")
        ax.text(x, -0.85, name, ha="center", va="center", fontsize=11, fontweight="bold", color=color)
        gap = max(2.4, span * 0.09)
        last_y = -999.0
        for t, label, red in events:
            y = t if t - last_y >= gap else last_y + gap
            last_y = y
            ax.scatter([x], [t], s=46, c="#C0392B" if red else color, zorder=3, edgecolors="white", linewidths=0.6)
            if abs(y - t) > 0.4:
                ax.plot([x + 0.08, x + 0.20], [t, y], color="#D0D7E2", lw=0.6, zorder=2)
            ax.text(x + 0.28, y, label, ha="left", va="center", fontsize=8, color="#922B21" if red else "#1A1A1A")

    robi_events = [(0.0, "A party starts the call", False)]
    if b is not None:
        b_at = (pd.Timestamp(b["Time"]) - pd.Timestamp(row["Time"])).total_seconds()
        robi_events.append((max(0.0, b_at), f"B party starts  ·  own setup {float(b['CST (S)']):.3f} s", False))
        robi_events.append((b_at + float(b["CST (S)"]), "B party alerts", False))
    robi_events.append((cst_s, f"A party alerts  ·  setup {cst_s:.3f} s", True))
    column(1.15, "Robi", robi_events, "#1F4E79", "#C0392B")
    ax.text(0.05, cst_s / 2, f"Long\nsetup\n{cst_s:.1f} s", ha="left", va="center", fontsize=8, color="#922B21")

    if compare_s is not None:
        other = [
            (0.0, "A party starts", False),
            (compare_s, f"A party alerts  ·  {compare_s:.3f} s", compare_s >= 5),
        ]
        column(6.4, compare_name, other, "#1E8449", "#1E8449")
    else:
        ax.text(6.4, span / 2, "No Banglalink or Grameenphone\nA-party call within 5 seconds", ha="center", fontsize=9)

    import textwrap

    note = "\n".join(textwrap.wrap(_timing(call)["sentence"] + " " + cov["sentence"], 150))
    fig.text(0.04, 0.012, note, fontsize=8, color="#1A1A1A")
    fig.tight_layout(rect=(0, 0.07, 1, 0.90))
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120, facecolor="white")
    plt.close(fig)


def _chart(samples: pd.DataFrame, start: datetime, cst_s: float, out: Path) -> None:
    fig, ax = plt.subplots(figsize=(6.2, 4.4))
    if samples is None or samples.empty:
        ax.text(0.5, 0.5, "No Robi serving-cell sample in this window", ha="center", va="center")
        ax.set_axis_off()
    else:
        work = samples.dropna(subset=["RSRP", "Time"]).copy()
        work["Time"] = pd.to_datetime(work["Time"])
        work["sec"] = (work["Time"] - pd.Timestamp(start)).dt.total_seconds()
        work = work.sort_values("sec")
        work["gap"] = work["sec"].diff().fillna(0).gt(8).cumsum()
        for _, part in work.groupby("gap"):
            ax.plot(part["sec"], part["RSRP"], color="#1F4E79", lw=1.6, marker="o", ms=3)
        ax.axhline(-120, color="#C0392B", ls="--", lw=1, label="−120 dBm")
        ax.axvspan(0, cst_s, color="#F5B7B1", alpha=0.35, label="Setup")
        ax.set_xlim(-20, cst_s + 25)
        ax.set_xlabel("Seconds from call start")
        ax.set_ylabel("RSRP (dBm)")
        ax.legend(fontsize=8, loc="lower right")
        ax.grid(True, alpha=0.3)
    ax.set_title("Robi RSRP through the setup", fontsize=11, fontweight="bold", color="#1F4E79")
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120, facecolor="white")
    plt.close(fig)


def _map(call: dict, samples: pd.DataFrame, out: Path) -> None:
    row = call["row"]

    class Stub:
        pass

    stub = Stub()
    stub.session_id_a = str(row["Raw Session Id"])
    stub.call_status = "Alert"
    stub.lat = float(row["Latitude"])
    stub.lon = float(row["Longitude"])
    stub.time = cst._fmt_time(row["Time"])
    alert = pd.Timestamp(row["Time"]) + pd.Timedelta(seconds=float(row["CST (S)"]))
    stub.drop_fail_clock = alert.strftime("%H:%M:%S.%f")
    plot_volte_rsrp_map(
        stub,
        samples if samples is not None else pd.DataFrame(),
        out,
        serving_distances=True,
    )


PPT_SEED = 20261219


def _select_ppt(findings: list[dict]) -> None:
    """15 calls: 5 longest from 5–10 s, all 5 from 10–15 s, 5 longest from 15 s up.

    The deck then shows those 15 from the shortest setup to the longest.
    """
    def band(finding: dict) -> str:
        cst = float(finding["cst"])
        if cst < 10:
            return "5 to 10 s"
        if cst < 15:
            return "10 to 15 s"
        return "15 s and above"

    picked: list[dict] = []
    for name, limit in (("5 to 10 s", 5), ("10 to 15 s", 5), ("15 s and above", 5)):
        rows = [f for f in findings if band(f) == name]
        rows.sort(key=lambda f: (-f["cst"], f["time"]))
        if name == "10 to 15 s":
            chosen = rows
        else:
            chosen = rows[:limit]
        if len(chosen) != limit:
            raise SystemExit(f"Need {limit} calls in {name}, found {len(chosen)}")
        picked.extend(chosen)
    picked.sort(key=lambda f: (f["cst"], f["time"]))
    chosen_ids = {id(f) for f in picked}
    for finding in findings:
        finding["ppt"] = id(finding) in chosen_ids
        finding["ppt_group"] = band(finding) if finding["ppt"] else ""
        finding["ppt_order"] = 0
    for order, finding in enumerate(picked, start=1):
        finding["ppt_order"] = order
    print(
        "PPT ascending",
        [(f["n"], f["cst"], f["ppt_group"]) for f in picked],
        flush=True,
    )


def build() -> list[dict]:
    OUT.mkdir(parents=True, exist_ok=True)
    df = cst._load()
    calls = cst._calls(df)
    print(f"{len(calls)} slow Robi calls", flush=True)
    samples = _extract(calls)
    findings = []
    for i, call in enumerate(calls):
        row = call["row"]
        start = pd.Timestamp(row["Time"]).to_pydatetime()
        alert = start + timedelta(seconds=float(row["CST (S)"]))
        sample = samples.get(i, pd.DataFrame())
        cov = _coverage(sample, start, alert)
        cause, title, reason, solution, evidence = _texts(call, cov)
        timing = _timing(call)
        n = i + 1
        folder = OUT / f"call_{n:02d}"
        folder.mkdir(parents=True, exist_ok=True)
        ladder = folder / "ladder.png"
        chart = folder / "rsrp.png"
        amap = folder / "map.png"
        combo = folder / "combo.png"
        _ladder(call, cov, title, ladder)
        _chart(sample, start, float(row["CST (S)"]), chart)
        _map(call, sample, amap)
        compose_chart_map(chart, amap, combo, height=520)
        events = []
        for ts, kind, a_txt, b_txt in cst._timeline(call):
            events.append(
                {
                    "time": cst._fmt_time(ts),
                    "kind": kind,
                    "a": a_txt,
                    "b": b_txt,
                    "red": kind == "a_alert",
                }
            )
        findings.append(
            {
                "n": n,
                "time": cst._fmt_time(row["Time"]),
                "cst": round(float(row["CST (S)"]), 3),
                "mode": str(row["Call Mode"]),
                "bside": str(row["Call Mode B Side"]),
                "status": str(row["Status"]),
                "session": str(row["Raw Session Id"]),
                "lat": round(float(row["Latitude"]), 5),
                "lon": round(float(row["Longitude"]), 5),
                "collection": str(row["Collection"]),
                "campaign": str(row["Campaign"]),
                "gp": _party(call["gp"]),
                "bl": _party(call["bl"]),
                "b": _party(call["b"]),
                "base_cause": call["cause"],
                "cause": cause,
                "title": title,
                "reason": reason,
                "solution": solution,
                "evidence": evidence,
                "coverage": cov,
                "timing": timing,
                "events": events,
                "ladder": str(ladder),
                "chart": str(chart),
                "map": str(amap),
                "combo": str(combo),
            }
        )
        print(f"  call {n:02d} {cause} {cov['klass']} {cov['median_rsrp']}", flush=True)
    _select_ppt(findings)
    (OUT / "findings.json").write_text(json.dumps(findings, indent=2))
    print("wrote", OUT / "findings.json", flush=True)
    return findings


def refresh_views() -> None:
    """Redraw ladders, charts, and combos. Keep the maps already drawn."""
    findings = json.loads((OUT / "findings.json").read_text())
    df = cst._load()
    calls = cst._calls(df)
    samples = _extract(calls)
    for i, call in enumerate(calls):
        row = call["row"]
        start = pd.Timestamp(row["Time"]).to_pydatetime()
        alert = start + timedelta(seconds=float(row["CST (S)"]))
        sample = samples.get(i, pd.DataFrame())
        cov = _coverage(sample, start, alert)
        cause, title, reason, solution, evidence = _texts(call, cov)
        finding = findings[i]
        finding.update(
            {
                "base_cause": call["cause"],
                "cause": cause,
                "title": title,
                "reason": reason,
                "solution": solution,
                "evidence": evidence,
                "coverage": cov,
                "timing": _timing(call),
            }
        )
        folder = OUT / f"call_{i + 1:02d}"
        _ladder(call, cov, title, folder / "ladder.png")
        _chart(sample, start, float(row["CST (S)"]), folder / "rsrp.png")
        compose_chart_map(folder / "rsrp.png", folder / "map.png", folder / "combo.png", height=520)
        print(f"  refreshed {i + 1:02d} {cause} {cov['klass']}", flush=True)
    _select_ppt(findings)
    (OUT / "findings.json").write_text(json.dumps(findings, indent=2))
    print("refreshed views", flush=True)


def rewrite_texts() -> None:
    """Rewrite cause, timing, and ladders. Keep the coverage charts and maps."""
    findings = json.loads((OUT / "findings.json").read_text())
    calls = cst._calls(cst._load())
    if len(findings) != len(calls):
        raise SystemExit("findings and calls differ")
    for i, call in enumerate(calls):
        finding = findings[i]
        cause, title, reason, solution, evidence = _texts(call, finding["coverage"])
        finding.update(
            {
                "base_cause": call["cause"],
                "cause": cause,
                "title": title,
                "reason": reason,
                "solution": solution,
                "evidence": evidence,
                "timing": _timing(call),
            }
        )
        _ladder(call, finding["coverage"], title, OUT / f"call_{i + 1:02d}" / "ladder.png")
        print(f"  rewrote {i + 1:02d} {cause}", flush=True)
    _select_ppt(findings)
    (OUT / "findings.json").write_text(json.dumps(findings, indent=2))
    print("rewrote texts", flush=True)


def redraw_maps() -> None:
    """Redraw CST maps and chart-map combos. Keep the written findings."""
    findings = json.loads((OUT / "findings.json").read_text())
    calls = cst._calls(cst._load())
    if len(findings) != len(calls):
        raise SystemExit("findings and calls differ")
    samples = _extract(calls)
    for i, call in enumerate(calls):
        folder = OUT / f"call_{i + 1:02d}"
        folder.mkdir(parents=True, exist_ok=True)
        _map(call, samples.get(i, pd.DataFrame()), folder / "map.png")
        compose_chart_map(folder / "rsrp.png", folder / "map.png", folder / "combo.png", height=520)
        print(f"  redrew map {i + 1:02d}", flush=True)
    print("redrew maps", flush=True)


def redraw_ladders() -> None:
    findings = json.loads((OUT / "findings.json").read_text())
    calls = cst._calls(cst._load())
    for i, call in enumerate(calls):
        finding = findings[i]
        _ladder(call, finding["coverage"], finding["title"], OUT / f"call_{i + 1:02d}" / "ladder.png")
    print("redrew ladders", flush=True)


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "refresh":
        refresh_views()
    elif len(sys.argv) > 1 and sys.argv[1] == "ladders":
        redraw_ladders()
    elif len(sys.argv) > 1 and sys.argv[1] == "rewrite":
        rewrite_texts()
    elif len(sys.argv) > 1 and sys.argv[1] == "maps":
        redraw_maps()
    elif len(sys.argv) > 1 and sys.argv[1] == "select":
        findings = json.loads((OUT / "findings.json").read_text())
        _select_ppt(findings)
        (OUT / "findings.json").write_text(json.dumps(findings, indent=2))
        print("updated PPT selection", flush=True)
    else:
        build()
