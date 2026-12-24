#!/usr/bin/env python3
"""README hero figure: expected interpolated Bz maps from the simulated 8x8 array.

For each source the Biot-Savart forward model gives Bz at the 64 sensor positions; the DRV5053OA /
ADS1115 readout model adds the fixed per-pixel offset/gain spread, noise and 16-bit quantisation;
two-point calibration (zero-field frame + uniform 10 mT reference frame) corrects each pixel; the 64
calibrated samples are then interpolated onto a 0.25 mm grid with a 2-D cubic spline
(RegularGridInterpolator, method="cubic"). Same chain, seed and stand-offs as run_all.py, so the maps
are identical to the "Array, calibrated + interpolation" column of fig02.

Stand-off h = distance from the source surface facing the board to the Hall element.

Usage:  PYTHONPATH=src python3 hero_interp_field.py
        -> ../docs/figures/fig00d_expected_interpolated_field.png
"""
import sys, json
from pathlib import Path
import numpy as np
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Circle

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from hallimg import printstyle as ps
from hallimg.sources import Magnet, PlanarCoil, Trace, fine_grid, MM
from hallimg.readout import (Sensor, ADC, ArrayGeom, draw_pixel_errors, sensor_voltage, adc_codes,
                             codes_to_volts)
from hallimg.imaging import calibrate_two_point, apply_calibration, interp_map

plt = ps.setup()
OUT = ROOT.parent / "docs" / "figures" / "fig00d_expected_interpolated_field.png"

SEED = 20261209          # same as run_all.py
B_REF_MT = 10.0
N_CAL = 16
sensor, adc = Sensor(), ADC()
arr = ArrayGeom(8, 5.0 * MM)
AX, AY = arr.coords()
ac = (np.arange(arr.n) - (arr.n - 1) / 2) * arr.pitch_m
fc, (FX, FY) = fine_grid(17.5, 0.25)

rng = np.random.default_rng(SEED)
array_err = draw_pixel_errors(AX.shape, sensor, rng)
scan_err = draw_pixel_errors((1,), sensor, rng, spread=False)
scan = ArrayGeom(36, 1.0 * MM)
SX, SY = scan.coords()


def measure(b_true_t, err, averages=1):
    v = sensor_voltage(b_true_t, err, sensor, rng, averages)
    return codes_to_volts(adc_codes(v, adc, rng), adc)


def simulated_array(src, h, averages):
    b_true = src.bz(AX, AY, h)
    z = np.mean([measure(np.zeros_like(b_true), array_err) for _ in range(N_CAL)], axis=0)
    ref = np.mean([measure(np.full_like(b_true, B_REF_MT * 1e-3), array_err) for _ in range(N_CAL)], axis=0)
    v = measure(b_true, array_err, averages)
    off, gain = calibrate_two_point(z, ref, B_REF_MT, adc.lsb_v)
    cal = apply_calibration(v, off, gain)
    sat = ((np.abs(b_true) * 1e3 > sensor.bsat_mt) | (v <= sensor.vout_min + 1e-9)
           | (v >= sensor.vout_max - 1e-9))
    return cal, sat


def replay_scan(src, h, averages):
    """run_all.py reads the 1 mm raster scan of the same source right after the array; replay it so
    the random stream stays in step."""
    b_true = src.bz(SX, SY, h)
    for _ in range(N_CAL):
        measure(np.zeros_like(b_true), scan_err)
    for _ in range(N_CAL):
        measure(np.full_like(b_true, B_REF_MT * 1e-3), scan_err)
    measure(b_true, scan_err, averages)


def solve(src, h, averages):
    cal, sat = simulated_array(src, h, averages)
    replay_scan(src, h, averages)
    return dict(cal=cal, sat=sat, interp=interp_map(ac, cal, fc, "cubic"),
                true=src.bz(FX, FY, h) * 1e3)


# run_all.py processes magnet, coil, trace in that order from one random stream (array + scan each);
# replay the coil and the scans so
# the trace readout noise sequence (and hence the map) is identical to run_all.py / fig02.
magnet = solve(Magnet(), 8.0 * MM, 1)
_coil = solve(PlanarCoil(current=2.0), 2.0 * MM, 16)
trace = solve(Trace(), 2.0 * MM, 16)

PANELS = [
    dict(key="magnet", d=magnet,
         title="A    NdFeB N42 disc magnet, \u00d86.35 \u00d7 3.175 mm",
         sub="Axially magnetised, Br = 1.32 T\nStand-off h = 8 mm, magnet face to Hall elements\n1 conversion per pixel",
         outline="magnet"),
    dict(key="trace", d=trace,
         title="B    PCB trace, 2.0 mm wide \u00d7 60 mm long, 10 A",
         sub="Single straight trace along x\nStand-off h = 2 mm, trace surface to Hall elements\n16 conversions averaged per pixel",
         outline="trace"),
]

results = {}
for p in PANELS:
    d = p["d"]
    results[p["key"]] = dict(
        peak_true_mT=float(np.abs(d["true"]).max()),
        peak_interp_mT=float(np.abs(d["interp"]).max()),
        interp_rmse_vs_true_mT=float(np.sqrt(np.mean((d["interp"] - d["true"]) ** 2))),
        saturated_pixels=int(d["sat"].sum()))

# ------------------------------------------------------------------ drawing
mm = lambda a: np.asarray(a) * 1e3
W, H = 200.0, 136.0
fig = ps.new_fig(W, H)
fig.text(0.5, 0.972, "Expected interpolated magnetic field from the 8\u00d78 DRV5053OA array (5.0 mm pitch, 35 \u00d7 35 mm)",
         ha="center", va="top", fontsize=12, weight="bold")
fig.text(0.5, 0.925, "64 simulated, two-point-calibrated sensor readings per panel, interpolated onto a 0.25 mm grid with a 2-D cubic spline",
         ha="center", va="top", fontsize=8.5, color=ps.MUTED)

pw = 0.34
ph = pw * W / H
y0 = 0.225
xs0 = [0.062, 0.572]
PX, PY = np.meshgrid(mm(ac), mm(ac))
LIM = 18.6
for p, x0 in zip(PANELS, xs0):
    d = p["d"]
    ax = fig.add_axes([x0, y0, pw, ph])
    vmax = float(max(np.abs(d["true"]).max(), np.abs(d["interp"]).max()))
    step = 5.0 if vmax > 5 else 0.1
    vmax = np.ceil(vmax / step - 1e-9) * step
    p["vmax"] = vmax
    im = ax.imshow(d["interp"], origin="lower", extent=[-17.5, 17.5, -17.5, 17.5], cmap="RdBu_r",
                   norm=TwoSlopeNorm(0, -vmax, vmax), interpolation="bilinear")
    ax.plot(PX.ravel(), PY.ravel(), "o", ms=3.0, mfc="none", mec="#202020", mew=0.6)
    if p["outline"] == "magnet":
        ax.add_patch(Circle((0, 0), 6.35 / 2, fill=False, ls=(0, (4, 2.5)), lw=1.2, ec="#ffffff"))
        ax.add_patch(Circle((0, 0), 6.35 / 2, fill=False, ls=(0, (4, 2.5)), lw=0.6, ec="#111111"))
    else:
        for yy in (-1.0, 1.0):
            ax.plot([-17.5, 17.5], [yy, yy], ls=(0, (4, 2.5)), lw=2.0, color="#ffffff")
            ax.plot([-17.5, 17.5], [yy, yy], ls=(0, (4, 2.5)), lw=0.9, color="#111111")
    ax.set_xlim(-LIM, LIM); ax.set_ylim(-LIM, LIM)
    t = [-15, -10, -5, 0, 5, 10, 15]
    ax.set_xticks(t); ax.set_yticks(t)
    ax.set_xlabel("x (mm)"); ax.set_ylabel("y (mm)")
    ax.grid(False)
    ax.text(0.0, 1.19, p["title"], transform=ax.transAxes, fontsize=10, weight="bold", va="bottom")
    ax.text(0.0, 1.015, p["sub"], transform=ax.transAxes, fontsize=8, color=ps.MUTED, va="bottom",
            linespacing=1.3)
    cax = fig.add_axes([x0 + pw + 0.010, y0, 0.011, ph])
    cb = fig.colorbar(im, cax=cax)
    cb.set_label("Bz (mT)", fontsize=9)
    cb.outline.set_linewidth(0.5)

# legend strip
from matplotlib.lines import Line2D
handles = [Line2D([], [], marker="o", ls="none", ms=4.5, mfc="none", mec="#202020", mew=0.7,
                  label="DRV5053OA sensor position (5.0 mm pitch)"),
           Line2D([], [], ls=(0, (4, 2.5)), lw=1.2, color="#111111",
                  label="source outline projected onto the sensor plane")]
fig.legend(handles=handles, loc="center", bbox_to_anchor=(0.5, 0.112), ncol=2, fontsize=8,
           frameon=False, handletextpad=0.6, columnspacing=2.5)

fig.text(0.5, 0.015,
         "SIMULATED: Biot\u2013Savart forward model + simulated DRV5053OA / ADS1115 readout and two-point calibration; not measured.\n"
         f"Colour scales \u00b1{PANELS[0]['vmax']:g} mT (A) and \u00b1{PANELS[1]['vmax']:g} mT (B), within the DRV5053OA linear range (\u00b173 mT typical saturation).",
         ha="center", va="bottom", fontsize=8, color=ps.MUTED, linespacing=1.4)

OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, dpi=300, facecolor="#ffffff")
from PIL import Image
im0 = Image.open(OUT)
if im0.mode != "RGB":
    bg = Image.new("RGB", im0.size, "#ffffff"); bg.paste(im0.convert("RGBA"), mask=im0.convert("RGBA").getchannel("A"))
    bg.save(OUT, dpi=(300, 300))
print("saved", OUT, Image.open(OUT).size)
print(json.dumps(results, indent=1))
