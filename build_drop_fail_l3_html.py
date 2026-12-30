#!/usr/bin/env python3
"""Interactive HTML report for every Bogura call drop and call failure.

Each call shows A party on the left and B party on the right on one shared
time axis. Every Layer 3 message is a compact row; buttons on the row open a
side window with the serving cell, neighbour list, UE Tx power, causes, and
the full decoded message.
"""
from __future__ import annotations

import base64
import html
import io
import json
import math
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import pyxlsb

ROOT = Path(__file__).resolve().parent
FINDINGS = ROOT / "output" / "volte_rca_findings.json"
L3_DIRS = {
    "Dropped": ROOT / "data" / "volte_rca" / "l3_dropped" / "dropped calls_layer3",
    "Failed": ROOT / "data" / "volte_rca" / "l3_failed" / "failed calls_layer3",
}
DUMP = ROOT / "System DUMP.xlsb"
TEMPLATE = ROOT / "drop_fail_l3_html_template.html"
VERSION = "2.66"
OUT = ROOT / "output" / f"Bogura_Drop_Fail_L3_Interactive_v{VERSION}.html"
APP = ROOT / "l3-explorer" / "index.html"

NEIGHBOUR_RADIUS_KM = 25.0


# ---------------------------------------------------------------- helpers

def clock_ms(clock: str) -> int:
    hh, mm, rest = clock.split(":")
    return int(round((int(hh) * 3600 + int(mm) * 60 + float(rest)) * 1000))


def ms_clock(ms: int) -> str:
    sec, milli = divmod(int(ms), 1000)
    return f"{sec // 3600:02d}:{(sec // 60) % 60:02d}:{sec % 60:02d}.{milli:03d}"


def _fact(msg: dict, name: str):
    for key, val in msg.get("f") or []:
        if key == name:
            return val
    return None


def reest_rca(msgs: list[dict]) -> list[str]:
    """One call re-establishment RCA, built only from Layer 3 messages."""
    lines = []
    outcome = {}
    for side in "AB":
        sm = [m for m in msgs if m["s"] == side]
        gsm = next((m for m in sm if m["n"] == "CM Re-Establishment Request"), None)
        lte = next((m for m in sm if m["n"] == "RRCConnectionReestablishmentRequest"), None)
        who = f"{side} party"
        if gsm:
            after = [m for m in sm if m["t"] >= gsm["t"]]
            assign = next((m for m in after if m["n"] == "Immediate Assignment" and "re-establishment" in " ".join(m.get("sum") or [])), None)
            reject = next((m for m in after if m["n"] == "CM Service Reject"), None)
            accept = next((m for m in after if m["n"] == "CM Service Accept"), None)
            release = next((m for m in after if m["n"] == "Channel Release"), None)
            lac = _fact(gsm, "Previous LAC")
            text = f"{who}: GSM call re-establishment started at {ms_clock(gsm['t'])} with CM Re-Establishment Request."
            if lac:
                text += f" The request carried previous LAC {lac}."
            if assign:
                text += f" The network sent Immediate Assignment for call re-establishment at {ms_clock(assign['t'])}."
            else:
                text += " No Immediate Assignment for call re-establishment followed."
            if reject:
                reject_cause = (reject.get("cause") or "").replace("CM service reject: ", "")
                text += f" The network then sent CM Service Reject at {ms_clock(reject['t'])}"
                text += f", cause {reject_cause}." if reject_cause else "."
                text += " Call re-establishment failed, and the call was not restored."
                outcome[side] = "failed"
            elif accept:
                text += f" CM Service Accept followed at {ms_clock(accept['t'])}, so call re-establishment succeeded."
                outcome[side] = "success"
            elif release:
                text += (
                    f" No CM Service Accept is present. The network sent Channel Release at {ms_clock(release['t'])}"
                    f"{', ' + release['cause'] if release.get('cause') else ''}."
                    " Call re-establishment did not restore the call."
                )
                outcome[side] = "failed"
            else:
                text += " The log does not show the call being restored after the re-establishment request."
                outcome[side] = "failed"
            lines.append(text)
            continue
        if lte:
            after = [m for m in sm if m["t"] >= lte["t"]]
            reject = next((m for m in after if m["n"] == "RRCConnectionReestablishmentReject"), None)
            complete = next((m for m in after if m["n"] == "RRCConnectionReestablishmentComplete"), None)
            accept = next((m for m in after if m["n"] == "RRCConnectionReestablishment"), None)
            cause = (lte.get("cause") or "cause not decoded").replace("RRC re-establishment request, ", "")
            text = f"{who}: LTE re-establishment started at {ms_clock(lte['t'])} with RRCConnectionReestablishmentRequest, {cause}."
            if reject:
                text += f" The network sent RRCConnectionReestablishmentReject at {ms_clock(reject['t'])}. LTE re-establishment failed."
                bye = next((m for m in after if m["n"] == "SIP BYE"), None)
                if bye:
                    text += f" {side} party then sent SIP BYE at {ms_clock(bye['t'])}."
                outcome[side] = "failed"
            elif complete:
                text += (
                    f" The network accepted re-establishment at {ms_clock(accept['t'])}."
                    if accept else ""
                )
                text += f" {side} party sent RRCConnectionReestablishmentComplete at {ms_clock(complete['t'])}. LTE re-establishment restored the radio link."
                rlf = next((m for m in after if m["n"] == "UEInformationResponse (RLF report)"), None)
                if rlf and rlf.get("cause"):
                    text += f" The RLF report says {rlf['cause'].replace('Radio link failure report: ', '')}."
                outcome[side] = "success"
            else:
                text += " The network did not complete LTE re-establishment."
                outcome[side] = "failed"
            lines.append(text)
            continue
        # Not started: explain how the call ended, from the call-clear message.
        end = None
        for name in ("Disconnect", "SIP BYE", "SIP CANCEL", "Channel Release", "RRCConnectionRelease"):
            end = next((m for m in sm if m["n"] == name), None)
            if end:
                break
        established = any(m["n"] in ("SIP 200 OK (INVITE)", "Connect", "Alerting", "Handover Complete") for m in sm)
        text = f"{who}: call re-establishment did not start. No CM Re-Establishment Request and no RRCConnectionReestablishmentRequest are present."
        if not established:
            text += " This leg never reached an established call, so there was no active call for re-establishment to restore."
        if end:
            text += f" The leg ended with {end['n']} at {ms_clock(end['t'])}"
            text += f", {end['cause']}." if end.get("cause") else "."
            if end["n"] in ("Disconnect", "SIP BYE", "SIP CANCEL", "Channel Release"):
                text += " The call was cleared by call control or session signalling, and the phone did not start radio-link re-establishment."
        lines.append(text)
        outcome[side] = "not started"
    # If one party had already cleared the call, say so before the other party asked to re-establish.
    for side, other in (("A", "B"), ("B", "A")):
        req = next((m for m in msgs if m["s"] == side and m["n"] in ("CM Re-Establishment Request", "RRCConnectionReestablishmentRequest")), None)
        if not req:
            continue
        cleared = next((m for m in msgs if m["s"] == other and m["n"] in ("SIP BYE", "Disconnect") and m["t"] < req["t"]), None)
        if cleared:
            lines.append(
                f"{other} party had already cleared the call with {cleared['n']} at {ms_clock(cleared['t'])}, "
                f"before {side} party sent the re-establishment request at {ms_clock(req['t'])}."
            )
    if outcome.get("A") == "success" and outcome.get("B") == "failed":
        lines.append("A party re-establishment succeeded and B party re-establishment did not succeed.")
    elif outcome.get("B") == "success" and outcome.get("A") == "failed":
        lines.append("B party re-establishment succeeded and A party re-establishment did not succeed. The call still failed because the A party radio link was not restored.")
    elif outcome.get("A") == "not started" and outcome.get("B") == "not started":
        lines.append("Neither party started call re-establishment before the drop or call failure.")
    elif outcome.get("A") == "failed" and outcome.get("B") == "not started":
        lines.append("A party re-establishment did not succeed, and B party did not start call re-establishment.")
    elif outcome.get("B") == "failed" and outcome.get("A") == "not started":
        lines.append("B party started call re-establishment and it did not succeed. A party did not start call re-establishment.")
    return lines


def rsrp(raw) -> int:
    return int(raw) - 140


def rsrq(raw) -> float:
    return (int(raw) - 40) / 2.0


def rxlev(idx: int) -> int:
    """Lower edge of the GSM RXLEV bin, in dBm."""
    return -111 + int(idx) if idx > 0 else -111


def enum(value: str | None) -> str:
    if value is None:
        return ""
    return re.sub(r"\s*\(\d+\)$", "", value).strip()


def code_of(value: str | None) -> int | None:
    if value is None:
        return None
    m = re.search(r"\((\d+)\)\s*$", value)
    if m:
        return int(m.group(1))
    m = re.match(r"-?\d+$", value.strip())
    return int(m.group(0)) if m else None


def km(lat1, lon1, lat2, lon2) -> float:
    return math.hypot((lat1 - lat2) * 111.32, (lon1 - lon2) * 111.32 * math.cos(math.radians(lat1)))


def band_of(earfcn: int | None) -> str:
    if earfcn is None:
        return ""
    if 0 <= earfcn <= 599:
        return "L2100"
    if 1200 <= earfcn <= 1949:
        return "L1800"
    if 3450 <= earfcn <= 3799:
        return "L900"
    if 39650 <= earfcn <= 41589:
        return "L2600"
    return ""


def gsm_band(arfcn: int | None) -> str:
    if arfcn is None:
        return ""
    if 512 <= arfcn <= 885:
        return "GSM1800"
    if 0 <= arfcn <= 124 or 975 <= arfcn <= 1023:
        return "GSM900"
    return "GSM"


def gsm_power_dbm(level: int, arfcn: int | None) -> int | None:
    """3GPP TS 45.005 power control level to nominal output power."""
    band = gsm_band(arfcn)
    if band == "GSM900":
        if level <= 2:
            return 39
        if level >= 19:
            return 5
        return 43 - 2 * level
    if band == "GSM1800":
        if level <= 15:
            return 30 - 2 * level
        if level <= 28:
            return 0
        return {29: 36, 30: 34, 31: 32}.get(level)
    return None


def colour_code(hex_value: str | None) -> int | None:
    if not hex_value:
        return None
    try:
        return int(hex_value, 16) >> 5
    except ValueError:
        return None


# ---------------------------------------------------------------- decoded tree

class Node:
    __slots__ = ("key", "val", "kids", "depth")

    def __init__(self, key: str, val: str | None, depth: int):
        self.key = key
        self.val = val
        self.kids: list[Node] = []
        self.depth = depth

    def walk(self):
        for kid in self.kids:
            yield kid
            yield from kid.walk()

    def find(self, key: str) -> "Node | None":
        for n in self.walk():
            if n.key == key:
                return n
        return None

    def find_all(self, key: str) -> list["Node"]:
        return [n for n in self.walk() if n.key == key]

    def get(self, key: str) -> str | None:
        for n in self.walk():
            if n.key == key and n.val is not None:
                return n.val
        return None

    def int(self, key: str) -> int | None:
        v = self.get(key)
        if v is None:
            return None
        m = re.match(r"-?\d+", v)
        return int(m.group(0)) if m else None

    def has(self, key: str) -> bool:
        return self.find(key) is not None

    def items(self, key: str) -> list["Node"]:
        """List entries written as [i] key."""
        holder = self.find(key)
        if holder is None:
            return []
        return [k for k in holder.kids if k.key.startswith("[")]

    def indexed(self, prefix: str) -> list[str]:
        pat = re.compile(rf"{re.escape(prefix)} \[\d+\]$")
        return [n.val for n in self.walk() if n.val is not None and pat.match(n.key)]


def parse_tree(lines: list[str]) -> Node:
    root = Node("root", None, -1)
    stack = [root]
    for raw in lines:
        if not raw.strip():
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        depth = indent // 2
        body = raw.strip()
        if "\t:\t" in body:
            k, v = body.split("\t:\t", 1)
        elif body.endswith("\t:"):
            k, v = body[:-2], ""
        else:
            k, v = body, None
        k = k.replace("\t", " ").strip()
        if v is not None:
            v = v.replace("\t", " ").strip()
        node = Node(k, v, depth)
        while stack[-1].depth >= depth:
            stack.pop()
        stack[-1].kids.append(node)
        stack.append(node)
    return root


@dataclass
class Msg:
    clock: str
    ms: int
    dir: str
    layer: str
    name: str
    tech: str
    side: str
    lines: list[str]
    tree: Node | None = None
    sip: list[str] = field(default_factory=list)


HEADER = re.compile(r"(?m)^(?=\d{2}:\d{2}:\d{2}\.\d+\s+[UD]\s+)")


def read_l3(path: Path, side: str) -> list[Msg]:
    text = path.read_text(errors="ignore")
    out: list[Msg] = []
    for block in HEADER.split(text):
        if not re.match(r"\d{2}:", block):
            continue
        lines = block.splitlines()
        parts = [p.strip() for p in re.split(r"\s{2,}|\t", lines[0].strip()) if p.strip()]
        if len(parts) == 8:
            clock, direction, layer, name, tech = parts[:5]
        elif len(parts) == 7:
            clock, direction, layer, tech = parts[:4]
            name = ""
        else:
            raise ValueError(f"Unexpected L3 header in {path.name}: {lines[0]}")
        body: list[str] = []
        inside = False
        for ln in lines[1:]:
            s = ln.strip()
            if s == "Decoded" and not inside:
                inside = True
                continue
            if s == "Encoded" and ln.startswith("    Encoded"):
                break
            if inside:
                body.append(ln)
        msg = Msg(clock, clock_ms(clock), direction, layer, name, tech, side, body)
        if layer == "SIP":
            msg.sip = [html.unescape(ln.strip()) for ln in body if ln.strip()]
        else:
            msg.tree = parse_tree(body)
            if not msg.name:
                msg.name = enum(msg.tree.get("Control Message Contents")) or f"{layer} message"
        out.append(msg)
    out.sort(key=lambda m: m.ms)
    return out


# ---------------------------------------------------------------- redaction

SECRET_KEYS = re.compile(
    r"(Identity digits|TMSI|IMSI|IMEI|RAND DATA|AUTN DATA|SRES DATA|^RES$|MAC value DATA|"
    r"authentication code DATA|DedicatedInfoNAS DATA|nas message \(ciphered\)|targetRAT_MessageContainer DATA|"
    r"CONTAINER_DATA DATA|shortMAC_I DATA|randomValue DATA|Nonce value DATA|nas_SecurityParamFromEUTRA DATA|"
    r"TLLI|ueCapabilityRAT_Container DATA|ue_CapabilityRAT_Container DATA|^Number$|IPv4 [Aa]ddress|^Address$)",
    re.I,
)


def redact_value(key: str, val: str) -> str:
    if SECRET_KEYS.search(key) and not key.endswith("Length") and "type" not in key.lower():
        return "[masked]"
    if key.endswith(" DATA") and len(val) > 64:
        return f"[{len(val) // 2} bytes of raw data]"
    if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", val) and "mask" not in key.lower():
        return "[masked IP]"
    return val


def decoded_text(msg: Msg) -> str:
    if msg.layer == "SIP":
        return "\n".join(redact_sip(ln) for ln in msg.sip)
    out = []
    base = None
    for n in msg.tree.walk():
        if base is None:
            base = n.depth
        pad = "  " * max(0, n.depth - base)
        if n.val is None:
            out.append(pad + n.key)
        else:
            out.append(f"{pad}{n.key}: {redact_value(n.key, n.val)}")
    return "\n".join(out)


CALL_IDS: dict[str, str] = {}


def redact_sip(line: str) -> str:
    head = line.split(":", 1)[0]
    if head in ("Authorization", "WWW-Authenticate", "Proxy-Authorization", "Proxy-Authenticate"):
        return f"{head}: [masked]"
    if head.startswith("Security-"):
        return f"{head}: ipsec-3gpp [masked]"
    if head == "Call-ID":
        cid = line.split(":", 1)[1].strip()
        alias = CALL_IDS.setdefault(cid, f"dialog-{len(CALL_IDS) + 1}")
        return f"Call-ID: {alias}"
    s = re.sub(r"urn:gsma:imei:[0-9\-]+", "urn:gsma:imei:[masked]", line)
    s = re.sub(r"\+?\s?8801\d{9}", " [phone]", s)
    s = re.sub(r"(?<!\d)4700\d{11}(?!\d)", "[imsi]", s)
    s = re.sub(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", "[ip]", s)
    s = re.sub(r"(branch|tag|Hpt|X-HwB2bUaCookie|Dpt|ca)=[^;>,\s]+", r"\1=[masked]", s)
    s = re.sub(r"^(o=\S+) \d+ \d+", r"\1 [id] [id]", s)
    return s


# ---------------------------------------------------------------- dump

@dataclass
class Cell:
    eci: int
    name: str
    site: str
    sector: str
    pci: int
    earfcn: int
    lat: float | None
    lon: float | None
    azimuth: float | None
    height: float | None
    etilt: float | None
    mtilt: float | None
    bw: float | None
    rs: float | None
    tac: int | None

    def public(self) -> dict:
        return {
            "eci": self.eci, "name": self.name, "site": self.site, "sector": self.sector,
            "pci": self.pci, "earfcn": self.earfcn, "band": band_of(self.earfcn),
            "az": self.azimuth, "h": self.height, "et": self.etilt, "mt": self.mtilt,
            "bw": None if self.bw is None else round(self.bw / 1000, 1),
            "rs": None if self.rs is None else round(self.rs, 1), "tac": self.tac,
        }


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def load_dump() -> tuple[dict[int, Cell], dict[tuple[int, int], list[Cell]]]:
    by_eci: dict[int, Cell] = {}
    by_pci: dict[tuple[int, int], list[Cell]] = {}
    with pyxlsb.open_workbook(str(DUMP)) as wb:
        with wb.get_sheet("4G") as sh:
            rows = sh.rows()
            header = [c.v for c in next(rows)]
            ix = {h: i for i, h in enumerate(header)}
            for row in rows:
                v = [c.v for c in row]
                try:
                    enb, cid = int(v[ix["eNBId"]]), int(v[ix["cellId"]])
                    pci, ear = int(v[ix["PCI"]]), int(v[ix["EARFCN"]])
                except (TypeError, ValueError):
                    continue
                tac = num(v[ix["TAC"]])
                cell = Cell(
                    enb * 256 + cid, str(v[ix["EUtranCellId"]] or ""), str(v[ix["Site"]] or ""),
                    str(v[ix["Sector"]] or ""), pci, ear, num(v[ix["Lat"]]), num(v[ix["Lon"]]),
                    num(v[ix["Azimuth"]]), num(v[ix["Height"]]), num(v[ix["E_tilt"]]), num(v[ix["M_tilt"]]),
                    num(v[ix["dlChannelBandwidth"]]), num(v[ix["RS Power(dBm)"]]),
                    None if tac is None else int(tac),
                )
                by_eci[cell.eci] = cell
                by_pci.setdefault((pci, ear), []).append(cell)
    return by_eci, by_pci


class Locator:
    def __init__(self, by_eci, by_pci, lat, lon):
        self.by_eci, self.by_pci, self.lat, self.lon = by_eci, by_pci, lat, lon
        self.cache: dict[tuple[int, int], tuple[Cell | None, float | None, int]] = {}
        self.used: dict[int, dict] = {}

    def cell(self, eci: int | None) -> Cell | None:
        if eci is None:
            return None
        c = self.by_eci.get(eci)
        if c and eci not in self.used:
            info = c.public()
            if c.lat is not None and c.lon is not None:
                info["km"] = round(km(self.lat, self.lon, c.lat, c.lon), 2)
            self.used[eci] = info
        return c

    def nearest(self, pci: int, earfcn: int | None) -> tuple[Cell | None, float | None, int]:
        if earfcn is None:
            return None, None, 0
        key = (pci, earfcn)
        if key in self.cache:
            return self.cache[key]
        hits = []
        for c in self.by_pci.get(key, []):
            if c.lat is None or c.lon is None:
                continue
            d = km(self.lat, self.lon, c.lat, c.lon)
            if d <= NEIGHBOUR_RADIUS_KM:
                hits.append((d, c))
        hits.sort(key=lambda x: x[0])
        res = (hits[0][1], hits[0][0], len(hits)) if hits else (None, None, 0)
        if res[0]:
            self.cell(res[0].eci)
        self.cache[key] = res
        return res

    def guess_earfcn(self, pcis: list[int], candidates: list[int]) -> int | None:
        """Pick the carrier on which every reported PCI exists nearby."""
        scores = []
        for ear in candidates:
            found = [self.nearest(p, ear) for p in pcis]
            ok = [f for f in found if f[0] is not None]
            if len(ok) == len(pcis) and pcis:
                scores.append((sum(f[1] for f in ok) / len(ok), ear))
        if not scores:
            return None
        scores.sort()
        if len(scores) > 1 and scores[1][0] < scores[0][0] * 1.5:
            return None
        return scores[0][1]


# ---------------------------------------------------------------- measurement config

EVENT_MEANING = {
    "A1": "Serving cell becomes better than the threshold",
    "A2": "Serving cell becomes worse than the threshold",
    "A3": "Neighbour becomes better than the serving cell by the offset",
    "A4": "Neighbour becomes better than the threshold",
    "A5": "Serving cell becomes worse than threshold 1 and neighbour becomes better than threshold 2",
    "A6": "Neighbour becomes better than the SCell by the offset",
    "B1": "Inter-RAT neighbour becomes better than the threshold",
    "B2": "Serving cell becomes worse than threshold 1 and inter-RAT neighbour becomes better than threshold 2",
}


def threshold(node: Node | None) -> str:
    if node is None:
        return ""
    v = node.int("threshold_RSRP")
    if v is not None:
        return f"RSRP {rsrp(v)} dBm"
    v = node.int("threshold_RSRQ")
    if v is not None:
        return f"RSRQ {rsrq(v):.1f} dB"
    v = node.int("b2_Threshold2GERAN")
    if v is None:
        v = node.int("b1_ThresholdGERAN")
    if v is not None:
        return f"GSM RxLev {rxlev(v)} dBm"
    return ""


def report_config(el: Node) -> dict:
    ev = enum(el.get("eventId"))
    if ev:
        name = re.sub(r"_r\d+$", "", ev.replace("event", ""))
        params = []
        if name in ("A1", "A2", "A4"):
            params.append(f"threshold {threshold(el.find(name.lower() + '_Threshold'))}")
        elif name == "A3":
            params.append(f"offset {el.int('a3_Offset') / 2:g} dB")
        elif name == "A5":
            params.append(f"serving {threshold(el.find('a5_Threshold1'))}")
            params.append(f"neighbour {threshold(el.find('a5_Threshold2'))}")
        elif name == "A6":
            params.append(f"offset {el.int('a6_Offset_r10') / 2:g} dB")
        elif name == "B1":
            params.append(f"threshold {threshold(el.find('b1_Threshold'))}")
        elif name == "B2":
            params.append(f"serving {threshold(el.find('b2_Threshold1'))}")
            params.append(f"inter-RAT {threshold(el.find('b2_Threshold2'))}")
        hyst = el.int("hysteresis")
        if hyst is not None:
            params.append(f"hysteresis {hyst / 2:g} dB")
        ttt = enum(el.get("timeToTrigger"))
        if ttt:
            params.append(f"time to trigger {ttt.replace('ms', '')} ms")
        meaning = EVENT_MEANING.get(name, name)
    else:
        name = "Periodic"
        purpose = enum(el.get("purpose"))
        params = [{"reportStrongestCells": "report strongest cells", "reportCGI": "report CGI"}.get(purpose, purpose)]
        meaning = "Periodic measurement report"
    interval = enum(el.get("reportInterval"))
    if interval:
        params.append(f"interval {interval.replace('ms', '')} ms")
    amount = enum(el.get("reportAmount"))
    if amount:
        params.append(f"amount {amount.lstrip('r')}")
    return {"ev": name, "meaning": meaning, "params": ", ".join(p for p in params if p)}


def geran_freqs(node: Node) -> list[int]:
    start = node.int("startingARFCN")
    out = [start] if start is not None else []
    out += [int(v) for v in node.indexed("ARFCN_ValueGERAN")]
    return out


def ba_list(tree: Node) -> list[int]:
    out = []
    orig = tree.int("Original ARFCN")
    if orig is not None:
        out.append(orig)
    out += [int(v) for v in tree.indexed("Channel")]
    for n in tree.walk():
        m = re.fullmatch(r"ARFCN (\d+)", n.key)
        if m and n.val == "available":
            out.append(int(m.group(1)))
    if tree.get("Frequency 0 indicator") and "is a member" in tree.get("Frequency 0 indicator"):
        out.append(0)
    return sorted(set(out))


# ---------------------------------------------------------------- classification

NOISE = {
    "PCCH-Paging", "Paging Request Type 1", "Paging Request Type 2", "Paging Request Type 3",
    "DCCH-RRCConnectionReconfigurationComplete", "DCCH-ULInformationTransfer", "DCCH-DLInformationTransfer",
    "DCCH-SecurityModeCommand", "DCCH-SecurityModeComplete", "DCCH-UECapabilityEnquiry",
    "DCCH-UECapabilityInformation", "Identity Request", "Identity Response", "Authentication Request",
    "Authentication Response", "TMSI Reallocation Command", "TMSI Reallocation Complete", "Classmark Change",
    "Ciphering Mode Command", "Ciphering Mode Complete", "EMM-Tracking area update complete",
    "ESM-Activate dedicated EPS bearer context accept", "ESM-Modify EPS bearer context accept",
    "ESM-Deactivate EPS bearer context accept", "ESM-Activate default EPS bearer context accept",
    "EMM-EMM information", "GMM information", "Routing area update complete",
    "Authentication and ciphering req", "Authentication and ciphering resp",
    "System Information Type 1", "System Information Type 4", "System Information Type 13",
    "System Information Type 2quater", "Measurement Information",
    "IMS SIP PRACK: Request", "IMS SIP PRACK: OK", "IMS SIP ACK: Request", "IMS SIP NOTIFY: OK",
    "IMS SIP SUBSCRIBE: OK", "IMS SIP UPDATE: OK", "DCCH-UEInformationRequest-r9",
}
REPEATABLE = {
    "System Information Type 2", "System Information Type 2ter", "System Information Type 3",
    "System Information Type 5", "System Information Type 5ter", "System Information Type 6",
    "BCCH:SCH-SystemInformation", "BCCH:SCH-SystemInformationBlockType1",
}


def short_name(msg: Msg) -> str:
    n = msg.name
    if msg.layer == "SIP":
        n = n.replace("IMS SIP ", "SIP ")
        first = msg.sip[0] if msg.sip else ""
        m = re.match(r"SIP/2\.0 (\d{3}) (.+)", first)
        if m:
            method = n.split(" ")[1].rstrip(":")
            return f"SIP {m.group(1)} {m.group(2)} ({method})"
        return n.replace(": Request", "")
    n = re.sub(r"^(DCCH|CCCH|PCCH|BCCH:SCH|EMM|ESM)-", "", n)
    n = re.sub(r" message$", "", n)
    return n


def category(msg: Msg) -> str:
    n = msg.name
    if msg.layer == "SIP":
        return "sip"
    if n in ("DCCH-MeasurementReport", "Measurement Report", "Packet Measurement Report message"):
        return "meas"
    if "Reestablishment" in n or "Re-Establishment" in n:
        return "reest"
    if "UEInformationResponse" in n or n.endswith("Reject"):
        return "fail"
    if any(k in n for k in ("Disconnect", "Release", "Deactivate", "SM Status")):
        return "release"
    if "Handover" in n or "MobilityFromEUTRA" in n or n == "Physical Information":
        return "mobility"
    if msg.tree is not None and n == "DCCH-RRCConnectionReconfiguration" and msg.tree.has("mobilityControlInfo"):
        return "mobility"
    if "SystemInformation" in n or n.startswith("System Information") or n == "Measurement Information":
        return "sysinfo"
    if "Paging" in n:
        return "paging"
    if msg.layer == "GPRS RLC/MAC":
        return "gprs"
    if msg.layer in ("LTE-NAS", "MM", "CC", "GMM", "SM"):
        return "nas"
    return "rrc"


# ---------------------------------------------------------------- per-side analysis

POWER_COMMON = [
    ("referenceSignalPower", "Reference signal power", "dBm"),
    ("p0_NominalPUSCH", "P0 nominal PUSCH", "dBm"),
    ("alpha", "Alpha (path-loss compensation)", ""),
    ("p0_NominalPUCCH", "P0 nominal PUCCH", "dBm"),
    ("deltaF_PUCCH_Format1", "Delta F PUCCH format 1", ""),
    ("deltaF_PUCCH_Format1b", "Delta F PUCCH format 1b", ""),
    ("deltaF_PUCCH_Format2", "Delta F PUCCH format 2", ""),
    ("deltaF_PUCCH_Format2a", "Delta F PUCCH format 2a", ""),
    ("deltaF_PUCCH_Format2b", "Delta F PUCCH format 2b", ""),
    ("deltaPreambleMsg3", "Delta preamble Msg3", ""),
    ("preambleInitialReceivedTargetPower", "Preamble initial received target power", ""),
    ("powerRampingStep", "Power ramping step", ""),
    ("preambleTransMax", "Preamble transmissions max", ""),
    ("ul_Bandwidth", "Uplink bandwidth", ""),
]
POWER_DEDICATED = [
    ("p0_UE_PUSCH", "P0 UE PUSCH", "dB"),
    ("p0_UE_PUCCH", "P0 UE PUCCH", "dB"),
    ("accumulationEnabled", "TPC accumulation enabled", ""),
    ("deltaMCS_Enabled", "Delta MCS enabled", ""),
    ("pSRS_Offset", "SRS power offset", ""),
    ("tpc_PDCCH_ConfigPUSCH", "TPC PDCCH config PUSCH", ""),
    ("tpc_PDCCH_ConfigPUCCH", "TPC PDCCH config PUCCH", ""),
    ("periodicPHR_Timer", "Periodic PHR timer", ""),
    ("prohibitPHR_Timer", "Prohibit PHR timer", ""),
    ("dl_PathlossChange", "DL path-loss change", ""),
]
ALPHA = {"al0": 0, "al04": 0.4, "al05": 0.5, "al06": 0.6, "al07": 0.7, "al08": 0.8, "al09": 0.9, "al1": 1.0}


def pretty_power(key: str, val: str, unit: str) -> str:
    v = enum(val)
    if key == "alpha" and v in ALPHA:
        return f"{ALPHA[v]:g}"
    if v.startswith("deltaF"):
        return f"{v[6:].replace('_', '-')} dB"
    if v.startswith("dBm_"):
        return f"-{v[4:]} dBm"
    if re.fullmatch(r"dB-?\d+", v):
        return f"{v[2:]} dB"
    if key == "ul_Bandwidth":
        return f"{v.lstrip('n')} PRB"
    if key == "deltaPreambleMsg3":
        return f"{int(v) * 2} dB"
    if key == "preambleTransMax":
        return v.lstrip("n")
    if v.startswith("sf") and v[2:].isdigit():
        return f"{v[2:]} subframes"
    return f"{v} {unit}".strip()


# ---------------------------------------------------------------- codecs

AMR_RATES = {
    "AMR": ["4.75", "5.15", "5.9", "6.7", "7.4", "7.95", "10.2", "12.2"],
    "AMR-WB": ["6.6", "8.85", "12.65", "14.25", "15.85", "18.25", "19.85", "23.05", "23.85"],
}
CODEC_KIND = {"AMR": "Narrowband", "AMR-WB": "Wideband (HD voice)", "EVS": "Enhanced Voice Services",
              "G729": "Narrowband", "G722": "Wideband", "PCMU": "Narrowband", "PCMA": "Narrowband"}
STATIC_PT = {"0": ("PCMU", 8000), "8": ("PCMA", 8000), "9": ("G722", 8000), "18": ("G729", 8000)}


def rate_text(r: str) -> str:
    return f"{float(r):g}"


def sdp_codec(lines: list[str]) -> dict | None:
    """Audio codec negotiation carried in one SDP body."""
    body = [ln.strip() for ln in lines]
    start = next((i for i, ln in enumerate(body) if ln.startswith("m=audio ")), None)
    if start is None:
        return None
    media = []
    for ln in body[start + 1:]:
        if ln.startswith("m="):
            break
        media.append(ln)
    pts = body[start].split()[3:]
    rtp, fmtp = {}, {}
    for ln in media:
        mm = re.match(r"a=rtpmap:(\d+) ([^/\s]+)/(\d+)", ln)
        if mm:
            rtp[mm.group(1)] = (mm.group(2), int(mm.group(3)))
        mm = re.match(r"a=fmtp:(\d+) (.*)", ln)
        if mm:
            fmtp[mm.group(1)] = mm.group(2)
    codecs, dtmf = [], []
    for pt in pts:
        name, hz = rtp.get(pt) or STATIC_PT.get(pt, (None, 0))
        if not name:
            continue
        if name.lower() == "telephone-event":
            dtmf.append(f"{hz // 1000} kHz")
            continue
        params = dict(p.strip().split("=", 1) for p in fmtp.get(pt, "").split(";") if "=" in p)
        item = {"n": name, "pt": int(pt), "khz": hz // 1000, "kind": CODEC_KIND.get(name, ""), "p": []}
        rates = AMR_RATES.get(name)
        if rates:
            chosen = [rates[int(x)] for x in params.get("mode-set", "").split(",") if x.strip().isdigit() and int(x) < len(rates)]
            item["rate"] = ", ".join(chosen) + " kbps" if chosen else f"All modes {rates[0]} to {rates[-1]} kbps"
            item["pack"] = "Octet-aligned" if params.get("octet-align") == "1" else "Bandwidth-efficient"
        elif name == "EVS" and params.get("br"):
            item["rate"] = params["br"].replace("-", " to ") + " kbps"
        if params.get("bw"):
            item["kind"] = {"nb": "Narrowband", "wb": "Wideband", "swb": "Super-wideband", "fb": "Fullband"}.get(params["bw"], params["bw"])
        labels = (("mode-change-period", "Mode change period", " frames"), ("mode-change-neighbor", "Change to neighbouring mode only", ""),
                  ("mode-change-capability", "Mode change capability", ""), ("max-red", "Max redundancy", " ms"),
                  ("dtx", "DTX", ""), ("cmr", "Codec mode request", ""), ("ch-aw-recv", "Channel-aware receive", ""),
                  ("annexb", "Annex B silence suppression", ""))
        for key, label, unit in labels:
            if key in params:
                v = params[key]
                if key == "max-red" and v == "0":
                    item["p"].append([label, "Off"])
                elif key in ("dtx", "mode-change-neighbor"):
                    item["p"].append([label, "On" if v == "1" else "Off"])
                else:
                    item["p"].append([label, v + unit])
        codecs.append(item)
    if not codecs:
        return None
    out = {"rat": "LTE", "list": codecs, "rows": []}
    text = "\n".join(media)

    def one(pat):
        mm = re.search(pat, text, re.M)
        return mm.group(1) if mm else None
    bw = one(r"^b=AS:(\d+)")
    if bw:
        out["bw"] = int(bw)
    ptime, maxp = one(r"^a=ptime:(\d+)"), one(r"^a=maxptime:(\d+)")
    if ptime:
        out["rows"].append(["Packet time", f"{ptime} ms" + (f" (max {maxp} ms)" if maxp else "")])
    direction = one(r"^a=(sendrecv|sendonly|recvonly|inactive)$")
    if direction:
        out["rows"].append(["Media direction", {"sendrecv": "Send and receive", "sendonly": "Send only",
                                                "recvonly": "Receive only", "inactive": "Inactive"}[direction]])
    if dtmf:
        out["rows"].append(["DTMF (telephone-event)", ", ".join(dict.fromkeys(dtmf))])
    rs, rr = one(r"^b=RS:(\d+)"), one(r"^b=RR:(\d+)")
    if rs or rr:
        out["rows"].append(["RTCP bandwidth", f"sender {rs or 0} bps, receiver {rr or 0} bps"])
    if re.search(r"^a=3gOoBTC", text, re.M):
        out["rows"].append(["Transcoding control", "3GPP out-of-band transcoder control"])
    return out


def gsm_codec(t: Node) -> dict | None:
    mode = t.get("Mode") or ""
    if "Speech" not in mode:
        return None
    ch = enum(t.get("Channel type and TDMA offset"))
    half = "TCH/H" in ch
    if "version 3" in mode:
        name = "HR AMR" if half else "FR AMR"
    elif "version 5" in mode or "AMR-WB" in mode or "AMR WB" in mode:
        name = "FR AMR-WB"
    elif "version 2" in mode or "EFR" in mode:
        name = "GSM EFR"
    elif "version 1" in mode:
        name = "GSM HR" if half else "GSM FR"
    else:
        name = enum(mode)
    rates = sorted((rate_text(x.val.split(" ")[0].replace(",", ".")) for x in t.find_all("AMR codec mode") if x.val), key=float)
    item = {"n": name, "kind": "Wideband (HD voice)" if "WB" in name else "Narrowband", "p": []}
    if rates:
        item["rate"] = ", ".join(rates) + " kbps"
    out = {"rat": "GSM", "role": "assign", "list": [item], "rows": [["Channel", ch], ["Channel mode", enum(mode)]]}
    start = re.search(r"(\d+)$", t.get("Start mode") or "")
    ind = t.get("Initial Codec Mode Indicator") or ""
    if start and rates and "Start Mode" in ind and 1 <= int(start.group(1)) <= len(rates):
        out["start"] = rates[int(start.group(1)) - 1]
        out["rows"].append(["Start rate", f"{out['start']} kbps"])
    elif ind:
        out["rows"].append(["Start rate", ind])
    steps = []
    for i in range(1, 4):
        th, hy = t.get(f"Threshold {i}"), t.get(f"Hysteresis {i}")
        if th and i < len(rates):
            steps.append(f"{rates[i - 1]} to {rates[i]} kbps at {th}" + (f", hysteresis {hy}" if hy else ""))
    if steps:
        out["steps"] = steps
    ns = t.get("Noise Suppression Control Bit")
    if ns:
        out["rows"].append(["Noise suppression", ns])
    return out


def supported_codecs(t: Node) -> dict:
    holder = t.find("Supported Codecs")
    out = {}
    if holder is None:
        return out
    for sysn in holder.find_all("System Identification"):
        sysname = enum(sysn.val)
        found = [x.key for x in sysn.walk() if x.val and x.val.startswith("Supported")]
        if found:
            out[sysname] = found
    return out


class Side:
    def __init__(self, side: str, msgs: list[Msg], loc: Locator, start_eci: int | None, start_earfcn: int | None):
        self.side = side
        self.msgs = msgs
        self.loc = loc
        self.segments: list[dict] = []
        self.seg = self.new_seg("LTE")
        first = self.first_identity()
        if first:
            self.set_eci(self.seg, *first)
        elif start_eci is not None:
            self.set_eci(self.seg, start_eci, "Call log")
            if start_earfcn is not None and self.seg.get("earfcn") is None:
                self.seg["earfcn"] = start_earfcn
        self.objs: dict[int, dict] = {}
        self.reps: dict[int, dict] = {}
        self.mids: dict[int, tuple[int, int]] = {}
        self.scells: dict[int, dict] = {}
        self.power: dict[str, dict] = {}
        self.power_snaps: list[dict] = []
        self.common_by_seg: dict[int, dict] = {}
        self.gsm_power: dict[str, dict] = {}
        self.out: list[dict] = []
        self.seen_repeat: set = set()
        self.last_lte: dict | None = None
        self.last_gsm: dict | None = None
        self.sip_seen: dict[tuple, int] = {}
        self.pending_ho: dict | None = None
        self.codec: dict | None = None
        self.codec_seen: set = set()
        self.answered: set = set()
        self.codecs_supported: dict = {}

    def first_identity(self):
        for m in self.msgs:
            if m.layer == "SIP" and m.dir == "U":
                for ln in m.sip:
                    pm = re.search(r"utran-cell-id-3gpp=([0-9a-fA-F]{16})", ln)
                    if pm and ln.startswith("P-Access-Network-Info"):
                        return int(pm.group(1)[9:], 16), "SIP P-Access-Network-Info"
            if m.tree is None:
                continue
            if m.name == "BCCH:SCH-SystemInformationBlockType1" and m.tree.int("CI") is not None:
                return m.tree.int("CI"), "SIB1"
            if m.tree.has("mobilityControlInfo") or m.tech == "GSM":
                return None
        return None

    def new_seg(self, rat: str) -> dict:
        seg = {"id": len(self.segments), "rat": rat, "ba": {}, "eutran": [], "eutran_cfg": None, "src": ""}
        self.segments.append(seg)
        self.seg = seg
        return seg

    def set_eci(self, seg: dict, eci: int, src: str):
        seg["eci"] = eci
        seg["src"] = src
        c = self.loc.cell(eci)
        if c:
            seg["pci"] = c.pci
            seg["earfcn"] = c.earfcn

    def reset_meas(self):
        self.objs.clear()
        self.reps.clear()
        self.mids.clear()
        self.scells.clear()

    def lte_neighbour(self, pci: int, earfcn: int | None, r, q, kind="LTE", inferred=False) -> dict:
        c, d, count = self.loc.nearest(pci, earfcn)
        nb = {"rat": kind, "pci": pci, "f": earfcn, "lvl": r, "q": q}
        if c:
            nb["eci"] = c.eci
            if count > 1:
                nb["amb"] = count
        if inferred:
            nb["inf"] = 1
        return nb

    def run(self) -> list[dict]:
        self.prescan()
        for i, m in enumerate(self.msgs):
            self.pos = i
            self.out.append(self.handle(m))
        self.finish()
        return self.out

    def prescan(self):
        # Carriers observed anywhere on this side, used only to infer an unknown measId carrier.
        ears = set()
        for m in self.msgs:
            if m.tree is None:
                continue
            for k in ("carrierFreq", "dl_CarrierFreq", "dl_CarrierFreq_r10", "EARFCN"):
                for n in m.tree.find_all(k):
                    if n.val and n.val.isdigit():
                        ears.add(int(n.val))
        if self.seg.get("earfcn"):
            ears.add(self.seg["earfcn"])
        self.carriers = sorted(ears)

    # -- config updates
    def update_meas(self, m: Msg, rec: dict):
        t = m.tree
        cfg = t.find("measConfig")
        if cfg is None:
            return
        notes = []
        for prefix, store in (("MeasObjectId", self.objs), ("ReportConfigId", self.reps), ("MeasId", self.mids)):
            for v in cfg.indexed(prefix):
                store.pop(int(v), None)
                if prefix == "MeasObjectId":
                    for mid in [k for k, (o, _) in self.mids.items() if o == int(v)]:
                        self.mids.pop(mid)
                if prefix == "ReportConfigId":
                    for mid in [k for k, (_, r) in self.mids.items() if r == int(v)]:
                        self.mids.pop(mid)
        for el in cfg.items("measObjectToAddModList"):
            oid = el.int("measObjectId")
            kind = enum(el.get("measObject"))
            if kind == "measObjectEUTRA":
                ear = el.int("carrierFreq")
                prev = self.objs.get(oid, {})
                cells = dict(prev.get("cells", {})) if prev.get("earfcn") == ear else {}
                for c in el.items("cellsToAddModList"):
                    cells[c.int("cellIndex")] = (c.int("physCellId"), enum(c.get("cellIndividualOffset")))
                self.objs[oid] = {"rat": "LTE", "earfcn": ear, "cells": cells, "off": enum(el.get("offsetFreq"))}
                txt = f"LTE measurement object {oid}: EARFCN {ear} {band_of(ear)}"
                if cells:
                    txt += "; configured neighbour PCI " + ", ".join(
                        f"{p}" + (f" (offset {o[2:]} dB)" if o and o != "dB0" else "") for p, o in cells.values())
                notes.append(txt)
            elif kind == "measObjectGERAN":
                freqs = geran_freqs(el)
                self.objs[oid] = {"rat": "GERAN", "freqs": freqs}
                notes.append(f"GERAN measurement object {oid}: ARFCN " + ", ".join(map(str, freqs)))
        for el in cfg.items("reportConfigToAddModList"):
            rid = el.int("reportConfigId")
            self.reps[rid] = report_config(el)
        added = []
        for el in cfg.items("measIdToAddModList"):
            mid = el.int("measId")
            self.mids[mid] = (el.int("measObjectId"), el.int("reportConfigId"))
            added.append(mid)
        for mid in added:
            info = self.meas_info(mid)
            if info:
                notes.append(f"measId {mid}: event {info['ev']} on {info['target']} ({info['params']})")
        gap = enum(cfg.get("measGapConfig"))
        if gap:
            gp = cfg.int("gp0")
            notes.append(f"Measurement gap {gap}" + (f" (pattern 0, offset {gp})" if gp is not None else ""))
        if notes:
            rec.setdefault("cfg", []).extend(notes)
            evs = sorted({self.meas_info(mid)["ev"] for mid in added if self.meas_info(mid)})
            if evs:
                rec["sum"].append("Configures " + ", ".join(evs))
            if any(self.objs.get(el.int("measObjectId"), {}).get("rat") == "GERAN" for el in cfg.items("measObjectToAddModList")):
                rec["sum"].append("Adds GERAN neighbour list")
                rec["key"] = 1

    def meas_info(self, mid: int | None) -> dict | None:
        if mid not in self.mids:
            return None
        oid, rid = self.mids[mid]
        obj, rep = self.objs.get(oid), self.reps.get(rid)
        if not obj or not rep:
            return None
        target = f"EARFCN {obj['earfcn']}" if obj["rat"] == "LTE" else "GERAN"
        return {**rep, "target": target, "obj": obj}

    def update_power(self, m: Msg, rec: dict):
        t = m.tree
        changed = False
        common = t.find("uplinkPowerControlCommon")
        if common is not None:
            src = t.find("radioResourceConfigCommon") or t
            for key, label, unit in POWER_COMMON:
                v = src.get(key) if key != "ul_Bandwidth" else t.get(key)
                if v is not None:
                    self.power[key] = {"k": label, "v": pretty_power(key, v, unit), "raw": enum(v), "t": m.ms, "seg": self.seg["id"]}
                    changed = True
        ded = t.find("physicalConfigDedicated")
        if ded is not None:
            for key, label, unit in POWER_DEDICATED:
                v = ded.get(key)
                if v is not None:
                    self.power[key] = {"k": label, "v": pretty_power(key, v, unit), "raw": enum(v), "t": m.ms}
                    changed = True
        phr = t.find("phr_Config")
        if phr is not None:
            for key, label, unit in POWER_DEDICATED:
                v = phr.get(key)
                if v is not None:
                    self.power[key] = {"k": label, "v": pretty_power(key, v, unit), "raw": enum(v), "t": m.ms}
                    changed = True
        pm = t.int("p_Max")
        if pm is not None and m.name.endswith("SystemInformationBlockType1"):
            self.power["p_Max"] = {"k": "P-Max", "v": f"{pm} dBm", "raw": str(pm), "t": m.ms}
            changed = True
        if common is not None:
            self.common_by_seg[self.seg["id"]] = {k: self.power[k] for k, _, _ in POWER_COMMON if k in self.power}
        if changed:
            rec["pw"] = 1
            self.power_snaps.append({k: dict(v) for k, v in self.power.items()})
            self.pw_idx = len(self.power_snaps) - 1

    def handle(self, m: Msg) -> dict:
        rec = {
            "t": m.ms, "s": self.side, "d": m.dir, "l": m.layer, "n": short_name(m),
            "c": category(m), "sum": [], "f": [], "tech": m.tech,
        }
        if m.layer == "SIP":
            self.handle_sip(m, rec)
        else:
            self.handle_tree(m, rec)
            if not self.codecs_supported and m.tree is not None:
                self.codecs_supported = supported_codecs(m.tree)
            if m.name == "Channel Release" and self.codec and self.codec["rat"] == "GSM":
                self.end_codec(rec)
        rec["seg"] = self.seg["id"]
        if self.power_snaps:
            rec["p"] = self.pw_idx
        if self.gsm_power:
            rec["gp"] = dict(self.gsm_power)
        if m.name in NOISE or (m.layer == "GPRS RLC/MAC" and m.name not in (
                "Packet Measurement Report message", "Packet TBF Release message", "Packet Power Control/Timing Advance message")):
            rec["noise"] = 1
        if rec.get("cd") and not rec["cd"].get("dup"):
            rec.pop("noise", None)
        if m.name in REPEATABLE:
            sig = (self.seg["id"], m.name, hash(tuple(m.lines)))
            if sig in self.seen_repeat:
                rec["noise"] = 1
            self.seen_repeat.add(sig)
        rec["raw"] = decoded_text(m)
        rec["_m"] = m
        return rec

    def fact(self, rec, k, v):
        if v is None or v == "":
            return
        rec["f"].append([k, str(v)])

    def cause(self, rec, text, bad=True):
        rec["cause"] = text
        if bad:
            rec.setdefault("iss", []).append(text)

    def end_codec(self, rec: dict):
        if self.codec and not self.codec.get("ended"):
            self.codec["ended"] = True
            rec["cdEnd"] = 1

    def use_codec(self, rec: dict, cd: dict, dialog: str = ""):
        name = cd["list"][0]["n"]
        prev = self.codec
        if prev and not prev.get("ended") and prev["n"] != name:
            cd["prev"] = prev["n"]
        self.codec = {"n": name, "rat": cd["rat"], "dialog": dialog, "t": rec["t"], "rate": cd["list"][0].get("rate")}

    def handle_sip(self, m: Msg, rec: dict):
        hdrs: dict[str, list[str]] = {}
        for ln in m.sip[1:]:
            mm = re.match(r"([A-Za-z][A-Za-z0-9\-]*):\s*(.*)", ln)
            if mm:
                hdrs.setdefault(mm.group(1), []).append(mm.group(2))
        first = m.sip[0] if m.sip else ""
        status = re.match(r"SIP/2\.0 (\d{3}) (.+)", first)
        cseq = hdrs.get("CSeq", [""])[0]
        cid = hdrs.get("Call-ID", [""])[0]
        dialog = CALL_IDS.setdefault(cid, f"dialog-{len(CALL_IDS) + 1}") if cid else ""
        self.fact(rec, "SIP message", redact_sip(first))
        self.fact(rec, "CSeq", cseq)
        self.fact(rec, "Dialog", dialog)
        key = (m.dir, cid, cseq, first if status else first.split(" ")[0], hdrs.get("RSeq", [""])[0])
        if key in self.sip_seen:
            gap = (m.ms - self.sip_seen[key]) / 1000
            if gap >= 0.3:
                rec["sum"].append(f"Retransmission after {gap:.2f} s")
                rec.setdefault("iss", []).append(f"SIP retransmission after {gap:.2f} s")
            else:
                rec["sum"].append("Duplicate copy in the log")
                rec["noise"] = 1
        self.sip_seen[key] = m.ms
        for r in hdrs.get("Reason", []):
            texts = re.findall(r'text="([^"]+)"', r)
            codes = re.findall(r"(SIP|Q\.850);cause=(\d+)", r)
            clean = [re.sub(r"^[\dA-F.]{20,}\s*|^SS\w+\s*", "", x) for x in texts]
            label = "; ".join(clean) if clean else r
            if codes:
                label += " (" + ", ".join(f"{p} {c}" for p, c in codes) + ")"
            self.cause(rec, label)
            self.fact(rec, "Reason", r)
        for w in hdrs.get("Warning", []):
            q = re.search(r'"([^"]+)"', w)
            txt = q.group(1) if q else w
            txt = re.sub(r"^RelPos:\d+--|^SS\w+\[\d+\]\s*", "", txt)
            rec.setdefault("iss", []).append(f"Warning: {txt}")
            rec.setdefault("cause", f"Warning: {txt}")
            self.fact(rec, "Warning", redact_sip(w))
        if status and int(status.group(1)) >= 400 and status.group(1) != "401" and "cause" not in rec:
            self.cause(rec, f"SIP {status.group(1)} {status.group(2)}")
        pani = hdrs.get("P-Access-Network-Info", [""])[0]
        pm = re.search(r"utran-cell-id-3gpp=([0-9a-fA-F]{16})", pani)
        if pm:
            code = pm.group(1)
            tac, eci = int(code[5:9], 16), int(code[9:], 16)
            access = pani.split(";")[0]
            self.fact(rec, "Access network", f"{access}, TAC {tac}, Cell Id {eci}")
            if m.dir == "U" and self.seg["rat"] == "LTE":
                if self.seg.get("eci") is None:
                    self.set_eci(self.seg, eci, "SIP P-Access-Network-Info")
                elif self.seg["eci"] != eci:
                    c = self.loc.cell(eci)
                    if c and self.seg.get("pci") == c.pci:
                        self.set_eci(self.seg, eci, "SIP P-Access-Network-Info")
        cd = sdp_codec(m.sip)
        if cd:
            cd["role"] = "answer" if status else "offer"
            sig = (m.dir, cid, cseq, cd["role"], json.dumps(cd["list"], sort_keys=True))
            if sig in self.codec_seen:
                cd["dup"] = 1
            else:
                self.codec_seen.add(sig)
                if cd["role"] == "answer":
                    self.use_codec(rec, cd, cid)
            rec["cd"] = cd
        if status and status.group(1).startswith("2") and cseq.endswith("INVITE"):
            self.answered.add(cid)
        if self.codec and self.codec["rat"] == "LTE" and cid and cid == self.codec["dialog"]:
            if m.name in ("IMS SIP BYE: Request", "IMS SIP CANCEL: Request") or (
                    status and int(status.group(1)) >= 400 and status.group(1) != "401"
                    and cseq.endswith("INVITE") and cid not in self.answered):
                self.end_codec(rec)
        body = "\n".join(m.sip)
        qos = re.findall(r"a=(curr|des):qos ([^\n]+)", body)
        if qos:
            self.fact(rec, "QoS precondition", "; ".join(f"{a} {b}" for a, b in qos))
        for h, label in (("P-Early-Media", "Early media"), ("Session-Expires", "Session expires"),
                         ("P-Notification", "Notification"), ("Event", "Event"), ("Subscription-State", "Subscription state"),
                         ("Expires", "Expires"), ("User-Agent", "User agent"), ("Feature-Caps", "Network features"),
                         ("Supported", "Supported"), ("Require", "Require")):
            if h in hdrs:
                self.fact(rec, label, hdrs[h][0])
        if "P-Notification" in hdrs:
            rec["sum"].append(hdrs["P-Notification"][0])
        if m.name in ("IMS SIP BYE: Request", "IMS SIP CANCEL: Request"):
            rec["c"] = "release"
        if status and int(status.group(1)) >= 400 and status.group(1) != "401":
            rec["c"] = "fail"

    def handle_tree(self, m: Msg, rec: dict):
        t, n = m.tree, m.name

        # RAT transitions
        if m.tech == "GSM" and self.seg["rat"] != "GSM" and n != "Handover Command":
            self.new_seg("GSM")
            self.gsm_power = {}
            self.reset_meas()
        if m.tech == "LTE" and self.seg["rat"] != "LTE" and m.layer == "LTE-RRC":
            self.new_seg("LTE")
            self.gsm_power = {}
            self.reset_meas()
            self.power = {}

        if n == "BCCH:SCH-SystemInformationBlockType1":
            eci = t.int("CI")
            if eci is not None:
                c = self.loc.cell(eci)
                upcoming = None
                for nxt in self.msgs[self.pos + 1:self.pos + 6]:
                    if nxt.ms - m.ms > 500:
                        break
                    if nxt.tree is not None and nxt.tree.has("mobilityControlInfo"):
                        upcoming = nxt.tree.int("targetPhysCellId")
                        break
                if c and upcoming == c.pci and self.seg.get("eci") not in (None, eci):
                    rec["sum"].append("Read from the upcoming handover target")
                    self.fact(rec, "Cell Id", eci)
                    rec["noise"] = 1
                    return
                if self.seg.get("eci") not in (None, eci):
                    self.new_seg("LTE")
                    self.power = {}
                elif self.seg.get("eci") is None and self.seg.get("pci") is not None and c and c.pci != self.seg["pci"]:
                    self.new_seg("LTE")
                    self.power = {}
                self.set_eci(self.seg, eci, "SIB1")
                tac = t.get("trackingAreaCode DATA")
                self.fact(rec, "Cell Id", eci)
                self.fact(rec, "eNB / sector", f"{t.int('Macro eNB ID')} / {t.int('Sector ID')}")
                if tac:
                    self.fact(rec, "TAC", int(tac, 16))
                self.fact(rec, "Frequency band", t.get("freqBandIndicator"))
                q = t.int("q_RxLevMin")
                if q is not None:
                    self.fact(rec, "Minimum Rx level", f"{q * 2} dBm")
                self.fact(rec, "Cell barred", enum(t.get("cellBarred")))
                rec["sum"].append(f"Cell Id {eci}")

        if n == "DCCH-RRCConnectionReconfiguration":
            mci = t.find("mobilityControlInfo")
            if mci is not None:
                pci = mci.int("targetPhysCellId")
                ear = mci.int("dl_CarrierFreq") or self.seg.get("earfcn")
                prev = self.seg
                seg = self.new_seg("LTE")
                seg.update(pci=pci, earfcn=ear, src="Handover command")
                c, _, _ = self.loc.nearest(pci, ear)
                if c:
                    seg["eci"] = c.eci
                    seg["src"] = "Handover command, nearest dump match"
                rec["n"] = "LTE Handover (RRCConnectionReconfiguration)"
                if prev.get("pci") == pci and prev.get("earfcn") == ear:
                    rec["n"] = "Intra-cell Handover (RRCConnectionReconfiguration)"
                    rec["sum"].append(f"Same cell PCI {pci} on EARFCN {ear}")
                else:
                    rec["sum"].append(f"To PCI {pci} on EARFCN {ear}")
                self.fact(rec, "Handover from", self.seg_label(prev))
                self.fact(rec, "Target PCI", pci)
                self.fact(rec, "Target EARFCN", f"{ear} {band_of(ear)}")
                self.fact(rec, "T304", enum(mci.get("t304")))
                self.fact(rec, "Dedicated preamble", mci.get("ra_PreambleIndex"))
                self.fact(rec, "Handover type", enum(t.get("handoverType")))
                rec["ho"] = 1
                rec["key"] = 1
                self.pending_ho = {"rec": rec, "tx": t.int("rrc_TransactionIdentifier")}
                keep = {k: v for k, v in self.power.items() if k in {x[0] for x in POWER_DEDICATED}}
                self.power = keep
            self.update_meas(m, rec)
            for v in t.indexed("SCellIndex_r10"):
                self.scells.pop(int(v), None)
                rec["sum"].append(f"Releases SCell {v}")
            for el in t.items("sCellToAddModList_r10"):
                idx = el.int("sCellIndex_r10")
                pci, ear = el.int("physCellId_r10"), el.int("dl_CarrierFreq_r10")
                if pci is not None:
                    self.scells[idx] = {"pci": pci, "earfcn": ear}
                    rec["sum"].append(f"Adds SCell PCI {pci} on EARFCN {ear}")
                    self.fact(rec, f"SCell {idx}", f"PCI {pci}, EARFCN {ear} {band_of(ear)}")
            for el in t.items("drb_ToAddModList"):
                ebi = el.int("eps_BearerIdentity")
                drb = el.int("drb_Identity")
                rohc = enum(el.get("headerCompression"))
                txt = f"DRB {drb}" + (f" for EPS bearer {ebi}" if ebi is not None else "")
                self.fact(rec, "Radio bearer", txt + (f", header compression {rohc}" if rohc else ""))
                if ebi is not None:
                    rec["sum"].append(f"Sets up DRB {drb} (EPS bearer {ebi})")
            rel = t.find("drb_ToReleaseList")
            if rel is not None:
                ids = rel.indexed("DRB_Identity")
                rec["sum"].append("Releases DRB " + ", ".join(ids))
                self.fact(rec, "Released DRB", ", ".join(ids))
            tm = enum(t.get("transmissionMode"))
            if tm:
                self.fact(rec, "Transmission mode", tm.upper())
            if t.has("drx_Config"):
                self.fact(rec, "DRX", enum(t.get("drx_Config")))
            if not rec["sum"] and not rec.get("cfg"):
                rec["noise"] = 1

        if n == "DCCH-RRCConnectionReconfigurationComplete" and self.pending_ho:
            if t.int("rrc_TransactionIdentifier") == self.pending_ho["tx"]:
                ho = self.pending_ho["rec"]
                dt = m.ms - ho["t"]
                rec["n"] = "LTE Handover complete"
                rec["c"] = "mobility"
                rec["sum"].append(f"Completed in {dt} ms")
                self.fact(rec, "Handover completion time", f"{dt} ms")
                ho["f"].append(["Handover completion time", f"{dt} ms"])
                rec["key"] = 1
                self.pending_ho = None

        if n == "CCCH-RRCConnectionSetup":
            self.reset_meas()
            self.power = {k: v for k, v in self.power.items() if k not in {x[0] for x in POWER_DEDICATED}}

        self.update_power(m, rec)

        if n == "BCCH:SCH-SystemInformation":
            sibs = [enum(x.val) for x in t.find_all("element") if x.val and x.val.startswith("sib")]
            rec["n"] = "SystemInformation " + ", ".join(s.upper() for s in sibs)
            for k in ("t300", "t301", "t310", "n310", "t311", "n311"):
                v = enum(t.get(k))
                if v:
                    self.fact(rec, k.upper(), v)
            inter = [int(x.val) for x in t.find_all("dl_CarrierFreq") + t.find_all("dl_CarrierFreq_r12") if x.val]
            if inter:
                rec.setdefault("cfg", []).append("Inter-frequency reselection carriers: " + ", ".join(map(str, inter)))
            for el in t.items("intraFreqNeighCellList"):
                rec.setdefault("cfg", []).append(f"Intra-frequency neighbour PCI {el.int('physCellId')} offset {enum(el.get('q_OffsetCell'))}")
            g = t.find("sib7")
            if g is not None:
                freqs = geran_freqs(g)
                if freqs:
                    rec.setdefault("cfg", []).append("GERAN reselection ARFCN: " + ", ".join(map(str, freqs)))

        if n == "CCCH-RRCConnectionRequest":
            c = enum(t.get("establishmentCause"))
            rec["sum"].append(f"Cause {c}")
            self.fact(rec, "Establishment cause", c)
        if n == "CCCH-RRCConnectionReject":
            w = t.int("waitTime")
            self.cause(rec, f"RRC connection rejected, wait time {w} s")
        if n == "CCCH-RRCConnectionReestablishmentRequest":
            c = enum(t.get("reestablishmentCause"))
            pci = t.int("physCellId")
            self.cause(rec, f"RRC re-establishment request, cause {c}, from PCI {pci}")
            self.fact(rec, "Re-establishment cause", c)
            self.fact(rec, "Previous PCI", pci)
            rec["key"] = 1
        if n == "CCCH-RRCConnectionReestablishmentReject":
            self.cause(rec, "RRC re-establishment rejected by the network")
            self.reset_meas()
            rec["key"] = 1
        if n == "CCCH-RRCConnectionReestablishment":
            rec["sum"].append("Network accepts RRC re-establishment")
            rec["key"] = 1
        if n == "DCCH-RRCConnectionRelease":
            c = enum(t.get("releaseCause"))
            self.cause(rec, f"RRC release cause {c}", bad=False)
            red = t.find("redirectedCarrierInfo")
            if red is not None:
                freqs = geran_freqs(red)
                txt = f"Redirected to {enum(red.val).upper()}" + (f" ARFCN {', '.join(map(str, freqs))}" if freqs else "")
                self.fact(rec, "Redirection", txt)
                rec["sum"].append(txt)
            rec["key"] = 1
            self.reset_meas()

        if n == "DCCH-MeasurementReport":
            self.lte_report(m, rec)
        if n == "DCCH-UEInformationResponse-r9":
            self.rlf_report(m, rec)

        if n == "DCCH-MobilityFromEUTRACommand":
            arfcn, ncc, bcc = t.int("BCCH ARFCN"), t.int("NCC"), t.int("BCC")
            rec["n"] = "MobilityFromEUTRACommand (SRVCC to GSM)"
            rec["sum"].append(f"To GSM ARFCN {arfcn} BSIC {ncc}-{bcc}")
            self.fact(rec, "Target RAT", enum(t.get("targetRAT_Type")).upper())
            self.fact(rec, "CS fallback indicator", enum(t.get("cs_FallbackIndicator")))
            self.gsm_ho_facts(t, rec)
            rec["key"] = 1
            rec["ho"] = 1

        if n == "Handover Command":
            prev = self.seg
            seg = self.new_seg("GSM")
            seg.update(arfcn=t.int("BCCH ARFCN"), ncc=t.int("NCC"), bcc=t.int("BCC"), src="Handover Command")
            self.reset_meas()
            self.gsm_power = {}
            rec["sum"].append(f"To ARFCN {seg['arfcn']} BSIC {seg['ncc']}-{seg['bcc']}")
            self.fact(rec, "Handover from", self.seg_label(prev))
            self.gsm_ho_facts(t, rec)
            lvl = t.int("POWER LEVEL")
            if lvl is not None:
                dbm = gsm_power_dbm(lvl, seg["arfcn"])
                self.gsm_power["Commanded MS power"] = {"v": f"level {lvl}" + (f" ({dbm} dBm)" if dbm is not None else ""), "t": m.ms, "dbm": dbm}
                rec["pw"] = 1
            rec["ho"] = 1
            rec["key"] = 1
            self.pending_ho = {"rec": rec, "gsm": 1}
        if n == "Handover Complete":
            self.fact(rec, "RR cause", t.get("RRCause"))
            if self.pending_ho and self.pending_ho.get("gsm"):
                ho = self.pending_ho["rec"]
                dt = m.ms - ho["t"]
                rec["sum"].append(f"Completed in {dt} ms")
                self.fact(rec, "Handover completion time", f"{dt} ms")
                ho["f"].append(["Handover completion time", f"{dt} ms"])
                self.pending_ho = None
            rec["key"] = 1

        ta = t.int("Timing advance value")
        if ta is None:
            ta = t.int("TIMING_ADVANCE_VALUE")
        if ta is not None and n == "Immediate Assignment":
            self.fact(rec, "Timing advance", f"{ta} (about {ta * 0.55:.2f} km)")
            ta = None
        if ta is not None:
            dist = ta * 0.55
            self.fact(rec, "Timing advance", f"{ta} (about {dist:.2f} km)")
            rec["sum"].append(f"TA {ta} (about {dist:.1f} km)")
            self.gsm_power["Timing advance"] = {"v": f"{ta} (about {dist:.2f} km)", "t": m.ms}

        if n in ("System Information Type 3", "System Information Type 6"):
            ci, lac = t.int("CI value"), t.int("LAC")
            if self.seg.get("ci") is not None and ci != self.seg["ci"]:
                confirmed = n.endswith("6") or any(
                    x.name in ("System Information Type 3", "System Information Type 6") and x.tree.int("CI value") == ci
                    for x in self.msgs[self.pos + 1:self.pos + 40])
                if not confirmed:
                    rec["sum"].append(f"Neighbour cell GSM CI {ci} LAC {lac}")
                    self.fact(rec, "Neighbour GSM CI", ci)
                    self.fact(rec, "Neighbour LAC", lac)
                    rec["noise"] = 1
                    return
                self.new_seg("GSM")
                self.gsm_power = {}
                for prev in reversed(self.out[-3:]):
                    if prev["n"] == "CM Re-Establishment Request":
                        prev["seg"] = self.seg["id"]
                        prev.pop("gp", None)
            self.seg.update(ci=ci, lac=lac)
            self.seg["src"] = self.seg["src"] or n
            rec["sum"].append(f"GSM CI {ci} LAC {lac}")
            self.fact(rec, "GSM CI", ci)
            self.fact(rec, "LAC", lac)
            self.fact(rec, "Radio link timeout", enum(t.get("RADIO-LINK-TIMEOUT")))
            self.fact(rec, "Call re-establishment", t.get("RE"))
        if n == "System Information Type 4":
            lac = t.int("LAC")
            if lac is not None and self.seg.get("lac") is None:
                self.seg["lac"] = lac
            ci = t.int("CI value")
            if ci is not None and self.seg.get("ci") is None:
                self.seg["ci"] = ci
        mstx = t.int("MS-TXPWR-MAX-CCH")
        if mstx is not None:
            self.gsm_power["MS-TXPWR-MAX-CCH"] = {"v": f"level {mstx}", "lvl": mstx, "t": m.ms}
            self.fact(rec, "MS-TXPWR-MAX-CCH", mstx)
            self.fact(rec, "RXLEV-ACCESS-MIN", t.get("RXLEV-ACCESS-MIN"))
            self.fact(rec, "Cell reselect hysteresis", enum(t.get("CELL-RESELECT-HYSTERESIS")))
            rec["pw"] = 1
        if n == "Immediate Assignment":
            ch = t.get("Channel type and TDMA offset") or t.get("TBF or dedicated mode")
            rec["noise"] = 1
            self.fact(rec, "Assigned channel", enum(ch))
            self.fact(rec, "Timeslot", t.get("TN"))
            self.fact(rec, "Establishment cause", t.get("Establishment cause"))
            arfcn = t.int("ARFCN")
            if arfcn is not None:
                self.fact(rec, "ARFCN", arfcn)
                if self.seg.get("arfcn") is None and t.get("Channel type and TDMA offset"):
                    self.seg["arfcn"] = arfcn
                    self.seg["src"] = self.seg["src"] or "Immediate Assignment"
            if "re-establishment" in (t.get("Establishment cause") or ""):
                rec["sum"].append("For call re-establishment")
                rec["c"] = "reest"
                rec["key"] = 1
                rec.pop("noise", None)
        if n == "Immediate Assignment Reject":
            self.cause(rec, "Immediate assignment rejected", bad=False)

        if n in ("System Information Type 2", "System Information Type 2ter", "System Information Type 2bis",
                 "System Information Type 5", "System Information Type 5ter", "System Information Type 5bis"):
            freqs = ba_list(t)
            self.seg["ba"][n] = freqs
            rec.setdefault("cfg", []).append(f"{n} BA list: " + (", ".join(map(str, freqs)) or "empty"))
            rec["sum"].append(f"{len(freqs)} BA carrier" + ("" if len(freqs) == 1 else "s"))
        if n in ("Measurement Information", "System Information Type 2quater"):
            ears = [int(x.val) for x in t.find_all("EARFCN") if x.val and x.val.isdigit()]
            if ears and n == "Measurement Information":
                self.seg["eutran"] = ears
                self.seg["eutran_cfg"] = {
                    "off": t.int("E-UTRAN_FDD_MEASUREMENT_REPORT_OFFSET") or 0,
                    "step": 3 if t.int("REPORTING_GRANULARITY") == 1 else 2,
                    "bits": enum(t.get("Reporting")),
                }
                rec.setdefault("cfg", []).append("E-UTRAN neighbour EARFCN list: " + ", ".join(map(str, ears)))
                rec["sum"].append("E-UTRAN neighbours " + ", ".join(map(str, ears)))
            elif ears:
                rec.setdefault("cfg", []).append("E-UTRAN reselection EARFCN: " + ", ".join(map(str, ears)))

        if n == "Measurement Report":
            self.gsm_report(m, rec)
        if n == "Packet Measurement Report message":
            self.packet_report(m, rec)

        if m.layer == "GPRS RLC/MAC":
            for key, label in (("ALPHA", "GPRS ALPHA"), ("GAMMA_TN", "GPRS GAMMA_TN"), ("P0", "GPRS P0")):
                v = t.get(key)
                if v is not None:
                    self.gsm_power[label] = {"v": enum(v), "t": m.ms}
                    self.fact(rec, label, enum(v))
                    rec["pw"] = 1
            cv = t.get("C_VALUE")
            if cv:
                self.fact(rec, "C value", enum(cv))
            for key in ("GMSK_MEAN_BEP", "8PSK_MEAN_BEP", "EGPRS Channel Coding Command", "EGPRS CHANNEL_CODING_COMMAND"):
                if t.get(key):
                    self.fact(rec, key, enum(t.get(key)))
            if t.get("TBF_RELEASE_CAUSE"):
                self.cause(rec, f"TBF release: {enum(t.get('TBF_RELEASE_CAUSE'))}", bad=False)
                rec["noise"] = 1

        if n == "Channel Release":
            self.cause(rec, f"RR cause {t.get('RRCause')}", bad=False)
            ears = [x.val for x in t.find_all("EARFCN") if x.val]
            if ears:
                txt = "Redirected to LTE EARFCN " + ", ".join(ears)
                self.fact(rec, "Redirection", txt)
                rec["sum"].append(txt)
            rec["key"] = 1

        if m.layer == "CC":
            cv = t.find("Cause value")
            if cv is not None:
                val = cv.get("Value")
                loc = enum(t.get("Location"))
                self.cause(rec, f"{val} ({loc})")
                self.fact(rec, "Cause class", cv.get("Class"))
                self.fact(rec, "Cause location", loc)
            if t.get("Progress description"):
                self.fact(rec, "Progress", enum(t.get("Progress description")))
            rec["key"] = 1

        if n == "CM Re-Establishment Request":
            self.cause(rec, "UE attempts GSM call re-establishment")
            self.fact(rec, "Previous LAC", t.get("LAC"))
            rec["c"] = "reest"
            rec["key"] = 1
        if n == "CM Service Reject":
            self.cause(rec, f"CM service reject: {enum(t.get('Cause value'))}")
            rec["key"] = 1
        if n == "Location Updating Request":
            self.fact(rec, "Location update type", enum(t.get("Location Update Type")))
            self.fact(rec, "Previous LAC", t.get("LAC"))
            rec["sum"].append(enum(t.get("Location Update Type")))
        if n == "GPRS Suspension Request":
            cause = enum(t.get("Suspension cause value"))
            self.fact(rec, "Suspension cause", cause)
            if "re-establishment" in (cause or ""):
                rec["sum"].append("GPRS suspended for call re-establishment")
            rec["noise"] = 1
        if m.layer == "SM" and t.get("SM cause"):
            self.cause(rec, f"SM cause {enum(t.get('SM cause'))}")
        if n.startswith("Routing area update"):
            self.fact(rec, "Update type", enum(t.get("Update type")))
            self.fact(rec, "Update result", enum(t.get("Update result")))

        if m.layer == "LTE-NAS":
            ebi = t.int("EPS bearer identity")
            qci = t.int("QCI")
            if ebi is not None and n.startswith("ESM"):
                self.fact(rec, "EPS bearer", ebi)
            if qci is not None:
                self.fact(rec, "QCI", qci)
                rec["sum"].append(f"QCI {qci}" + (" (VoLTE voice)" if qci == 1 else ""))
                gbr = t.int("Guaranteed bit rate for uplink (kbps)")
                if gbr:
                    self.fact(rec, "Guaranteed bit rate", f"{gbr} kbps")
                rec["key"] = 1
            self.fact(rec, "APN", t.get("APN"))
            esm = t.find("ESM cause")
            if esm is not None and esm.get("Cause value"):
                self.cause(rec, f"ESM cause {enum(esm.get('Cause value'))}", bad=False)
            emm = t.find("EMM cause")
            if emm is not None and emm.get("Cause value"):
                self.cause(rec, f"EMM cause {enum(emm.get('Cause value'))}")
            if t.get("EPS update type value"):
                rec["sum"].append(enum(t.get("EPS update type value")))
                self.fact(rec, "Update type", enum(t.get("EPS update type value")))
            if t.get("EPS update result value"):
                rec["sum"].append(enum(t.get("EPS update result value")))
                self.fact(rec, "Update result", enum(t.get("EPS update result value")))
                tacs = [x.val for x in t.find_all("TAC") if x.val]
                if tacs:
                    self.fact(rec, "TAI list", ", ".join(tacs))

        if rec.get("key"):
            rec.pop("noise", None)

    def gsm_ho_facts(self, t: Node, rec: dict):
        arfcn = t.int("BCCH ARFCN")
        self.fact(rec, "Target GSM cell", f"ARFCN {arfcn} {gsm_band(arfcn)}, BSIC {t.int('NCC')}-{t.int('BCC')}")
        self.fact(rec, "Channel", enum(t.get("Channel type and TDMA offset")))
        self.fact(rec, "Timeslot", t.get("TN"))
        self.fact(rec, "Hopping", t.get("Hopping Channel"))
        if t.get("MAIO") is not None:
            self.fact(rec, "MAIO / HSN", f"{t.get('MAIO')} / {t.get('HSN')}")
        ca = [re.sub(r"\D", "", x.key) for x in t.walk() if re.fullmatch(r"ARFCN \d+", x.key)]
        if ca:
            self.fact(rec, "Cell channel allocation", ", ".join(ca))
        cd = gsm_codec(t)
        if not cd:
            self.fact(rec, "Channel mode", t.get("Mode"))
        if cd:
            prev = self.codec
            if (prev and prev["rat"] == "GSM" and prev.get("srvcc") and rec["t"] - prev["t"] < 1000
                    and prev["n"] == cd["list"][0]["n"] and prev["rate"] == cd["list"][0].get("rate")):
                cd["dup"] = 1
                prev["srvcc"] = False
            else:
                self.use_codec(rec, cd)
                self.codec["srvcc"] = rec["n"].startswith("MobilityFromEUTRA")
            rec["cd"] = cd
        lvl = t.int("POWER LEVEL")
        if lvl is not None:
            dbm = gsm_power_dbm(lvl, arfcn)
            self.fact(rec, "Commanded MS power", f"level {lvl}" + (f" ({dbm} dBm)" if dbm is not None else ""))
        self.fact(rec, "Synchronization", enum(t.get("SI")))

    def seg_label(self, seg: dict) -> str:
        if seg["rat"] == "GSM":
            bits = ["GSM"]
            if seg.get("ci") is not None:
                bits.append(f"CI {seg['ci']}")
            if seg.get("arfcn") is not None:
                bits.append(f"ARFCN {seg['arfcn']}")
            if seg.get("ncc") is not None:
                bits.append(f"BSIC {seg['ncc']}-{seg['bcc']}")
            return " ".join(bits)
        bits = ["LTE"]
        c = self.loc.cell(seg.get("eci"))
        if c:
            bits.append(c.name)
        if seg.get("pci") is not None:
            bits.append(f"PCI {seg['pci']}")
        if seg.get("earfcn") is not None:
            bits.append(f"EARFCN {seg['earfcn']}")
        return " ".join(bits)

    def lte_report(self, m: Msg, rec: dict):
        t = m.tree
        mid = t.int("measId")
        pc = t.find("measResultPCell")
        r, q = rsrp(pc.int("rsrpResult")), rsrq(pc.int("rsrqResult"))
        rec["m"] = {"rat": "LTE", "lvl": r, "q": q}
        info = self.meas_info(mid)
        rec["mid"] = mid
        nbrs = []
        eutra = t.items("measResultListEUTRA")
        ear = None
        inferred = False
        if info:
            rec["ev"] = {k: info[k] for k in ("ev", "meaning", "params", "target")}
            if info["obj"]["rat"] == "LTE":
                ear = info["obj"]["earfcn"]
        elif eutra:
            pcis = [el.int("physCellId") for el in eutra]
            ear = self.loc.guess_earfcn(pcis, self.carriers)
            inferred = ear is not None
        for el in eutra:
            rr, qq = el.int("rsrpResult"), el.int("rsrqResult")
            nbrs.append(self.lte_neighbour(el.int("physCellId"), ear, None if rr is None else rsrp(rr),
                                          None if qq is None else rsrq(qq), inferred=inferred))
        for el in t.items("measResultListGERAN"):
            arfcn = el.int("arfcn")
            ncc, bcc = colour_code(el.get("networkColourCode DATA")), colour_code(el.get("baseStationColourCode DATA"))
            nbrs.append({"rat": "GSM", "f": arfcn, "bsic": f"{ncc}-{bcc}", "lvl": rxlev(el.int("rssi"))})
        for el in t.items("measResultServFreqList_r10"):
            idx = el.int("servFreqId_r10")
            sc = self.scells.get(idx, {})
            if idx == 0 and self.seg.get("earfcn") is not None:
                sc = {"pci": self.seg.get("pci"), "earfcn": self.seg["earfcn"]}
            sr = el.int("rsrpResultSCell_r10")
            if sr is not None:
                nb = self.lte_neighbour(sc["pci"], sc["earfcn"], rsrp(sr), rsrq(el.int("rsrqResultSCell_r10")), "SCell") if sc else \
                    {"rat": "SCell", "pci": None, "f": None, "lvl": rsrp(sr), "q": rsrq(el.int("rsrqResultSCell_r10"))}
                nb["idx"] = idx
                nbrs.append(nb)
            bp = el.int("physCellId_r10")
            if bp is not None:
                nb = self.lte_neighbour(bp, sc.get("earfcn"), rsrp(el.int("rsrpResultNCell_r10")),
                                        rsrq(el.int("rsrqResultNCell_r10")), "SCell NBR")
                nb["idx"] = idx
                nbrs.append(nb)
        rec["nb"] = nbrs
        if r < -120:
            rec.setdefault("iss", []).append(f"Poor LTE coverage: RSRP {r} dBm")
        if q <= -20:
            rec.setdefault("iss", []).append(f"Poor LTE quality: RSRQ {q:.1f} dB")
        if rec.get("ev", {}).get("ev") in ("A2", "A5", "B2"):
            rec["key"] = 1

    def rlf_report(self, m: Msg, rec: dict):
        t = m.tree
        rec["n"] = "UEInformationResponse (RLF report)"
        last = t.find("measResultLastServCell_r9")
        r = rsrp(last.int("rsrpResult_r9"))
        qq = last.int("rsrqResult_r9")
        q = None if qq is None else rsrq(qq)
        rec["m"] = {"rat": "LTE", "lvl": r, "q": q, "rlf": 1}
        cause = enum(t.get("rlf_Cause_r11")) or enum(t.get("connectionFailureType_r10"))
        self.cause(rec, f"Radio link failure report: {cause}")
        for key, label in (("failedPCellId_r10", "Failed PCell"), ("reestablishmentCellId_r10", "Re-establishment cell"),
                           ("previousPCellId_r10", "Previous PCell")):
            node = t.find(key)
            if node is not None and node.int("CI") is not None:
                eci = node.int("CI")
                c = self.loc.cell(eci)
                self.fact(rec, label, f"{c.name} (Cell Id {eci}, PCI {c.pci}, EARFCN {c.earfcn})" if c else f"Cell Id {eci}")
                if key == "failedPCellId_r10":
                    rec["rlfcell"] = eci
        since = t.int("timeSinceFailure_r11")
        if since is not None:
            self.fact(rec, "Time since failure", f"{since} s")
        self.fact(rec, "Last serving RSRP", f"{r} dBm")
        if q is not None:
            self.fact(rec, "Last serving RSRQ", f"{q:.1f} dB")
        nbrs = []
        for fr in t.items("measResultListEUTRA_r9"):
            ear = fr.int("carrierFreq_r9")
            for el in fr.items("measResultList_r9"):
                rr, q2 = el.int("rsrpResult"), el.int("rsrqResult")
                nbrs.append(self.lte_neighbour(el.int("physCellId"), ear, None if rr is None else rsrp(rr),
                                              None if q2 is None else rsrq(q2)))
        rec["nb"] = nbrs
        rec["key"] = 1

    def gsm_report(self, m: Msg, rec: dict):
        t = m.tree
        full = code_of(t.get("RXLEV-FULL-SERVING-CELL"))
        sub = code_of(t.get("RXLEV-SUB-SERVING-CELL"))
        qf, qs = t.int("RXQUAL-FULL SERVING-CELL"), t.int("RXQUAL-SUB SERVING-CELL")
        dtx = code_of(t.get("DTX-USED")) == 1
        valid = code_of(t.get("MEAS-VALID")) == 0
        lvl, q = (sub, qs) if dtx else (full, qf)
        rec["m"] = {"rat": "GSM", "lvl": rxlev(lvl), "q": q}
        self.fact(rec, "RxLev full / sub", f"{rxlev(full)} / {rxlev(sub)} dBm")
        self.fact(rec, "RxQual full / sub", f"{qf} / {qs}")
        self.fact(rec, "DTX used", "Yes" if dtx else "No")
        if not valid:
            rec["m"]["invalid"] = 1
            rec.setdefault("iss", []).append("GSM measurement results marked invalid")
        raw = []
        for el in t.items("NCELL"):
            raw.append((code_of(el.get("RXLEV-NCELL")), el.int("BCCH-FREQ-NCELL"), el.int("BSIC-NCELL")))
        rec["_gsm"] = raw
        if not valid:
            return
        if q is not None and q >= 5:
            rec.setdefault("iss", []).append(f"Poor GSM quality: RxQual {q}")
        if rxlev(lvl) < -95:
            rec.setdefault("iss", []).append(f"Weak GSM coverage: RxLev {rxlev(lvl)} dBm")

    def packet_report(self, m: Msg, rec: dict):
        t = m.tree
        s = t.int("RXLEV_SERVING_CELL")
        if s is not None:
            rec["m"] = {"rat": "GSM", "lvl": rxlev(s), "q": None}
        pmo = enum(t.get("PMO_USED")) == "TRUE"
        nbrs = []
        for el in t.walk():
            if re.fullmatch(r"Measurement \[\d+\]", el.key):
                idx, b, r = el.int("FREQUENCY_N"), el.int("BSIC_N"), el.int("RXLEV_N")
                nb = {"rat": "GSM", "f": None, "idx": idx, "bsic": f"{b >> 3}-{b & 7}", "lvl": rxlev(r)}
                nbrs.append(nb)
        rec["nb"] = nbrs
        if pmo:
            self.fact(rec, "Neighbour indexing", "Packet measurement order list is in use, so the ARFCN behind each index is not decoded")
        else:
            rec["_pmr"] = 1

    def finish(self):
        # Fill in identities learned later within the same serving segment.
        for seg in self.segments:
            if seg["rat"] == "GSM":
                ba = seg["ba"]
                ded = [ba[k] for k in ("System Information Type 5", "System Information Type 5bis", "System Information Type 5ter") if k in ba]
                idle = [ba[k] for k in ("System Information Type 2", "System Information Type 2bis", "System Information Type 2ter") if k in ba]
                chosen = ded or idle
                seg["balist"] = sorted({f for part in chosen for f in part})
                seg["basrc"] = "SI5" if ded else ("SI2" if idle else "")
        gsm_known = {}
        for seg in self.segments:
            if seg["rat"] == "GSM" and seg.get("arfcn") is not None and seg.get("ncc") is not None and seg.get("ci") is not None:
                gsm_known[(seg["arfcn"], f"{seg['ncc']}-{seg['bcc']}")] = seg["ci"]
        self.gsm_known = gsm_known
        self.mark_reest()
        for rec in self.out:
            seg = self.segments[rec["seg"]]
            raw = rec.pop("_gsm", None)
            if raw is not None:
                nbrs = []
                eut = seg["eutran"]
                cfg = seg["eutran_cfg"]
                for rx, idx, b in raw:
                    if eut and cfg and cfg["bits"] == "3 bit" and 31 - len(eut) <= idx <= 30:
                        ear = eut[30 - idx]
                        pci = ((rx & 7) << 6) | b
                        qv = rx >> 3
                        lo = -140 + cfg["off"] + qv * cfg["step"]
                        nb = self.lte_neighbour(pci, ear, lo, None, "LTE")
                        nb["rng"] = f"at least {lo} dBm" if qv == 7 else f"{lo} to {lo + cfg['step']} dBm"
                        nbrs.append(nb)
                    elif idx < len(seg["balist"]):
                        nbrs.append({"rat": "GSM", "f": seg["balist"][idx], "idx": idx, "bsic": f"{b >> 3}-{b & 7}", "lvl": rxlev(rx)})
                    else:
                        nbrs.append({"rat": "GSM", "f": None, "idx": idx, "bsic": f"{b >> 3}-{b & 7}", "lvl": rxlev(rx)})
                rec["nb"] = nbrs
            if rec.pop("_pmr", None):
                for nb in rec["nb"]:
                    if nb["idx"] < len(seg["balist"]):
                        nb["f"] = seg["balist"][nb["idx"]]
            if rec.get("gp"):
                for k, v in rec["gp"].items():
                    if "lvl" in v:
                        dbm = gsm_power_dbm(v["lvl"], seg.get("arfcn"))
                        if dbm is not None:
                            rec["gp"][k] = {**v, "v": f"level {v['lvl']} ({dbm} dBm)"}
            m = rec.pop("_m")
            if m.name == "DCCH-RRCConnectionReconfigurationComplete" and rec.get("key"):
                rec.pop("noise", None)
            if rec.get("c") == "reest":
                rec.pop("noise", None)
            meas = rec.get("m")
            if meas and meas["rat"] == "LTE" and not meas.get("rlf"):
                for nb in rec.get("nb", []):
                    if nb["rat"] == "LTE" and nb.get("f") == seg.get("earfcn") and nb.get("lvl") is not None and nb["lvl"] - meas["lvl"] >= 3:
                        rec.setdefault("iss", []).append(f"Intra-frequency neighbour PCI {nb['pci']} is {nb['lvl'] - meas['lvl']} dB stronger than serving")
                        break

    def mark_reest(self):
        """Keep the messages that belong to one call re-establishment attempt."""
        active = False
        until = 0
        for rec in self.out:
            if rec.get("c") == "reest":
                active = True
                until = rec["t"] + 8000
                rec["key"] = 1
                rec.pop("noise", None)
                continue
            if not active:
                continue
            if rec["t"] > until or rec["n"] in ("Channel Release", "RRCConnectionRelease", "CM Service Reject",
                                                 "RRCConnectionReestablishmentReject", "Disconnect", "Release"):
                if rec["n"] == "CM Service Reject" and rec["t"] <= until:
                    rec["c"] = "reest"
                    rec["key"] = 1
                    rec.pop("noise", None)
                    rec.setdefault("sum", []).append("Call re-establishment rejected")
                active = False
                continue
            if rec["n"] in ("Classmark Change", "GPRS Suspension Request", "Ciphering Mode Command", "Ciphering Mode Complete"):
                rec["c"] = "reest"
                rec["key"] = 1
                rec.pop("noise", None)
                if rec["n"] == "Classmark Change":
                    rec.setdefault("sum", []).append("Sent during call re-establishment")
                if rec["n"].startswith("Ciphering Mode"):
                    rec.setdefault("sum", []).append("During call re-establishment")


def estimate_tx(r: int, common: dict, ded: dict, cell: Cell | None, src: str) -> dict | None:
    def val(store, k):
        e = store.get(k)
        return e["raw"] if e else None
    rs = val(common, "referenceSignalPower")
    if rs is None:
        if not cell or cell.rs is None:
            return None
        rs, src = cell.rs, "system dump"
    pl = float(rs) - r
    out = {"pl": round(pl, 1), "rs": round(float(rs), 1), "src": src}
    p0s, a, p0c = val(common, "p0_NominalPUSCH"), val(common, "alpha"), val(common, "p0_NominalPUCCH")
    if p0s is None or a is None or p0c is None:
        return out
    pmax = float(val(ded, "p_Max") or 23)
    ue_s = float(val(ded, "p0_UE_PUSCH") or 0)
    ue_c = float(val(ded, "p0_UE_PUCCH") or 0)
    pusch1 = float(p0s) + ue_s + ALPHA[a] * pl
    df = val(common, "deltaF_PUCCH_Format1") or "deltaF0"
    dfv = float(df.replace("deltaF", "").replace("_", "-"))
    pucch = float(p0c) + ue_c + pl + dfv
    out.update(
        pusch=round(min(pmax, pusch1), 1),
        pusch3=round(min(pmax, pusch1 + 10 * math.log10(3)), 1),
        pucch=round(min(pmax, pucch), 1),
        pmax=pmax,
        cap=1 if pusch1 + 10 * math.log10(3) >= pmax or pucch >= pmax else 0,
    )
    return out


def attach_power(sides: list[Side], cell_power: dict):
    """Give every LTE message the SIB2 power settings of its serving cell."""
    for side in sides:
        snaps: list[dict] = []
        index: dict[tuple, int] = {}
        for rec in side.out:
            seg = side.segments[rec["seg"]]
            old = side.power_snaps[rec.pop("p")] if "p" in rec else {}
            if seg["rat"] != "LTE":
                continue
            ded = {k: v for k, v in old.items() if "seg" not in v}
            common = side.common_by_seg.get(seg["id"])
            src = "SIB2 of this cell"
            if common is None and seg.get("eci") in cell_power:
                common = cell_power[seg["eci"]]
                src = "SIB2 of this cell seen elsewhere in the L3 logs"
            if common is None:
                cell = side.loc.cell(seg.get("eci"))
                typical = cell_power.get(("carrier", seg.get("earfcn")))
                if cell and typical and cell.rs is not None and abs(cell.rs - float(typical["referenceSignalPower"]["raw"])) <= 1.5:
                    common = dict(typical)
                    common["referenceSignalPower"] = {"k": "Reference signal power", "v": f"{cell.rs:.1f} dBm", "raw": f"{cell.rs:.1f}", "t": None}
                    src = f"typical SIB2 settings of other EARFCN {cell.earfcn} cells in these logs, with reference signal power from the system dump"
            common = common or {}
            merged = {**common, **ded}
            if merged:
                key = (seg["id"], tuple((k, v["t"]) for k, v in merged.items()))
                if key not in index:
                    index[key] = len(snaps)
                    snaps.append({"src": src if common else "", "rows": [{k: v[k] for k in ("k", "v", "t")} for v in merged.values()]})
                rec["p"] = index[key]
            meas = rec.get("m")
            if meas and meas["rat"] == "LTE" and not meas.get("rlf"):
                tx = estimate_tx(meas["lvl"], common, ded, side.loc.cell(seg.get("eci")), src)
                if tx:
                    rec["tx"] = tx
        side.power_out = snaps


# ---------------------------------------------------------------- build

def image_data(path: str) -> str:
    if not path:
        return ""
    p = ROOT / "output" / "plots" / "volte_rca" / Path(path).name
    if not p.exists():
        return ""
    from PIL import Image
    im = Image.open(p).convert("RGB")
    if im.width > 1400:
        im = im.resize((1400, round(im.height * 1400 / im.width)))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=78, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def bullets(text: str) -> list[str]:
    return [ln.lstrip("• ").strip() for ln in (text or "").splitlines() if ln.strip()]


def solutions(text: str) -> list[str]:
    parts = re.split(r"(?:^|\s)\d+\)\s+", text or "")
    return [p.strip() for p in parts if p.strip()]


def build_call(f: dict, by_eci, by_pci, cell_power: dict) -> dict:
    loc = Locator(by_eci, by_pci, f["lat"], f["lon"])
    folder = L3_DIRS[f["call_status"]]
    sid = f["session_id_a"]
    sides = {}
    for s in "AB":
        msgs = read_l3(folder / f"{sid}_{s}.txt", s)
        eci = int(f[f"cell_{s.lower()}"]) if f.get(f"cell_{s.lower()}") else None
        ear = int(f[f"carrier_{s.lower()}"]) if f.get(f"carrier_{s.lower()}") else None
        side = Side(s, msgs, loc, eci, ear)
        side.run()
        sides[s] = side
    attach_power(list(sides.values()), cell_power)
    gsm_known = {**sides["A"].gsm_known, **sides["B"].gsm_known}
    msgs = sorted(sides["A"].out + sides["B"].out, key=lambda r: (r["t"], r["s"]))
    for r in msgs:
        for nb in r.get("nb", []):
            if nb["rat"] == "GSM" and (nb.get("f"), nb.get("bsic")) in gsm_known:
                nb["ci"] = gsm_known[(nb["f"], nb["bsic"])]

    marks = []
    for side, clock in re.findall(r"([AB]) @ (\d{2}:\d{2}:\d{2}\.\d+)", f["drop_fail_side"]):
        ms = clock_ms(clock)
        marks.append({"s": side, "t": ms, "clock": clock})
        cands = [r for r in msgs if r["s"] == side and abs(r["t"] - ms) <= 1500]
        if cands:
            pref = [r for r in cands if r["c"] in ("release", "fail", "reest") or r.get("cause")]
            best = min(pref or cands, key=lambda r: abs(r["t"] - ms))
            best["mark"] = 1
            best.pop("noise", None)

    gsm_bsic = {(ci, arfcn): bsic for (arfcn, bsic), ci in gsm_known.items()}
    segs = {}
    power = {}
    for s, side in sides.items():
        segs[s] = []
        for seg in side.segments:
            item = {k: v for k, v in seg.items() if k not in ("ba", "eutran_cfg") and v not in (None, "", [])}
            if seg["rat"] == "GSM" and seg.get("ncc") is not None:
                item["bsic"] = f"{seg['ncc']}-{seg['bcc']}"
                item.pop("ncc", None)
                item.pop("bcc", None)
            elif seg["rat"] == "GSM" and (seg.get("ci"), seg.get("arfcn")) in gsm_bsic:
                item["bsic"] = gsm_bsic[(seg["ci"], seg["arfcn"])]
            segs[s].append(item)
        power[s] = side.power_out

    for i, r in enumerate(msgs):
        r["i"] = i
        for k in ("sum", "f", "nb", "cfg", "iss"):
            if not r.get(k):
                r.pop(k, None)
        if r.get("tx") is None:
            r.pop("tx", None)

    return {
        "id": f["index"], "status": f["call_status"], "start": f["time"],
        "sidA": str(f["session_id_a"]), "sidB": str(f["session_id_b"]),
        "cat": f["primary_category"], "side": f["drop_fail_side"], "label": f["drop_fail_label"],
        "marks": marks, "root": bullets(f["root_cause"]), "contrib": bullets(f["contributing"]),
        "reest": reest_rca(msgs),
        "solution": solutions(f["solution"]), "intA": bullets(f.get("internal_a")), "intB": bullets(f.get("internal_b")),
        "modeA": f.get("call_mode_a"), "modeB": f.get("call_mode_b"),
        "kpi": {k: (round(f[k], 1) if isinstance(f.get(k), float) else f.get(k)) for k in (
            "start_rsrp_a", "start_rsrp_b", "start_rsrq_a", "start_rsrq_b", "start_sinr_a", "start_sinr_b",
            "min_rsrp_a", "min_rsrp_b", "min_rsrq_a", "min_rsrq_b", "avg_mos", "min_mos")},
        "cellA": int(f["cell_a"]), "cellB": int(f["cell_b"]),
        "lat": f["lat"], "lon": f["lon"],
        "img": image_data(f.get("combo_path", "")),
        "segs": segs, "power": power, "cells": loc.used, "msgs": msgs,
        "ueCodecs": {s: side.codecs_supported for s, side in sides.items()},
    }


def collect_cell_power(findings: list[dict], by_eci: dict[int, Cell]) -> dict:
    out: dict[int, dict] = {}
    for f in findings:
        for s in "AB":
            eci = None
            for m in read_l3(L3_DIRS[f["call_status"]] / f"{f['session_id_a']}_{s}.txt", s):
                if m.tree is None:
                    continue
                if m.name == "BCCH:SCH-SystemInformationBlockType1":
                    eci = m.tree.int("CI")
                if m.tree.has("mobilityControlInfo"):
                    eci = None
                if eci is not None and m.name == "BCCH:SCH-SystemInformation" and m.tree.has("uplinkPowerControlCommon"):
                    src = m.tree.find("radioResourceConfigCommon")
                    vals = {}
                    for key, label, unit in POWER_COMMON:
                        v = m.tree.get(key) if key == "ul_Bandwidth" else src.get(key)
                        if v is not None:
                            vals[key] = {"k": label, "v": pretty_power(key, v, unit), "raw": enum(v), "t": None}
                    out.setdefault(eci, vals)
    groups: dict[int, list[dict]] = {}
    for eci, vals in out.items():
        if eci in by_eci:
            groups.setdefault(by_eci[eci].earfcn, []).append(vals)
    for ear, items in groups.items():
        sig = lambda v: tuple(v[k]["raw"] for k in ("p0_NominalPUSCH", "alpha", "p0_NominalPUCCH"))
        best = max(items, key=lambda v: sum(sig(x) == sig(v) for x in items))
        if sum(sig(x) == sig(best) for x in items) >= 2:
            out[("carrier", ear)] = best
    return out


def main():
    findings = json.loads(FINDINGS.read_text())
    by_eci, by_pci = load_dump()
    cell_power = collect_cell_power(findings, by_eci)
    calls = [build_call(f, by_eci, by_pci, cell_power) for f in findings]
    for c in calls:
        for txt in c["root"] + c["solution"] + c["reest"]:
            assert "…" not in txt and "..." not in txt, txt
        assert c["reest"], c["id"]
    payload = json.dumps({"calls": calls}, separators=(",", ":"), ensure_ascii=False)
    for leak in ("8801847146053", "8801847146055", "470021800543053", "35494961-"):
        assert leak not in payload, leak
    page = TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", html.escape(payload, quote=False))
    APP.parent.mkdir(exist_ok=True)
    APP.write_text(page, encoding="utf-8")
    bundle = OUT.with_suffix(".zip")
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.write(APP, OUT.name)
    print(f"{APP} {APP.stat().st_size / 1e6:.2f} MB, {bundle.name} {bundle.stat().st_size / 1e6:.2f} MB, {sum(len(c['msgs']) for c in calls)} messages")
    for c in calls:
        print(c["id"], c["status"], len(c["msgs"]), "shown", sum(1 for m in c["msgs"] if not m.get("noise")))


if __name__ == "__main__":
    main()
