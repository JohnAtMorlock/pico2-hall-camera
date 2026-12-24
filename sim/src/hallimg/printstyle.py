"""Print-figure helpers: exact 170 mm / 82 mm widths, 300 dpi, text >= 8 pt, white background."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.text import Text

DPI = 300
FULL_MM = 170.0
COL_MM = 82.0
MIN_PT = 8.0
INK = "#14171c"
MUTED = "#44474d"
PAPER = "#ffffff"

_FIRA = Path("/usr/share/fonts/truetype/sand-box/google/Fira Sans")
if _FIRA.is_dir():
    for fn in ("FiraSans-Regular.ttf", "FiraSans-Bold.ttf", "FiraSans-Italic.ttf",
               "FiraSans-BoldItalic.ttf", "FiraSans-Medium.ttf"):
        p = _FIRA / fn
        if p.exists():
            font_manager.fontManager.addfont(str(p))
    _FAMILY = "Fira Sans"
else:
    _FAMILY = "DejaVu Sans"

# bar / series colours (print-safe on white; same hue families as the lab notebook)
COLORS = {"tim": "#8a8f98", "base": "#d6342a", "spread": "#f0a08c", "conv": "#2b5fa8",
          "fluid": "#3f8f4f", "pkg": "#6b4a32", "vias": "#0f7b8a", "other": "#e0a21a",
          "ink": INK}


def setup():
    plt.rcParams.update({
        "font.family": _FAMILY,
        "font.size": 8,
        "axes.titlesize": 10,
        "axes.labelsize": 9,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "legend.fontsize": 8,
        "figure.titlesize": 11,
        "axes.linewidth": 0.6,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "xtick.major.size": 3.0, "ytick.major.size": 3.0,
        "xtick.minor.width": 0.4, "ytick.minor.width": 0.4,
        "xtick.minor.size": 1.8, "ytick.minor.size": 1.8,
        "grid.linewidth": 0.4, "grid.alpha": 0.35, "grid.color": "#d0d0d0",
        "axes.grid": True, "axes.axisbelow": True,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": INK, "axes.labelcolor": INK, "text.color": INK,
        "xtick.color": INK, "ytick.color": INK,
        "figure.facecolor": PAPER, "axes.facecolor": PAPER,
        "savefig.facecolor": PAPER, "savefig.edgecolor": "none",
        "savefig.dpi": DPI, "figure.dpi": DPI,
        "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "path",
        "text.usetex": False, "mathtext.fontset": "dejavusans",
        "legend.frameon": False, "lines.linewidth": 1.4,
        "axes.titlelocation": "left",
    })
    return plt


def figsize_mm(width_mm, height_mm, dpi=DPI):
    w_px = int(round(width_mm / 25.4 * dpi))
    h_px = int(round(height_mm / 25.4 * dpi))
    return (w_px / dpi, h_px / dpi), w_px, h_px


def new_fig(width_mm, height_mm):
    size, w_px, h_px = figsize_mm(width_mm, height_mm)
    fig = plt.figure(figsize=size, facecolor=PAPER, dpi=DPI, layout=None)
    fig._print_w_px, fig._print_h_px = w_px, h_px
    fig._print_w_mm, fig._print_h_mm = width_mm, height_mm
    return fig


def enforce_min_font(fig, min_pt=MIN_PT):
    for t in fig.findobj(Text):
        if t.get_text().strip() and t.get_fontsize() < min_pt:
            t.set_fontsize(min_pt)


def add_footer(fig, text, width_mm=FULL_MM):
    """8 pt footer, pre-wrapped. Sits in the bottom reserved margin."""
    # ~2.9 mm per 8 pt em; ~0.5 em per character for Fira Sans
    cpl = 100 if width_mm >= 140 else 56
    lines = []
    for para in text.split("\n"):
        words = para.split()
        row = []
        for w in words:
            trial = (" ".join(row + [w]))
            if len(trial) > cpl and row:
                lines.append(" ".join(row)); row = [w]
            else:
                row.append(w)
        if row:
            lines.append(" ".join(row))
    fig.text(0.01, 0.008, "\n".join(lines), ha="left", va="bottom", fontsize=8,
             color=MUTED, linespacing=1.25)


def save_print(fig, outdir, name):
    """Write PNG @300 dpi (exact pixel canvas), PDF and SVG. No tight bbox — size is the trim size."""
    enforce_min_font(fig)
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    w_in, h_in = fig.get_size_inches()
    w_px, h_px = int(round(w_in * DPI)), int(round(h_in * DPI))
    fig.set_facecolor(PAPER)
    fig.canvas.draw()
    kw = dict(facecolor=PAPER, edgecolor="none", pad_inches=0, bbox_inches=None)
    png = outdir / f"{name}.png"
    pdf = outdir / f"{name}.pdf"
    svg = outdir / f"{name}.svg"
    fig.savefig(png, dpi=DPI, format="png", **kw)
    fig.savefig(pdf, format="pdf", **kw,
                metadata={"Title": name, "Creator": "Hall-array imaging demo",
                          "Subject": "Simulated (ngspice + Python); not measured"})
    fig.savefig(svg, format="svg", **kw)
    from PIL import Image
    im = Image.open(png)
    info = dict(name=name, png=str(png), pdf=str(pdf), svg=str(svg),
                px=im.size, dpi=im.info.get("dpi", (DPI, DPI)),
                inches=(w_in, h_in),
                mm=(w_in * 25.4, h_in * 25.4),
                expected_px=(w_px, h_px))
    if im.size != (w_px, h_px):
        print(f"WARNING {name}: png {im.size} != expected {w_px}x{h_px}")
    else:
        print(f"saved {name}: {im.size[0]}x{im.size[1]} px, {w_in*25.4:.1f}x{h_in*25.4:.1f} mm @ {DPI} dpi")
    return info
