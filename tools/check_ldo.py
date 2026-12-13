#!/usr/bin/env python3
"""Check the 5 V LDO power stage (docs/superpowers/specs/2026-12-13-5v-ldo-design.md) and EEPROM decoupling."""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCH = ROOT / "MCU Datalogger.kicad_sch"
BASELINE = ROOT / "docs/superpowers/plans/baseline.net"
CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
CHANGED_NETS = {"/Vcc", "GND"}


def parse_netlist(text):
    nets = {}
    for m in re.finditer(r'\(net\s+\(code "\d+"\)\s+\(name "([^"]*)"\)(.*?)(?=\n\t\t\(net\s|\n\t\)\n)', text, re.S):
        nets[m.group(1)] = set(re.findall(r'\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', m.group(2)))
    values = dict(re.findall(r'\(comp\s+\(ref "([^"]+)"\)\s+\(value "([^"]*)"\)', text))
    return nets, values


def norm_value(v):
    return v.replace(" ", "").replace("Κ", "k").replace("K", "k").replace("µ", "u").replace("Ω", "").lower()


def main():
    with tempfile.TemporaryDirectory() as tmp:
        net_path, erc_path = Path(tmp, "n.net"), Path(tmp, "erc.json")
        subprocess.run([CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", net_path, SCH],
                       check=True, capture_output=True)
        subprocess.run([CLI, "sch", "erc", "--format", "json", "--severity-all", "-o", erc_path, SCH],
                       capture_output=True)
        nets, values = parse_netlist(net_path.read_text())
        erc = json.loads(erc_path.read_text())

    fails = []

    def net_has(name, nodes):
        missing = set(nodes) - nets.get(name, set())
        if missing:
            fails.append(f"net {name} missing {sorted(missing)}")

    net_has("/VBAT", {("BT1", "1"), ("D3", "2")})
    net_has("/VIN", {("D3", "1"), ("U5", "3"), ("C6", "1")})
    net_has("/Vcc", {("U5", "2"), ("C7", "1"), ("C8", "1"), ("C9", "1")})
    net_has("GND", {("U5", "1"), ("C6", "2"), ("C7", "2"), ("BT1", "2"), ("C8", "2"), ("C9", "2")})
    if ("BT1", "1") in nets.get("/Vcc", set()):
        fails.append("BT1+ still on /Vcc: regulator bypassed")

    for ref, want in [("U5", "mcp1703a-5002"), ("D3", "ss14"), ("C6", "1uf"), ("C7", "10uf"), ("R7", "10k"),
                      ("C8", "100nf"), ("C9", "100nf")]:
        if norm_value(values.get(ref, "")) != want:
            fails.append(f"{ref} value {values.get(ref)!r}, want {want}")

    for sheet in erc["sheets"]:
        for v in sheet["violations"]:
            if v["severity"] == "error":
                fails.append(f"ERC error {v['type']}: {[i['description'] for i in v['items']]}")

    base_nets, _ = parse_netlist(BASELINE.read_text())
    by_nodes = {frozenset(n) for n in nets.values()}
    for name, nodes in base_nets.items():
        if name not in CHANGED_NETS and frozenset(nodes) not in by_nodes:
            fails.append(f"existing net {name} changed")
    for name in CHANGED_NETS:
        lost = base_nets[name] - {("BT1", "1")} - nets.get(name, set())
        if lost:
            fails.append(f"net {name} lost {sorted(lost)}")

    for f in fails:
        print(f)
    print("OK" if not fails else f"{len(fails)} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
