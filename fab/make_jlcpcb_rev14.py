#!/usr/bin/env python3
"""Write the Rev 1.4 JLCPCB BOM and CPL from the board position export."""
import csv, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "..", "hardware", "hall_array_8x8.kicad_pcb")
CLI = os.environ.get("KICAD_CLI", "kicad-cli")
pos = "/tmp/hall_array_pos14.csv"
subprocess.run([CLI, "pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "-o", pos, PCB], check=True, capture_output=True)
TBD = "TBD (verify before JLCPCB order)"
rows = [
    ("DRV5053OA", "SOT-23", [f"U{i}" for i in range(101, 165)], "DRV5053OAQDBZR", "C165150"),
    ("CD74HC4067PWR", "TSSOP-24", [f"U{i}" for i in range(65, 69)], "CD74HC4067PWR", TBD),
    ("ADS1115IDGSR", "MSOP-10", ["U69"], "ADS1115IDGSR", TBD),
    ("100nF 16V X7R", "0603", [f"C{i}" for i in range(11, 16)] + [f"C{i}" for i in range(101, 109)], "CL10B104KO8NNNC", TBD),
    ("100nF 16V X7R", "0402", [f"C{i}" for i in range(201, 209)], "", TBD),
    ("4.7uF 16V X7R", "0805", ["C16"], "", TBD),
    ("10uF 10V X7R", "0805", ["C17"], "", TBD),
    ("4.7k 1%", "0603", ["R5", "R6"], "RC0603FR-074K7L", TBD),
    ("Raspberry Pi Pico 2 (RP2350A)", "RaspberryPi_Pico_SMD", ["U1"], "SC1631", "DNP / manual post-reflow"),
]
with open(os.path.join(HERE, "hall_array_8x8_rev1.4_bom.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "MPN", "Qty"])
    for c, fp, refs, mpn, lcsc in rows:
        w.writerow([c, ",".join(refs), fp, lcsc, mpn, len(refs)])
with open(pos) as f, open(os.path.join(HERE, "hall_array_8x8_rev1.4_cpl.csv"), "w", newline="") as o:
    w = csv.writer(o)
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    n = 0
    for r in csv.DictReader(f):
        if r["Ref"] == "U1":
            continue
        rot = float(r["Rot"]) % 360
        w.writerow([r["Ref"], f'{float(r["PosX"]):.4f}mm', f'{float(r["PosY"]):.4f}mm', "Top" if r["Side"] == "top" else "Bottom", f"{rot:.1f}"])
        n += 1
print("CPL placements:", n)
