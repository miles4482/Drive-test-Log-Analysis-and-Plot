#!/usr/bin/env python3
"""Separate Bogura drop-call Excel and PPT with full A/B Layer 3.

Only the three Dropped calls are included. The published full workbook and
the full summary deck are left unchanged.

Detail L3 keeps the call setup, handover, and a few coverage samples, then
lists more messages in the 15 seconds before the drop. After a CM
Re-Establishment Request, the report keeps the re-establishment messages
through the clear, with serving cell, neighbour list, RxLev, and the
PUCCH/PUSCH power-control settings. Measured UE Tx power on PUCCH and PUSCH
is not present in the Layer 3 files or the drive logs; the report says that
and writes the last configured power-control values.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import pyxlsb
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

import build_summary_ppt as ppt

ROOT = Path(__file__).resolve().parent
FINDINGS = ROOT / "output" / "volte_rca_findings.json"
L3_DIR = ROOT / "data" / "volte_rca" / "l3_dropped" / "dropped calls_layer3"
DUMP = ROOT / "System DUMP.xlsb"
VERSION = "2.54"
PRE_DROP_SECONDS = 15.0
XLSX = ROOT / "output" / f"Bogura_Drop_Call_Report_v{VERSION}.xlsx"
PPTX = ROOT / "output" / f"Bogura_Drop_Call_Summary_v{VERSION}.pptx"

HDR = re.compile(
    r"^(\d{2}:\d{2}:\d{2}\.\d+)\s+([UD])\s+(\S+)\s+(.+?)\s+"
    r"(LTE|VoIP|GSM|UMTS|WCDMA)\s+([AB])\s+(\d+)\s+(\S+)\s*$",
    re.M,
)
HDR_LOOSE = re.compile(
    r"^(\d{2}:\d{2}:\d{2}\.\d+)\s+([UD])\s+(\S+)\s+(.+)$",
    re.M,
)

NAVY = "0F2942"
INK = "1A1A1A"
WHITE = "FFFFFF"
PAPER = "F7F9FB"
YELLOW = "F4D03F"
RED = "C0392B"
TEAL = "0B5F78"
LINE = "D5DDE4"
ORANGE = "D35400"

POWER_ABSENT = (
    "Measured UE Tx power on PUCCH and PUSCH is not present in the Layer 3 files "
    "or in the drive-test logs. The values below are the last PUCCH and PUSCH "
    "power-control settings received before the drop. They are configured values, "
    "not a measured transmit power."
)


def clock_sec(clock: str) -> float:
    hh, mm, rest = clock.split(":")
    return int(hh) * 3600 + int(mm) * 60 + float(rest)


def rsrp_dbm(raw: int) -> int:
    return int(raw) - 140


def rsrq_db(raw: int) -> float:
    return (int(raw) - 40) / 2.0


def gsm_rxlev_text(raw: str) -> str:
    txt = re.sub(r"\s+", " ", str(raw or "")).strip()
    nums = [int(x) for x in re.findall(r"-?\d+", txt)]
    if "Less" in txt and nums:
        return f"less than {nums[0]} dBm"
    if len(nums) >= 2 and "to" in txt:
        return f"{nums[0]} to {nums[1]} dBm"
    if nums:
        return f"{nums[0]} dBm"
    return txt


def field_value(block: str, name: str) -> str | None:
    # GSM decodes use tabs between words, so compare on normalised spaces.
    text = block.replace("\t", " ")
    m = re.search(rf"{re.escape(name)}\s*:\s*([^\n]+)", text)
    if not m:
        return None
    return re.sub(r"\s+", " ", m.group(1)).strip()


def field_values(block: str, name: str) -> list[str]:
    return [re.sub(r"\s+", " ", m).strip() for m in re.findall(rf"{re.escape(name)}\s*:\s*([^\n]+)", block)]


@dataclass
class DumpCell:
    site: str
    sector: str
    enb: int
    cell_id: int
    pci: int
    earfcn: int
    eutran: str

    @property
    def eci(self) -> int:
        return self.enb * 256 + self.cell_id

    def label(self) -> str:
        return (
            f"{self.site} {self.sector} Cell Id {self.eci} "
            f"PCI {self.pci} EARFCN {self.earfcn}"
        )


@dataclass
class Serving:
    rat: str = ""
    pci: int | None = None
    earfcn: int | None = None
    eci: int | None = None
    enb: int | None = None
    sector: int | None = None
    site: str = ""
    sector_name: str = ""
    gsm_arfcn: int | None = None
    gsm_bsic: str = ""
    gsm_ci: str = ""
    gsm_lac: str = ""
    named: bool = False

    def label(self) -> str:
        if self.rat == "GSM":
            parts = ["GSM"]
            if self.gsm_ci:
                parts.append(f"CI {self.gsm_ci}")
            if self.gsm_lac:
                parts.append(f"LAC {self.gsm_lac}")
            if self.gsm_arfcn is not None:
                parts.append(f"ARFCN {self.gsm_arfcn}")
            if self.gsm_bsic:
                parts.append(f"BSIC {self.gsm_bsic}")
            if len(parts) == 1:
                return "GSM serving cell not yet named in Layer 3"
            return " ".join(parts)
        if self.rat == "LTE":
            parts = ["LTE"]
            if self.site:
                parts.append(self.site)
            if self.sector_name:
                parts.append(self.sector_name)
            if self.eci is not None:
                parts.append(f"Cell Id {self.eci}")
            if self.pci is not None:
                parts.append(f"PCI {self.pci}")
            if self.earfcn is not None:
                parts.append(f"EARFCN {self.earfcn}")
            if len(parts) == 1:
                return "LTE serving cell not yet named in Layer 3"
            if self.eci is None and self.pci is None:
                return "LTE serving cell not yet named in Layer 3"
            if self.eci is None:
                parts.append("Cell Id not yet in Layer 3")
            return " ".join(parts)
        return "Serving cell not yet named in Layer 3"


@dataclass
class Neighbor:
    time: str
    party: str
    rat: str
    serving: str
    neighbor: str
    level: str
    source: str


@dataclass
class L3Row:
    time: str
    party: str
    direction: str
    layer: str
    message: str
    serving: str
    level: str
    neighbors: str
    detail: str
    kind: str = "normal"
    lines: list[str] = field(default_factory=list)


@dataclass
class PowerSnap:
    time: str
    party: str
    values: dict[str, str]


def load_dump() -> tuple[dict[tuple[int, int], DumpCell], dict[tuple[int, int], list[DumpCell]]]:
    by_enb: dict[tuple[int, int], DumpCell] = {}
    by_pci: dict[tuple[int, int], list[DumpCell]] = {}
    with pyxlsb.open_workbook(str(DUMP)) as wb:
        with wb.get_sheet("4G") as sh:
            rows = sh.rows()
            header = [c.v for c in next(rows)]
            idx = {name: i for i, name in enumerate(header)}
            for row in rows:
                vals = [c.v for c in row]
                try:
                    cell = DumpCell(
                        site=str(vals[idx["Site"]] or ""),
                        sector=str(vals[idx["Sector"]] or ""),
                        enb=int(float(vals[idx["eNBId"]])),
                        cell_id=int(float(vals[idx["cellId"]])),
                        pci=int(float(vals[idx["PCI"]])),
                        earfcn=int(float(vals[idx["EARFCN"]])),
                        eutran=str(vals[idx["EUtranCellId"]] or ""),
                    )
                except (TypeError, ValueError):
                    continue
                by_enb[(cell.enb, cell.cell_id)] = cell
                by_pci.setdefault((cell.pci, cell.earfcn), []).append(cell)
    return by_enb, by_pci


def lookup_pci(by_pci: dict[tuple[int, int], list[DumpCell]], pci: int, earfcn: int | None) -> str:
    if earfcn is None:
        return f"PCI {pci}"
    hits = by_pci.get((pci, earfcn)) or []
    if len(hits) == 1:
        return hits[0].label()
    if len(hits) > 1:
        return f"PCI {pci} EARFCN {earfcn} (Cell Id not unique in the dump)"
    return f"PCI {pci} EARFCN {earfcn}"


def apply_dump(serving: Serving, by_enb: dict[tuple[int, int], DumpCell]) -> None:
    if serving.enb is None or serving.sector is None:
        return
    hit = by_enb.get((serving.enb, serving.sector))
    if not hit:
        return
    serving.site = hit.site
    serving.sector_name = hit.sector
    serving.pci = hit.pci
    serving.earfcn = hit.earfcn
    serving.eci = hit.eci


def parse_blocks(path: Path) -> list[tuple[str, str, str, str, str]]:
    text = path.read_text(errors="ignore")
    raw_blocks = re.split(r"(?m)^(?=\d{2}:\d{2}:\d{2}\.\d+\s+[UD]\s+)", text)
    out = []
    for block in raw_blocks:
        if not block.strip():
            continue
        first = block.splitlines()[0]
        m = HDR.match(first)
        if m:
            name = m.group(4).strip()
            out.append((m.group(1), m.group(2), m.group(3), name, block))
            continue
        m = HDR_LOOSE.match(first)
        if not m:
            continue
        rest = m.group(4).strip()
        name = re.split(r"\s{2,}|\t+", rest)[0].strip()
        out.append((m.group(1), m.group(2), m.group(3), name, block))
    return out


def parse_ba(block: str) -> list[int]:
    ordered: list[int] = []
    orig = re.search(r"Original\s+ARFCN\s*:\s*(\d+)", block)
    if orig:
        ordered.append(int(orig.group(1)))
    for m in re.finditer(r"Channel\s*\[\d+\]\s*:\s*(\d+)", block):
        val = int(m.group(1))
        if val not in ordered:
            ordered.append(val)
    for m in re.finditer(r"ARFCN\s+(\d+)\s*:\s*available", block):
        val = int(m.group(1))
        if val not in ordered:
            ordered.append(val)
    return ordered


def parse_eutra_neighbors(block: str, serving: Serving, by_pci, party: str, time: str) -> list[Neighbor]:
    out: list[Neighbor] = []
    # Each neighbour element starts at physCellId inside measResultListEUTRA.
    section = block
    start = block.find("measResultListEUTRA")
    if start < 0:
        return out
    section = block[start:]
    end = section.find("measResultListGERAN")
    if end > 0:
        section = section[:end]
    chunks = re.split(r"physCellId\s*:\s*", section)[1:]
    earfcn = None
    for chunk in chunks:
        pci_m = re.match(r"(\d+)", chunk)
        if not pci_m:
            continue
        pci = int(pci_m.group(1))
        rsrp_m = re.search(r"rsrpResult\s*:\s*(\d+)", chunk)
        rsrq_m = re.search(r"rsrqResult\s*:\s*(\d+)", chunk)
        level = []
        if rsrp_m:
            level.append(f"RSRP {rsrp_dbm(int(rsrp_m.group(1)))} dBm")
        if rsrq_m:
            level.append(f"RSRQ {rsrq_db(int(rsrq_m.group(1))):.1f} dB")
        # Neighbour EARFCN is the measurement-object frequency tracked by the caller
        # and passed in serving.earfcn only for the serving cell. The caller fills
        # the frequency after this function via the measId map; keep PCI here.
        ident = f"PCI {pci}"
        out.append(
            Neighbor(time, party, "LTE", serving.label(), ident, ", ".join(level) or "level not decoded", "MeasurementReport")
        )
    return out


def meas_freq_for_id(state: dict, meas_id: str | None) -> int | None:
    if not meas_id:
        return None
    obj = state["meas_id_to_obj"].get(meas_id)
    if obj is None:
        return None
    return state["obj_freq"].get(obj)


def update_meas_config(block: str, state: dict) -> list[str]:
    notes: list[str] = []
    # Walk measObjectToAddMod entries in order.
    parts = re.split(r"measObjectId\s*:\s*", block)
    for part in parts[1:]:
        id_m = re.match(r"(\d+)", part)
        if not id_m:
            continue
        obj_id = id_m.group(1)
        freq_m = re.search(r"carrierFreq\s*:\s*(\d+)", part)
        if freq_m and "measObjectEUTRA" in part[:400]:
            state["obj_freq"][obj_id] = int(freq_m.group(1))
        geran = re.findall(r"(?:startingARFCN|ARFCN_ValueGERAN\s*\[\d+\]|arfcn)\s*:\s*(\d+)", part, re.I)
        if geran and "GERAN" in part[:500]:
            state["geran_arfcn"][obj_id] = [int(x) for x in geran]
        pcis = re.findall(r"physCellId\s*:\s*(\d+)", part)
        if pcis and "measObjectEUTRA" in part[:800]:
            state["obj_cells"][obj_id] = [int(x) for x in pcis]
    for m in re.finditer(
        r"measId\s*:\s*(\d+)\s*\n\s*measObjectId\s*:\s*(\d+)\s*\n\s*reportConfigId\s*:\s*(\d+)",
        block,
    ):
        state["meas_id_to_obj"][m.group(1)] = m.group(2)
    # Configured neighbour summary
    for obj_id, freq in state["obj_freq"].items():
        cells = state["obj_cells"].get(obj_id) or []
        if cells:
            notes.append(f"LTE neighbour list EARFCN {freq}: PCI " + ", ".join(str(c) for c in cells))
        else:
            notes.append(f"LTE measurement object EARFCN {freq}: no explicit PCI list in this message")
    for obj_id, arfcns in state["geran_arfcn"].items():
        if arfcns:
            notes.append("GERAN neighbour ARFCN list: " + ", ".join(str(a) for a in arfcns))
    # de-dup while keeping order
    seen = set()
    uniq = []
    for n in notes:
        if n not in seen:
            seen.add(n)
            uniq.append(n)
    return uniq


def power_fields(block: str) -> dict[str, str]:
    keys = [
        "p0_NominalPUSCH",
        "alpha",
        "p0_UE_PUSCH",
        "p0_NominalPUCCH",
        "p0_UE_PUCCH",
        "deltaF_PUCCH_Format1",
        "deltaF_PUCCH_Format1b",
        "deltaF_PUCCH_Format2",
        "deltaF_PUCCH_Format2a",
        "deltaF_PUCCH_Format2b",
        "referenceSignalPower",
        "p_Max",
        "periodicPHR_Timer",
        "prohibitPHR_Timer",
        "dl_PathlossChange",
        "MS-TXPWR-MAX-CCH",
        "POWER LEVEL",
    ]
    found = {}
    for key in keys:
        val = field_value(block, key)
        if val:
            found[key] = val
    return found


def cause_text(block: str) -> str:
    for pat in (
        r"releaseCause\s*:\s*([^\n]+)",
        r"Cause\s*:\s*([^\n]+)",
        r'Reason\s*=\s*"?([^"\n;]+)',
        r'text\s*=\s*"([^"]+)"',
    ):
        m = re.search(pat, block, re.I)
        if m:
            return re.sub(r"\s+", " ", m.group(1)).strip()
    return ""


def build_side(
    path: Path,
    party: str,
    by_enb,
    by_pci,
    drop_clock: str,
) -> tuple[list[L3Row], list[Neighbor], PowerSnap | None, dict]:
    serving = Serving()
    state = {
        "meas_id_to_obj": {},
        "obj_freq": {},
        "obj_cells": {},
        "geran_arfcn": {},
        "ba": [],
        "eutran_nbr_freq": [],
    }
    rows: list[L3Row] = []
    neighbors: list[Neighbor] = []
    last_power: dict[str, str] = {}
    last_power_time = ""
    power_before: PowerSnap | None = None
    drop_sec = clock_sec(drop_clock)
    stats = {"messages": 0, "mr_lte": 0, "mr_gsm": 0, "unnamed_rsrp": 0}

    for time, direction, layer, name, block in parse_blocks(path):
        stats["messages"] += 1
        # Serving-cell updates happen on the message that carries the new identity.
        if "mobilityControlInfo" in block and "targetPhysCellId" in block:
            pci = field_value(block, "targetPhysCellId")
            ear = field_value(block, "dl_CarrierFreq")
            serving = Serving(rat="LTE", named=True)
            if pci:
                serving.pci = int(pci)
            if ear:
                serving.earfcn = int(ear)
            # Cell Id arrives on the following SIB1.
            serving.eci = None
        if "SystemInformationBlockType1" in name:
            ci = field_value(block, "CI")
            enb = field_value(block, "Macro eNB ID")
            sec = field_value(block, "Sector ID")
            serving.rat = "LTE"
            serving.named = True
            if ci:
                serving.eci = int(ci)
            if enb:
                serving.enb = int(enb)
            if sec:
                serving.sector = int(sec)
            apply_dump(serving, by_enb)
        if name == "Handover Command" or name.endswith("Handover Command"):
            arfcn = field_value(block, "BCCH ARFCN")
            ncc = field_value(block, "NCC")
            bcc = field_value(block, "BCC")
            serving = Serving(rat="GSM", named=True)
            if arfcn:
                serving.gsm_arfcn = int(arfcn)
            if ncc is not None and bcc is not None:
                serving.gsm_bsic = f"{ncc}-{bcc}"
        if "System Information Type 6" in name:
            serving.rat = "GSM"
            ci = field_value(block, "CI value")
            lac = field_value(block, "LAC")
            if ci:
                serving.gsm_ci = ci
            if lac:
                serving.gsm_lac = lac
            serving.named = True

        ba = parse_ba(block)
        if ba and ("System Information Type 2" in name or "System Information Type 5" in name):
            # SI5 / SI5ter replace the dedicated BA. SI2 is used until SI5 arrives.
            if "System Information Type 5" in name or not state["ba"]:
                if "5ter" in name or "2ter" in name:
                    for a in ba:
                        if a not in state["ba"]:
                            state["ba"].append(a)
                else:
                    state["ba"] = ba

        if "Repeated E-UTRAN Neighbour Cells" in block or "E-UTRAN Neighbour Cell" in block:
            freqs = [int(x) for x in re.findall(r"EARFCN\s*:\s*(\d+)", block)]
            if freqs:
                state["eutran_nbr_freq"] = freqs

        cfg_notes: list[str] = []
        if "measObjectToAddModList" in block or "measIdToAddModList" in block:
            cfg_notes = update_meas_config(block, state)

        pwr = power_fields(block)
        if pwr:
            last_power.update(pwr)
            last_power_time = time
        if clock_sec(time) <= drop_sec and last_power:
            power_before = PowerSnap(last_power_time, party, dict(last_power))

        serving_label = serving.label()
        level = ""
        nbr_bits: list[str] = []
        detail_bits: list[str] = []
        kind = "normal"
        if any(k in name for k in ("GSM", "Measurement Report")) or "GERAN" in block or serving.rat == "GSM":
            if serving.rat == "GSM" or "GSM" in layer or name == "Measurement Report":
                kind = "gsm"
        if any(k in name for k in ("Disconnect", "Channel Release", "BYE", "CANCEL", "ConnectionRelease")):
            kind = "drop"

        if "MeasurementReport" in name:
            stats["mr_lte"] += 1
            meas_id = field_value(block, "measId")
            pcell_rsrp = field_value(block, "rsrpResult")
            # First rsrpResult after measResultPCell is the serving cell.
            pcell = re.search(
                r"measResultPCell\s*\n\s*rsrpResult\s*:\s*(\d+)\s*\n\s*rsrqResult\s*:\s*(\d+)",
                block,
            )
            if pcell:
                level = f"RSRP {rsrp_dbm(int(pcell.group(1)))} dBm, RSRQ {rsrq_db(int(pcell.group(2))):.1f} dB"
            if serving.eci is None and serving.pci is None:
                stats["unnamed_rsrp"] += 1
            freq = meas_freq_for_id(state, meas_id)
            eutra = parse_eutra_neighbors(block, serving, by_pci, party, time)
            for nb in eutra:
                pci = int(nb.neighbor.split()[1])
                nb.neighbor = lookup_pci(by_pci, pci, freq)
                if freq is not None and f"EARFCN {freq}" not in nb.neighbor:
                    nb.neighbor = f"{nb.neighbor} EARFCN {freq}"
                neighbors.append(nb)
                nbr_bits.append(f"{nb.neighbor} {nb.level}")
            if "measResultListGERAN" in block:
                geran_chunks = re.split(r"arfcn\s*:\s*", block)[1:]
                for chunk in geran_chunks:
                    ar_m = re.match(r"(\d+)", chunk)
                    if not ar_m:
                        continue
                    arfcn = int(ar_m.group(1))
                    band = field_value(chunk, "bandIndicator") or ""
                    ncc = field_value(chunk, "networkColourCode DATA") or field_value(chunk, "networkColourCode")
                    bcc = field_value(chunk, "baseStationColourCode DATA") or field_value(chunk, "baseStationColourCode")
                    rssi = field_value(chunk, "rssi")
                    bsic = ""
                    if ncc and bcc:
                        try:
                            bsic = f"{int(ncc, 16)}-{int(bcc, 16)}"
                        except ValueError:
                            bsic = f"{ncc}-{bcc}"
                    rx = ""
                    if rssi:
                        rx = f"RxLev index {rssi} (~{-110 + int(rssi)} dBm)"
                    ident = f"GSM ARFCN {arfcn}"
                    if band:
                        ident += f" {band.split()[0]}"
                    if bsic:
                        ident += f" BSIC {bsic}"
                    nb = Neighbor(time, party, "GERAN", serving_label, ident, rx or "RxLev not decoded", "MeasurementReport")
                    neighbors.append(nb)
                    nbr_bits.append(f"{ident} {nb.level}")
            # SCell reports are other serving frequencies, so they belong in the cell list.
            for m in re.finditer(
                r"servFreqId_r10\s*:\s*(\d+)[\s\S]{0,180}?rsrpResultSCell_r10\s*:\s*(\d+)[\s\S]{0,80}?rsrqResultSCell_r10\s*:\s*(\d+)",
                block,
            ):
                nbr_bits.append(
                    f"SCell index {m.group(1)} RSRP {rsrp_dbm(int(m.group(2)))} dBm, "
                    f"RSRQ {rsrq_db(int(m.group(3))):.1f} dB"
                )
            if not nbr_bits:
                nbr_bits.append("No neighbour cell was reported in this MeasurementReport")
            detail_bits.append(f"measId {meas_id}" if meas_id else "measId not decoded")
            if freq is not None:
                detail_bits.append(f"neighbour frequency EARFCN {freq}")

        elif name == "Measurement Report" or name.endswith("Measurement Report"):
            stats["mr_gsm"] += 1
            kind = "gsm"
            rx = field_value(block, "RXLEV-FULL-SERVING-CELL")
            rq = field_value(block, "RXQUAL-FULL SERVING-CELL")
            if rx:
                level = f"RxLev {gsm_rxlev_text(rx)}"
            if rq:
                level = (level + f", RxQual {rq.split()[0]}").strip(", ")
            if not serving.named:
                stats["unnamed_rsrp"] += 1
            ncell_chunks = re.split(r"RXLEV-NCELL\s*:\s*", block)[1:]
            ba_list = state["ba"]
            for chunk in ncell_chunks:
                rx_n = chunk.splitlines()[0]
                idx_s = field_value(chunk, "BCCH-FREQ-NCELL")
                bsic = field_value(chunk, "BSIC-NCELL")
                ident = "GSM neighbour"
                if idx_s is not None:
                    idx = int(idx_s)
                    if ba_list and 0 <= idx < len(ba_list):
                        ident = f"ARFCN {ba_list[idx]} (BA index {idx})"
                    else:
                        ident = (
                            f"BA index {idx} is outside the decoded GSM BA list"
                            + (f" ({', '.join(str(a) for a in ba_list)})" if ba_list else "")
                        )
                if bsic:
                    ident += f" BSIC {bsic}"
                nb = Neighbor(
                    time, party, "GSM", serving_label, ident, f"RxLev {gsm_rxlev_text(rx_n)}", "Measurement Report"
                )
                neighbors.append(nb)
                nbr_bits.append(f"{ident} {nb.level}")
            if "NO-NCELL-M" in block or not ncell_chunks:
                nbr_bits.append("No neighbour cell measurement result in this GSM Measurement Report")
            if ba_list:
                detail_bits.append("GSM BA neighbour list: " + ", ".join(str(a) for a in ba_list))
            if state["eutran_nbr_freq"]:
                detail_bits.append(
                    "E-UTRAN neighbour EARFCN list: " + ", ".join(str(a) for a in state["eutran_nbr_freq"])
                )

        if cfg_notes:
            nbr_bits.extend(cfg_notes)
            for note in cfg_notes:
                neighbors.append(Neighbor(time, party, "CONFIG", serving_label, note, "configured list", name))
        if ba and ("System Information" in name):
            note = "GSM BA neighbour list: " + ", ".join(str(a) for a in ba)
            nbr_bits.append(note)
            neighbors.append(Neighbor(time, party, "GSM-BA", serving_label, note, "configured list", name))
        if state["eutran_nbr_freq"] and "Measurement Information" in name:
            note = "E-UTRAN neighbour EARFCN list: " + ", ".join(str(a) for a in state["eutran_nbr_freq"])
            nbr_bits.append(note)
            neighbors.append(Neighbor(time, party, "EUTRAN-BA", serving_label, note, "configured list", name))

        if pwr:
            detail_bits.append(
                "Power control: " + ", ".join(f"{k} {v}" for k, v in pwr.items())
            )

        cause = cause_text(block)
        if cause:
            detail_bits.append(cause)

        head = f"{time} {direction} {layer} {name}"
        if level:
            head += f" | serving {serving_label} | {level}"
        elif serving.named and any(k in name for k in ("Handover", "SystemInformation", "System Information", "Reconfiguration")):
            head += f" | serving {serving_label}"
        lines = [head]
        if detail_bits:
            lines.append("  " + " | ".join(detail_bits))
        for bit in nbr_bits:
            lines.append("  NBR " + bit)

        rows.append(
            L3Row(
                time=time,
                party=party,
                direction=direction,
                layer=layer,
                message=name,
                serving=serving_label if (level or serving.named) else "",
                level=level,
                neighbors=" | ".join(nbr_bits),
                detail=" | ".join(detail_bits),
                kind=kind,
                lines=lines,
            )
        )

    return rows, neighbors, power_before, stats


def power_lines(party: str, snap: PowerSnap | None) -> list[str]:
    lines = [f"{party} party. {POWER_ABSENT}"]
    if snap is None or not snap.values:
        lines.append(f"{party} party: no PUCCH or PUSCH power-control setting was decoded before the drop.")
        return lines
    lines.append(f"{party} party last power-control settings at {snap.time}:")
    labels = {
        "p0_NominalPUSCH": "PUSCH p0-NominalPUSCH (dBm)",
        "alpha": "PUSCH alpha",
        "p0_UE_PUSCH": "PUSCH p0-UE-PUSCH (dB)",
        "p0_NominalPUCCH": "PUCCH p0-NominalPUCCH (dBm)",
        "p0_UE_PUCCH": "PUCCH p0-UE-PUCCH (dB)",
        "deltaF_PUCCH_Format1": "PUCCH deltaF format 1",
        "deltaF_PUCCH_Format1b": "PUCCH deltaF format 1b",
        "deltaF_PUCCH_Format2": "PUCCH deltaF format 2",
        "deltaF_PUCCH_Format2a": "PUCCH deltaF format 2a",
        "deltaF_PUCCH_Format2b": "PUCCH deltaF format 2b",
        "referenceSignalPower": "Reference signal power (dBm)",
        "p_Max": "p-Max",
        "periodicPHR_Timer": "Power headroom periodic timer",
        "prohibitPHR_Timer": "Power headroom prohibit timer",
        "dl_PathlossChange": "Power headroom pathloss change",
        "MS-TXPWR-MAX-CCH": "GSM MS TXPWR MAX CCH (commanded maximum, not PUCCH/PUSCH Tx power)",
        "POWER LEVEL": "GSM handover POWER LEVEL (commanded level, not PUCCH/PUSCH Tx power)",
    }
    for key, label in labels.items():
        if key in snap.values:
            lines.append(f"  {label}: {snap.values[key]}")
    missing = [labels[k] for k in ("p0_UE_PUSCH", "p0_UE_PUCCH", "p0_NominalPUSCH", "p0_NominalPUCCH") if k not in snap.values]
    if missing:
        lines.append("  Not decoded before the drop: " + ", ".join(missing))
    return lines


def wrap_line(text: str, width: int = 92) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= width:
        return [text]
    words = text.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if len(trial) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            if len(word) <= width:
                cur = word
            else:
                # Keep the full token. Split only when a single token is wider than the column.
                for i in range(0, len(word), width):
                    piece = word[i : i + width]
                    if i + width < len(word):
                        lines.append(piece)
                    else:
                        cur = piece
                if len(word) % width == 0:
                    cur = ""
    if cur:
        lines.append(cur)
    return lines or [text]


def level_dbm(level: str) -> float | None:
    nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", level or "")]
    if not nums:
        return None
    return nums[0]


def is_paging(row: L3Row) -> bool:
    return "Paging" in row.message


def is_reconfig_complete(row: L3Row) -> bool:
    return "ReconfigurationComplete" in row.message


def is_key_message(row: L3Row) -> bool:
    name = row.message
    keys = (
        "SIP",
        "INVITE",
        "PRACK",
        "BYE",
        "CANCEL",
        "MobilityFromEUTRA",
        "Handover",
        "Re-Establishment",
        "Reestablishment",
        "Immediate Assignment",
        "Disconnect",
        "Channel Release",
        "Service Reject",
        "ConnectionRelease",
        "RRCConnectionRequest",
        "RRCConnectionSetup",
        "RRCConnectionRelease",
    )
    return any(k in name for k in keys)


def is_geran_config(row: L3Row) -> bool:
    blob = " ".join(row.lines) + " " + (row.neighbors or "") + " " + (row.detail or "")
    return "RRCConnectionReconfiguration" in row.message and "GERAN" in blob


def is_measurement(row: L3Row) -> bool:
    return "MeasurementReport" in row.message or row.message == "Measurement Report"


def reestablishment_time(rows: list[L3Row]) -> float | None:
    times = [
        clock_sec(r.time)
        for r in rows
        if "Re-Establishment" in r.message or "Reestablishment" in r.message
    ]
    return min(times) if times else None


def clear_end_time(rows: list[L3Row], drop_sec: float) -> float:
    times = [
        clock_sec(r.time)
        for r in rows
        if clock_sec(r.time) >= drop_sec - 0.05
        and any(k in r.message for k in ("Disconnect", "Channel Release", "BYE", "ConnectionRelease"))
    ]
    if times:
        return max(times) + 0.4
    return drop_sec + 4.0


def sample_measurements(rows: list[L3Row], before_sec: float) -> set[int]:
    """Keep the first, worst, and last measurement of each party before the pre-drop window."""
    picked: set[int] = set()
    meas = [(i, r) for i, r in enumerate(rows) if is_measurement(r) and clock_sec(r.time) < before_sec and r.level]
    if not meas:
        return picked
    picked.add(meas[0][0])
    picked.add(meas[-1][0])
    worst = min(meas, key=lambda item: level_dbm(item[1].level) if level_dbm(item[1].level) is not None else 0)
    picked.add(worst[0])
    return picked


def select_rows(rows: list[L3Row], dense_start: float, dense_end: float) -> list[L3Row]:
    samples = sample_measurements(rows, dense_start)
    kept: list[L3Row] = []
    for i, row in enumerate(rows):
        sec = clock_sec(row.time)
        if dense_start <= sec <= dense_end:
            if is_paging(row) or is_reconfig_complete(row):
                continue
            kept.append(row)
            continue
        if sec > dense_end:
            continue
        if i in samples or is_key_message(row) or is_geran_config(row):
            kept.append(row)
    return kept


def window_rca_lines(party: str, rows: list[L3Row], dense_start: float, dense_end: float, drop_clock: str) -> list[str]:
    window = [r for r in rows if dense_start <= clock_sec(r.time) <= dense_end]
    meas = [r for r in window if is_measurement(r) and r.level]
    lines = [f"{party} party pre-drop RCA through the clear. First drop time is {drop_clock}."]
    if meas:
        last = meas[-1]
        worst = min(meas, key=lambda r: level_dbm(r.level) if level_dbm(r.level) is not None else 0)
        lines.append(f"{party} last level {last.time}: serving {last.serving or 'not named'} | {last.level}")
        lines.append(f"{party} neighbour list is written on each measurement row in this window.")
        lines.append(f"{party} worst level in this window {worst.time}: serving {worst.serving or 'not named'} | {worst.level}")
    else:
        lines.append(f"{party} party: no measurement report was decoded in the pre-drop window.")
    reest = [r for r in window if "Re-Establishment" in r.message or "Reestablishment" in r.message]
    if reest:
        lines.append(
            f"{party} sent {reest[0].message} at {reest[0].time}. "
            "The messages after that request are listed through the clear."
        )
        reject = next((r for r in window if "Service Reject" in r.message), None)
        assigned = next((r for r in window if "Immediate Assignment" in r.message), None)
        cleared = next((r for r in window if "Channel Release" in r.message or "Disconnect" in r.message), None)
        if assigned:
            lines.append(f"{party} Immediate Assignment at {assigned.time}: {assigned.detail or assigned.message}")
        if reject:
            lines.append(f"{party} CM Service Reject at {reject.time}: {reject.detail or 'cause not decoded'}")
        if cleared:
            lines.append(f"{party} clear at {cleared.time}: {cleared.message}. {cleared.detail}".strip())
    else:
        lines.append(f"{party} party: no CM Re-Establishment Request was decoded before the clear at {drop_clock}.")
        cleared = next((r for r in window if "Channel Release" in r.message or "Disconnect" in r.message or "BYE" in r.message), None)
        if cleared:
            lines.append(f"{party} clear at {cleared.time}: {cleared.message}. {cleared.detail}".strip())
    return lines


def short_power_lines(party: str, power_lines_in: list[str]) -> list[str]:
    keep = [
        line for line in power_lines_in
        if any(k in line for k in ("PUSCH p0-NominalPUSCH", "PUSCH p0-UE-PUSCH", "PUCCH p0-NominalPUCCH", "PUCCH p0-UE-PUCCH", "Not decoded", "GSM handover POWER LEVEL", "GSM MS TXPWR"))
    ]
    return [
        f"{party} party after re-establishment. Measured PUCCH and PUSCH Tx power is not in the logs.",
        *keep,
    ]


def timeline_rows(
    a_rows: list[L3Row],
    b_rows: list[L3Row],
    power_a: list[str],
    power_b: list[str],
    drop_clock: str,
    dense_start: float,
    rca_a: list[str],
    rca_b: list[str],
    reest_a: float | None,
    reest_b: float | None,
) -> list[tuple[str, str, str]]:
    events: list[tuple[float, int, str, list[str], str]] = []
    for row in a_rows:
        events.append((clock_sec(row.time), 0, "A", row.lines, row.kind))
    for row in b_rows:
        events.append((clock_sec(row.time), 1, "B", row.lines, row.kind))
    events.sort(key=lambda x: (x[0], x[1]))
    inserted_window = False
    inserted_reest = False
    reest_times = [t for t in (reest_a, reest_b) if t is not None]
    reest_sec = min(reest_times) if reest_times else None
    display: list[tuple[str, str, str]] = []

    def add_block(party: str, lines: list[str], kind: str) -> None:
        for line in lines:
            for piece in wrap_line(line):
                display.append((party, piece, kind))

    for sec, _ord, party, lines, kind in events:
        if not inserted_window and sec >= dense_start:
            add_block("A", ["Pre-drop window. More messages are listed from here to the clear."] + rca_a + power_a, "power")
            add_block("B", ["Pre-drop window. More messages are listed from here to the clear."] + rca_b + power_b, "power")
            inserted_window = True
        if reest_sec is not None and not inserted_reest and sec >= reest_sec:
            add_block("A", short_power_lines("A", power_a), "power")
            add_block("B", short_power_lines("B", power_b), "power")
            inserted_reest = True
        for line in lines:
            for piece in wrap_line(line):
                display.append((party, piece, kind))
    if not inserted_window:
        add_block("A", rca_a + power_a, "power")
        add_block("B", rca_b + power_b, "power")
    return display


def style_header(ws, row, ncol, fill):
    for col in range(1, ncol + 1):
        cell = ws.cell(row, col)
        cell.font = Font(name="Calibri", size=10, bold=True, color=WHITE)
        cell.fill = PatternFill("solid", fgColor=fill)
        cell.alignment = Alignment(wrap_text=True, vertical="center")


def write_excel(calls: list[dict]) -> None:
    wb = Workbook()
    thin = Border(
        left=Side(style="thin", color=LINE),
        right=Side(style="thin", color=LINE),
        top=Side(style="thin", color=LINE),
        bottom=Side(style="thin", color=LINE),
    )
    wrap = Alignment(wrap_text=True, vertical="top")

    ws = wb.active
    ws.title = "Drop call summary"
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = None
    ws.page_setup.orientation = "landscape"
    ws["A1"] = "Bogura drop-call report"
    ws["A1"].font = Font(name="Calibri", size=16, bold=True, color=NAVY)
    ws.merge_cells("A1:G1")
    ws["A2"] = (
        "This workbook contains the three Dropped calls only. "
        "Detail L3 keeps call setup and handover, then lists more messages in the 15 seconds before the drop and after re-establishment. "
        "Each RSRP or RxLev names the serving cell. "
        "The full neighbour list is included. "
        + POWER_ABSENT
    )
    ws["A2"].alignment = wrap
    ws.merge_cells("A2:G2")
    ws.row_dimensions[2].height = 48
    headers = [
        "Call",
        "Time",
        "Session A",
        "Session B",
        "Drop order",
        "Root cause",
        "Solution",
    ]
    for c, h in enumerate(headers, 1):
        ws.cell(4, c, h)
    style_header(ws, 4, len(headers), NAVY)
    for i, call in enumerate(calls):
        f = call["finding"]
        values = [
            i + 1,
            f.get("time"),
            f.get("session_id_a"),
            f.get("session_id_b"),
            f.get("drop_fail_label"),
            f.get("root_cause"),
            f.get("solution"),
        ]
        for c, v in enumerate(values, 1):
            cell = ws.cell(5 + i, c, v)
            cell.alignment = wrap
            cell.font = Font(name="Calibri", size=10, color=INK)
            cell.border = thin
        ws.row_dimensions[5 + i].height = 90
    widths = [8, 22, 16, 16, 42, 70, 55]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # Charts sit on their own sheet so no picture covers text.
    chart = wb.create_sheet("Drop charts")
    chart.sheet_view.showGridLines = False
    chart.freeze_panes = None
    chart["A1"] = "RSRP charts for the three dropped calls"
    chart["A1"].font = Font(name="Calibri", size=14, bold=True, color=NAVY)
    row = 3
    for i, call in enumerate(calls):
        f = call["finding"]
        chart.cell(row, 1, f"Drop {i + 1}  Session {f.get('session_id_a')}  {f.get('time')}")
        chart.cell(row, 1).font = Font(name="Calibri", size=12, bold=True, color=NAVY)
        combo = Path(str(f.get("combo_path") or ""))
        if combo.exists():
            img = XLImage(str(combo))
            img.width = 720
            img.height = 280
            chart.add_image(img, f"A{row + 1}")
        row += 18

    pws = wb.create_sheet("Power before drop")
    pws.sheet_view.showGridLines = False
    pws.freeze_panes = None
    pws["A1"] = POWER_ABSENT
    pws["A1"].alignment = wrap
    pws.merge_cells("A1:E1")
    pws.row_dimensions[1].height = 36
    ph = ["Call", "Party", "Last setting time", "Parameter", "Value"]
    for c, h in enumerate(ph, 1):
        pws.cell(3, c, h)
    style_header(pws, 3, len(ph), NAVY)
    pr = 4
    for i, call in enumerate(calls):
        for party, snap in (("A", call["power_a"]), ("B", call["power_b"])):
            if snap is None or not snap.values:
                pws.cell(pr, 1, i + 1)
                pws.cell(pr, 2, party)
                pws.cell(pr, 3, "")
                pws.cell(pr, 4, "Measured PUCCH/PUSCH Tx power")
                pws.cell(pr, 5, "Not present in the Layer 3 files or the drive-test logs")
                pr += 1
                continue
            pws.cell(pr, 1, i + 1)
            pws.cell(pr, 2, party)
            pws.cell(pr, 3, snap.time)
            pws.cell(pr, 4, "Measured PUCCH/PUSCH Tx power")
            pws.cell(pr, 5, "Not present in the Layer 3 files or the drive-test logs")
            pr += 1
            for key, val in snap.values.items():
                pws.cell(pr, 1, i + 1)
                pws.cell(pr, 2, party)
                pws.cell(pr, 3, snap.time)
                pws.cell(pr, 4, key)
                pws.cell(pr, 5, val)
                pr += 1
    for col, w in enumerate([10, 10, 22, 42, 70], 1):
        pws.column_dimensions[get_column_letter(col)].width = w
    for r in range(4, pr):
        for c in range(1, 6):
            pws.cell(r, c).alignment = wrap
            pws.cell(r, c).font = Font(name="Calibri", size=10)
            pws.cell(r, c).border = thin

    for i, call in enumerate(calls):
        f = call["finding"]
        lws = wb.create_sheet(f"Drop {i + 1} L3")
        lws.sheet_view.showGridLines = False
        lws.freeze_panes = None
        lws["A1"] = (
            f"Drop {i + 1} Layer 3. Session A {f.get('session_id_a')} and session B {f.get('session_id_b')}. "
            f"{f.get('drop_fail_label')}. Early messages are the call setup, handover, and coverage samples. "
            f"The 15 seconds before the drop, and the messages after re-establishment, are listed in full with the neighbour list and power-control settings."
        )
        lws["A1"].alignment = wrap
        lws.merge_cells("A1:I1")
        lws.row_dimensions[1].height = 32
        headers = [
            "Time",
            "Party",
            "Dir",
            "Layer",
            "Message",
            "Serving cell",
            "RSRP or RxLev",
            "Neighbour list",
            "Detail",
        ]
        for c, h in enumerate(headers, 1):
            lws.cell(3, c, h)
        style_header(lws, 3, len(headers), NAVY)
        rr = 4
        merged = sorted(call["selected_a"] + call["selected_b"], key=lambda r: (clock_sec(r.time), r.party))
        for item in merged:
            values = [
                item.time,
                item.party,
                item.direction,
                item.layer,
                item.message,
                item.serving,
                item.level,
                item.neighbors,
                item.detail,
            ]
            for c, v in enumerate(values, 1):
                cell = lws.cell(rr, c, None if v == "" else v)
                cell.alignment = wrap
                cell.font = Font(name="Calibri", size=9, color=RED if item.kind == "drop" else (TEAL if item.kind == "gsm" else INK))
                cell.border = thin
            # Height grows with neighbour text so the full list stays visible.
            text_len = len(item.neighbors or "") + len(item.detail or "") + len(item.serving or "")
            lws.row_dimensions[rr].height = min(409, max(18, 15 * (1 + text_len // 70)))
            rr += 1
        for col, w in enumerate([14, 8, 8, 12, 42, 46, 32, 70, 55], 1):
            lws.column_dimensions[get_column_letter(col)].width = w

        nws = wb.create_sheet(f"Drop {i + 1} neighbours")
        nws.sheet_view.showGridLines = False
        nws.freeze_panes = None
        nws["A1"] = (
            f"Drop {i + 1} neighbour list in the pre-drop window and after re-establishment, "
            "for A party and B party."
        )
        nws["A1"].font = Font(name="Calibri", size=12, bold=True, color=NAVY)
        nh = ["Time", "Party", "RAT", "Serving cell", "Neighbour", "Level", "Source"]
        for c, h in enumerate(nh, 1):
            nws.cell(3, c, h)
        style_header(nws, 3, len(nh), NAVY)
        nr = 4
        for nb in sorted(call["neighbors_window"], key=lambda n: (clock_sec(n.time), n.party)):
            vals = [nb.time, nb.party, nb.rat, nb.serving, nb.neighbor, nb.level, nb.source]
            for c, v in enumerate(vals, 1):
                cell = nws.cell(nr, c, v)
                cell.alignment = wrap
                cell.font = Font(name="Calibri", size=9)
                cell.border = thin
            nr += 1
        for col, w in enumerate([14, 8, 12, 46, 70, 36, 28], 1):
            nws.column_dimensions[get_column_letter(col)].width = w

    XLSX.parent.mkdir(parents=True, exist_ok=True)
    wb.save(XLSX)


def add_text(slide, left, top, width, height, text, size, color, bold=False):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = "Calibri"
    return box


def build_ppt(calls: list[dict]) -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # Plan the deck first so each footer can show the real page count.
    # Slides are added once. The shared drop/fail helpers add their own slide.
    planned: list[dict] = []
    planned.append({"kind": "title"})
    planned.append({"kind": "summary"})
    for i, call in enumerate(calls):
        planned.append({"kind": "rca", "call": call, "ordinal": i + 1})
        planned.append({"kind": "power", "call": call, "ordinal": i + 1})
        rows = call["display"]
        per = 36
        pages_rows = [rows[n : n + per] for n in range(0, len(rows), per)] or [[]]
        for pi, page_rows in enumerate(pages_rows, 1):
            planned.append(
                {
                    "kind": "l3",
                    "call": call,
                    "ordinal": i + 1,
                    "rows": page_rows,
                    "l3_idx": pi,
                    "l3_n": len(pages_rows),
                }
            )
        planned.append({"kind": "full", "call": call, "ordinal": i + 1})

    pages = len(planned)
    for page, item in enumerate(planned, 1):
        if item["kind"] == "rca":
            f = item["call"]["finding"]
            slide = ppt._drop_fail_slide(prs, f, item["ordinal"], len(calls), page, pages, part=1, parts=3)
            for shape in slide.shapes:
                if not getattr(shape, "has_text_frame", False):
                    continue
                if "Every remaining L3 message is written in full on the following slides." in shape.text_frame.text:
                    for paragraph in shape.text_frame.paragraphs:
                        for run in paragraph.runs:
                            if "Every remaining L3 message" in run.text:
                                run.text = "Setup, handover, and the pre-drop messages are on the following slides."
            continue
        if item["kind"] == "full":
            f = item["call"]["finding"]
            ppt._drop_fail_full_text_slide(prs, f, item["ordinal"], len(calls), page, pages, part=3, parts=3)
            continue
        slide = prs.slides.add_slide(blank)
        if item["kind"] == "title":
            ppt._box(slide, 0, 0, prs.slide_width, prs.slide_height, ppt.NAVY)
            add_text(slide, 0.5, 2.2, 12.2, 0.6, "Bogura drop-call report", 32, ppt.WHITE, True)
            add_text(
                slide, 0.5, 3.0, 12.2, 1.4,
                "Three dropped calls. Detail L3 keeps setup and handover, then lists more messages in the 15 seconds before the drop and after re-establishment, with serving cell, neighbour list, and PUCCH / PUSCH power-control settings.",
                16, ppt.WHITE,
            )
            add_text(slide, 0.5, 6.6, 8, 0.3, "Bogura drive test", 14, ppt.WHITE)
        elif item["kind"] == "summary":
            ppt._box(slide, 0, 0, prs.slide_width, Inches(0.56), ppt.NAVY)
            add_text(slide, 0.28, 0.10, 12.5, 0.36, "Drop call summary", 20, ppt.WHITE, True)
            y = 0.75
            add_text(slide, 0.28, y, 12.6, 0.7, POWER_ABSENT, 12, ppt.INK)
            y = 1.55
            for i, call in enumerate(calls):
                f = call["finding"]
                text = (
                    f"Drop {i + 1}. {f.get('time')}. Session A {f.get('session_id_a')}, session B {f.get('session_id_b')}. "
                    f"{f.get('drop_fail_label')}. {f.get('primary_category')}."
                )
                ppt._box(slide, Inches(0.28), Inches(y), Inches(12.7), Inches(1.15), ppt.PAPER, ppt.LINE)
                add_text(slide, 0.40, y + 0.08, 12.4, 0.98, text, 13, ppt.INK)
                y += 1.28
            ppt._footer(slide, page, pages)
        elif item["kind"] == "power":
            ppt._box(slide, 0, 0, prs.slide_width, Inches(0.50), ppt.NAVY)
            f = item["call"]["finding"]
            add_text(
                slide, 0.24, 0.08, 12.6, 0.34,
                f"PUCCH and PUSCH power before drop    ·    Drop {item['ordinal']} of {len(calls)}    ·    Session {f.get('session_id_a')}",
                16, ppt.WHITE, True,
            )
            add_text(slide, 0.28, 0.62, 12.7, 0.7, POWER_ABSENT, 13, ppt.INK)
            left_lines = item["call"]["power_lines_a"]
            right_lines = item["call"]["power_lines_b"]
            ppt._box(slide, Inches(0.22), Inches(1.45), Inches(6.35), Inches(5.45), ppt.PAPER, ppt.LINE)
            ppt._box(slide, Inches(6.75), Inches(1.45), Inches(6.35), Inches(5.45), ppt.PAPER, ppt.LINE)
            add_text(slide, 0.34, 1.52, 6.1, 0.28, "A party", 14, ppt.NAVY, True)
            add_text(slide, 6.87, 1.52, 6.1, 0.28, "B party", 14, ppt.NAVY, True)
            add_text(slide, 0.34, 1.88, 6.1, 4.85, "\n".join(left_lines), 11, ppt.INK)
            add_text(slide, 6.87, 1.88, 6.1, 4.85, "\n".join(right_lines), 11, ppt.INK)
            ppt._footer(slide, page, pages)
        elif item["kind"] == "l3":
            f = item["call"]["finding"]
            ppt._box(slide, 0, 0, prs.slide_width, Inches(0.46), ppt.NAVY)
            add_text(
                slide, 0.20, 0.06, 12.8, 0.34,
                f"Detail L3    ·    Drop {item['ordinal']} of {len(calls)}    ·    Session {f.get('session_id_a')}"
                f"    ·    A | B time order    ·    L3 {item['l3_idx']}/{item['l3_n']}",
                14, ppt.WHITE, True,
            )
            note = (
                "A party is left and B party is right, in time order. Early rows are setup, handover, and coverage samples. "
                "From 15 seconds before the drop, and after re-establishment, more messages are listed with serving cell, neighbour list, and power-control settings."
            )
            ppt._box(slide, Inches(0.16), Inches(0.50), Inches(13.02), Inches(0.48), ppt.YELLOW, ppt.LINE)
            add_text(slide, 0.24, 0.52, 12.84, 0.44, note, 10, ppt.INK)
            ppt._box(slide, Inches(0.16), Inches(1.02), Inches(6.45), Inches(0.22), ppt.NAVY, ppt.LINE)
            ppt._box(slide, Inches(6.71), Inches(1.02), Inches(6.45), Inches(0.22), ppt.NAVY, ppt.LINE)
            add_text(slide, 0.24, 1.02, 6.2, 0.20, "A party", 11, ppt.WHITE, True)
            add_text(slide, 6.79, 1.02, 6.2, 0.20, "B party", 11, ppt.WHITE, True)
            y = 1.28
            line_h = 0.155
            for side, text, kind in item["rows"]:
                if y + line_h > 7.05:
                    raise SystemExit(f"L3 overflow on drop {item['ordinal']} page {item['l3_idx']}")
                color = ppt.INK
                bold = False
                if kind == "drop":
                    color, bold = ppt.DROP_RED, True
                elif kind == "gsm":
                    color, bold = ppt.GSM_INK, True
                elif kind == "power":
                    color, bold = ppt.ORANGE, True
                x = 0.16 if side == "A" else 6.71
                if kind == "drop":
                    ppt._box(slide, Inches(x), Inches(y), Inches(6.45), Inches(line_h - 0.01), RGBColor(0xFD, 0xED, 0xEC), ppt.DROP_RED)
                box = add_text(slide, x + 0.04, y, 6.37, line_h, text, 8, color, bold)
                box.text_frame.word_wrap = False
                y += line_h
            ppt._footer(slide, page, pages)

    PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(PPTX)
    print(f"Wrote {PPTX} slides={pages}", flush=True)


def main() -> None:
    findings = json.loads(FINDINGS.read_text())
    dropped = [f for f in findings if str(f.get("call_status") or "").lower().startswith("drop")]
    if len(dropped) != 3:
        raise SystemExit(f"Expected 3 dropped calls, found {len(dropped)}")
    by_enb, by_pci = load_dump()
    calls = []
    for finding in dropped:
        sid_a = int(finding["session_id_a"])
        sid_b = int(finding["session_id_b"])
        drop_clock = str(finding.get("drop_fail_clock") or "")
        path_a = L3_DIR / f"{sid_a}_A.txt"
        path_b = L3_DIR / f"{sid_a}_B.txt"
        if not path_a.exists() or not path_b.exists():
            raise SystemExit(f"Missing L3 for {sid_a} / {sid_b}")
        rows_a, nbr_a, power_a, stats_a = build_side(path_a, "A", by_enb, by_pci, drop_clock)
        rows_b, nbr_b, power_b, stats_b = build_side(path_b, "B", by_enb, by_pci, drop_clock)
        if stats_a["messages"] != len(rows_a) or stats_b["messages"] != len(rows_b):
            raise SystemExit("Parsed message count does not match written rows")
        lines_a = power_lines("A", power_a)
        lines_b = power_lines("B", power_b)
        drop_sec = clock_sec(drop_clock)
        all_rows = rows_a + rows_b
        dense_end = clear_end_time(all_rows, drop_sec)
        dense_start = drop_sec - PRE_DROP_SECONDS
        reest_a = reestablishment_time(rows_a)
        reest_b = reestablishment_time(rows_b)
        selected_a = select_rows(rows_a, dense_start, dense_end)
        selected_b = select_rows(rows_b, dense_start, dense_end)
        rca_a = window_rca_lines("A", rows_a, dense_start, dense_end, drop_clock)
        rca_b = window_rca_lines("B", rows_b, dense_start, dense_end, drop_clock)
        display = timeline_rows(
            selected_a, selected_b, lines_a, lines_b, drop_clock, dense_start, rca_a, rca_b, reest_a, reest_b
        )
        window_neighbors = [
            nb for nb in (nbr_a + nbr_b) if dense_start <= clock_sec(nb.time) <= dense_end
        ]
        print(
            f"Drop session {sid_a}: selected A {len(selected_a)}/{len(rows_a)} "
            f"B {len(selected_b)}/{len(rows_b)} window neighbours {len(window_neighbors)} "
            f"display rows {len(display)}",
            flush=True,
        )
        calls.append(
            {
                "finding": finding,
                "rows_a": rows_a,
                "rows_b": rows_b,
                "selected_a": selected_a,
                "selected_b": selected_b,
                "neighbors": nbr_a + nbr_b,
                "neighbors_window": window_neighbors,
                "power_a": power_a,
                "power_b": power_b,
                "power_lines_a": lines_a,
                "power_lines_b": lines_b,
                "display": display,
                "stats_a": stats_a,
                "stats_b": stats_b,
            }
        )
    write_excel(calls)
    print(f"Wrote {XLSX}", flush=True)
    build_ppt(calls)


if __name__ == "__main__":
    main()
