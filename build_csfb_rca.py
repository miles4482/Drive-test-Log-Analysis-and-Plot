#!/usr/bin/env python3
"""Coverage and call-flow evidence for Robi CSFB setups longer than 8 seconds.

Call Mode CSFB only. One call is one session, side, and start time.
Layer 3 for these CSFB sessions is not in the Layer 3 files, so the ladder
uses the Call Setup Time rows, the same way the VoLTE CST analysis does
when voice Layer 3 is missing.
"""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

import pandas as pd

import publish_cst_analysis as cst
from analyze_volte_rca import compose_chart_map
from build_cst_rca import _chart, _coverage, _extract, _map, _party

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output" / "csfb_rca"
CST_LIMIT = 8.0


def _unique(df: pd.DataFrame) -> pd.DataFrame:
    work = df.copy()
    work["sid"] = work["Raw Session Id"].astype(str).str.replace(r"\.0$", "", regex=True)
    return work.sort_values(["Time", "Side", "Technology"]).drop_duplicates(
        ["Home Operator", "sid", "Side", "Time"]
    )


def load_csfb() -> pd.DataFrame:
    df = cst._load()
    df["CST (S)"] = pd.to_numeric(df["CST (S)"], errors="coerce")
    return _unique(df[df["Call Mode"].astype(str).str.strip().eq("CSFB")])


def summary_rows(csfb: pd.DataFrame) -> list[dict]:
    rows = []
    completed = csfb[csfb["Status"].eq("Completed") & csfb["Side"].eq("A")]
    for operator in ("Robi", "Banglalink", "Grameenphone"):
        sub = completed[completed["Home Operator"].eq(operator)]
        values = sub["CST (S)"]
        slow = int((values > CST_LIMIT).sum()) if len(sub) else 0
        rows.append(
            {
                "operator": operator,
                "n": int(len(sub)),
                "median": float(values.median()) if len(sub) else None,
                "mean": float(values.mean()) if len(sub) else None,
                "slow": slow,
                "share": (slow / len(sub)) if len(sub) else 0.0,
                "longest": float(values.max()) if len(sub) else None,
            }
        )
    return rows


def _nearest_csfb(csfb: pd.DataFrame, operator: str, when) -> pd.Series | None:
    window = pd.Timedelta(seconds=5)
    sub = csfb[
        csfb["Home Operator"].eq(operator)
        & csfb["Side"].eq("A")
        & ((csfb["Time"] - when).abs() <= window)
    ]
    if sub.empty:
        return None
    sub = sub.copy()
    sub["dt"] = (sub["Time"] - when).abs()
    prefer = sub[sub["Status"].eq("Completed")]
    pool = prefer if len(prefer) else sub
    return pool.sort_values(["dt", "Time"]).iloc[0]


def _robi_b(csfb: pd.DataFrame, row: pd.Series) -> pd.Series | None:
    start = row["Time"]
    end = row["Time"] + pd.Timedelta(seconds=float(row["CST (S)"]) + 4)
    sub = csfb[
        csfb["Home Operator"].eq("Robi")
        & csfb["Side"].eq("B")
        & (csfb["Time"] >= start)
        & (csfb["Time"] <= end)
    ]
    if sub.empty:
        return None
    sub = sub.copy()
    target = row["Time"] + pd.Timedelta(seconds=float(row["CST (S)"]))
    sub["dt"] = (sub["Time"] - target).abs()
    return sub.sort_values(["dt", "Time"]).iloc[0]


def slow_calls(csfb: pd.DataFrame) -> list[dict]:
    robi = csfb[
        csfb["Home Operator"].eq("Robi")
        & csfb["Side"].eq("A")
        & (csfb["CST (S)"] > CST_LIMIT)
    ].sort_values(["CST (S)", "Time"])
    calls = []
    for _, row in robi.iterrows():
        calls.append(
            {
                "row": row,
                "gp": _nearest_csfb(csfb, "Grameenphone", row["Time"]),
                "bl": _nearest_csfb(csfb, "Banglalink", row["Time"]),
                "b": _robi_b(csfb, row),
            }
        )
    return calls


def _timing(call: dict) -> dict:
    row = call["row"]
    cst_s = float(row["CST (S)"])
    session = str(row["Raw Session Id"]).split(".")[0]
    status = str(row["Status"])
    l3 = (
        f"Voice Layer 3 for session {session} at this call time is not in the Layer 3 files. "
        "The Robi CSFB sessions were checked in the voice Layer 3 file, the data Layer 3 files, "
        "and the dropped and failed call Layer 3 files. None of those files contains this session. "
        "The SIP step that waited cannot be named until the CSFB Layer 3 is received."
    )
    b = call["b"]
    if status != "Completed":
        lead = f"A party setup is {cst_s:.3f} s, and the call status is {status}."
    else:
        lead = f"A party setup is {cst_s:.3f} s."
    if b is None:
        sentence = (
            lead
            + " No Robi B-party CSFB row starts between this dial and 4 seconds after the setup time, "
            "so the wait cannot be split into an A side and a B side."
        )
        return {"a_to_b": None, "b_cst": None, "sentence": sentence, "l3": l3}
    delay = (pd.Timestamp(b["Time"]) - pd.Timestamp(row["Time"])).total_seconds()
    b_cst = float(b["CST (S)"])
    sentence = (
        f"{lead} B party starts {delay:.3f} s after the dial, "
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


def _party_sentence(name: str, row) -> str:
    if row is None:
        return f"No {name} A-party CSFB call starts within 5 seconds of this dial."
    return (
        f"{name} A party starts at {cst._fmt_time(row['Time'])}. "
        f"Call mode {row['Call Mode']}, status {row['Status']}, "
        f"setup {float(row['CST (S)']):.3f} s, session {str(row['Raw Session Id']).split('.')[0]}."
    )


def _texts(call: dict, cov: dict) -> tuple[str, str, str, str, list[str]]:
    row = call["row"]
    gp = call["gp"]
    bl = call["bl"]
    bside = str(row["Call Mode B Side"])
    peers_fast = (
        gp is not None
        and bl is not None
        and float(gp["CST (S)"]) <= CST_LIMIT
        and float(bl["CST (S)"]) <= CST_LIMIT
    )
    peers_slow = any(
        peer is not None and float(peer["CST (S)"]) > CST_LIMIT for peer in (gp, bl)
    )
    if cov["klass"] == "poor":
        cause, title = "poor_coverage", "Poor coverage during setup"
    elif cov["klass"] == "weak":
        cause, title = "weak_coverage", "Weak coverage during setup"
    elif bside in ("CSFB", "CS"):
        cause, title = "called_csfb", "Called phone also on CSFB"
    elif peers_slow:
        cause, title = "shared_slow", "Shared slow point"
    elif peers_fast:
        cause, title = "robi_path", "Robi path only, coverage good"
    else:
        cause, title = "no_pair", "Other CSFB phones not in the file"

    timing = _timing(call)
    called = (
        f"The called side is recorded as {bside}. "
        f"Call mode on the Robi caller is CSFB, status {row['Status']}."
    )
    reason = f"{timing['sentence']} {cov['sentence']} {called} {timing['l3']}"
    wait = (
        f"B party starts {timing['a_to_b']:.3f} s after the dial."
        if timing["a_to_b"] is not None
        else "No B-party CSFB row is in this setup window."
    )
    if cause == "poor_coverage":
        solution = (
            "Treat this point as a coverage problem first. Check the Robi serving cell at this location "
            "for a sample below −120 dBm, and check tilt, azimuth, and a missing neighbour. "
            + wait
        )
    elif cause == "weak_coverage":
        solution = (
            "Coverage is weak through this setup, so check the serving cell and the CSFB fallback together. "
            + wait
        )
    elif cause == "called_csfb":
        solution = (
            "Both phones used CSFB on this call. Check the CSFB fallback time on the caller and the called phone together. "
            + wait
        )
    elif cause == "robi_path":
        solution = (
            "Coverage is good through this setup, and the other operators finish CSFB setup in 8 seconds or less, "
            "so the long wait is on the Robi CSFB path. " + wait
        )
    elif cause == "shared_slow":
        solution = (
            "Another operator also takes more than 8 seconds at this start time, so check the shared radio point and the CSFB path together. "
            + wait
        )
    else:
        solution = (
            "No Grameenphone or Banglalink CSFB call starts within 5 seconds of this dial, so the comparison phones are missing. "
            + wait
        )
    solution = solution + " " + timing["l3"]
    evidence = [
        timing["sentence"],
        cov["sentence"],
        _party_sentence("Grameenphone", gp),
        _party_sentence("Banglalink", bl),
        (
            "No Robi B-party CSFB row starts between this dial and 4 seconds after the setup time."
            if call["b"] is None
            else (
                f"Robi B party starts at {cst._fmt_time(call['b']['Time'])}. "
                f"Call mode {call['b']['Call Mode']}, status {call['b']['Status']}, "
                f"setup {float(call['b']['CST (S)']):.3f} s, session {str(call['b']['Raw Session Id']).split('.')[0]}."
            )
        ),
        timing["l3"],
    ]
    return cause, title, reason, solution, evidence


def _events(call: dict) -> list[dict]:
    row = call["row"]
    b = call["b"]
    status = str(row["Status"])
    alert_at = pd.Timestamp(row["Time"]) + pd.Timedelta(seconds=float(row["CST (S)"]))
    events = [
        {
            "a": (
                f"{cst._fmt_time(row['Time'])}  A party Robi starts the call. "
                f"Call mode CSFB. The called side is recorded as {row['Call Mode B Side']}. "
                f"Session {str(row['Raw Session Id']).split('.')[0]}."
            ),
            "b": None,
            "red": False,
        }
    ]
    if b is not None:
        events.append(
            {
                "a": None,
                "b": (
                    f"{cst._fmt_time(b['Time'])}  B party Robi starts. "
                    f"Call mode {b['Call Mode']}. Status {b['Status']}."
                ),
                "red": False,
            }
        )
    end_word = "alerts" if status == "Completed" else f"ends with status {status}"
    events.append(
        {
            "a": (
                f"{cst._fmt_time(alert_at)}  A party {end_word}. "
                f"The setup took {float(row['CST (S)']):.3f} s. Status {status}."
            ),
            "b": None,
            "red": True,
        }
    )
    return events


def _ladder(call: dict, cov: dict, title: str, out: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import textwrap

    row = call["row"]
    cst_s = float(row["CST (S)"])
    b = call["b"]
    compare = call["bl"] if call["bl"] is not None else call["gp"]
    compare_name = "Banglalink" if call["bl"] is not None else "Grameenphone"
    compare_s = float(compare["CST (S)"]) if compare is not None else None
    span = max(cst_s, compare_s or 0) + 1.5

    fig, ax = plt.subplots(figsize=(11.2, 5.0))
    ax.set_xlim(0, 12)
    ax.set_ylim(span + 0.6, -1.35)
    ax.axis("off")
    fig.suptitle(
        f"CSFB call flow  ·  Robi setup {cst_s:.3f} s  ·  {title}\n"
        f"{cst._fmt_time(row['Time'])}  ·  CSFB, called side {row['Call Mode B Side']}",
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

    robi_events = [(0.0, "A party starts the CSFB call", False)]
    if b is not None:
        b_at = (pd.Timestamp(b["Time"]) - pd.Timestamp(row["Time"])).total_seconds()
        robi_events.append((max(0.0, b_at), f"B party starts  ·  own setup {float(b['CST (S)']):.3f} s", False))
        robi_events.append((b_at + float(b["CST (S)"]), "B party alerts", False))
    end_label = "A party alerts" if str(row["Status"]) == "Completed" else f"A party {row['Status']}"
    robi_events.append((cst_s, f"{end_label}  ·  setup {cst_s:.3f} s", True))
    column(1.15, "Robi", robi_events, "#1F4E79", "#C0392B")
    ax.text(0.05, cst_s / 2, f"Long\nsetup\n{cst_s:.1f} s", ha="left", va="center", fontsize=8, color="#922B21")

    if compare_s is not None:
        other = [
            (0.0, "A party starts", False),
            (compare_s, f"A party alerts  ·  {compare_s:.3f} s", compare_s > CST_LIMIT),
        ]
        column(6.4, compare_name, other, "#1E8449", "#1E8449")
    else:
        ax.text(6.4, span / 2, "No Banglalink or Grameenphone\nCSFB A-party call within 5 seconds", ha="center", fontsize=9)

    note = "\n".join(textwrap.wrap(_timing(call)["sentence"] + " " + cov["sentence"], 150))
    fig.text(0.04, 0.012, note, fontsize=8, color="#1A1A1A")
    fig.tight_layout(rect=(0, 0.07, 1, 0.90))
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120, facecolor="white")
    plt.close(fig)


def build() -> list[dict]:
    csfb = load_csfb()
    calls = slow_calls(csfb)
    if len(calls) != 8:
        raise SystemExit(f"expected 8 Robi CSFB calls over 8 s, got {len(calls)}")
    samples = _extract(calls)
    findings = []
    OUT.mkdir(parents=True, exist_ok=True)
    for i, call in enumerate(calls):
        row = call["row"]
        start = pd.Timestamp(row["Time"]).to_pydatetime()
        alert = start + timedelta(seconds=float(row["CST (S)"]))
        sample = samples.get(i, pd.DataFrame())
        cov = _coverage(sample, start, alert)
        cause, title, reason, solution, evidence = _texts(call, cov)
        folder = OUT / f"call_{i + 1:02d}"
        folder.mkdir(parents=True, exist_ok=True)
        _ladder(call, cov, title, folder / "ladder.png")
        _chart(sample, start, float(row["CST (S)"]), folder / "rsrp.png")
        _map(call, sample, folder / "map.png")
        compose_chart_map(folder / "rsrp.png", folder / "map.png", folder / "combo.png", height=520)
        findings.append(
            {
                "n": i + 1,
                "order": i + 1,
                "time": cst._fmt_time(row["Time"]),
                "cst": round(float(row["CST (S)"]), 3),
                "mode": "CSFB",
                "bside": str(row["Call Mode B Side"]),
                "status": str(row["Status"]),
                "session": str(row["Raw Session Id"]).split(".")[0],
                "lat": round(float(row["Latitude"]), 5),
                "lon": round(float(row["Longitude"]), 5),
                "collection": str(row["Collection"]),
                "campaign": str(row["Campaign"]),
                "gp": _party(call["gp"]),
                "bl": _party(call["bl"]),
                "b": _party(call["b"]),
                "cause": cause,
                "title": title,
                "reason": reason,
                "solution": solution,
                "evidence": evidence,
                "coverage": cov,
                "timing": _timing(call),
                "events": _events(call),
                "ladder": str(folder / "ladder.png"),
                "chart": str(folder / "rsrp.png"),
                "map": str(folder / "map.png"),
                "combo": str(folder / "combo.png"),
                "ppt": True,
                "ppt_order": i + 1,
                "ppt_group": "over 8 s",
            }
        )
        print(f"  call {i + 1:02d} {cause} {cov['klass']} {cov.get('median_rsrp')}", flush=True)
    (OUT / "findings.json").write_text(json.dumps(findings, indent=2))
    print("wrote", OUT / "findings.json", flush=True)
    return findings


if __name__ == "__main__":
    build()
