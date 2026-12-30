#!/usr/bin/env python3
"""Adaptive Bogura call-drop and call-fail PowerPoint.

Each call uses as many slides as the analysis needs. Root cause, solution,
call re-establishment, last codec, and the Layer 3 timeline are written in
full. Nothing is shortened with an ellipsis.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from PIL import ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

import build_drop_fail_l3_html as l3

ROOT = Path(__file__).resolve().parent
FINDINGS = ROOT / "output" / "volte_rca_findings.json"
VERSION = "2.68"
DEST = ROOT / "output" / f"Bogura_Call_Drop_and_Fail_v{VERSION}.pptx"

NAVY = RGBColor(0x0F, 0x29, 0x42)
INK = RGBColor(0x1B, 0x27, 0x33)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PAPER = RGBColor(0xF7, 0xF9, 0xFB)
YELLOW = RGBColor(0xF4, 0xD0, 0x3F)
RED = RGBColor(0xC0, 0x39, 0x2B)
ORANGE = RGBColor(0xD3, 0x54, 0x00)
TEAL = RGBColor(0x0B, 0x5F, 0x78)
LINE = RGBColor(0xD5, 0xDD, 0xE4)
MUTED = RGBColor(0x5D, 0x6B, 0x7A)
GREEN = RGBColor(0x1B, 0x7F, 0x3B)

L3_FONT = 6
L3_LINE_H = 0.148
L3_TOP = 1.34
L3_BOTTOM = 7.02
L3_LEFT = 0.11
L3_COL_W = 6.54
L3_GAP = 0.05
L3_TEXT_W = L3_COL_W - 0.08

FONT_REG = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
_FONTS: dict[tuple[int, bool], ImageFont.FreeTypeFont] = {}


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    key = (size, bold)
    if key not in _FONTS:
        path = FONT_BOLD if bold else FONT_REG
        _FONTS[key] = ImageFont.truetype(path, max(1, int(round(size * 96 / 72))))
    return _FONTS[key]


def text_width_in(value: str, size: int, bold: bool = False) -> float:
    # Liberation Sans is the export face. Leave a margin so Calibri stays inside the box.
    return font(size, bold).getlength(value) / 96.0 * 1.08


def box(slide, left, top, width, height, fill, line=None):
    shape = slide.shapes.add_shape(1, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(0.75)
    shape.shadow.inherit = False
    return shape


def text(slide, left, top, width, height, value, size, color, bold=False, align=PP_ALIGN.LEFT, wrap=True):
    shape = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = shape.text_frame
    frame.word_wrap = wrap
    frame.auto_size = None
    frame.margin_left = Emu(0)
    frame.margin_right = Emu(0)
    frame.margin_top = Emu(0)
    frame.margin_bottom = Emu(0)
    lines = str(value).split("\n") or [""]
    for i, line in enumerate(lines):
        paragraph = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        paragraph.alignment = align
        paragraph.space_before = Pt(0)
        paragraph.space_after = Pt(0)
        run = paragraph.add_run()
        run.text = line
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
        run.font.name = "Calibri"
    return shape


def footer(slide, page, pages):
    text(slide, 0.22, 7.18, 6.2, 0.24, "Bogura call drop and call fail", 11, MUTED)
    text(slide, 10.4, 7.18, 2.6, 0.24, f"{page} / {pages}", 11, MUTED, align=PP_ALIGN.RIGHT)


def clock(ms: int) -> str:
    sec, milli = divmod(int(ms), 1000)
    return f"{sec // 3600:02d}:{(sec // 60) % 60:02d}:{sec % 60:02d}.{milli:03d}"


def start_ms(call: dict) -> int:
    stamp = call["start"].split(" ")[1]
    hh, mm, rest = stamp.split(":")
    return int(round((int(hh) * 3600 + int(mm) * 60 + float(rest)) * 1000))


def duration(ms: int) -> str:
    ms = max(0, ms)
    return f"{ms // 60000:02d}:{(ms % 60000) / 1000:04.1f}"


def live(msg: dict) -> bool:
    meas = msg.get("m")
    return bool(meas) and not meas.get("rlf") and not meas.get("invalid")


def side_segment(call: dict, side: str, when: int) -> dict | None:
    found = None
    for msg in call["msgs"]:
        if msg["s"] == side and msg["t"] <= when:
            found = call["segs"][side][msg["seg"]]
    return found


def side_meas(call: dict, side: str, when: int, rat: str | None) -> dict | None:
    last = None
    nxt = None
    for msg in call["msgs"]:
        if msg["s"] != side or not live(msg):
            continue
        if rat and msg["m"].get("rat") != rat:
            continue
        if msg["t"] <= when:
            last = msg
        elif nxt is None and msg["t"] <= when + 1500:
            nxt = msg
    return last or nxt


def timing_km(call: dict, side: str, when: int) -> float | None:
    found = None
    for msg in call["msgs"]:
        if msg["s"] != side or msg["t"] > when + 300:
            continue
        for key, val in msg.get("f") or []:
            if key == "Timing advance":
                hit = re.search(r"about ([0-9.]+) km", str(val))
                if hit:
                    found = float(hit.group(1))
    return found


def coverage_label(rat: str, level) -> str:
    if level is None:
        return "–"
    if rat == "GSM":
        if level < -95:
            return "Weak"
        if level < -85:
            return "Partly weak"
        return "Above limit"
    if level < -120:
        return "Weak"
    if level < -110:
        return "Partly weak"
    return "Above limit"


def codec_used(call: dict, side: str) -> list[dict]:
    return [
        msg for msg in call["msgs"]
        if msg["s"] == side and msg.get("cd") and not msg["cd"].get("dup") and msg["cd"].get("role") != "offer"
    ]


def codec_when(call: dict, side: str) -> int:
    mark = next((item for item in call["marks"] if item["s"] == side), None)
    return mark["t"] if mark else call["marks"][-1]["t"]


def last_codec(call: dict, side: str, when: int) -> dict | None:
    used = [msg for msg in codec_used(call, side) if msg["t"] <= when]
    return used[-1] if used else None


def codec_short(msg: dict | None) -> str:
    if not msg:
        return "Not selected"
    detail = msg["cd"]
    top = detail["list"][0]
    if detail.get("rat") == "GSM" and detail.get("start"):
        rate = f"starts {detail['start']} kbps"
    else:
        rate = top.get("rate") or ""
    where = "2G" if detail.get("rat") == "GSM" else "VoLTE"
    return f"{top['n']} on {where}" + (f" · {rate}" if rate else "")


def codec_findings(call: dict) -> list[str]:
    word = "drop" if call["status"] == "Dropped" else "failure"
    lines = []
    for side in "AB":
        when = codec_when(call, side)
        chosen = last_codec(call, side, when)
        seq = [msg for msg in codec_used(call, side) if msg["t"] <= when]
        later = [msg for msg in codec_used(call, side) if msg["t"] > when]
        if chosen:
            detail = chosen["cd"]
            top = detail["list"][0]
            where = "2G" if detail.get("rat") == "GSM" else "VoLTE"
            line = (
                f"{side} party last codec at the {word} was {top['n']} on {where}, "
                f"set by {chosen['n']} at {clock(chosen['t'])}."
            )
            if detail.get("prev"):
                line += f" It changed from {detail['prev']}."
            if detail.get("rat") == "GSM" and detail.get("start"):
                line += f" The GSM channel started at {detail['start']} kbps."
            if top.get("rate"):
                line += f" Allowed rates were {top['rate']}."
            path = []
            for msg in seq:
                name = msg["cd"]["list"][0]["n"]
                if not path or path[-1] != name:
                    path.append(name)
            if len(path) > 1:
                line += " Codec path was " + " then ".join(path) + "."
        else:
            offers = [
                msg for msg in call["msgs"]
                if msg["s"] == side and msg.get("cd") and msg["cd"].get("role") == "offer" and msg["t"] <= when
            ]
            line = f"{side} party had no selected codec at the {word}."
            if offers:
                names = []
                for item in offers[-1]["cd"]["list"]:
                    if item["n"] not in names:
                        names.append(item["n"])
                line += " The last offer was " + ", ".join(names) + "."
        if later:
            line += f" After the {word}, {later[-1]['cd']['list'][0]['n']} was selected at {clock(later[-1]['t'])}."
        lines.append(line)
    return lines


def summary_reason(call: dict) -> str:
    side = call["marks"][0]["s"]
    when = call["marks"][0]["t"]
    mine = [msg for msg in call["msgs"] if msg["s"] == side and msg["t"] <= when + 200]
    srvcc = any("MobilityFromEUTRA" in msg["n"] for msg in mine)
    handover = any(msg["n"] == "Handover Complete" for msg in mine)
    bye = next((msg for msg in mine if msg["n"] == "SIP BYE" and msg.get("cause")), None)
    interwork = any(msg.get("cause") and "Channel type not implemented" in msg["cause"] for msg in call["msgs"])
    if srvcc and not handover:
        return "SRVCC to 2G failed. Handover Complete was not seen before the call cleared."
    if srvcc and handover and interwork:
        return "Call lost on 2G after SRVCC handover completed. IMS then cleared with Channel type not implemented."
    if srvcc and handover:
        return "Call lost on 2G after SRVCC handover completed."
    if interwork:
        return "SIP BYE with Channel type not implemented after the other party moved to 2G."
    if any(msg["n"] == "RRCConnectionReestablishmentRequest" for msg in call["msgs"]):
        return (
            "Radio link failure. Handover did not protect the call. "
            "B party re-establishment succeeded. A party re-establishment was rejected."
        )
    if bye and "Media Bearer Lost" in bye["cause"]:
        return "VoLTE setup failed. SIP BYE reported Media Bearer Lost."
    if any(msg["n"] == "SIP CANCEL" for msg in mine):
        return "Call failed due to weak coverage. Calling party sent SIP CANCEL before stable VoLTE setup."
    return call["cat"]


def summary_row(call: dict) -> dict:
    mark = call["marks"][0]
    side = mark["s"]
    segment = side_segment(call, side, mark["t"])
    rat = segment.get("rat") if segment else None
    meas = side_meas(call, side, mark["t"], rat)
    level = meas["m"]["lvl"] if meas else None
    quality = meas["m"].get("q") if meas else None
    source = rat or ""
    if level is None and rat == "LTE":
        level = call["kpi"].get(f"start_rsrp_{side.lower()}")
        quality = call["kpi"].get(f"start_rsrq_{side.lower()}")
        source = "LTE start"
    cell = "unknown cell"
    distance = "–"
    if segment and segment.get("rat") == "LTE":
        info = call["cells"].get(segment.get("eci")) or call["cells"].get(str(segment.get("eci")))
        if info and segment.get("eci") is not None:
            cell = f"{info['name']}\nCI {segment['eci']}"
        elif segment.get("eci") is not None:
            cell = f"CI {segment['eci']}"
        else:
            cell = "unknown cell"
        if info and info.get("km") is not None:
            distance = f"{info['km']:.2f} km"
    elif segment and segment.get("rat") == "GSM":
        cell = "2G"
        if segment.get("ci") is not None:
            cell = f"2G\nCI {segment['ci']}"
            if segment.get("arfcn") is not None:
                cell += f"\nARFCN {segment['arfcn']}"
        km = timing_km(call, side, mark["t"])
        if km is not None:
            distance = f"{km:.2f} km TA"
    start = call["kpi"].get(f"start_rsrp_{side.lower()}")
    level_text = ""
    if level is not None:
        level_text = f"{'RxLev' if rat == 'GSM' else 'RSRP'} {level} dBm"
        if source == "LTE start":
            level_text += " at start"
        elif rat == "LTE" and start is not None and start < -120:
            level_text += f" · start {start} dBm"
    if quality is None:
        quality_text = "–"
    elif rat == "GSM":
        quality_text = ">= 5" if quality >= 5 else str(quality)
    else:
        quality_text = f"{float(quality):.1f} dB"
    to_2g = rat == "GSM" or any("MobilityFromEUTRA" in msg["n"] for msg in call["msgs"])
    codec = []
    for party in "AB":
        when = codec_when(call, party)
        chosen = last_codec(call, party, when)
        later = [msg for msg in codec_used(call, party) if msg["t"] > when]
        extra = ""
        if chosen is None and later:
            extra = f"Later {later[-1]['cd']['list'][0]['n']}"
        short = codec_short(chosen).split(" · ")[0]
        codec.append(f"{party} {short}" + (f" · {extra}" if extra else ""))
    return {
        "call": f"Call {call['id']}",
        "session": f"A {call['sidA']}\nB {call['sidB']}",
        "type": "VoLTE to 2G" if to_2g else "VoLTE",
        "result": call["status"],
        "party": " then ".join(item["s"] for item in call["marks"]),
        "time": f"{duration(mark['t'] - start_ms(call))}\n{mark['clock']}",
        "cell": f"{cell}\n{side} party",
        "distance": distance,
        "coverage": coverage_label("GSM" if rat == "GSM" else "LTE", level) + (f"\n{level_text}" if level_text else ""),
        "quality": quality_text,
        "codec": "\n".join(codec),
        "reason": summary_reason(call),
    }


def finish_sentence(value: str) -> str:
    text_value = " ".join(str(value).split())
    text_value = text_value.replace(" — ", ". ").replace("—", ". ")
    text_value = text_value.replace("→", " then ").replace("–", "-")
    text_value = text_value.replace("LTE→GSM", "LTE to GSM").replace("IMS↔CS", "IMS and CS")
    text_value = text_value.replace(" / ", " and ").replace("+", " and ")
    text_value = text_value.replace("dBm@", "dBm at ").replace("RXLEV", "RxLev").replace("RXQUAL", "RxQual")
    text_value = text_value.replace("Post-HO", "After the handover").replace(" HO ", " handover ")
    text_value = re.sub(r"\s+", " ", text_value).replace(" .", ".").strip(" .")
    if text_value and text_value[-1] not in ".!?":
        text_value += "."
    if text_value:
        text_value = text_value[0].upper() + text_value[1:]
    return text_value


def prose_root(finding: dict) -> str:
    status = "Dropped" if str(finding.get("call_status")) == "Dropped" else "Failed"
    verb = "dropped" if status == "Dropped" else "failed"
    lines = []
    for raw in str(finding.get("root_cause") or "").splitlines():
        item = raw.strip().lstrip("• ").strip()
        if not item:
            continue
        item = " ".join(item.replace("→", " then ").replace("—", ". ").replace(" .", ".").replace(" / ", " and ").split())
        ho = re.match(
            r"([AB]): HO to GSM completed \(MobilityFromEUTRA then RR Handover Complete @ ([0-9:.]+)\)",
            item,
        )
        if ho:
            lines.append(
                f"• {ho.group(1)} party handover to GSM completed. "
                f"MobilityFromEUTRA was followed by Handover Complete at {ho.group(2)}."
            )
            continue
        gsm = re.match(
            r"([AB]): on 2G serving RXLEV start (-?\d+) dBm@([0-9:.]+) then worst (-?\d+) dBm@([0-9:.]+) "
            r"RXQUAL (\d+) then last (-?\d+) dBm@([0-9:.]+) \((.+)\)",
            item,
        )
        if gsm:
            note = gsm.group(9)
            if "poor" in note:
                note = "GSM coverage and quality were poor"
            elif "not the main" in note:
                note = "GSM radio was not the main failure"
            lines.append(
                f"• {gsm.group(1)} party on 2G started at RxLev {gsm.group(2)} dBm at {gsm.group(3)}, "
                f"reached worst RxLev {gsm.group(4)} dBm at {gsm.group(5)} with RxQual {gsm.group(6)}, "
                f"and ended at RxLev {gsm.group(7)} dBm at {gsm.group(8)}. {note}."
            )
            continue
        dropped = re.match(r"([AB]): Dropped AFTER call already on GSM via (.+)", item)
        if dropped:
            how = dropped.group(2).replace(" / ", " and ")
            if how == "Call re-establishment then clear":
                how = "call re-establishment, then the call cleared"
            lines.append(
                f"• {dropped.group(1)} party {verb} after the call was already on GSM. The clear was {how}."
            )
            continue
        spoken = {
            "A-side RRC Reestablishment (otherFailure) rejected":
                "A party RRC re-establishment with cause otherFailure was rejected.",
            "VoLTE then SIP BYE. Handover did not protect the call. RLF with poor RSRQ (quality).":
                "The VoLTE call then ended with SIP BYE. Handover did not protect the call. The radio link failed while RSRQ was poor.",
            "A-side RF much worse than B at start. RRCConnectionRelease then SIP CANCEL and Service Unavailable. VoLTE never stable on A.":
                "A party radio was much worse than B party at the start. RRCConnectionRelease was followed by SIP CANCEL and Service Unavailable. VoLTE never became stable on A party.",
            "A-side RF much worse than B at start. RRCConnectionRelease then SIP CANCEL and Service Unavailable. VoLTE never stable on A":
                "A party radio was much worse than B party at the start. RRCConnectionRelease was followed by SIP CANCEL and Service Unavailable. VoLTE never became stable on A party.",
            "After the call was already on GSM, IMS cleared with SIP reason 'Channel type not implemented'. CS/IMS interworking mismatch (not only RF).":
                "After the call was already on GSM, IMS cleared with SIP reason Channel type not implemented. This is a CS and IMS interworking mismatch, and radio alone does not explain it.",
            "B showed Busy/Unavailable.":
                "B party showed Busy or Unavailable.",
            "Failed under severe LTE coverage/quality (RSRP < −120 dBm, low RSRQ/SINR)":
                "The call failed under severe LTE coverage and quality. RSRP was below −120 dBm, and RSRQ and SINR were low.",
            "Calling party sent SIP CANCEL before stable VoLTE setup.":
                "The calling party sent SIP CANCEL before VoLTE setup was stable.",
        }
        key = item.rstrip(".")
        if item in spoken:
            lines.append("• " + spoken[item])
        elif key in spoken:
            lines.append("• " + spoken[key])
        else:
            lines.append("• " + finish_sentence(item))
    return "\n".join(lines) or "No root cause was written for this call."


def prose_contrib(finding: dict) -> str:
    lines = []
    for raw in str(finding.get("contributing") or "").splitlines():
        item = raw.strip().lstrip("• ").strip()
        if item:
            lines.append("• " + finish_sentence(item))
    return "\n".join(lines)


SOLUTION_SENTENCES = {
    "Improve LTE coverage on route cells (avoid late SRVCC under RSRP < −120 dBm).":
        "Improve LTE coverage on the route cells, so SRVCC does not start late while RSRP is below −120 dBm.",
    "Start SRVCC earlier (threshold/margin) while RF still usable.":
        "Start SRVCC earlier, with a threshold and margin that still leave the radio usable.",
    "Fix weak/poor 2G target cells (RXLEV/RXQUAL) so the GSM leg survives after SRVCC.":
        "Fix weak 2G target cells, using RxLev and RxQual, so the GSM leg survives after SRVCC.",
    "For silence/timer: check MGW/IMS media anchoring on SRVCC.":
        "When the call goes silent or a timer expires, check MGW and IMS media anchoring on SRVCC.",
    "Audit SRVCC target BSC/MSC channel-type and AMR/codec mapping (Robi Bogura).":
        "Audit the SRVCC target BSC and MSC channel type and the AMR codec mapping for Robi Bogura.",
    "Fix IMS↔CS interworking so SRVCC does not end with 'Channel type not implemented'.":
        "Fix IMS and CS interworking so SRVCC does not end with Channel type not implemented.",
    "Retune A2/A5 SRVCC thresholds so HO is not late under RSRP < −120 dBm.":
        "Retune the A2 and A5 SRVCC thresholds so handover is not late while RSRP is below −120 dBm.",
    "Validate 2G target RXLEV/RXQUAL after SRVCC":
        "Validate the 2G target RxLev and RxQual after SRVCC.",
    "fix poor GSM cells on the route.":
        "Fix the poor GSM cells on the route.",
    "Neighbour list + A3/A5 HO audit on serving PCI/ECI.":
        "Audit the neighbour list and the A3 and A5 handover settings on the serving PCI and ECI.",
    "Improve dominance / cut interference (RSRQ).":
        "Improve cell dominance and cut interference, so RSRQ recovers.",
    "Review T310/N310 and reestablishment configuration.":
        "Review the T310 and N310 timers and the re-establishment configuration.",
    "Confirm VoLTE QCI1 robustness in mobility.":
        "Confirm that VoLTE QCI1 stays robust during mobility.",
    "Fix A-side coverage hole at fail coordinate (site/RET/power).":
        "Fix the A party coverage hole at the fail location, using site, tilt, or power.",
    "IMS trace for 503/481 and A registration.":
        "Take an IMS trace for SIP 503 and SIP 481, and check A party registration.",
    "Align SIP INVITE timers with RRC.":
        "Align the SIP INVITE timers with RRC.",
    "Retest after RF+IMS fixes.":
        "Retest after the radio and IMS fixes.",
    "Coverage fill-in at fail lat/lon.":
        "Fill the coverage gap at the fail latitude and longitude.",
    "Ensure HO neighbours toward stronger cells.":
        "Make sure handover neighbours point toward stronger cells.",
    "Retest VoLTE setup after RF fix.":
        "Retest VoLTE setup after the radio fix.",
}


def prose_solution(finding: dict) -> str:
    raw = str(finding.get("solution") or "").replace("•", "\n")
    chunks = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        for part in re.split(r"(?=\d+\)\s*)", line):
            part = re.sub(r"^\d+\)\s*", "", part.strip()).strip()
            if part:
                chunks.append(SOLUTION_SENTENCES.get(part) or finish_sentence(part))
    return "\n".join(f"{i}) {item}" for i, item in enumerate(chunks, 1)) or "No solution was written for this call."


def shown_msgs(call: dict) -> list[dict]:
    return [msg for msg in call["msgs"] if not msg.get("noise") or msg.get("mark")]


def cell_label(call: dict, msg: dict) -> str:
    """Cell name and CI together. The system dump has LTE names and no 2G names."""
    segment = call["segs"][msg["s"]][msg["seg"]]
    if segment.get("rat") == "LTE" and segment.get("eci") is not None:
        info = call["cells"].get(segment["eci"]) or call["cells"].get(str(segment["eci"]))
        if info and info.get("name"):
            return f"{info['name']} CI {segment['eci']}"
        return f"CI {segment['eci']}"
    if segment.get("rat") == "GSM" and segment.get("ci") is not None:
        return f"CI {segment['ci']}"
    return ""


def l3_line(call: dict, msg: dict, *, with_cell: bool = True) -> str:
    bits = [clock(msg["t"]), msg.get("d") or "", msg["n"]]
    cause = str(msg.get("cause") or "").strip()
    if cause and cause not in msg["n"] and msg["n"] not in cause:
        bits.append(cause)
    meas = msg.get("m")
    if meas and not meas.get("rlf"):
        if meas.get("rat") == "GSM":
            bits.append(f"RxLev {meas['lvl']} dBm")
            if meas.get("q") is not None:
                bits.append(f"RxQual {meas['q']}")
        else:
            bits.append(f"RSRP {meas['lvl']} dBm")
            if meas.get("q") is not None:
                bits.append(f"RSRQ {float(meas['q']):.1f} dB")
    if msg.get("cd") and not msg["cd"].get("dup") and msg["cd"].get("role") != "offer":
        bits.append("Codec " + msg["cd"]["list"][0]["n"])
    if with_cell:
        label = cell_label(call, msg)
        if label:
            bits.append(label)
    return " ".join(str(bit) for bit in bits if bit)


def fitted_l3_line(call: dict, msg: dict) -> str:
    line = l3_line(call, msg, with_cell=True)
    bold = bool(msg.get("mark"))
    if text_width_in(line, L3_FONT, bold) <= L3_TEXT_W:
        return line
    raise SystemExit(f"L3 line does not fit on one row for call {call['id']}: {line}")


def l3_pages(call: dict) -> list[list[dict]]:
    per = max(8, int((L3_BOTTOM - L3_TOP) / L3_LINE_H))
    msgs = shown_msgs(call)
    return [msgs[i:i + per] for i in range(0, len(msgs), per)] or [[]]


def wrap_lines(value: str, width_in: float, size: int, bold: bool = False) -> list[str]:
    out = []
    for para in str(value).split("\n"):
        para = para.strip()
        if not para:
            continue
        words = para.split()
        current = ""
        for word in words:
            trial = word if not current else current + " " + word
            if current and text_width_in(trial, size, bold) > width_in:
                out.append(current)
                current = word
            else:
                current = trial
        if current:
            out.append(current)
    return out or [""]


def block_height(title: str, body: str, width: float, size: int) -> float:
    lines = wrap_lines(body, width, size)
    return 0.30 + len(lines) * ((size * 1.28) / 72.0) + 0.10


def paginate(blocks: list[tuple[str, str]], width: float, height: float, size: int = 13) -> list[list[tuple[str, str]]]:
    line_h = (size * 1.28) / 72.0
    pages: list[list[tuple[str, str]]] = []
    current: list[tuple[str, str]] = []
    used = 0.0
    for title, body in blocks:
        lines = wrap_lines(body, width, size)
        need = 0.30 + len(lines) * line_h + 0.10
        if need > height:
            chunk: list[str] = []
            chunk_h = 0.30
            part = 1
            for line in lines:
                if chunk and chunk_h + line_h > height - 0.12:
                    if current:
                        pages.append(current)
                        current, used = [], 0.0
                    pages.append([(f"{title}, continued" if part > 1 else title, "\n".join(chunk))])
                    part += 1
                    chunk, chunk_h = [], 0.30
                chunk.append(line)
                chunk_h += line_h
            if chunk:
                if current:
                    pages.append(current)
                    current, used = [], 0.0
                current = [(f"{title}, continued" if part > 1 else title, "\n".join(chunk))]
                used = chunk_h
            continue
        if current and used + need + 0.08 > height:
            pages.append(current)
            current, used = [], 0.0
        current.append((title, body))
        used += need + 0.08
    if current:
        pages.append(current)
    return pages or [[("Analysis", "No analysis text was available for this call.")]]


def analysis_blocks(call: dict, finding: dict) -> list[tuple[str, str]]:
    row = summary_row(call)
    radio = (
        f"The first {call['status'].lower()} party is {call['marks'][0]['s']} at {call['marks'][0]['clock']}. "
        f"Serving cell {row['cell'].replace(chr(10), ', ')}. Distance {row['distance']}. "
        f"Coverage {row['coverage'].replace(chr(10), ', ')}. Quality {row['quality']}. "
        f"{row['reason']}"
    )
    blocks = [
        ("Drop / fail side", side_label(finding.get("drop_fail_label") or call["label"])),
        ("Root cause", prose_root(finding)),
        ("Call re-establishment", "\n".join("• " + item for item in call["reest"])),
        ("Last codec", "\n".join("• " + item for item in codec_findings(call))),
        ("Radio, serving cell, and reason", radio),
        ("Solution", prose_solution(finding)),
    ]
    contrib = prose_contrib(finding)
    if contrib:
        blocks.insert(2, ("Contributing factors", contrib))
    return blocks


def key_l3_lines(call: dict) -> list[str]:
    keys = (
        "MobilityFromEUTRA", "Handover Complete", "Channel Release", "Disconnect",
        "SIP BYE", "SIP CANCEL", "Reestablishment", "Re-Establishment", "Reject", "RLF",
    )
    picked = []
    for msg in shown_msgs(call):
        if not (msg.get("mark") or any(key in msg["n"] for key in keys)):
            continue
        bits = [msg["s"], clock(msg["t"]), msg["n"]]
        if msg.get("cause"):
            bits.append(str(msg["cause"]))
        line = " ".join(bits)
        if text_width_in(line, 9) > 5.05:
            line = " ".join(bits[:3])
        picked.append(line)
    return picked


def fit_prefix(lines: list[str], width: float, height: float, size: int) -> tuple[list[str], list[str]]:
    shown = []
    used = 0.0
    line_h = (size * 1.28) / 72.0
    for index, line in enumerate(lines):
        wrapped = wrap_lines(line, width, size)
        need = len(wrapped) * line_h
        if shown and used + need > height:
            return shown, lines[index:]
        if not shown and need > height:
            return [], lines
        shown.append(line)
        used += need
    return shown, []


def load_calls() -> list[tuple[dict, dict]]:
    findings = json.loads(FINDINGS.read_text())
    by_eci, by_pci = l3.load_dump()
    power = l3.collect_cell_power(findings, by_eci)
    out = []
    for finding in findings:
        call = l3.build_call(finding, by_eci, by_pci, power)
        texts = call["reest"] + codec_findings(call) + [summary_reason(call), prose_root(finding), prose_solution(finding)]
        for sentence in texts:
            if "…" in sentence or "..." in sentence:
                raise SystemExit(f"Shortened analysis text on call {call['id']}: {sentence}")
            if re.search(r"\bYES\b", sentence):
                raise SystemExit(f"Bare YES token on call {call['id']}: {sentence}")
        out.append((call, finding))
    return out


def pack_table(rows: list[dict]) -> list[list[dict]]:
    pages = []
    current = []
    used = 0.0
    limit = 5.35
    for row in rows:
        height = 0.42
        for key, width in (("session", 1.35), ("cell", 1.35), ("coverage", 1.15), ("codec", 1.85), ("reason", 2.09), ("time", 0.85)):
            height = max(height, 0.16 * len(wrap_lines(row[key], width - 0.08, 9)) + 0.10)
        if current and used + height > limit:
            pages.append(current)
            current, used = [], 0.0
        current.append(row)
        used += height
    if current:
        pages.append(current)
    return pages


def side_label(value: str) -> str:
    text_value = str(value).replace("→ then", "then").replace("→", "then")
    return finish_sentence(text_value)


def overview_root_fit(finding: dict) -> tuple[str, str]:
    lines = [line for line in prose_root(finding).splitlines() if line.strip()]
    shown, rest = fit_prefix(lines, 7.05, 2.28, 9)
    if rest and not shown:
        shown, rest = [], lines
    note = ""
    if rest:
        note = "The remaining root-cause sentences are written in full on the next slide."
    body = "\n".join(shown)
    if note:
        body = (body + "\n" + note).strip()
    return body, "\n".join(rest)


def plan(calls: list[tuple[dict, dict]]) -> list[dict]:
    table_pages = pack_table([summary_row(call) for call, _ in calls])
    planned = [{"kind": "title"}]
    for index, rows in enumerate(table_pages, 1):
        planned.append({"kind": "table", "rows": rows, "idx": index, "n": len(table_pages)})
    for call, finding in calls:
        blocks = analysis_blocks(call, finding)
        pages = paginate(blocks, 12.4, 6.20, 13)
        l3s = l3_pages(call)
        _shown, root_rest = overview_root_fit(finding)
        cont = 1 if root_rest else 0
        total = 1 + cont + len(pages) + len(l3s)
        planned.append({"kind": "overview", "call": call, "finding": finding, "part": 1, "parts": total})
        if root_rest:
            planned.append({
                "kind": "rootcont", "call": call, "finding": finding, "body": root_rest,
                "part": 2, "parts": total,
            })
        base = 1 + cont
        for i, page_blocks in enumerate(pages, 1):
            planned.append({
                "kind": "analysis", "call": call, "finding": finding,
                "blocks": page_blocks, "part": base + i, "parts": total, "idx": i, "n": len(pages),
            })
        for i, rows in enumerate(l3s, 1):
            planned.append({
                "kind": "l3", "call": call, "finding": finding, "rows": rows,
                "part": base + len(pages) + i, "parts": total, "idx": i, "n": len(l3s),
            })
    return planned


def draw_title(slide, page, pages):
    box(slide, 0, 0, 13.333, 7.5, NAVY)
    text(slide, 0.55, 2.15, 12.2, 0.6, "Bogura call drop and call fail", 32, WHITE, True)
    text(
        slide, 0.55, 2.95, 12.0, 1.6,
        "Nine Robi calls: three dropped and six failed. Each call uses as many slides as the analysis needs. "
        "Root cause, solution, call re-establishment, last codec, and the Layer 3 timeline are written in full.",
        16, WHITE,
    )
    text(slide, 0.55, 6.55, 8, 0.3, f"Bogura drive test  ·  v{VERSION}", 14, WHITE)
    footer(slide, page, pages)


def draw_table(slide, item, page, pages):
    box(slide, 0, 0, 13.333, 0.52, NAVY)
    text(slide, 0.24, 0.08, 12.6, 0.36, f"Call drop and fail summary    ·    {item['idx']} of {item['n']}", 18, WHITE, True)
    headers = ["Call", "Session", "Type", "Result", "Party", "Time", "Serving cell", "Distance", "Coverage", "Quality", "Last codec", "Reason"]
    widths = [0.62, 1.35, 0.78, 0.72, 0.62, 0.85, 1.35, 0.78, 1.15, 0.70, 1.85, 2.09]
    keys = ["call", "session", "type", "result", "party", "time", "cell", "distance", "coverage", "quality", "codec", "reason"]
    x = 0.16
    y = 0.64
    for header, width in zip(headers, widths):
        box(slide, x, y, width, 0.32, NAVY, LINE)
        text(slide, x + 0.03, y + 0.04, width - 0.06, 0.24, header, 9, WHITE, True, PP_ALIGN.CENTER)
        x += width
    y = 0.96
    for row in item["rows"]:
        height = 0.42
        for key, width in zip(keys, widths):
            height = max(height, 0.16 * len(wrap_lines(row[key], width - 0.08, 9)) + 0.10)
        x = 0.16
        for key, width in zip(keys, widths):
            box(slide, x, y, width, height, WHITE, LINE)
            color = INK
            bold = key in ("result", "coverage", "quality")
            if key == "result":
                color = RED if row[key] == "Dropped" else ORANGE
            if key == "coverage":
                label = row[key].split("\n", 1)[0]
                color = RED if label == "Weak" else ORANGE if label == "Partly weak" else GREEN if label == "Above limit" else INK
            if key == "quality" and (row[key] == ">= 5" or (row[key].startswith("-") and float(row[key].split()[0]) <= -20)):
                color = RED
            text(slide, x + 0.03, y + 0.03, width - 0.06, height - 0.06, row[key], 9, color, bold)
            x += width
        y += height
    note = (
        "Time is the duration from call start to the first drop or fail. Serving cell, coverage, and quality are for the party that failed first. "
        "Last codec is the last selected voice codec on each party at that party's drop or fail. "
        "LTE distance is from the call location to the serving site. An LTE serving cell shows the cell name and CI. A 2G serving cell shows CI, because the system dump has no 2G cell names. A 2G distance is the timing-advance estimate."
    )
    text(slide, 0.18, min(y + 0.08, 6.50), 12.9, 0.62, note, 10, MUTED)
    footer(slide, page, pages)


def draw_overview(slide, item, page, pages):
    call, finding = item["call"], item["finding"]
    accent = ORANGE if call["status"] == "Dropped" else RED
    box(slide, 0, 0, 13.333, 0.52, NAVY)
    box(slide, 0, 0, 0.12, 0.52, accent)
    text(
        slide, 0.24, 0.08, 12.8, 0.36,
        f"Call {call['id']} of 9    ·    {call['status']}    ·    Session {call['sidA']}    ·    {item['part']}/{item['parts']}",
        16, WHITE, True,
    )
    box(slide, 0.18, 0.60, 7.40, 0.50, PAPER, LINE)
    text(slide, 0.28, 0.62, 7.15, 0.16, "Drop / fail side", 11, accent, True)
    text(slide, 0.28, 0.80, 7.15, 0.24, side_label(finding.get("drop_fail_label") or call["label"]), 12, INK)
    combo = Path(str(finding.get("combo_path") or ""))
    if combo.exists():
        slide.shapes.add_picture(str(combo), Inches(0.18), Inches(1.18), Inches(7.40), Inches(3.18))
    else:
        text(slide, 0.28, 1.40, 7.0, 0.4, f"Coverage picture is missing: {combo}", 12, ORANGE)
    root_body, _rest = overview_root_fit(finding)
    box(slide, 0.18, 4.44, 7.40, 2.60, PAPER, LINE)
    text(slide, 0.28, 4.48, 7.15, 0.20, "Root cause", 12, accent, True)
    text(slide, 0.28, 4.72, 7.15, 2.24, root_body, 9, INK)

    panel, panel_w = 7.74, 5.38
    box(slide, panel, 0.60, panel_w, 0.78, PAPER, LINE)
    text(slide, panel + 0.10, 0.64, panel_w - 0.20, 0.18, "When / category", 12, accent, True)
    text(slide, panel + 0.10, 0.84, panel_w - 0.20, 0.48, f"{call['start']}\n{call['cat']}", 11, INK)

    solution = prose_solution(finding)
    sol_lines = wrap_lines(solution, panel_w - 0.24, 11)
    sol_body_h = min(2.15, max(1.20, len(sol_lines) * (11 * 1.28) / 72.0 + 0.08))
    shown_sol, rest_sol = fit_prefix(solution.splitlines(), panel_w - 0.24, sol_body_h, 11)
    sol_text = "\n".join(shown_sol)
    if rest_sol:
        sol_text += "\nThe remaining solution lines are written in full on the analysis slides."
        sol_body_h = min(2.40, sol_body_h + 0.28)
    sol_top = 1.48
    sol_h = 0.24 + sol_body_h
    box(slide, panel, sol_top, panel_w, sol_h, YELLOW, LINE)
    text(slide, panel + 0.10, sol_top + 0.04, panel_w - 0.20, 0.18, "Solution", 12, accent, True)
    text(slide, panel + 0.10, sol_top + 0.26, panel_w - 0.20, sol_body_h - 0.04, sol_text, 11, INK)

    l3_top = sol_top + sol_h + 0.10
    l3_h = 7.04 - l3_top
    box(slide, panel, l3_top, panel_w, l3_h, PAPER, LINE)
    text(slide, panel + 0.10, l3_top + 0.04, panel_w - 0.20, 0.18, "Key L3", 12, accent, True)
    key_lines = key_l3_lines(call)
    usable = l3_h - 0.46
    shown_keys, rest_keys = fit_prefix(key_lines, panel_w - 0.24, usable, 9)
    key_text = "\n".join(shown_keys) if shown_keys else "No key Layer 3 line was selected."
    if rest_keys:
        key_text += "\nEvery remaining Layer 3 message is written in full on the Layer 3 slides."
    text(slide, panel + 0.10, l3_top + 0.26, panel_w - 0.20, l3_h - 0.32, key_text, 9, INK)
    footer(slide, page, pages)
    assert_drop_fail_panel_no_overlap(slide)


def draw_rootcont(slide, item, page, pages):
    call = item["call"]
    accent = ORANGE if call["status"] == "Dropped" else RED
    box(slide, 0, 0, 13.333, 0.52, NAVY)
    box(slide, 0, 0, 0.12, 0.52, accent)
    text(
        slide, 0.24, 0.08, 12.8, 0.36,
        f"Root cause continued    ·    Call {call['id']} of 9    ·    {call['status']}    ·    {item['part']}/{item['parts']}",
        16, WHITE, True,
    )
    box(slide, 0.20, 0.68, 12.92, 6.32, PAPER, LINE)
    text(slide, 0.36, 0.80, 12.5, 0.28, "Root cause", 14, accent, True)
    text(slide, 0.36, 1.16, 12.5, 5.60, item["body"], 14, INK)
    footer(slide, page, pages)


def draw_analysis(slide, item, page, pages):
    call = item["call"]
    accent = ORANGE if call["status"] == "Dropped" else RED
    box(slide, 0, 0, 13.333, 0.52, NAVY)
    box(slide, 0, 0, 0.12, 0.52, accent)
    text(
        slide, 0.24, 0.08, 12.8, 0.36,
        f"Full analysis    ·    Call {call['id']} of 9    ·    {call['status']}    ·    {item['idx']}/{item['n']}    ·    {item['part']}/{item['parts']}",
        16, WHITE, True,
    )
    y = 0.64
    for title, body in item["blocks"]:
        lines = wrap_lines(body, 12.4, 13)
        height = 0.30 + len(lines) * (13 * 1.28) / 72.0 + 0.10
        if y + height > 7.08:
            raise SystemExit(f"Analysis overflow on call {call['id']} page {item['idx']}")
        box(slide, 0.20, y, 12.92, height, PAPER, LINE)
        text(slide, 0.32, y + 0.04, 12.6, 0.22, title, 13, accent, True)
        text(slide, 0.32, y + 0.28, 12.5, height - 0.34, "\n".join(lines), 13, INK)
        y += height + 0.08
    footer(slide, page, pages)


def draw_l3(slide, item, page, pages):
    call = item["call"]
    accent = ORANGE if call["status"] == "Dropped" else RED
    box(slide, 0, 0, 13.333, 0.48, NAVY)
    box(slide, 0, 0, 0.12, 0.48, accent)
    text(
        slide, 0.22, 0.06, 12.9, 0.34,
        f"Layer 3    ·    Call {call['id']} of 9    ·    {call['status']}    ·    A left, B right    ·    L3 {item['idx']}/{item['n']}    ·    {item['part']}/{item['parts']}",
        14, WHITE, True,
    )
    box(slide, 0.11, 0.52, 13.10, 0.50, YELLOW, LINE)
    text(
        slide, 0.20, 0.54, 12.92, 0.46,
        "A party is on the left and B party is on the right, in one time order. Each row shows the cell name and CI. A 2G row shows CI, because the system dump has no 2G cell name. A red row is the drop or fail.",
        11, INK,
    )
    box(slide, L3_LEFT, 1.06, L3_COL_W, 0.22, NAVY, LINE)
    box(slide, L3_LEFT + L3_COL_W + L3_GAP, 1.06, L3_COL_W, 0.22, NAVY, LINE)
    text(slide, L3_LEFT + 0.08, 1.07, L3_COL_W - 0.12, 0.18, "A party", 11, WHITE, True)
    text(slide, L3_LEFT + L3_COL_W + L3_GAP + 0.08, 1.07, L3_COL_W - 0.12, 0.18, "B party", 11, WHITE, True)
    y = L3_TOP
    for msg in item["rows"]:
        if y + L3_LINE_H > L3_BOTTOM + 0.01:
            raise SystemExit(f"L3 overflow on call {call['id']} page {item['idx']}")
        line = fitted_l3_line(call, msg)
        x = L3_LEFT if msg["s"] == "A" else L3_LEFT + L3_COL_W + L3_GAP
        marked = bool(msg.get("mark"))
        if marked:
            box(slide, x, y, L3_COL_W, L3_LINE_H - 0.01, RGBColor(0xFD, 0xED, 0xEC), RED)
        text(slide, x + 0.04, y, L3_COL_W - 0.08, L3_LINE_H, line, L3_FONT, RED if marked else INK, marked, wrap=False)
        y += L3_LINE_H
    footer(slide, page, pages)


def _shape_box(shape) -> tuple[float, float, float, float]:
    left = shape.left / 914400
    top = shape.top / 914400
    return left, top, left + shape.width / 914400, top + shape.height / 914400


def _contains(outer, inner, tol=0.02) -> bool:
    return outer[0] <= inner[0] + tol and outer[1] <= inner[1] + tol and outer[2] + tol >= inner[2] and outer[3] + tol >= inner[3]


def _overlaps(a, b, tol=0.02) -> bool:
    return a[0] < b[2] - tol and b[0] < a[2] - tol and a[1] < b[3] - tol and b[1] < a[3] - tol


def assert_drop_fail_panel_no_overlap(slide, *, panel_left: float = 7.55) -> None:
    boxes = []
    for shape in slide.shapes:
        left, top, right, bottom = _shape_box(shape)
        if right < panel_left or bottom < 0.55 or top > 7.12:
            continue
        if (right - left) < 0.15 or (bottom - top) < 0.08:
            continue
        label = ""
        if getattr(shape, "has_text_frame", False):
            label = (shape.text_frame.text or "").strip().split("\n")[0][:40]
        boxes.append((label or "shape", (left, top, right, bottom)))
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i][1], boxes[j][1]
            if _contains(a, b) or _contains(b, a):
                continue
            if _overlaps(a, b):
                raise SystemExit(f"Drop/Fail panel overlap: '{boxes[i][0]}' overlaps '{boxes[j][0]}'")


def assert_no_ellipsis(prs: Presentation) -> None:
    for index, slide in enumerate(prs.slides, 1):
        for shape in slide.shapes:
            if not getattr(shape, "has_text_frame", False):
                continue
            value = shape.text_frame.text
            if "…" in value or "..." in value:
                raise SystemExit(f"Ellipsis on slide {index}: {value[:180]}")


def assert_boxes_inside(prs: Presentation) -> None:
    for index, slide in enumerate(prs.slides, 1):
        for shape in slide.shapes:
            _left, _top, right, bottom = _shape_box(shape)
            if right > 13.40 or bottom > 7.52:
                raise SystemExit(f"Shape outside slide {index}: right {right:.2f}, bottom {bottom:.2f}")


def build() -> Path:
    calls = load_calls()
    planned = plan(calls)
    pages = len(planned)
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    for page, item in enumerate(planned, 1):
        slide = prs.slides.add_slide(blank)
        if item["kind"] == "title":
            draw_title(slide, page, pages)
        elif item["kind"] == "table":
            draw_table(slide, item, page, pages)
        elif item["kind"] == "overview":
            draw_overview(slide, item, page, pages)
        elif item["kind"] == "rootcont":
            draw_rootcont(slide, item, page, pages)
        elif item["kind"] == "analysis":
            draw_analysis(slide, item, page, pages)
        elif item["kind"] == "l3":
            draw_l3(slide, item, page, pages)
        else:
            raise SystemExit(item["kind"])
    assert_no_ellipsis(prs)
    assert_boxes_inside(prs)
    DEST.parent.mkdir(exist_ok=True)
    prs.save(DEST)
    print(f"{DEST}  {pages} slides")
    for call, finding in calls:
        _body, rest = overview_root_fit(finding)
        print(
            f"Call {call['id']} {call['status']}: {len(paginate(analysis_blocks(call, finding), 12.4, 6.20, 13))} analysis pages, "
            f"{len(l3_pages(call))} L3 pages, {len(shown_msgs(call))} messages, root continued {bool(rest)}"
        )
    return DEST


if __name__ == "__main__":
    build()
