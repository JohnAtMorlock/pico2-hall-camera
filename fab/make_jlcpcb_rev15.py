#!/usr/bin/env python3
"""Build Rev 1.5 JLCPCB fabrication outputs: Gerbers + PTH/NPTH drills zip, BOM, CPL, and 3D STEP."""
import csv
import os
import shutil
import subprocess
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "..", "hardware", "hall_array_8x8.kicad_pcb")
CLI = os.environ.get("KICAD_CLI", "/workspace/pcb-magnetics/bin/kicad-cli")
M3D = os.environ.get("KICAD10_3DMODEL_DIR", "/workspace/weekly-john-lab/kicad-3dmodels/kicad-packages3D")
REV = "1.5"

env = os.environ.copy()
env["KICAD10_3DMODEL_DIR"] = M3D

# 1. Gerbers + split PTH/NPTH Excellon drills + drill maps -> zip
gerb_layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"
with tempfile.TemporaryDirectory(prefix="hall_gerb_") as td:
    subprocess.run(
        [CLI, "pcb", "export", "gerbers", "--layers", gerb_layers, "--subtract-soldermask",
         "--use-drill-file-origin", "-o", td + "/", PCB],
        check=True, env=env, capture_output=True, text=True,
    )
    subprocess.run(
        [CLI, "pcb", "export", "drill", "--format", "excellon", "--drill-origin", "plot",
         "--excellon-units", "mm", "--generate-map", "--map-format", "gerberx2", "-o", td + "/", PCB],
        check=True, env=env, capture_output=True, text=True,
    )
    zip_path = os.path.join(HERE, f"hall_array_8x8_rev{REV}_gerbers.zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fn in sorted(os.listdir(td)):
            zf.write(os.path.join(td, fn), arcname=fn)
    print(f"Gerbers zip: {zip_path} ({len(os.listdir(td))} files)")

# 2. JLCPCB BOM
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
bom_path = os.path.join(HERE, f"hall_array_8x8_rev{REV}_bom.csv")
with open(bom_path, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "MPN", "Qty"])
    for c, fp, refs, mpn, lcsc in rows:
        w.writerow([c, ",".join(refs), fp, lcsc, mpn, len(refs)])
print(f"BOM: {bom_path} ({len(rows)} lines)")

# 3. JLCPCB CPL
pos = "/tmp/hall_array_pos15.csv"
subprocess.run(
    [CLI, "pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "-o", pos, PCB],
    check=True, env=env, capture_output=True, text=True,
)
cpl_path = os.path.join(HERE, f"hall_array_8x8_rev{REV}_cpl.csv")
with open(pos) as f, open(cpl_path, "w", newline="") as o:
    w = csv.writer(o)
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    n = 0
    for r in csv.DictReader(f):
        if r["Ref"] == "U1":
            continue
        rot = float(r["Rot"]) % 360
        w.writerow([r["Ref"], f'{float(r["PosX"]):.4f}mm', f'{float(r["PosY"]):.4f}mm',
                    "Top" if r["Side"] == "top" else "Bottom", f"{rot:.1f}"])
        n += 1
print(f"CPL: {cpl_path} ({n} placements)")

# 4. 3D STEP model export (hard gate: 0 missing 3D models)
step_path = os.path.join(HERE, f"hall_array_8x8_rev{REV}.step")
p = subprocess.run(
    [CLI, "pcb", "export", "step", "--subst-models", "-o", step_path, PCB],
    check=True, env=env, capture_output=True, text=True,
)
combined = (p.stdout or "") + (p.stderr or "")
if "Could not add 3D model" in combined or "File not found" in combined:
    raise RuntimeError("Missing 3D model(s) during STEP export:\n" + combined)
print(f"STEP: {step_path} ({os.path.getsize(step_path) / (1024*1024):.2f} MB, 0 missing 3D models)")
