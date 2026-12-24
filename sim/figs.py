#!/usr/bin/env python3
"""Print figures (170 mm wide, 300 dpi, opaque white background, >= 8 pt): PNG + PDF + SVG.\nReads results/results.json and results/maps.npz produced by run_all.py.\n\nLayout rules applied: every axes sits above a reserved footer band (bottom >= 0.12 of the canvas),\ntitles are short enough for their column, legends sit in empty corners or outside the data,\nfig02 gives every panel a colour bar on its own scale (the uncalibrated array is dominated by the\npixel offset / gain spread, so it needs a wider scale than the true and calibrated maps)."""
import sys, json
from pathlib import Path
import numpy as np
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
from matplotlib.colors import TwoSlopeNorm

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from hallimg import printstyle as ps
plt = ps.setup()
RES = ROOT / "results"; FIG = ROOT / "figures"; FIG.mkdir(exist_ok=True)
R = json.load(open(RES / "results.json")); M = np.load(RES / "maps.npz")
FOOT = ("SIMULATED / CALCULATED: analytic Biot-Savart and current-sheet forward models + simulated DRV5053OA / ADS1115 readout. "
        "Not measured; no hardware was built. Sensor constants from TI datasheets.")
BLUE, RED, GRN, AMB, GRY = "#2b5fa8", "#d6342a", "#3f8f4f", "#e0a21a", "#8a8f98"
CMAP = "RdBu_r"
info = []


def save(fig, name, w=170):
    ps.add_footer(fig, FOOT, w)
    fig.set_facecolor("#ffffff")
    for ax in fig.axes:
        if ax.get_label() != "<colorbar>":
            ax.set_facecolor("#ffffff")
    info.append(ps.save_print(fig, FIG, name))
    # opaque white PNG (no alpha channel), so the figure looks the same on any viewer background
    from PIL import Image
    png = FIG / f"{name}.png"
    im = Image.open(png)
    if im.mode != "RGB":
        dpi = im.info.get("dpi", (300, 300))
        bg = Image.new("RGB", im.size, "#ffffff")
        bg.paste(im.convert("RGBA"), mask=im.convert("RGBA").getchannel("A"))
        bg.save(png, dpi=dpi)


mm = lambda a: np.asarray(a) * 1e3
ac, fc, sc = mm(M["ac"]), mm(M["fc"]), mm(M["sc"])


def extent(c, pitch):
    return [c[0] - pitch / 2, c[-1] + pitch / 2, c[0] - pitch / 2, c[-1] + pitch / 2]


def show_map(ax, data, c, pitch, vmax, title, dots=None, sat=None, ylabels=True):
    im = ax.imshow(data, origin="lower", extent=extent(c, pitch), cmap=CMAP,
                   norm=TwoSlopeNorm(0, -vmax, vmax), interpolation="nearest")
    if dots is not None:
        X, Y = np.meshgrid(dots, dots)
        ax.plot(X.ravel(), Y.ravel(), "k.", ms=1.6)
    if sat is not None and sat.any():
        X, Y = np.meshgrid(c, c)
        ax.plot(X[sat], Y[sat], "x", color="#111", ms=6, mew=1.4)
    if title:
        ax.set_title(title, fontsize=8.5)
    ax.grid(False)
    ax.set_xlim(-17.5, 17.5); ax.set_ylim(-17.5, 17.5)
    ax.set_xticks([-10, 0, 10]); ax.set_yticks([-10, 0, 10])
    if not ylabels:
        ax.set_yticklabels([])
    return im


def nice_lim(v):
    """Round a colour limit up to 2 significant digits."""
    from math import floor, log10
    if v <= 0:
        return 1.0
    e = floor(log10(v)) - 1
    return float(np.ceil(v / 10 ** e) * 10 ** e)


# ------------------------------------------------------------------ fig 01 block diagram
def box(ax, x, y, w, h, text, fc="#eef3fa", ec=BLUE, fs=8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.15", fc=fc, ec=ec, lw=0.9))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs)


def arrow(ax, p, q, color="#14171c", style="-|>"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=9, lw=0.9, color=color, shrinkA=0, shrinkB=0))


def fig01():
    fig = ps.new_fig(170, 112)
    ax = fig.add_axes([0.01, 0.08, 0.98, 0.86]); ax.set_xlim(0, 17); ax.set_ylim(0, 11.2); ax.axis("off")
    fig.text(0.02, 0.955, "Hall-sensor array and readout chain (design sketch; simulated only)", fontsize=10)
    ax.text(0.2, 10.5, "Side view", fontsize=9, weight="bold")
    ax.text(8.2, 10.5, "Readout chain", fontsize=9, weight="bold")
    # source
    ax.add_patch(Rectangle((0.2, 8.7), 3.9, 0.35, fc="#c9a25a", ec="#6b4a32"))
    ax.text(2.15, 8.875, "source: magnet / coil / trace", ha="center", va="center", fontsize=8)
    # sensor PCB cross-section; SOT-23 packages hang below the PCB (mounted on its underside)
    ax.add_patch(Rectangle((0.2, 7.0), 3.9, 0.18, fc="#3f8f4f", ec="#1f5a2c"))
    xs_pkg = [0.4 + i * 0.9 for i in range(4)]
    for x in xs_pkg:
        ax.add_patch(Rectangle((x, 6.5), 0.62, 0.5, fc="#333", ec="k", lw=0.5))
        ax.plot([x + 0.31], [6.85], marker="s", ms=2.5, color="#ffd24d")
    # stand-off: source bottom (8.7) to Hall element (6.85)
    ax.annotate("", (4.35, 8.7), (4.35, 6.85), arrowprops=dict(arrowstyle="<->", lw=0.8))
    ax.plot([4.1, 4.5], [6.85, 6.85], color="#14171c", lw=0.5, ls=":")
    ax.text(4.5, 7.8, "stand-off h\n(source surface\nto Hall element)", fontsize=8, va="center", ha="left")
    ax.text(2.15, 6.3, "sensor PCB, SOT-23 Hall ICs\non the underside (element\n0.7 mm above package bottom)",
            ha="center", va="top", fontsize=8)
    c0, c1 = xs_pkg[0] + 0.31, xs_pkg[1] + 0.31
    ax.annotate("", (c1, 4.75), (c0, 4.75), arrowprops=dict(arrowstyle="<->", lw=0.8))
    ax.text((c0 + c1) / 2, 4.6, "pitch 5 mm", fontsize=8, ha="center", va="top")
    # array top view 8x8
    gx, gy, cell = 8.2, 6.6, 0.34
    for i in range(8):
        for j in range(8):
            ax.add_patch(Rectangle((gx + i * cell, gy + j * cell), cell * 0.72, cell * 0.72, fc="#dfe7f3", ec=BLUE, lw=0.5))
    ax.text(gx + 4 * cell - 0.05, gy - 0.2, "8 x 8 Hall sensors\n(64 pixels)", ha="center", va="top", fontsize=8)
    # muxes
    mx = 11.55
    for k in range(4):
        box(ax, mx, 8.95 - k * 0.8, 1.7, 0.6, f"16:1 mux {k+1}", fc="#fff5e0", ec=AMB)
    arrow(ax, (gx + 8 * cell + 0.05, 8.3), (mx, 9.2))
    arrow(ax, (gx + 8 * cell + 0.05, 7.9), (mx, 6.95))
    ax.text(mx + 0.85, gy - 0.2, "4 banks of\n16 sensors", ha="center", va="top", fontsize=8)
    # ADC
    adx = 13.75
    box(ax, adx, 7.0, 1.55, 2.0, "16-bit ADC\nADS1115\n860 SPS\n(4 inputs)", fc="#eaf5ec", ec=GRN)
    for k in range(4):
        arrow(ax, (mx + 1.7, 9.25 - k * 0.8), (adx, 8.65 - k * 0.43))
    box(ax, 15.65, 7.3, 1.2, 1.4, "MCU\n+\nUSB", fc="#f3eef8", ec="#6b4a9a")
    arrow(ax, (adx + 1.55, 8.0), (15.65, 8.0))
    ax.text((adx + 1.55 + 15.65) / 2, 8.12, "I2C", fontsize=8, ha="center", va="bottom")
    # processing row
    box(ax, 7.3, 3.3, 4.3, 1.2, "Calibration frames\nzero field: per-pixel offset\nuniform 10 mT: per-pixel gain", fc="#fdeeee", ec=RED)
    box(ax, 12.1, 3.3, 4.6, 1.2, "Image processing\ninterpolate 5 mm grid to fine grid\noptional downward continuation", fc="#eef3fa", ec=BLUE)
    arrow(ax, (16.25, 7.3), (15.0, 4.5))
    arrow(ax, (11.6, 3.9), (12.1, 3.9))
    box(ax, 7.3, 1.25, 9.4, 1.25, "Alternative: one sensor on an XY stage, 1 mm raster scan\n(1296 points). One offset and gain for the whole map;\nfiner sampling, much slower (mechanical motion).", fc="#f5f5f5", ec=GRY)
    save(fig, "fig01_array_readout_block_diagram")


# ------------------------------------------------------------------ fig 02 three sources maps
def fig02():
    keys = [("magnet", "NdFeB disc\nD6.35 x 3.175 mm\nh = 8 mm"),
            ("coil", "10-turn PCB\nspiral coil, 2 A\nh = 2 mm"),
            ("trace", "PCB trace\n2 mm wide, 10 A\nh = 2 mm")]
    cols = ["True Bz\n(calculated)", "Array 8 x 8\nuncalibrated", "Array 8 x 8\ncalibrated",
            "Array, calibrated\n+ interpolation", "1 mm raster scan\n+ interpolation"]
    fig = ps.new_fig(170, 132)
    fig.text(0.02, 0.965, "True, uncalibrated and calibrated Bz maps of three known sources (simulated readout)", fontsize=10)
    fig.text(0.02, 0.928, "Colour scale per column: true, calibrated and interpolated maps of a row share the true-field scale; the uncalibrated",
             fontsize=8, color="#44474d")
    fig.text(0.02, 0.898, "array (dominated by the pixel offset and gain spread) has its own, wider scale.",
             fontsize=8, color="#44474d")
    L, Rr, B, T = 0.115, 0.95, 0.14, 0.81
    ncol, nrow = 5, 3
    gap_c, gap_r = 0.012, 0.045
    pw = (Rr - L - (ncol - 1) * gap_c) / ncol
    # panel + colour bar share the column width: panel 80 %, colour bar 5 %, rest padding/labels
    ph_w = pw * 0.74
    row_h_in = (T - B) * fig.get_figheight() / nrow
    ph_h = ph_w * fig.get_figwidth() / fig.get_figheight() * 0.92   # square panels in inches
    avail = (T - B - (nrow - 1) * gap_r) / nrow
    ph_h = min(ph_h, avail * 0.86)
    for r, (k, lab) in enumerate(keys):
        panels = [(M[f"{k}_fine_true"], fc, 0.25, None),
                  (M[f"{k}_array_raw"], ac, 5.0, ac),
                  (M[f"{k}_array_cal"], ac, 5.0, ac),
                  (M[f"{k}_array_interp"], fc, 0.25, ac),
                  (M[f"{k}_scan_interp"], fc, 0.25, None)]
        y0 = T - (r + 1) * avail - r * gap_r + (avail - ph_h) * 0.15
        shared = nice_lim(float(np.abs(M[f"{k}_fine_true"]).max()))
        for c, (d, cc, p, dots) in enumerate(panels):
            x0 = L + c * (pw + gap_c)
            ax = fig.add_axes([x0, y0, ph_w, ph_h])
            vmax = nice_lim(float(np.abs(d).max())) if c == 1 else shared
            im = show_map(ax, d, cc, p, vmax, "", dots=dots, ylabels=(c == 0))
            ax.tick_params(labelsize=8, pad=1.5)
            if c == 0:
                ax.set_ylabel("y (mm)", labelpad=1)
            if r == 2:
                ax.set_xlabel("x (mm)", labelpad=1)
            else:
                ax.set_xticklabels([])
            if r == 0:
                ax.set_title(cols[c], fontsize=8.5, loc="center", pad=4)
            cax = fig.add_axes([x0 + ph_w + 0.004, y0, 0.006, ph_h])
            cb = fig.colorbar(im, cax=cax)
            cb.ax.tick_params(labelsize=8, pad=1.5, length=2)
            if c == ncol - 1:
                cb.set_label("Bz (mT)", fontsize=8, labelpad=2)
        fig.text(0.012, y0 + ph_h / 2, lab, rotation=90, va="center", ha="left", fontsize=8)
    save(fig, "fig02_true_measured_calibrated_maps")


# ------------------------------------------------------------------ fig 03 line cuts
def fig03():
    fig = ps.new_fig(170, 128)
    fig.text(0.02, 0.962, "Line cuts through the centre of each map, and the close-range saturation of the magnet", fontsize=10)
    gs = fig.add_gridspec(2, 3, left=0.075, right=0.93, bottom=0.18, top=0.74, wspace=0.98, hspace=1.05)
    mid = lambda c: int(np.argmin(np.abs(c)))
    specs = [("magnet", "NdFeB disc, h = 8 mm"), ("coil", "PCB spiral coil 2 A, h = 2 mm"),
             ("trace", "PCB trace 10 A, h = 2 mm")]
    handles = None
    for i, (k, lab) in enumerate(specs):
        ax = fig.add_subplot(gs[0, i])
        jf, ja, js = mid(fc), mid(ac), mid(sc)
        ax.plot(fc, M[f"{k}_fine_true"][:, jf], color="k", lw=1.6, label="true (calculated)")
        ax.plot(ac, M[f"{k}_array_raw"][:, ja], "s", color=GRY, ms=4, label="array, uncalibrated")
        ax.plot(ac, M[f"{k}_array_cal"][:, ja], "o", color=RED, ms=4.5, mfc="none", label="array, calibrated")
        ax.plot(fc, M[f"{k}_array_interp"][:, jf], color=RED, lw=0.9, ls="--", label="array, interpolated")
        ax.plot(sc, M[f"{k}_scan_cal"][:, js], ".", color=BLUE, ms=3.5, label="raster scan 1 mm, calibrated")
        ax.set_title(lab, fontsize=9); ax.set_xlabel("position across the source (mm)"); ax.set_ylabel("Bz (mT)")
        lo, hi = ax.get_ylim(); ax.set_ylim(lo, hi + 0.12 * (hi - lo))
        if handles is None:
            handles = ax.get_legend_handles_labels()
    fig.legend(*handles, loc="upper center", bbox_to_anchor=(0.52, 0.94), ncol=3, fontsize=8,
               handlelength=1.8, columnspacing=1.6)
    # bottom left: magnet peak vs standoff with saturation limits
    ax = fig.add_subplot(gs[1, 0])
    d = R["magnet_saturation"]["peak_vs_standoff"]
    ms = R["magnet_saturation"]
    ax.semilogy(d["h_mm"], d["peak_mT"], color=BLUE, label="peak")
    ax.axhline(ms["bsat_typical_mT"], color=RED, ls="--", lw=1, label=f"{ms['bsat_typical_mT']:.0f} mT typ.")
    ax.axhline(ms["linear_range_worst_case_mT"], color=AMB, ls=":", lw=1.4,
               label=f"{ms['linear_range_worst_case_mT']:.0f} mT min.")
    ax.axvline(0.7, color=GRY, lw=0.8)
    ax.set_ylim(top=3e5)
    ax.set_xlabel("stand-off h (mm)"); ax.set_ylabel("Bz (mT)"); ax.set_title("Magnet peak vs stand-off", fontsize=9)
    ax.legend(fontsize=8, loc="upper right", handlelength=1.6, borderpad=0.3, labelspacing=0.3)
    # the grey vertical line at h = 0.7 mm is the minimum stand-off (Hall element height); a text label
    # here collided with the legend and the 37 mT line, and the band above the 73 mT line is too short for it
    # bottom middle: close magnet array
    ax = fig.add_subplot(gs[1, 1])
    im = show_map(ax, M["magnet_close_array_cal"], ac, 5.0, 80, "Magnet at h = 0.7 mm\n(x = clipped pixel)", dots=ac,
                  sat=M["magnet_close_array_sat"])
    cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04); cb.set_label("Bz (mT)", fontsize=8)
    ax.set_xlabel("x (mm)"); ax.set_ylabel("y (mm)")
    # bottom right: pixel constants
    ax = fig.add_subplot(gs[1, 2])
    vq = M["array_pixel_vq"]; se = M["array_pixel_sens"] * 1e3
    ax.scatter(-se, (vq - 1.02) / 11e-3, c=BLUE, s=14)
    ax.axhline(0, color=GRY, lw=0.7); ax.axvline(11, color=GRY, lw=0.7)
    ax.set_xlabel("pixel sensitivity magnitude (mV/mT)"); ax.set_ylabel("pixel offset (mT)")
    ax.set_title("64 simulated pixels\n(datasheet min..max spread)", fontsize=9)
    save(fig, "fig03_line_cuts_and_saturation")


# ------------------------------------------------------------------ fig 04 resolution vs standoff
def fig04():
    fig = ps.new_fig(170, 122)
    fig.text(0.02, 0.958, "Resolution versus stand-off: two small magnets 10 mm apart, and the sampling pitch", fontsize=10)
    gs = fig.add_gridspec(2, 2, left=0.075, right=0.965, bottom=0.175, top=0.86, wspace=0.3, hspace=1.0)
    xl = mm(M["xl"])
    ax = fig.add_subplot(gs[0, 0])
    for h, col in zip((0.7, 2, 5, 8), (RED, AMB, GRN, BLUE)):
        p = M[f"mp_prof_h{h:g}"]
        ax.plot(xl, p / np.abs(p).max(), color=col, label=f"h = {h:g} mm")
    for x0 in (-5, 5):
        ax.axvline(x0, color=GRY, lw=0.6, ls=":")
    ax.set_xlabel("x (mm)"); ax.set_ylabel("Bz / peak"); ax.set_title("True profiles, normalised (calculated)", fontsize=9)
    ax.set_ylim(-0.12, 1.62)
    ax.legend(fontsize=8, ncol=2, loc="upper center", handlelength=1.4, columnspacing=1.0,
              borderpad=0.3, labelspacing=0.3)
    # dip ratio + resolved fraction
    ax = fig.add_subplot(gs[0, 1])
    e = R["resolution"]["magnet_pair_10mm"]
    hs = [d["h_mm"] for d in e["true"]]
    dip = [np.nan if d["dip_ratio"] is None else d["dip_ratio"] for d in e["true"]]
    ax.plot(hs, dip, "k-", lw=1.6, label="true field: saddle / peak")
    ax.axhline(0.81, color=GRY, ls="--", lw=0.9)
    ax.text(11.1, 0.64, "Rayleigh-like\nlimit 0.81", fontsize=8, color="#44474d", va="top", ha="center", linespacing=1.1)
    for p, col, mk in (("pitch_5mm", RED, "s"), ("pitch_2.5mm", AMB, "^"), ("pitch_1mm", BLUE, "o")):
        fr = [d["resolved_fraction"] for d in e[p]]
        ax.plot([d["h_mm"] for d in e[p]], fr, mk + "-", color=col, ms=4, mfc="none", label=f"resolved fraction, pitch {p[6:]}")
    ax.set_xlabel("stand-off h (mm)"); ax.set_ylabel("dip ratio  /  fraction resolved")
    ax.set_title("Two N42 discs D3 x 1.5 mm, 10 mm apart", fontsize=9)
    h_leg, l_leg = ax.get_legend_handles_labels()
    ax.set_ylim(-0.5, 1.1); ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    fig.legend(h_leg, l_leg, fontsize=8, ncol=2, loc="center", bbox_to_anchor=(0.52, 0.482),
               handlelength=1.6, columnspacing=1.6)
    # magnet FWHM vs standoff
    ax = fig.add_subplot(gs[1, 0])
    fw = R["magnet_fwhm_vs_standoff"]
    ax.plot([d["h_mm"] for d in fw], [d["fwhm_mm"] for d in fw], "o-", color=BLUE, ms=4, label="FWHM of Bz peak (calculated)")
    ax.axhline(6.35, color=GRY, ls=":", label="magnet diameter 6.35 mm")
    for p, col in ((5.0, RED), (2.5, AMB), (1.0, GRN)):
        ax.axhline(2 * p, color=col, lw=0.8, ls="--", label=f"2 x {p:g} mm pitch")
    ax.set_xlim(0, 12.5)
    ax.set_xlabel("stand-off h (mm)"); ax.set_ylabel("width (mm)")
    ax.set_title("Single NdFeB disc D6.35 x 3.175 mm: peak width", fontsize=9)
    ax.set_ylim(0, 30)
    ax.legend(fontsize=8, loc="upper left", ncol=2, handlelength=1.6, columnspacing=1.0,
              borderpad=0.3, labelspacing=0.3)
    # trace pair profiles
    ax = fig.add_subplot(gs[1, 1])
    for h, col in zip((0.7, 2, 5, 8), (RED, AMB, GRN, BLUE)):
        p = M[f"tp_prof_h{h:g}"]
        ax.plot(xl, p, color=col, label=f"h = {h:g} mm")
    for x0 in (-4, 4):
        ax.axvline(x0, color=GRY, lw=0.6, ls=":")
    ax.set_xlabel("y across the traces (mm)"); ax.set_ylabel("Bz (mT)")
    ax.set_title("Two parallel traces, 8 mm apart, 10 A", fontsize=9)
    lo, hi = ax.get_ylim(); ax.set_ylim(lo - 0.08 * (hi - lo), hi + 0.62 * (hi - lo))
    ax.legend(fontsize=8, ncol=2, loc="upper right", handlelength=1.4, columnspacing=1.0,
              borderpad=0.3, labelspacing=0.3)
    save(fig, "fig04_resolution_vs_standoff")


# ------------------------------------------------------------------ fig 05 aliasing + continuation
def fig05():
    fig = ps.new_fig(170, 124)
    fig.text(0.02, 0.958, "Aliasing at small stand-off, and downward continuation to a closer plane", fontsize=10)
    gs = fig.add_gridspec(2, 3, left=0.075, right=0.925, bottom=0.165, top=0.80, wspace=0.62, hspace=0.62)
    ax = fig.add_subplot(gs[0, 0])
    for h, col in zip((0.7, 2, 5, 10), (RED, AMB, GRN, BLUE)):
        k = M[f"alias_k_h{h:g}"]; F = M[f"alias_F_h{h:g}"]
        ax.semilogy(k, np.maximum(F, 1e-6), color=col, label=f"h = {h:g} mm")
    ax.axvline(0.1, color="k", ls="--", lw=0.9); ax.text(0.115, 0.985, "Nyquist,\n5 mm pitch", transform=ax.get_xaxis_transform(), fontsize=8, va="top", ha="left")
    ax.axvline(0.5, color=GRY, ls=":", lw=1); ax.text(0.985, 0.985, "Nyquist,\n1 mm scan", transform=ax.get_xaxis_transform(), fontsize=8, color=GRY, va="top", ha="right")
    ax.set_xlim(0, 1.0); ax.set_ylim(1e-6, 1e3)
    ax.set_xlabel("spatial frequency (cycles/mm)"); ax.set_ylabel("normalised amplitude")
    ax.set_title("Spectrum across a single trace", fontsize=9, pad=3)
    ax.legend(fontsize=8, ncol=2, loc="lower center", bbox_to_anchor=(0.5, 1.17), borderpad=0.2, labelspacing=0.25, columnspacing=0.8, handlelength=1.4)
    jf = int(np.argmin(np.abs(fc))); ja = int(np.argmin(np.abs(ac))); js = int(np.argmin(np.abs(sc)))
    ax = fig.add_subplot(gs[0, 1])
    h1, = ax.plot(fc, M["alias_demo_fine_true"][:, jf], "k", lw=1.6, label="true, h = 0.7 mm")
    h2, = ax.plot(ac, M["alias_demo_array_cal"][:, ja], "s", color=RED, ms=4.5, label="8 x 8 array samples")
    h3, = ax.plot(fc, M["alias_demo_array_interp"][:, jf], "--", color=RED, lw=1, label="array interpolated")
    h4, = ax.plot(sc, M["alias_demo_scan_cal"][:, js], ".", color=BLUE, ms=3.5, label="1 mm raster scan")
    ax.set_xlabel("y (mm)"); ax.set_ylabel("Bz (mT)"); ax.set_title("Trace 10 A, min. stand-off", fontsize=9)
    lo, hi = ax.get_ylim(); ax.set_ylim(lo - 1.25 * (hi - lo), hi)
    ax.legend(fontsize=8, loc="lower center", ncol=1, handlelength=1.6, borderpad=0.3, labelspacing=0.3)
    ax = fig.add_subplot(gs[0, 2])
    k = M["dc_gain_k"]
    ax.semilogy(k, np.exp(2 * np.pi * k * 3), color=GRY, label="no reg.")
    for reg, col in ((0.001, RED), (0.01, AMB), (0.03, BLUE)):
        ax.semilogy(k, M[f"dc_gain_reg{reg:g}"], color=col, label=f"reg. {reg:g}")
    ax.set_ylim(0.1, 1e3); ax.set_xlim(0, 1)
    ax.set_xlabel("spatial frequency (cycles/mm)"); ax.set_ylabel("gain from 5 mm to 2 mm plane")
    ax.set_title("Downward continuation gain,\n5 mm to 2 mm plane", fontsize=9)
    ax.legend(fontsize=8, loc="lower right", borderpad=0.3, labelspacing=0.3)
    vmax = nice_lim(float(np.abs(M["dc_target_2mm"]).max()))
    for i, (key, t) in enumerate((("dc_measured_5mm", "Measured (1 mm scan) at h = 5 mm"),
                                  ("dc_result", "Continued down to h = 2 mm"),
                                  ("dc_target_2mm", "True field at h = 2 mm"))):
        ax = fig.add_subplot(gs[1, i])
        im = show_map(ax, M[key], sc, 1.0, vmax, t)
        cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03); cb.set_label("Bz (mT)", fontsize=8)
        ax.set_xlabel("x (mm)")
        if i == 0:
            ax.set_ylabel("y (mm)")
    save(fig, "fig05_aliasing_and_downward_continuation")


for f in (fig01, fig02, fig03, fig04, fig05):
    f()
json.dump(info, open(RES / "figures_info.json", "w"), indent=1, default=str)
