#!/usr/bin/env python3
"""Offline Arno VX13 generator for Tuya Local. No network or Home Assistant access."""
import argparse
import base64
import json
from pathlib import Path
import re
import struct

# Independent implementation based on @josepetridelima's VX13 measurements.
# See PROTOCOL.md for attribution, timing assumptions and verification status.
# Each tuple contains the seven function bits and the separate trailing pulse.
COMMANDS = {
    "liga_desliga": ("0000110", False),
    "luz": ("0000010", False),
    "desligar_vento": ("1010110", False),
    "velocidade_1": ("0000001", False),
    "velocidade_2": ("1101000", True),
    "velocidade_3": ("0000000", False),
    "velocidade_4": ("0000111", False),
    "velocidade_5": ("0000011", False),
    "velocidade_6": ("1110000", True),
    "brisa": ("1110001", False),
    "reversao": ("1010001", False),
    "verano": ("1010100", True),
    "dormir": ("1010000", False),  # Unknown ending. Try one variant at a time.
    "timer_1h": ("1010010", True),
    "timer_2h": ("0001000", True),
    "timer_4h": ("0010001", False),
    "timer_6h": ("0100010", False),
    "timer_8h": ("0110010", False),
    "timer_cancelar": ("1000100", False),
    "dormir_alternativo": ("1010000", True),
}
GROUPS = [
    ("", 3, [
        ("liga_desliga", "Liga / desliga", "power"),
        ("luz", "Luz", "lightbulb-outline"),
        ("desligar_vento", "Parar vento", "fan-off"),
    ]),
    ("Velocidade", 3, [
        (f"velocidade_{i}", f"Vel. {i}", f"numeric-{i}-circle-outline")
        for i in range(1, 7)
    ]),
    ("Modos", 2, [
        ("brisa", "Brisa", "weather-windy"),
        ("reversao", "Reversão", "swap-horizontal"),
        ("verano", "Verano", "white-balance-sunny"),
        ("dormir", "Dormir (ZZZ)", "power-sleep"),
    ]),
    ("Temporizador", 3, [
        (f"timer_{h}h", f"{h} h", "timer-outline") for h in (1, 2, 4, 6, 8)
    ] + [("timer_cancelar", "Cancelar", "timer-off-outline")]),
]


def b64(data):
    return base64.b64encode(data).decode("ascii")


def frame(dip, key):
    if not re.fullmatch("[01]{4}", dip):
        raise ValueError("DIP must be four bits in switch order 1 to 4")
    function, long_end = COMMANDS[key]
    return "1110" + dip + function, long_end


def synthetic(long_end):
    # Nominal timings in microseconds. No personal captures in this project.
    pulses = [4500 if long_end else 5500] + [885, 1095] * 8
    pulses += [1400, 600] * 3 + [400, 1600] * 12
    pulses.append(1400 if long_end else 400)
    return pulses, "433.92"


def unpack(code):
    """Read one Tuya RF v2 burst and check it against the VX13 pulse ranges."""
    if not isinstance(code, str) or not code.startswith("rf:"):
        raise ValueError("Expected an rf: string")
    data = json.loads(base64.b64decode(code[3:], validate=True))
    if not isinstance(data, dict) or (data.get("ver"), data.get("num"), data.get("lv")) != ("2", 1, [1]):
        raise ValueError("Expected a single Tuya RF v2 burst with lv [1]")
    freq = data["study_feq"]
    if not isinstance(freq, str) or not re.fullmatch(r"433[.][0-9]{1,4}", freq):
        raise ValueError("Expected a 433 MHz VX13 capture")
    pulses = list(struct.unpack("<48H", base64.b64decode(data["data0"], validate=True)))
    if not 3800 <= pulses[0] <= 8000:
        raise ValueError("Unexpected frame gap")
    for i in range(1, 17, 2):
        if not (750 <= pulses[i] <= 1000 and 1000 <= pulses[i + 1] <= 1250):
            raise ValueError("Unexpected preamble")
    bits = ""
    for i in range(17, 48, 2):
        one = pulses[i] > 900
        lo, hi = (1200, 1550) if one else (270, 560)
        if not lo <= pulses[i] <= hi:
            raise ValueError("Unexpected data pulse")
        if i < 47 and not 1800 <= pulses[i] + pulses[i + 1] <= 2200:
            raise ValueError("Unexpected bit duration")
        bits += "1" if one else "0"
    if not bits.startswith("1110"):
        raise ValueError("Unexpected VX13 prefix")
    return bits[:15], bits[-1] == "1", pulses, freq


def load_templates(path):
    """Accept just the two required samples. Do not pass extra metadata through."""
    samples = json.loads(Path(path).read_text(encoding="utf-8"))
    result = {}
    addresses = set()
    for key in ("liga_desliga", "velocidade_2"):
        bits, ending, pulses, freq = unpack(samples[key])
        addresses.add(bits[4:8])
        if frame(bits[4:8], key) != (bits, ending):
            raise ValueError(f"Capture labeled {key} has the wrong function or ending")
        result[ending] = (pulses, freq)
    if len(addresses) != 1:
        raise ValueError("The two reference captures must come from the same fan")
    return result


def encode(dip, key, templates=None):
    bits, ending = frame(dip, key)
    original, freq = synthetic(ending) if templates is None else templates[ending]
    t = original.copy()
    # The fixed 1110 prefix supplies one measured pair of each type.
    for i, bit in enumerate(bits):
        at = 17 + 2 * i
        if (t[at] > 900) != (bit == "1"):
            src = 17 if bit == "1" else 23
            t[at:at + 2] = original[src:src + 2]
    payload = {"num": 1, "ver": "2", "study_feq": freq,
               "data0": b64(struct.pack("<48H", *t)), "lv": [1]}
    code = "rf:" + b64(json.dumps(payload, separators=(",", ":")).encode("ascii"))
    if unpack(code)[:2] != (bits, ending):
        raise ValueError("RF round trip failed")
    return code


def dashboard(name, entity, codes, long_sleep=False):
    lines = ["type: vertical-stack", "cards:", "  - type: heading",
             "    heading: " + json.dumps(name.replace("_", " ").title()),
             "    heading_style: title", "    icon: mdi:ceiling-fan"]
    for title, columns, buttons in GROUPS:
        if title:
            lines += ["  - type: heading", f"    heading: {title}", "    heading_style: subtitle"]
        lines += ["  - type: grid", f"    columns: {columns}", "    square: false", "    cards:"]
        for key, label, icon in buttons:
            if key == "dormir" and long_sleep:
                key = "dormir_alternativo"
            lines.extend([
                "      - type: button", "        name: " + json.dumps(label, ensure_ascii=False),
                f"        icon: mdi:{icon}", "        icon_height: 28px",
                "        show_state: false", "        hold_action:", "          action: none",
                "        tap_action:", "          action: perform-action",
                "          perform_action: remote.send_command", "          target:",
                f"            entity_id: {entity}", "          data:", "            command:",
                f'              - "{codes[key]}"', "            num_repeats: 1",
            ])
    return "\n".join(lines) + "\n"


def generate(dip, name, entity, templates=None, long_sleep=False):
    if not re.fullmatch("[a-z][a-z0-9_]*", name):
        raise ValueError("Use a lowercase name such as ventilador_sala")
    if not re.fullmatch(r"remote\.[a-z0-9_]+", entity):
        raise ValueError("Use a remote entity ID such as remote.my_rm6")
    codes = {key: encode(dip, key, templates) for key in COMMANDS}
    light = (f"action: remote.send_command\ntarget:\n  entity_id: {entity}\n"
             f'data:\n  command:\n    - "{codes["luz"]}"\n  num_repeats: 1\n')
    return {"dashboard.yaml": dashboard(name, entity, codes, long_sleep),
            "light-test.yaml": light, "codes.json": json.dumps(codes, indent=2) + "\n"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dip", required=True, help="Four switches in order, ON=1, OFF=0")
    parser.add_argument("--name", required=True, help="Fan slug, e.g. ventilador_sala")
    parser.add_argument("--entity", default="remote.remote_control", help="Tuya Local remote entity")
    parser.add_argument("--templates", type=Path, help="Local JSON with two known-good rf: values")
    parser.add_argument("--long-sleep", action="store_true", help="Use the experimental long ZZZ ending")
    parser.add_argument("--out", type=Path, default=Path("output"), help="Parent output directory")
    args = parser.parse_args()
    try:
        samples = load_templates(args.templates) if args.templates else None
        files = generate(args.dip, args.name, args.entity, samples, args.long_sleep)
        dest = args.out / args.name
        dest.mkdir(parents=True, exist_ok=False)
        for filename, text in files.items():
            (dest / filename).write_text(text, encoding="utf-8")
    except FileExistsError:
        parser.error("Output exists. Use a new --name or --out to protect your previous files.")
    except (OSError, KeyError, TypeError, ValueError, struct.error) as exc:
        parser.error(str(exc))
    print(f"Created {dest} with a light test, dashboard card and RF codes. No signals sent.")


if __name__ == "__main__":
    main()
