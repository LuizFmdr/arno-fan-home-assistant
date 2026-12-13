import base64
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

import yaml

import generate as g

ROOT = Path(__file__).resolve().parent
# Reference function values in the researcher's shifted representation.
REFERENCE = {
    "liga_desliga": 0x0C, "luz": 0x04, "desligar_vento": 0xAC,
    **{f"velocidade_{i}": v for i, v in enumerate((2, 0xD0, 0, 0x0E, 6, 0xE0), 1)},
    "brisa": 0xE2, "reversao": 0xA2, "verano": 0xA8, "dormir": 0xA0,
    "timer_1h": 0xA4, "timer_2h": 0x10, "timer_4h": 0x22, "timer_6h": 0x44,
    "timer_8h": 0x64, "timer_cancelar": 0x88, "dormir_alternativo": 0xA0,
}
LONG = {"velocidade_2", "velocidade_6", "verano", "timer_1h", "timer_2h", "dormir_alternativo"}


class TestGenerator(unittest.TestCase):
    def test_all_switches_and_commands(self):
        distinct = set()
        for address in range(16):
            dip = f"{address:04b}"
            for key, value in REFERENCE.items():
                code = g.encode(dip, key)
                self.assertTrue(code.startswith("rf:"))
                data = json.loads(base64.b64decode(code[3:], validate=True))
                burst = struct.unpack("<48H", base64.b64decode(data.pop("data0")))
                self.assertEqual(data, {"ver": "2", "num": 1, "lv": [1], "study_feq": "433.92"})
                self.assertEqual(burst[1:17], (885, 1095) * 8)
                bits = "".join("1" if n > 900 else "0" for n in burst[17:47:2])
                self.assertEqual(bits[:8], "1110" + dip)
                self.assertEqual(int(bits[8:], 2) << 1, value)
                self.assertEqual(burst[-1], 1400 if key in LONG else 400)
                distinct.add(code)
        self.assertEqual(len(distinct), 320)

    def test_every_card(self):
        for alt in (False, True):
            files = g.generate("0101", "ventilador_teste", "remote.test", long_sleep=alt)
            codes = json.loads(files["codes.json"])
            card = yaml.safe_load(files["dashboard.yaml"])
            buttons = [b for row in card["cards"] if row["type"] == "grid" for b in row["cards"]]
            self.assertEqual(len(buttons), 19)
            actual = []
            for b in buttons:
                tap = b["tap_action"]
                self.assertEqual(tap["perform_action"], "remote.send_command")
                self.assertEqual(tap["target"], {"entity_id": "remote.test"})
                self.assertEqual(tap["data"]["num_repeats"], 1)
                actual.extend(tap["data"]["command"])
            del codes["dormir" if alt else "dormir_alternativo"]
            self.assertCountEqual(actual, codes.values())
            test = yaml.safe_load(files["light-test.yaml"])
            self.assertEqual(test["data"]["command"], [codes["luz"]])
            self.assertEqual(test["target"]["entity_id"], "remote.test")

    def test_example_is_reproducible(self):
        files = g.generate("0000", "ventilador_exemplo", "remote.remote_control")
        for filename in ("dashboard.yaml", "light-test.yaml"):
            self.assertEqual((ROOT / "examples" / filename).read_text(encoding="utf-8"), files[filename])

    def test_templates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "samples.json"
            pair = {k: g.encode("0011", k) for k in ("liga_desliga", "velocidade_2")}
            path.write_text(json.dumps(pair))
            templates = g.load_templates(path)
            for k in REFERENCE:
                self.assertEqual(g.encode("1100", k, templates), g.encode("1100", k))
            for wrong in (pair["velocidade_2"], g.encode("0000", "liga_desliga"), "rf:bad!"):
                path.write_text(json.dumps({**pair, "liga_desliga": wrong}))
                with self.assertRaises(ValueError):
                    g.load_templates(path)

    def test_bad_input_and_no_overwrite(self):
        for args in [("000", "fan", "remote.test"), ("0102", "fan", "remote.test"),
                     ("0001", "../fan", "remote.test"), ("0001", "fan", "remote.a\nkey: bad")]:
            with self.assertRaises(ValueError):
                g.generate(*args)
        with tempfile.TemporaryDirectory() as tmp:
            cmd = [sys.executable, str(ROOT / "generate.py"), "--name", "fan", "--dip", "1000", "--out", tmp]
            subprocess.run(cmd, check=True, capture_output=True)
            path = Path(tmp) / "fan" / "codes.json"
            path.write_text("keep")
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(path.read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
