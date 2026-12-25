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
# Typography pass (25 Dec 2026): the bold panel titles used to sit on top of the
# first metadata line, and the header, panel titles and footer ran almost the
# full width of the figure. Text is now wrapped, kept inside each panel, and
# spaced by measured gaps. The maps themselves are unchanged.
mm = lambda a: np.asarray(a) * 1e3
W = 200.0
pw = 0.34                      # panel width, fraction of figure width
plot_mm = pw * W               # square panels, 68 mm
xs0 = [0.062, 0.572]

TOP_MARGIN = 7.0
GAP_TITLE_LINES = 2.2
GAP_TITLE_TO_SUB = 4.0
GAP_SUB_LINES = 1.6
GAP_SUB_TO_PANEL = 7.5
GAP_PANEL_TITLE_LINES = 2.0
GAP_PANEL_TITLE_TO_META = 3.6
GAP_META_LINES = 1.8
GAP_META_TO_AXES = 4.5
GAP_XLABEL_TO_LEGEND = 6.0
GAP_LEGEND_TO_CAPTION = 5.5
GAP_CAPTION_LINES = 1.8
BOTTOM_MARGIN = 6.5

TITLE_LINES = [
    "Expected interpolated magnetic field",
    "from the 8\u00d78 DRV5053OA array (5.0 mm pitch, 35 \u00d7 35 mm)",
]
SUB_LINES = [
    "64 simulated, two-point-calibrated sensor readings per panel,",
    "interpolated onto a 0.25 mm grid with a 2-D cubic spline",
]
PANEL_TITLES = [
    ["A    NdFeB N42 disc magnet", "\u00d86.35 \u00d7 3.175 mm"],
    ["B    PCB trace, 10 A", "2.0 mm wide \u00d7 60 mm long"],
]
PANEL_META = [
    ["Axially magnetised, Br = 1.32 T",
     "Stand-off h = 8 mm, magnet face to Hall elements",
     "1 conversion per pixel"],
    ["Single straight trace along x",
     "Stand-off h = 2 mm, trace surface to Hall elements",
     "16 conversions averaged per pixel"],
]
for p, lines in zip(PANELS, PANEL_TITLES):
    p["title_lines"] = lines
for p, lines in zip(PANELS, PANEL_META):
    p["meta_lines"] = lines


def make_text_artists(fig):
    titles = [fig.text(0.5, 0.5, t, ha="center", va="top", fontsize=12, weight="bold")
              for t in TITLE_LINES]
    subs = [fig.text(0.5, 0.5, t, ha="center", va="top", fontsize=8.5, color=ps.MUTED)
            for t in SUB_LINES]
    pts, metas = [], []
    for p, x0 in zip(PANELS, xs0):
        pts.append([fig.text(x0, 0.5, t, ha="left", va="top", fontsize=10, weight="bold")
                    for t in p["title_lines"]])
        metas.append([fig.text(x0, 0.5, t, ha="left", va="top", fontsize=8, color=ps.MUTED)
                      for t in p["meta_lines"]])
    return titles, subs, pts, metas


def height_mm(fig, renderer, artist):
    bb = artist.get_window_extent(renderer)
    return (bb.height) * 25.4 / fig.dpi


# Measure text on a provisional canvas, then build the real canvas at the final height.
probe = ps.new_fig(W, 180.0)
probe_renderer = probe.canvas.get_renderer()
pt, psb, ppt, pmeta = make_text_artists(probe)
probe.canvas.draw()
probe_renderer = probe.canvas.get_renderer()
title_h = [height_mm(probe, probe_renderer, t) for t in pt]
sub_h = [height_mm(probe, probe_renderer, t) for t in psb]
pt_h = max(height_mm(probe, probe_renderer, t) for g in ppt for t in g)
meta_h = max(height_mm(probe, probe_renderer, t) for g in pmeta for t in g)
plt.close(probe)

header_mm = (TOP_MARGIN + sum(title_h) + GAP_TITLE_LINES
             + GAP_TITLE_TO_SUB + sum(sub_h) + GAP_SUB_LINES
             + GAP_SUB_TO_PANEL
             + 2 * pt_h + GAP_PANEL_TITLE_LINES
             + GAP_PANEL_TITLE_TO_META
             + 3 * meta_h + 2 * GAP_META_LINES
             + GAP_META_TO_AXES)
# x tick labels + xlabel, legend and caption are measured below; start with a close estimate
H = header_mm + plot_mm + 12.0 + GAP_XLABEL_TO_LEGEND + 5.0 + GAP_LEGEND_TO_CAPTION + 16.0 + BOTTOM_MARGIN

fig = ps.new_fig(W, H)
renderer = fig.canvas.get_renderer()
title_artists, sub_artists, pt_artists, meta_artists = make_text_artists(fig)


def place_top(artist, top_mm):
    """Place an artist so the top of its ink is top_mm below the figure top."""
    artist.set_position((artist.get_position()[0], 1.0 - top_mm / H))
    for _ in range(2):
        bb = artist.get_window_extent(renderer)
        ink_top_mm = (fig.get_figheight() * fig.dpi - bb.y1) * 25.4 / fig.dpi
        x, y = artist.get_position()
        artist.set_position((x, y - (top_mm - ink_top_mm) / H))
    bb = artist.get_window_extent(renderer)
    fig_h_px = fig.get_figheight() * fig.dpi
    return ((fig_h_px - bb.y1) * 25.4 / fig.dpi, (fig_h_px - bb.y0) * 25.4 / fig.dpi)


cursor = TOP_MARGIN
_, bot = place_top(title_artists[0], cursor)
cursor = bot + GAP_TITLE_LINES
_, bot = place_top(title_artists[1], cursor)
cursor = bot + GAP_TITLE_TO_SUB
_, bot = place_top(sub_artists[0], cursor)
cursor = bot + GAP_SUB_LINES
_, bot = place_top(sub_artists[1], cursor)
cursor = bot + GAP_SUB_TO_PANEL

panel_title_bottom = cursor
for group in pt_artists:
    _, b1 = place_top(group[0], cursor)
    _, b2 = place_top(group[1], b1 + GAP_PANEL_TITLE_LINES)
    panel_title_bottom = max(panel_title_bottom, b2)

meta_top = panel_title_bottom + GAP_PANEL_TITLE_TO_META
meta_bottom = meta_top
for group in meta_artists:
    top = meta_top
    for t in group:
        _, bot = place_top(t, top)
        top = bot + GAP_META_LINES
    meta_bottom = max(meta_bottom, bot)
axes_top_mm = meta_bottom + GAP_META_TO_AXES

PX, PY = np.meshgrid(mm(ac), mm(ac))
LIM = 18.6
ph = plot_mm / H
y0 = 1.0 - (axes_top_mm + plot_mm) / H
panel_axes = []
color_axes = []
for p, x0 in zip(PANELS, xs0):
    d = p["d"]
    ax = fig.add_axes([x0, y0, pw, ph])
    ax.set_aspect("equal", adjustable="box")
    panel_axes.append(ax)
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
    ticks = [-15, -10, -5, 0, 5, 10, 15]
    ax.set_xticks(ticks); ax.set_yticks(ticks)
    ax.set_xlabel("x (mm)"); ax.set_ylabel("y (mm)")
    ax.grid(False)
    cax = fig.add_axes([x0 + pw + 0.010, y0, 0.011, ph])
    color_axes.append(cax)
    cb = fig.colorbar(im, cax=cax)
    cb.set_label("Bz (mT)", fontsize=9)
    cb.outline.set_linewidth(0.5)

from matplotlib.lines import Line2D
handles = [Line2D([], [], marker="o", ls="none", ms=4.5, mfc="none", mec="#202020", mew=0.7,
                  label="DRV5053OA sensor position (5.0 mm pitch)"),
           Line2D([], [], ls=(0, (4, 2.5)), lw=1.2, color="#111111",
                  label="source outline projected onto the sensor plane")]
legend = fig.legend(handles=handles, loc="center", bbox_to_anchor=(0.5, 0.08), ncol=2, fontsize=8,
                    frameon=False, handletextpad=0.6, columnspacing=2.5)

caption_lines = [
    "SIMULATED: Biot\u2013Savart forward model + simulated DRV5053OA / ADS1115 readout",
    "and two-point calibration; not measured.",
    f"Colour scales \u00b1{PANELS[0]['vmax']:g} mT (A) and \u00b1{PANELS[1]['vmax']:g} mT (B),",
    "within the DRV5053OA linear range (\u00b173 mT typical saturation).",
]
cap_artists = [fig.text(0.5, 0.04, t, ha="center", va="top", fontsize=8, color=ps.MUTED)
               for t in caption_lines]

fig.canvas.draw()
renderer = fig.canvas.get_renderer()

# If the provisional height left extra space below the caption, trim the canvas
# without moving the panels: recompute the needed height and rebuild positions
# in millimetres on a correctly sized figure.
def lowest_xlabel_mm():
    fig_h_px = fig.get_figheight() * fig.dpi
    low = 0.0
    for ax in panel_axes:
        bb = ax.xaxis.label.get_window_extent(renderer)
        low = max(low, (fig_h_px - bb.y0) * 25.4 / fig.dpi)
    return low


def artist_h_mm(artist):
    bb = artist.get_window_extent(renderer)
    return (bb.y1 - bb.y0) * 25.4 / fig.dpi


xlab_bottom_mm = lowest_xlabel_mm()
leg_h = artist_h_mm(legend)
cap_h = [artist_h_mm(t) for t in cap_artists]
needed_H = (xlab_bottom_mm + GAP_XLABEL_TO_LEGEND + leg_h + GAP_LEGEND_TO_CAPTION
            + sum(cap_h) + GAP_CAPTION_LINES * (len(cap_h) - 1) + BOTTOM_MARGIN)

if abs(needed_H - H) > 0.15:
    # Record every placed item in mm from the top, then recreate the figure.
    def top_mm_of(artist):
        bb = artist.get_window_extent(renderer)
        return (fig.get_figheight() * fig.dpi - bb.y1) * 25.4 / fig.dpi

    text_tops = [(t, top_mm_of(t), t.get_position()[0]) for t in fig.texts]
    panel_pos_mm = []
    for ax in panel_axes + color_axes:
        pos = ax.get_position()
        # use the originally requested rectangle, not the aspect-adjusted one
        panel_pos_mm.append(ax)
    old_H = H
    H = needed_H
    fig.set_size_inches(W / 25.4, H / 25.4, forward=True)
    for t, top, x in text_tops:
        t.set_position((x, 1.0 - top / H))
        # restore ink top after the anchor shift caused by the new height
        place_top(t, top)
    # Restore axes to the requested square rectangle in mm.
    y0 = 1.0 - (axes_top_mm + plot_mm) / H
    ph = plot_mm / H
    for ax, x0 in zip(panel_axes, xs0):
        ax.set_position([x0, y0, pw, ph])
    for cax, x0 in zip(color_axes, xs0):
        cax.set_position([x0 + pw + 0.010, y0, 0.011, ph])
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()

xlab_bottom_mm = lowest_xlabel_mm()
legend_top = xlab_bottom_mm + GAP_XLABEL_TO_LEGEND
leg_h = artist_h_mm(legend)
legend.set_bbox_to_anchor((0.5, 1.0 - (legend_top + leg_h / 2.0) / H), transform=fig.transFigure)
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
leg_bb = legend.get_window_extent(renderer)
leg_bottom = (fig.get_figheight() * fig.dpi - leg_bb.y0) * 25.4 / fig.dpi

cursor = leg_bottom + GAP_LEGEND_TO_CAPTION
for t in cap_artists:
    _, bot = place_top(t, cursor)
    cursor = bot + GAP_CAPTION_LINES

fig.canvas.draw()
renderer = fig.canvas.get_renderer()


def box_mm(artist):
    bb = artist.get_window_extent(renderer)
    k = 25.4 / fig.dpi
    fig_h_mm = fig.get_figheight() * 25.4
    return dict(x0=bb.x0 * k, x1=bb.x1 * k,
                top=fig_h_mm - bb.y1 * k, bot=fig_h_mm - bb.y0 * k)


items = []
for t in fig.texts:
    if t.get_text().strip():
        items.append((t.get_text()[:64], box_mm(t)))
items.append(("legend", box_mm(legend)))

problems = []
for name, b in items:
    if b["x0"] < 8.0 or b["x1"] > W - 8.0:
        problems.append(f"edge margin: {name!r} x {b['x0']:.1f}-{b['x1']:.1f}")
    if b["top"] < 4.0 or b["bot"] > H - 4.0:
        problems.append(f"vertical margin: {name!r} y {b['top']:.1f}-{b['bot']:.1f}")

for i in range(len(items)):
    for j in range(i + 1, len(items)):
        n1, a = items[i]
        n2, b = items[j]
        x_overlap = min(a["x1"], b["x1"]) - max(a["x0"], b["x0"])
        y_overlap = min(a["bot"], b["bot"]) - max(a["top"], b["top"])
        if x_overlap > 0.2 and y_overlap > 0.05:
            problems.append(f"overlap: {n1!r} / {n2!r} by {y_overlap:.2f} mm")

print(f"canvas {W:.1f} x {H:.1f} mm")
for name, b in sorted(items, key=lambda it: it[1]["top"]):
    print(f"  {b['top']:6.2f}-{b['bot']:6.2f}  x {b['x0']:6.1f}-{b['x1']:6.1f}  {name}")
if problems:
    print("LAYOUT PROBLEMS:")
    for pr in problems:
        print("  ", pr)
else:
    print("layout audit: no overlaps and no edge crowding")

OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, dpi=300, facecolor="#ffffff")
from PIL import Image
im0 = Image.open(OUT)
if im0.mode != "RGB":
    bg = Image.new("RGB", im0.size, "#ffffff")
    bg.paste(im0.convert("RGBA"), mask=im0.convert("RGBA").getchannel("A"))
    bg.save(OUT, dpi=(300, 300))
print("saved", OUT, Image.open(OUT).size)
print(json.dumps(results, indent=1))
