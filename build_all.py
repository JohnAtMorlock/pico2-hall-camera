#!/usr/bin/env python3
"""Single-command deterministic rebuild pipeline for Pico 2 8x8 Hall Camera (Rev 1.5).

Regenerates in order:
  1. Schematic + self-contained symbol library (make_hall_array_sch.py)
  2. Schematic Aesthetic/Geometric + ERC QA gate (kicad-schematic-linter: 0 violations, 0 ERC errors/warnings)
  3. 4-layer PCB + project rules (make_hall_array_pcb.py)
  4. PCB DRC + schematic parity QA gate (0 errors, 0 warnings, 0 unconnected, 0 parity issues)
  5. Fabrication outputs: Gerbers + PTH/NPTH drills zip, JLCPCB BOM/CPL, 3D STEP (0 missing 3D models)
  6. KiCad 2D schematic, 4-layer 2D copper composite, and KiCad 3D top/bottom renders
  7. ngspice worst-case corners + sim_metrics.json + fig06_ltspice_corners.png
  8. A4 PDF Design Report (DESIGN_REPORT.pdf) & DFM Report (DFM_REPORT.pdf)
"""
import json
import os
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
HW = os.path.join(ROOT, "hardware")
FAB = os.path.join(ROOT, "fab")
DOCS = os.path.join(ROOT, "docs")
FIGS = os.path.join(DOCS, "figures")
LINT_DIR = os.path.join(HW, "schematic-lint")

PY = os.environ.get("PCB_PY", "/workspace/pcb-magnetics/bin/py")
KPY = os.environ.get("KICAD_PY", "/workspace/pcb-magnetics/bin/kpy")
CLI = os.environ.get("KICAD_CLI", "/workspace/pcb-magnetics/bin/kicad-cli")
SYS_PY = os.environ.get("SYS_PY", "python3")
M3D = os.environ.get("KICAD10_3DMODEL_DIR", "/workspace/weekly-john-lab/kicad-3dmodels/kicad-packages3D")
LINTER_ROOT = os.environ.get("KICAD_SCH_LINTER", "/workspace/kicad-schematic-linter")

SCH = os.path.join(HW, "hall_array_8x8.kicad_sch")
PCB = os.path.join(HW, "hall_array_8x8.kicad_pcb")

env = os.environ.copy()
env["KICAD_CLI"] = CLI
env["KICAD10_3DMODEL_DIR"] = M3D


def run(cmd, label, extra_env=None):
    print(f"\n==> {label}")
    e = env.copy()
    if extra_env:
        e.update(extra_env)
    subprocess.run(cmd, check=True, env=e)


def render_2d_and_3d():
    os.makedirs(FIGS, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="hall_viz_") as td:
        # 2D schematic PNG (from PDF via pdftoppm for crisp stroked text)
        sch_pdf = os.path.join(td, "sch.pdf")
        run([CLI, "sch", "export", "pdf", "-o", sch_pdf, SCH], "Export 2D schematic PDF")
        run(["pdftoppm", "-png", "-r", "150", "-singlefile", sch_pdf, os.path.join(td, "sch")], "Rasterize schematic PNG")
        Image.open(os.path.join(td, "sch.png")).save(os.path.join(FIGS, "fig00c_schematic.png"))

        # 4-layer 2D copper composite PNG
        panels = [
            ("F.Cu + F.SilkS + Edge.Cuts", "F.Cu,F.SilkS,Edge.Cuts"),
            ("In1.Cu (Solid GND Plane)", "In1.Cu,Edge.Cuts"),
            ("In2.Cu (Split +3V3 / +5V_VBUS)", "In2.Cu,Edge.Cuts"),
            ("B.Cu (Return Routing + GND Pour)", "B.Cu,B.SilkS,Edge.Cuts"),
        ]
        imgs = []
        for title, layers in panels:
            p_pdf = os.path.join(td, f"{len(imgs)}.pdf")
            subprocess.run(
                [CLI, "pcb", "export", "pdf", "--layers", layers, "-o", p_pdf, PCB],
                check=True, env=env, capture_output=True,
            )
            base = os.path.join(td, f"l_{len(imgs)}")
            subprocess.run(["pdftoppm", "-png", "-r", "180", "-singlefile", p_pdf, base], check=True)
            im = Image.open(base + ".png").convert("RGB")
            # tight crop around non-white board bbox
            bg = Image.new("RGB", im.size, (255, 255, 255))
            diff = im.point(lambda p: 255 if p < 250 else 0).convert("L")
            bbox = diff.getbbox()
            if bbox:
                pad = 24
                bbox = (max(0, bbox[0]-pad), max(0, bbox[1]-pad), min(im.width, bbox[2]+pad), min(im.height, bbox[3]+pad))
                im = im.crop(bbox)
            imgs.append((title, im))

        w = max(im.width for _, im in imgs)
        h = max(im.height for _, im in imgs)
        hdr = 42
        pad = 20
        canvas = Image.new("RGB", (2 * w + 3 * pad, 2 * (h + hdr) + 3 * pad), (255, 255, 255))
        draw = ImageDraw.Draw(canvas)
        for idx, (title, im) in enumerate(imgs):
            r, c = divmod(idx, 2)
            ox = pad + c * (w + pad)
            oy = pad + r * (h + hdr + pad)
            draw.text((ox + 8, oy + 10), title, fill=(20, 20, 20))
            canvas.paste(im, (ox + (w - im.width) // 2, oy + hdr))
        canvas.save(os.path.join(FIGS, "fig00b_pcb_4layers.png"))

        # KiCad 3D top studio render (white background)
        top_rgba = os.path.join(td, "top.png")
        run([
            CLI, "pcb", "render", "--side", "top", "--quality", "high",
            "--background", "transparent", "--perspective", "--floor",
            "--use-board-stackup-colors",
            "--width", "1800", "--height", "1200", "--zoom", "1.15",
            "--rotate", "-32,0,-18",
            "--light-top", "0.85", "--light-side", "0.55", "--light-camera", "0.45",
            "-o", top_rgba, PCB,
        ], "Render KiCad 3D top hero view")
        im_top = Image.open(top_rgba).convert("RGBA")
        bg_top = Image.new("RGBA", im_top.size, (255, 255, 255, 255))
        Image.alpha_composite(bg_top, im_top).convert("RGB").save(os.path.join(FIGS, "fig00_pcb_3d_render.png"))

        # KiCad 3D bottom studio render (white background, upright silkscreen)
        bot_rgba = os.path.join(td, "bot.png")
        run([
            CLI, "pcb", "render", "--side", "bottom", "--quality", "high",
            "--background", "transparent", "--perspective", "--floor",
            "--use-board-stackup-colors",
            "--width", "1800", "--height", "1200", "--zoom", "1.02",
            "--rotate", "28,0,18",
            "--light-bottom", "0.85", "--light-side", "0.55", "--light-camera", "0.50",
            "-o", bot_rgba, PCB,
        ], "Render KiCad 3D bottom view")
        im_bot = Image.open(bot_rgba).convert("RGBA")
        bg_bot = Image.new("RGBA", im_bot.size, (255, 255, 255, 255))
        Image.alpha_composite(bg_bot, im_bot).convert("RGB").save(os.path.join(FIGS, "fig00_pcb_3d_back.png"))


def main():
    # 1. Schematic
    run([PY, os.path.join(HW, "scripts", "make_hall_array_sch.py")], "1. Generate Rev 1.5 schematic + symbol library")

    # 2. Schematic Linter + ERC Gate
    os.makedirs(os.path.join(LINT_DIR, "overlays"), exist_ok=True)
    lint_json = os.path.join(LINT_DIR, "hall_array_8x8_lint.json")
    lint_txt = os.path.join(LINT_DIR, "hall_array_8x8_summary.txt")
    run(
        [PY, "-m", "kicad_sch_lint", SCH, "--json", lint_json, "--summary", lint_txt,
         "--overlay-dir", os.path.join(LINT_DIR, "overlays")],
        "2. Run kicad-schematic-linter QA gate",
        extra_env={"PYTHONPATH": LINTER_ROOT},
    )
    lint_data = json.load(open(lint_json))
    if lint_data.get("total_violations", 0) != 0:
        raise RuntimeError(f"Schematic linter gate FAILED: {lint_data.get('total_violations')} violations")

    # 3. PCB
    run([KPY, os.path.join(HW, "scripts", "make_hall_array_pcb.py")], "3. Generate Rev 1.5 4-layer PCB")

    # 4. PCB DRC + Schematic Parity Gate
    drc_json = os.path.join(LINT_DIR, "hall_array_8x8_drc.json")
    run([CLI, "pcb", "drc", "--severity-all", "--schematic-parity", "--format", "json", "-o", drc_json, PCB],
        "4. Run KiCad 10 PCB DRC + schematic parity gate")
    drc_data = json.load(open(drc_json))
    n_viol = len(drc_data.get("violations", []))
    n_unc = len(drc_data.get("unconnected_items", []))
    n_par = len(drc_data.get("schematic_parity", []))
    if n_viol or n_unc or n_par:
        raise RuntimeError(f"PCB DRC gate FAILED: violations={n_viol}, unconnected={n_unc}, parity={n_par}")

    # 5. Fab pack (Gerbers, BOM, CPL, STEP)
    run([PY, os.path.join(FAB, "make_jlcpcb_rev15.py")], "5. Export Rev 1.5 Gerbers, BOM, CPL, and 3D STEP")

    # 6. 2D & 3D renders
    print("\n==> 6. Render KiCad 2D schematic, 4-layer copper composite, and 3D top/bottom studio views")
    render_2d_and_3d()

    # 7. ngspice worst-case corners
    run([PY, os.path.join(ROOT, "ltspice", "run_corners.py")], "7. Run ngspice worst-case corners")

    # 8. A4 PDF reports
    run([SYS_PY, os.path.join(DOCS, "make_reports.py")], "8. Build A4 DESIGN_REPORT.pdf and DFM_REPORT.pdf")

    print("\nALL REV 1.5 GATES PASSED AND ARTIFACTS REBUILT CLEANLY.")


if __name__ == "__main__":
    main()
