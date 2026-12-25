#!/usr/bin/env python3
"""Build a 100% fabrication-ready 4-layer Raspberry Pi Pico 2 (RP2350) + 8x8 DRV5053OA
Hall-sensor array PCB (Rev 1.5) in KiCad 10.

Follows the project PCB design style and reporting guidelines:
  - Blackout aesthetic: matte-black soldermask, white silkscreen, ENIG gold pads
  - Selective designators: visible only on U1 (Pico 2), U65-U68 (muxes), U69 (ADS1115)
  - 1 mm metric placement grid, 90-degree rotations only
  - Strictly orthogonal (0/90 deg) routing - ZERO diagonal trace segments
  - 4-layer stackup: F.Cu, In1.Cu (solid GND), In2.Cu (split +3V3 / +5V_VBUS), B.Cu (routing + GND pour)
  - Perimeter + analog/digital isolation ground via fencing
  - JLCPCB 4-layer 5/5 mil rules (0.127 mm min trace/space, 0.25/0.45 mm signal vias)

Run with KiCad 10 Python:  <kicad>/bin/python3 make_hall_array_pcb.py
"""
import json
import os
import pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM

# Library locations: override with KICAD_FOOTPRINT_DIR / KICAD_3DMODEL_DIR if installed elsewhere
FP = os.environ.get("KICAD_FOOTPRINT_DIR", "/usr/share/kicad/footprints")
if not os.path.isdir(FP):
    for _cand in ("/workspace/kicad10/AppDir/share/kicad/footprints", "/usr/share/kicad/footprints", "/usr/local/share/kicad/footprints"):
        if os.path.isdir(_cand):
            FP = _cand
            break
M3D = os.environ.get("KICAD_3DMODEL_DIR", os.environ.get("KICAD10_3DMODEL_DIR", "${KICAD10_3DMODEL_DIR}"))
HERE = os.path.dirname(os.path.abspath(__file__))
# Scripts live in hardware/scripts/; the KiCad files live one level up in hardware/.
HW = os.path.dirname(HERE) if os.path.basename(HERE) == "scripts" else HERE
OUT_PCB = os.path.join(HW, "hall_array_8x8.kicad_pcb")
OUT_PRO = os.path.join(HW, "hall_array_8x8.kicad_pro")

# Board geometry: 108.0 x 60.0 mm landscape, 3.0 mm corner radius
X0, Y0, W, H, R = 100.0, 80.0, 108.0, 60.0, 3.0
X1, Y1 = X0 + W, Y0 + H


def pt(x, y):
    return VECTOR2I(FromMM(x), FromMM(y))


b = pcbnew.BOARD()
ds = b.GetDesignSettings()
ds.SetCopperLayerCount(4)
ds.SetBoardThickness(FromMM(1.6))
ds.m_TrackMinWidth = FromMM(0.127)
ds.m_ViasMinSize = FromMM(0.45)
ds.m_ViasMinDrill = FromMM(0.25)
ds.m_MinClearance = FromMM(0.127)
ds.m_CopperEdgeClearance = FromMM(0.30)
ds.m_HoleClearance = FromMM(0.18)
ds.m_SilkClearance = FromMM(0.05)

tb = b.GetTitleBlock()
tb.SetTitle("8x8 Hall-Effect Magnetic Camera (Raspberry Pi Pico 2 / RP2350 + DRV5053OA)")
tb.SetRevision("1.5")
tb.SetDate("2026-12-25")
tb.SetCompany("Open Hardware (MIT)")
tb.SetComment(0, "4-Layer FR-4 (1.6 mm), Matte Black Soldermask, White Silkscreen, ENIG")

net_names = [
    "GND", "+3V3", "+5V_VBUS",
    "I2C_SDA", "I2C_SCL",
    "MUX_S0", "MUX_S1", "MUX_S2", "MUX_S3", "ADC_ALERT",
    "MUX_OUT0", "MUX_OUT1", "MUX_OUT2", "MUX_OUT3",
]
for r in range(8):
    for c in range(8):
        net_names.append(f"HALL_R{r}C{c}")

nets = {}
for idx, name in enumerate(net_names, start=1):
    ni = pcbnew.NETINFO_ITEM(b, name, idx)
    b.Add(ni)
    nets[name] = b.FindNet(name)


def edge_line(a, c):
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pt(*a)); s.SetEnd(pt(*c))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(FromMM(0.1))
    b.Add(s)


def edge_arc(a, m, c):
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_ARC)
    s.SetArcGeometry(pt(*a), pt(*m), pt(*c))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(FromMM(0.1))
    b.Add(s)


k_arc = R * (1 - 2 ** -0.5)
edge_line((X0 + R, Y0), (X1 - R, Y0))
edge_arc((X1 - R, Y0), (X1 - R + k_arc, Y0 + R - k_arc), (X1, Y0 + R))
edge_line((X1, Y0 + R), (X1, Y1 - R))
edge_arc((X1, Y1 - R), (X1 - R + k_arc, Y1 - R + k_arc), (X1 - R, Y1))
edge_line((X1 - R, Y1), (X0 + R, Y1))
edge_arc((X0 + R, Y1), (X0 + R - k_arc, Y1 - R + k_arc), (X0, Y1 - R))
edge_line((X0, Y1 - R), (X0, Y0 + R))
edge_arc((X0, Y0 + R), (X0 + R - k_arc, Y0 + R - k_arc), (X0 + R, Y0))


def set_pad_nets(fp, pad_map):
    for p in fp.Pads():
        pname = p.GetName()
        if pname in pad_map and pad_map[pname] in nets:
            p.SetNet(nets[pad_map[pname]])


def place(lib, name, ref, value, x, y, rot=0, show_ref=False, ref_offset=(0.0, 0.0),
          pad_nets=None, mpn="", desc=""):
    assert rot in (0, 90, 180, 270), f"Non-90 rotation {rot} on {ref}"
    fp = pcbnew.FootprintLoad(os.path.join(FP, lib + ".pretty"), name)
    fp.SetReference(ref); fp.SetValue(value)
    fp.SetPosition(pt(x, y))
    if rot:
        fp.SetOrientationDegrees(rot)
    rfield = fp.Reference()
    rfield.SetVisible(show_ref)
    if show_ref:
        rfield.SetLayer(pcbnew.F_SilkS)
        rfield.SetTextSize(VECTOR2I(FromMM(0.9), FromMM(0.9)))
        rfield.SetTextThickness(FromMM(0.16))
        rfield.SetPosition(pt(x + ref_offset[0], y + ref_offset[1]))
        rfield.SetTextAngleDegrees(0)
    fp.Value().SetVisible(False)
    if mpn:
        fp.SetField("MPN", mpn)
    if desc:
        fp.SetField("Description", desc)
    for fld in fp.GetFields():
        if fld.GetName() != "Reference":
            fld.SetVisible(False)
            if fld.GetLayer() == pcbnew.F_SilkS:
                fld.SetLayer(pcbnew.F_Fab)
    for m in fp.Models():
        m.m_Filename = m.m_Filename.replace("$" + "{KICAD10_3DMODEL_DIR}", M3D)
        m.m_Filename = m.m_Filename.replace("$" + "{KICAD9_3DMODEL_DIR}", M3D)
    if pad_nets:
        set_pad_nets(fp, pad_nets)
    b.Add(fp)
    return fp


def silk_text(s, x, y, size=0.9, thick=0.16, layer=pcbnew.F_SilkS, rot=0, bold=False, hjust=None, knockout=False):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s); t.SetPosition(pt(x, y)); t.SetLayer(layer)
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size)))
    t.SetTextThickness(FromMM(thick)); t.SetBold(bold)
    if rot:
        t.SetTextAngleDegrees(rot)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)  # reads upright when the board is viewed from the back
    if hjust is not None:
        t.SetHorizJustify(hjust)
    if knockout:
        # KiCad knockout: solid silkscreen box with the glyphs cut out (dark soldermask letters)
        t.SetIsKnockout(True)
    b.Add(t)
    return t


# Silkscreen QR code linking to the project repository.
QR_URL = "https://github.com/JohnAtMorlock/pico2-hall-camera"


QR_ROWS = [
    "11111110011110100010001111111",
    "10000010000001101100001000001",
    "10111010010010100010001011101",
    "10111010101011101001101011101",
    "10111010100100101011101011101",
    "10000010011011001010101000001",
    "11111110101010101010101111111",
    "00000000010110000001100000000",
    "11000111011001000101000011000",
    "01101100101101110001010110110",
    "00110110010000110000000010000",
    "11011100101000100011010001000",
    "11010110011110010100101100001",
    "00100000001101011110101110011",
    "11010110011000011000110011100",
    "00111100011000110001000110101",
    "11000011110111100101010101100",
    "10011101010100010111001110111",
    "11110110111101110001000011001",
    "10001101011010110000101000000",
    "10011011111011100101111110111",
    "00000000111101110000100011000",
    "11111110111000111111101011100",
    "10000010110110010011100010001",
    "10111010000110011001111111011",
    "10111010001101011111110001111",
    "10111010001000111001111111110",
    "10000010110000110010001101101",
    "11111110100111000101001110100",
]


def qr_matrix(url=QR_URL):
    """QR module matrix (True = dark module) for QR_URL: version 3, ECC L, mask 5 (29 x 29).
    Generated with segno; embedded so the board generator needs no extra packages."""
    if url != QR_URL:
        raise ValueError("QR_ROWS only encodes " + QR_URL)
    return [[ch == "1" for ch in row] for row in QR_ROWS]


def silk_rect(xa, ya, xb, yb, layer=pcbnew.F_SilkS):
    r = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_RECT)
    r.SetStart(pt(xa, ya)); r.SetEnd(pt(xb, yb))
    r.SetLayer(layer); r.SetWidth(0); r.SetFilled(True)
    b.Add(r)
    return r


def silk_qr(cx, cy, module=0.32, quiet=2, layer=pcbnew.F_SilkS):
    """Dark-on-light QR code on white silkscreen: a solid white silkscreen square (QR +
    quiet zone) in which the DARK modules are left unprinted, showing the matte-black
    soldermask. Light modules and the quiet zone stay white."""
    m = qr_matrix()
    n = len(m)
    N = n + 2 * quiet
    tot = N * module
    x0, y0 = cx - tot / 2.0, cy - tot / 2.0
    dark = [[False] * N for _ in range(N)]
    for r in range(n):
        for c in range(n):
            dark[r + quiet][c + quiet] = m[r][c]
    open_runs = {}
    rects = []
    for r in range(N + 1):
        runs = set()
        if r < N:
            c = 0
            while c < N:
                if not dark[r][c]:
                    c2 = c
                    while c2 < N and not dark[r][c2]:
                        c2 += 1
                    runs.add((c, c2)); c = c2
                else:
                    c += 1
        for key in list(open_runs):
            if key not in runs:
                rects.append((key[0], key[1], open_runs.pop(key), r))
        for key in runs:
            if key not in open_runs:
                open_runs[key] = r
    for (ca, cb, ra, rb) in rects:
        silk_rect(x0 + ca * module, y0 + ra * module, x0 + cb * module, y0 + rb * module, layer)
    return len(rects), tot


def silk_dot(x, y, dia=0.5, layer=pcbnew.F_SilkS):
    """Small filled silkscreen circle used as a pin-1 / orientation marker."""
    c = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_CIRCLE)
    c.SetCenter(pt(x, y)); c.SetEnd(pt(x + dia / 2.0, y))
    c.SetLayer(layer); c.SetWidth(FromMM(0.1)); c.SetFilled(True)
    b.Add(c)
    return c


def silk_line(a, c, width=0.18, layer=pcbnew.F_SilkS):
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pt(*a)); s.SetEnd(pt(*c))
    s.SetLayer(layer); s.SetWidth(FromMM(width))
    b.Add(s)


def add_via(x, y, net_name, size=0.50, drill=0.25):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pt(x, y)); v.SetWidth(FromMM(size)); v.SetDrill(FromMM(drill))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(nets[net_name]); b.Add(v)
    return v


def add_ortho_track(points, net_name, width=0.15, layer=pcbnew.F_Cu):
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6:
            continue
        if abs(x1 - x2) > 1e-6 and abs(y1 - y2) > 1e-6:
            segs = [((x1, y1), (x2, y1)), ((x2, y1), (x2, y2))]
        else:
            segs = [((x1, y1), (x2, y2))]
        for a, c in segs:
            if abs(a[0] - c[0]) < 1e-6 and abs(a[1] - c[1]) < 1e-6:
                continue
            tr = pcbnew.PCB_TRACK(b)
            tr.SetStart(pt(*a)); tr.SetEnd(pt(*c))
            tr.SetWidth(FromMM(width)); tr.SetLayer(layer)
            tr.SetNet(nets[net_name]); b.Add(tr)


def pad_xy(fp, pname):
    for p in fp.Pads():
        if p.GetName() == pname:
            pos = p.GetPosition()
            return (round(ToMM(pos.x), 4), round(ToMM(pos.y), 4))
    raise KeyError(f"Pad {pname} not found on {fp.GetReference()}")


# 1. MOUNTING HOLES (4x symmetric corner M3 @ 5.0 mm inset, refs hidden)
for i, (hx, hy) in enumerate([(X0 + 5, Y0 + 5), (X1 - 5, Y0 + 5), (X0 + 5, Y1 - 5), (X1 - 5, Y1 - 5)]):
    place("MountingHole", "MountingHole_3.2mm_M3", f"H{i+1}", "M3", hx, hy,
          show_ref=False, desc="M3 Mounting Hole (NPTH)")

# 2. RP2350 MODULE: Raspberry Pi Pico 2, vertical, USB at top, left side
PICO_X, PICO_Y = X0 + 21.0, Y0 + 30.0
# Rev 1.4 USB-edge fix: move the Pico 2 up so the front lip of its micro-USB receptacle
# (3D model y = +26.80 mm from the module centre) sits ~0.8 mm past the top board edge (Y0),
# so a USB plug's overmould never lands on the carrier.
PICO_DY = -4.0
PICO_Y0 = PICO_Y          # original centre; routes that stay put are referenced to this row
PICO_Y = PICO_Y + PICO_DY
pico_nets = {
    "40": "+5V_VBUS",
    "36": "+3V3",
    "38": "GND", "28": "GND", "23": "GND", "18": "GND", "13": "GND", "8": "GND", "3": "GND", "33": "GND",
    "21": "MUX_S0",   # GP16
    "22": "MUX_S1",   # GP17
    "24": "MUX_S2",   # GP18
    "25": "MUX_S3",   # GP19
    "26": "I2C_SDA",  # GP20
    "27": "I2C_SCL",  # GP21
    "29": "ADC_ALERT",  # GP22 <- ADS1115 ALERT/RDY (Rev 1.4)
}
u1 = place(
    "Module", "RaspberryPi_Pico_SMD",
    "U1", "Raspberry Pi Pico 2 (RP2350)", PICO_X, PICO_Y, rot=0,
    show_ref=True, ref_offset=(0.0, -27.6),  # repositioned below the module after the USB-edge shift
    pad_nets=pico_nets,
    mpn="SC1631", desc="Raspberry Pi Pico 2 module (RP2350A, 4 MB flash, USB, 3.3 V regulator)"
)
# Assign unnamed duplicate castellation pads to their numbered twin's net
named_pads = [(p.GetName(), p.GetPosition(), p.GetNet()) for p in u1.Pads() if p.GetName().isdigit()]
for p in u1.Pads():
    if p.GetName() == "":
        px, py = p.GetPosition().x, p.GetPosition().y
        for nm, pos, nt in named_pads:
            if abs(pos.y - py) < FromMM(0.05) and (pos.x - PICO_X * 1e6) * (px - PICO_X * 1e6) > 0:
                if nt.GetNetCode() > 0:
                    p.SetNet(nt)
                break

# 3. ANALOG READOUT COLUMN (4x CD74HC4067 + 1x ADS1115 + bypass caps + I2C pull-ups)
# Geometric channel mapping (zero crossings, 100% F.Cu):
#   Even row 2*i -> RIGHT side of U{65+i}: pins 23..16 (C8..C15) = cols 0..7
#   Odd  row 2*i+1 -> LEFT side of U{65+i}: pins 9..2 (C0..C7) = cols 0..7
MUX_X = X0 + 50.0  # 150.0 mm
RIGHT_PINS = ["23", "22", "21", "20", "19", "18", "17", "16"]  # C8..C15 (top->bottom)
LEFT_PINS = ["9", "8", "7", "6", "5", "4", "3", "2"]           # C0..C7 (bottom->top)

mux_fps = []
c_mux_fps = []
for i in range(4):
    my = Y0 + 11.0 + i * 10.0  # 91, 101, 111, 121
    m_nets = {
        "1": f"MUX_OUT{i}", "12": "GND", "15": "GND", "24": "+3V3",
        "10": "MUX_S0", "11": "MUX_S1", "14": "MUX_S2", "13": "MUX_S3",
    }
    for c in range(8):
        m_nets[RIGHT_PINS[c]] = f"HALL_R{2*i}C{c}"
        m_nets[LEFT_PINS[c]] = f"HALL_R{2*i + 1}C{c}"
    mfp = place(
        "Package_SO", "TSSOP-24_4.4x7.8mm_P0.65mm",
        f"U{65+i}", "CD74HC4067", MUX_X, my, rot=0,
        show_ref=True, ref_offset=(-8.4, -3.4),
        pad_nets=m_nets,
        mpn="CD74HC4067PWR", desc="16:1 Analog Multiplexer TSSOP-24"
    )
    mux_fps.append(mfp)
    cfp = place(
        "Capacitor_SMD", "C_0603_1608Metric", f"C{11+i}", "100nF 16V",
        X0 + 42.0, my, rot=90,
        show_ref=False, pad_nets={"1": "+3V3", "2": "GND"},
        mpn="CL10B104KO8NNNC", desc="100nF 16V X7R 0603"
    )
    c_mux_fps.append(cfp)

ADC_X, ADC_Y = MUX_X, Y0 + 51.0  # (150.0, 131.0)
u69 = place(
    "Package_SO", "MSOP-10_3x3mm_P0.5mm",
    "U69", "ADS1115", ADC_X, ADC_Y, rot=0,
    show_ref=True, ref_offset=(0.0, -3.2),
    pad_nets={
        "1": "GND", "2": "ADC_ALERT", "3": "GND", "8": "+3V3",
        "4": "MUX_OUT3", "5": "MUX_OUT2", "6": "MUX_OUT1", "7": "MUX_OUT0",
        "9": "I2C_SDA", "10": "I2C_SCL",
    },
    mpn="ADS1115IDGSR", desc="16-Bit 860SPS 4-Ch I2C ADC MSOP-10"
)
c15 = place(
    "Capacitor_SMD", "C_0603_1608Metric", "C15", "100nF 16V",
    X0 + 43.0, Y0 + 51.0, rot=90,
    show_ref=False, pad_nets={"1": "+3V3", "2": "GND"},
    mpn="CL10B104KO8NNNC", desc="100nF 16V X7R 0603"
)
r5 = place(
    "Resistor_SMD", "R_0603_1608Metric", "R5", "4.7k",
    X0 + 45.0, Y0 + 56.0, rot=0,
    show_ref=False, pad_nets={"1": "+3V3", "2": "I2C_SDA"},
    mpn="RC0603FR-074K7L", desc="4.7k 1% 0603 I2C Pull-Up"
)
r6 = place(
    "Resistor_SMD", "R_0603_1608Metric", "R6", "4.7k",
    X0 + 51.0, Y0 + 56.0, rot=0,
    show_ref=False, pad_nets={"1": "+3V3", "2": "I2C_SCL"},
    mpn="RC0603FR-074K7L", desc="4.7k 1% 0603 I2C Pull-Up"
)

# Test points: 5V, 3V3, GND, SDA, SCL in the central corridor
tp_defs = [
    ("TP5", "+5V_VBUS", "5V",  X0 + 39.0, Y0 + 16.0),
    ("TP1", "+3V3",     "3V3", X0 + 39.0, Y0 + 21.0),
    ("TP2", "GND",      "GND", X0 + 39.0, Y0 + 26.0),
    ("TP3", "I2C_SDA",  "SDA", X0 + 39.0, Y0 + 31.0),
    ("TP4", "I2C_SCL",  "SCL", X0 + 39.0, Y0 + 36.0),
]
tp_fps = {}
for ref, netn, lbl, tx, ty in tp_defs:
    tp_fps[ref] = place(
        "TestPoint", "TestPoint_Pad_D1.0mm", ref, lbl, tx, ty, show_ref=False,
        pad_nets={"1": netn}, desc=f"1.0mm Test Point ({lbl})"
    )

# 4. 8x8 DRV5053OA HALL-SENSOR ARRAY (exact 5.0 mm x 5.0 mm grid, aligned to muxes)
CX_ARR, CY_ARR = X0 + 78.5, Y0 + 26.7  # rows at y = 89.0, 94.0, ..., 124.0
sensor_fps = {}
row_cap_fps = []
for r in range(8):
    row_y = CY_ARR + (r - 3.5) * 5.0
    rcap = place(
        "Capacitor_SMD", "C_0603_1608Metric", f"C{101+r}", "100nF 16V",
        X0 + 99.2, row_y, rot=90,
        show_ref=False, pad_nets={"1": "+5V_VBUS", "2": "GND"},
        mpn="CL10B104KO8NNNC", desc="100nF 16V X7R 0603 Row Bypass"
    )
    row_cap_fps.append(rcap)
    for c in range(8):
        sx = CX_ARR + (c - 3.5) * 5.0  # 161.0 .. 196.0
        sfp = place(
            "Package_TO_SOT_SMD", "SOT-23",
            f"U{101 + r*8 + c}", "DRV5053OA", sx, row_y, rot=0,
            show_ref=False,
            pad_nets={"1": "+5V_VBUS", "2": f"HALL_R{r}C{c}", "3": "GND"},
            mpn="DRV5053OAQDBZR", desc="Analog Bipolar Hall-Effect Sensor -11mV/mT SOT-23"
        )
        sensor_fps[(r, c)] = sfp

# ==============================================================================
# 5. STRICTLY ORTHOGONAL ROUTING (ZERO DIAGONAL TRACKS, 0 UNCONNECTED)
# ==============================================================================

# 5a. Pico 2 power & ALL 8 GND pads
# Left GND pads (3, 8, 13, 18) -> short stub left + via to In1.Cu GND
for gpin in ("3", "8", "13", "18"):
    gx, gy = pad_xy(u1, gpin)
    add_ortho_track([(gx, gy), (gx - 1.8, gy)], "GND", width=0.30, layer=pcbnew.F_Cu)
    add_via(gx - 1.8, gy, "GND", size=0.60, drill=0.30)

# Right GND pads (23, 28, 33, 38) -> short stub right + via to In1.Cu GND
for gpin in ("23", "28", "33", "38"):
    gx, gy = pad_xy(u1, gpin)
    vx = gx + 2.2
    add_ortho_track([(gx, gy), (vx, gy)], "GND", width=0.30, layer=pcbnew.F_Cu)
    add_via(vx, gy, "GND", size=0.60, drill=0.30)

# +3V3 from Pico pin 36 -> right into In2.Cu +3V3 zone (zone starts at x = 136.5)
p36 = pad_xy(u1, "36")
add_ortho_track([p36, (137.4, p36[1])], "+3V3", width=0.35, layer=pcbnew.F_Cu)
add_via(137.4, p36[1], "+3V3", size=0.60, drill=0.30)

# +5V_VBUS from Pico pin 40 -> via -> B.Cu left/bottom -> via into In2.Cu +5V_VBUS zone
p40 = pad_xy(u1, "40")
add_ortho_track([p40, (132.9, p40[1])], "+5V_VBUS", width=0.50, layer=pcbnew.F_Cu)
add_via(132.9, p40[1], "+5V_VBUS", size=0.60, drill=0.30)
VBUS_Y0 = p40[1] - PICO_DY  # original pin-40 row (85.87): B.Cu trunk + C16 feed stay here
add_ortho_track([(132.9, p40[1]), (132.9, VBUS_Y0), (108.2, VBUS_Y0), (108.2, 137.3), (162.0, 137.3)], "+5V_VBUS", width=0.50, layer=pcbnew.B_Cu)
add_via(162.0, 137.3, "+5V_VBUS", size=0.60, drill=0.30)

# TP5 (+5V_VBUS) tap from Pico pin 40 via F.Cu
tp5_xy = pad_xy(tp_fps["TP5"], "1")
add_ortho_track([(132.9, p40[1]), (132.9, VBUS_Y0), (140.4, VBUS_Y0), (140.4, tp5_xy[1]), tp5_xy], "+5V_VBUS", width=0.25, layer=pcbnew.F_Cu)

# TP1 (+3V3) & TP2 (GND) -> direct via right beside pad
tp1_xy = pad_xy(tp_fps["TP1"], "1")
add_ortho_track([tp1_xy, (tp1_xy[0] + 1.1, tp1_xy[1])], "+3V3", width=0.20, layer=pcbnew.F_Cu)
add_via(tp1_xy[0] + 1.1, tp1_xy[1], "+3V3", size=0.50, drill=0.25)

tp2_xy = pad_xy(tp_fps["TP2"], "1")
add_ortho_track([tp2_xy, (tp2_xy[0] + 1.1, tp2_xy[1])], "GND", width=0.20, layer=pcbnew.F_Cu)
add_via(tp2_xy[0] + 1.1, tp2_xy[1], "GND", size=0.50, drill=0.25)

# 5b. 64x DRV5053OA power/GND vias + 8x Row bypass caps (C101-C108)
for (r, c), sfp in sensor_fps.items():
    p1x, p1y = pad_xy(sfp, "1")  # +5V_VBUS
    p3x, p3y = pad_xy(sfp, "3")  # GND
    add_ortho_track([(p1x, p1y), (p1x, p1y + 0.90)], "+5V_VBUS", width=0.20, layer=pcbnew.F_Cu)
    add_via(p1x, p1y + 0.90, "+5V_VBUS", size=0.50, drill=0.25)
    add_ortho_track([(p3x, p3y), (p3x, p3y - 0.95)], "GND", width=0.20, layer=pcbnew.F_Cu)
    add_via(p3x, p3y - 0.95, "GND", size=0.50, drill=0.25)

for rcap in row_cap_fps:
    p1x, p1y = pad_xy(rcap, "1")  # +5V_VBUS
    p2x, p2y = pad_xy(rcap, "2")  # GND
    add_ortho_track([(p1x, p1y), (p1x + 1.0, p1y)], "+5V_VBUS", width=0.20, layer=pcbnew.F_Cu)
    add_via(p1x + 1.0, p1y, "+5V_VBUS", size=0.50, drill=0.25)
    add_ortho_track([(p2x, p2y), (p2x + 1.0, p2y)], "GND", width=0.20, layer=pcbnew.F_Cu)
    add_via(p2x + 1.0, p2y, "GND", size=0.50, drill=0.25)

# 5c. 64x HALL_R*C* SENSOR OUTPUTS — 100% F.Cu, ZERO VIAS, ZERO CROSSINGS!
P_ARR = 0.27   # 0.13 mm track + 0.14 mm gap inside sensor array
P_COL = 0.27   # 0.13 mm track + 0.14 mm gap in vertical fan-in columns
W_SIG = 0.13

def arr_lane_y(r, c):
    row_y = CY_ARR + (r - 3.5) * 5.0
    return round(row_y + 1.53 + P_ARR * c, 4)

for i in range(4):
    mfp = mux_fps[i]
    my = Y0 + 11.0 + i * 10.0

    # EVEN ROW (r = 2*i) -> RIGHT SIDE of U{65+i} (pins 23..16), 100% F.Cu
    r_even = 2 * i
    for c in range(8):
        n = f"HALL_R{r_even}C{c}"
        ox, oy = pad_xy(sensor_fps[(r_even, c)], "2")
        ly = arr_lane_y(r_even, c)
        px, py = pad_xy(mfp, RIGHT_PINS[c])
        cx = round(157.24 - P_COL * c, 4)  # 157.24 (c=0) .. 155.35 (c=7)
        add_ortho_track([(ox, oy), (ox, ly), (cx, ly), (cx, py), (px, py)], n, width=W_SIG, layer=pcbnew.F_Cu)

    # ODD ROW (r = 2*i + 1) -> through gap below U{65+i} -> LEFT SIDE of U{65+i} (pins 9..2), 100% F.Cu
    r_odd = 2 * i + 1
    gap_y0 = my + 4.055  # 95.055, 105.055, 115.055, 125.055
    for c in range(8):
        n = f"HALL_R{r_odd}C{c}"
        ox, oy = pad_xy(sensor_fps[(r_odd, c)], "2")
        ly = arr_lane_y(r_odd, c)
        gy = round(gap_y0 + P_ARR * c, 4)
        px, py = pad_xy(mfp, LEFT_PINS[c])
        rx = round(157.24 - P_COL * c, 4)     # jog column on right side of mux (c=0 rightmost)
        lx = round(145.35 - P_COL * c, 4)     # vertical fan-in on left side of mux (145.35 .. 143.46)
        add_ortho_track(
            [(ox, oy), (ox, ly), (rx, ly), (rx, gy), (lx, gy), (lx, py), (px, py)],
            n, width=W_SIG, layer=pcbnew.F_Cu
        )

# 5d. MUX local power/GND & bypass caps C11-C14
for i, (mfp, cfp) in enumerate(zip(mux_fps, c_mux_fps)):
    # Mux pin 24 (+3V3) -> via right at x = 154.05
    p24x, p24y = pad_xy(mfp, "24")
    add_ortho_track([(p24x, p24y), (154.05, p24y)], "+3V3", width=0.20, layer=pcbnew.F_Cu)
    add_via(154.05, p24y, "+3V3", size=0.45, drill=0.25)
    # Mux pin 15 (GND) -> via right at x = 154.05
    p15x, p15y = pad_xy(mfp, "15")
    add_ortho_track([(p15x, p15y), (154.05, p15y)], "GND", width=0.20, layer=pcbnew.F_Cu)
    add_via(154.05, p15y, "GND", size=0.45, drill=0.25)
    # Mux pin 12 (GND) -> via left at x = 145.95
    p12x, p12y = pad_xy(mfp, "12")
    add_ortho_track([(p12x, p12y), (145.95, p12y)], "GND", width=0.20, layer=pcbnew.F_Cu)
    add_via(145.95, p12y, "GND", size=0.45, drill=0.25)
    # C11-C14 bypass cap vias
    c1x, c1y = pad_xy(cfp, "1")  # +3V3
    c2x, c2y = pad_xy(cfp, "2")  # GND
    add_ortho_track([(c1x, c1y), (c1x - 1.0, c1y)], "+3V3", width=0.20, layer=pcbnew.F_Cu)
    add_via(c1x - 1.0, c1y, "+3V3", size=0.50, drill=0.25)
    add_ortho_track([(c2x, c2y), (c2x - 1.0, c2y)], "GND", width=0.20, layer=pcbnew.F_Cu)
    add_via(c2x - 1.0, c2y, "GND", size=0.50, drill=0.25)

# 5e. MUX_OUT0..3 -> ADS1115 (U69 pins 4, 5, 6, 7) via B.Cu under the muxes
mux_out_x = [150.6, 149.9, 149.2, 148.5]
# Pin 4 (MUX_OUT0, left y=131.5), Pin 5 (MUX_OUT1, left y=132.0),
# Pin 6 (MUX_OUT2, right y=132.0), Pin 7 (MUX_OUT3, right y=131.5)
adc_out_targets = [
    ("7", 154.30, 131.50, 131.50),
    ("6", 153.60, 132.10, 132.00),
    ("5", 145.70, 132.10, 132.00),
    ("4", 146.40, 131.50, 131.50),
]
for i, mfp in enumerate(mux_fps):
    n = f"MUX_OUT{i}"
    p1x, p1y = pad_xy(mfp, "1")
    add_ortho_track([(p1x, p1y), (145.95, p1y)], n, width=0.15, layer=pcbnew.F_Cu)
    add_via(145.95, p1y, n, size=0.45, drill=0.25)
    bx = mux_out_x[i]
    apin, vx, vy_b, py_adc = adc_out_targets[i]
    apx, apy = pad_xy(u69, apin)
    add_ortho_track([(145.95, p1y), (bx, p1y), (bx, vy_b), (vx, vy_b)], n, width=0.15, layer=pcbnew.B_Cu)
    add_via(vx, vy_b, n, size=0.45, drill=0.25)
    add_ortho_track([(vx, vy_b), (vx, apy), (apx, apy)], n, width=0.15, layer=pcbnew.F_Cu)

# 5f. MUX_S0, MUX_S1 (left B.Cu spines at x = 138.8, 138.2)
def module_via(pin_no, netn, vx):
    px, py = pad_xy(u1, pin_no)
    add_ortho_track([(px, py), (vx, py)], netn, width=0.18, layer=pcbnew.F_Cu)
    add_via(vx, py, netn, size=0.50, drill=0.25)
    return vx, py

lane_s0 = 139.0
lane_s1 = 138.3
ys0 = [pad_xy(mfp, "10")[1] for mfp in mux_fps]
vx, vy = module_via("21", "MUX_S0", 133.0)
add_ortho_track([(vx, vy), (vx, 136.4), (lane_s0, 136.4), (lane_s0, min(ys0))], "MUX_S0", width=0.18, layer=pcbnew.B_Cu)
for mfp in mux_fps:
    px, py = pad_xy(mfp, "10")
    add_ortho_track([(lane_s0, py), (145.95, py)], "MUX_S0", width=0.15, layer=pcbnew.B_Cu)
    add_via(145.95, py, "MUX_S0", size=0.45, drill=0.25)
    add_ortho_track([(145.95, py), (px, py)], "MUX_S0", width=0.15, layer=pcbnew.F_Cu)

ys1 = [pad_xy(mfp, "11")[1] for mfp in mux_fps]
vx, vy = module_via("22", "MUX_S1", 133.7)
add_ortho_track([(vx, vy), (vx, 135.7), (lane_s1, 135.7), (lane_s1, min(ys1))], "MUX_S1", width=0.18, layer=pcbnew.B_Cu)
for mfp in mux_fps:
    px, py = pad_xy(mfp, "11")
    add_via(lane_s1, py, "MUX_S1", size=0.45, drill=0.25)
    add_ortho_track([(lane_s1, py), (139.8, py)], "MUX_S1", width=0.15, layer=pcbnew.F_Cu)
    add_via(139.8, py, "MUX_S1", size=0.45, drill=0.25)
    add_ortho_track([(139.8, py), (145.95, py)], "MUX_S1", width=0.15, layer=pcbnew.B_Cu)
    add_via(145.95, py, "MUX_S1", size=0.45, drill=0.25)
    add_ortho_track([(145.95, py), (px, py)], "MUX_S1", width=0.15, layer=pcbnew.F_Cu)

# 5g. MUX_S2, MUX_S3 (up B.Cu -> top F.Cu -> down right B.Cu spines at x = 154.05, 154.70)
for netn, pin_no, vx_mod, top_y, lane_x, mpin in [
    ("MUX_S2", "24", 134.4, 83.6, 154.65, "14"),
    ("MUX_S3", "25", 135.1, 84.3, 155.20, "13"),
]:
    vx, vy = module_via(pin_no, netn, vx_mod)
    ys = [pad_xy(mfp, mpin)[1] for mfp in mux_fps]
    add_ortho_track([(vx, vy), (vx, top_y)], netn, width=0.18, layer=pcbnew.B_Cu)
    add_via(vx, top_y, netn, size=0.50, drill=0.25)
    add_ortho_track([(vx, top_y), (lane_x, top_y)], netn, width=0.18, layer=pcbnew.F_Cu)
    add_via(lane_x, top_y, netn, size=0.50, drill=0.25)
    add_ortho_track([(lane_x, top_y), (lane_x, max(ys))], netn, width=0.18, layer=pcbnew.B_Cu)
    for mfp in mux_fps:
        px, py = pad_xy(mfp, mpin)
        add_via(lane_x, py, netn, size=0.45, drill=0.25)
        add_ortho_track([(lane_x, py), (px, py)], netn, width=0.15, layer=pcbnew.F_Cu)

# 5h. I2C_SDA & I2C_SCL: Pico 2 -> TP3/TP4 -> R5/R6 -> ADS1115 (U69 pins 9, 10)
# Route up B.Cu to TP3/TP4, then down B.Cu -> F.Cu hop across S0/S1 -> B.Cu -> R5/R6 & U69
p_sda = pad_xy(u69, "9")   # (152.1, 130.5)
p_scl = pad_xy(u69, "10")  # (152.1, 130.0)
r5_p1, r5_p2 = pad_xy(r5, "1"), pad_xy(r5, "2")
r6_p1, r6_p2 = pad_xy(r6, "1"), pad_xy(r6, "2")
tp3_xy = pad_xy(tp_fps["TP3"], "1")
tp4_xy = pad_xy(tp_fps["TP4"], "1")

# I2C_SDA: Pico pin 26 -> via at 135.8 -> B.Cu to TP3 (y=111) & down to y=134.8 -> F.Cu across S0/S1 -> R5 pad 2 -> U69 pin 9
vx_sda, vy_sda = module_via("26", "I2C_SDA", 135.8)
add_ortho_track([(vx_sda, vy_sda), (vx_sda, tp3_xy[1])], "I2C_SDA", width=0.18, layer=pcbnew.B_Cu)
add_via(vx_sda, tp3_xy[1], "I2C_SDA", size=0.50, drill=0.25)
add_ortho_track([(vx_sda, tp3_xy[1]), tp3_xy], "I2C_SDA", width=0.18, layer=pcbnew.F_Cu)

add_ortho_track([(vx_sda, vy_sda), (vx_sda, 134.8)], "I2C_SDA", width=0.18, layer=pcbnew.B_Cu)
add_via(vx_sda, 134.8, "I2C_SDA", size=0.50, drill=0.25)
# F.Cu straight right across S0/S1 to R5 pad 2 (145.825, 136.0)
add_ortho_track([(vx_sda, 134.8), (r5_p2[0], 134.8), r5_p2], "I2C_SDA", width=0.18, layer=pcbnew.F_Cu)
# From R5 pad 2 -> via to B.Cu -> right to 154.0 -> up to 130.5 -> via to F.Cu -> U69 pin 9
add_ortho_track([r5_p2, (r5_p2[0], 134.8), (147.2, 134.8)], "I2C_SDA", width=0.18, layer=pcbnew.F_Cu)
add_via(147.2, 134.8, "I2C_SDA", size=0.50, drill=0.25)
add_ortho_track([(147.2, 134.8), (155.4, 134.8), (155.4, p_sda[1])], "I2C_SDA", width=0.18, layer=pcbnew.B_Cu)
add_via(155.4, p_sda[1], "I2C_SDA", size=0.45, drill=0.25)
add_ortho_track([(155.4, p_sda[1]), p_sda], "I2C_SDA", width=0.15, layer=pcbnew.F_Cu)

# I2C_SCL: Pico pin 27 -> via at 136.5 -> B.Cu to TP4 (y=116) & down to y=134.1 -> F.Cu across S0/S1 -> R6 pad 2 -> U69 pin 10
vx_scl, vy_scl = module_via("27", "I2C_SCL", 136.5)
add_ortho_track([(vx_scl, vy_scl), (vx_scl, tp4_xy[1])], "I2C_SCL", width=0.18, layer=pcbnew.B_Cu)
add_via(vx_scl, tp4_xy[1], "I2C_SCL", size=0.50, drill=0.25)
add_ortho_track([(vx_scl, tp4_xy[1]), tp4_xy], "I2C_SCL", width=0.18, layer=pcbnew.F_Cu)

add_ortho_track([(vx_scl, vy_scl), (vx_scl, 134.1)], "I2C_SCL", width=0.18, layer=pcbnew.B_Cu)
add_via(vx_scl, 134.1, "I2C_SCL", size=0.50, drill=0.25)
# F.Cu right across S0/S1 to x=151.825 (R6 pad 2) -> down to R6 pad 2, and up to U69 pin 10
add_ortho_track([(vx_scl, 134.1), (r6_p2[0], 134.1), r6_p2], "I2C_SCL", width=0.18, layer=pcbnew.F_Cu)
add_ortho_track([(r6_p2[0], 134.1), (153.2, 134.1)], "I2C_SCL", width=0.18, layer=pcbnew.F_Cu)
add_via(153.2, 134.1, "I2C_SCL", size=0.50, drill=0.25)
add_ortho_track([(153.2, 134.1), (154.8, 134.1), (154.8, p_scl[1])], "I2C_SCL", width=0.18, layer=pcbnew.B_Cu)
add_via(154.8, p_scl[1], "I2C_SCL", size=0.45, drill=0.25)
add_ortho_track([(154.8, p_scl[1]), p_scl], "I2C_SCL", width=0.15, layer=pcbnew.F_Cu)

# 5i. U69 (ADS1115), C15, R5, R6 local +3V3 and GND vias
# U69 pin 1 (GND, 147.9, 130.0) & pin 3 (GND, 147.9, 131.0)
u69_p1 = pad_xy(u69, "1")
u69_p3 = pad_xy(u69, "3")
u69_p8 = pad_xy(u69, "8")
add_ortho_track([u69_p1, (146.4, u69_p1[1])], "GND", width=0.18, layer=pcbnew.F_Cu)
add_via(146.4, u69_p1[1], "GND", size=0.45, drill=0.25)
add_ortho_track([u69_p3, (145.7, u69_p3[1])], "GND", width=0.18, layer=pcbnew.F_Cu)
add_via(145.7, u69_p3[1], "GND", size=0.45, drill=0.25)
add_ortho_track([u69_p8, (153.6, u69_p8[1])], "+3V3", width=0.18, layer=pcbnew.F_Cu)
add_via(153.6, u69_p8[1], "+3V3", size=0.45, drill=0.25)

# C15 vias
c15_p1, c15_p2 = pad_xy(c15, "1"), pad_xy(c15, "2")
add_ortho_track([c15_p1, (c15_p1[0] - 1.0, c15_p1[1])], "+3V3", width=0.20, layer=pcbnew.F_Cu)
add_via(c15_p1[0] - 1.0, c15_p1[1], "+3V3", size=0.50, drill=0.25)
add_ortho_track([c15_p2, (c15_p2[0] - 1.0, c15_p2[1])], "GND", width=0.20, layer=pcbnew.F_Cu)
add_via(c15_p2[0] - 1.0, c15_p2[1], "GND", size=0.50, drill=0.25)

# R5 & R6 pad 1 (+3V3) -> via straight below
add_ortho_track([r5_p1, (r5_p1[0] - 1.0, r5_p1[1])], "+3V3", width=0.20, layer=pcbnew.F_Cu)
add_via(r5_p1[0] - 1.0, r5_p1[1], "+3V3", size=0.50, drill=0.25)
add_ortho_track([r6_p1, (r6_p1[0] - 1.0, r6_p1[1])], "+3V3", width=0.20, layer=pcbnew.F_Cu)
add_via(r6_p1[0] - 1.0, r6_p1[1], "+3V3", size=0.50, drill=0.25)

# 5j. REV 1.4 BULK & COL-0 DECOUPLING
# C16: 4.7 uF 16 V X7R 0805 bulk on +5V_VBUS, right of Pico 2 pin 40 (USB inrush < 10 uF)
c16 = place(
    "Capacitor_SMD", "C_0805_2012Metric", "C16", "4.7uF 16V",
    135.2, 89.3, rot=270, show_ref=True, ref_offset=(2.6, -0.4),  # horizontal 0 deg, single-direction silkscreen
    pad_nets={"1": "+5V_VBUS", "2": "GND"},
    mpn="", desc="4.7uF 16V X7R 0805 VBUS Bulk (near Pico 2 pin 40)"
)
c16.Reference().SetTextAngleDegrees(0)
c16_p1 = pad_xy(c16, "1")  # +5V_VBUS (lower pad, rot 90)
c16_p2 = pad_xy(c16, "2")  # GND (upper pad)
print("C16 pads", c16_p1, c16_p2)
# +5V pad (top) -> straight up on F.Cu into the VBUS trace at y = 85.87
add_ortho_track([c16_p1, (c16_p1[0], 85.87)], "+5V_VBUS", width=0.40, layer=pcbnew.F_Cu)
# GND pad (bottom) -> via to the right, into In1.Cu GND
add_ortho_track([c16_p2, (c16_p2[0] + 1.3, c16_p2[1])], "GND", width=0.25, layer=pcbnew.F_Cu)
add_via(c16_p2[0] + 1.3, c16_p2[1], "GND", size=0.50, drill=0.25)

# C17: 10 uF 10 V X7R 0805 bulk on +3V3, left of C15 / ADS1115 U69, over the In2.Cu +3V3 plane
c17 = place(
    "Capacitor_SMD", "C_0805_2012Metric", "C17", "10uF 10V",
    139.8, 131.0, rot=90, show_ref=True, ref_offset=(0.0, 2.3),  # horizontal 0 deg, single-direction silkscreen
    pad_nets={"1": "+3V3", "2": "GND"},
    mpn="", desc="10uF 10V X7R 0805 +3V3 Bulk (near ADS1115 U69)"
)
c17.Reference().SetTextAngleDegrees(0)
c17_p1 = pad_xy(c17, "1")
c17_p2 = pad_xy(c17, "2")
print("C17 pads", c17_p1, c17_p2)
add_ortho_track([c17_p1, (c17_p1[0] + 1.1, c17_p1[1])], "+3V3", width=0.25, layer=pcbnew.F_Cu)
add_via(c17_p1[0] + 1.1, c17_p1[1], "+3V3", size=0.50, drill=0.25)
add_ortho_track([c17_p2, (c17_p2[0] + 1.1, c17_p2[1])], "GND", width=0.25, layer=pcbnew.F_Cu)
add_via(c17_p2[0] + 1.1, c17_p2[1], "GND", size=0.50, drill=0.25)

# C201-C208: 100 nF 16 V X7R 0402 Col-0 bypass caps on the left edge of column 0 (one per row)
col0_caps = []
for r in range(8):
    row_y = CY_ARR + (r - 3.5) * 5.0
    cfp = place(
        "Capacitor_SMD", "C_0402_1005Metric", f"C{201+r}", "100nF 16V",
        158.2, row_y - 0.2, rot=90, show_ref=False,
        pad_nets={"1": "+5V_VBUS", "2": "GND"},
        mpn="", desc="100nF 16V X7R 0402 Col 0 Bypass"
    )
    col0_caps.append(cfp)
    q1 = pad_xy(cfp, "1")  # +5V_VBUS
    q2 = pad_xy(cfp, "2")  # GND
    if r == 0:
        print("C201 pads", q1, q2)
    # vias placed beyond the pad ends (above the GND pad, below the +5V pad) within the pocket
    # +5V pad (lower) -> right on F.Cu into the sensor's own +5V via (160.062, row_y - 0.05)
    add_ortho_track([q1, (160.062, q1[1]), (160.062, row_y - 0.05)], "+5V_VBUS", width=0.20, layer=pcbnew.F_Cu)
    # GND pad (upper) -> right, down the gap between cap and sensor pads, to a GND via below the cap
    add_ortho_track([q2, (157.58, q2[1]), (157.58, row_y + 0.95), (158.35, row_y + 0.95)], "GND", width=0.15, layer=pcbnew.F_Cu)
    add_via(158.35, row_y + 0.95, "GND", size=0.45, drill=0.25)

# 5k. REV 1.4: ADS1115 pin 2 (ALERT/RDY) -> Pico 2 pin 29 (GP22)
# F.Cu left from U69 pin 2, via to B.Cu, B.Cu left (clear of MUX_OUT2/3 at y = 131.5/132.1),
# via between C17 and C15, F.Cu up, left above C17/fence, down at x = 133.3, left into pin 29.
alert_p2 = pad_xy(u69, "2")
add_ortho_track([alert_p2, (145.2, 130.5)], "ADC_ALERT", width=0.15, layer=pcbnew.F_Cu)
add_via(145.2, 130.5, "ADC_ALERT", size=0.45, drill=0.25)
add_ortho_track([(145.2, 130.5), (145.2, 129.2), (141.4, 129.2)], "ADC_ALERT", width=0.15, layer=pcbnew.B_Cu)
add_via(141.4, 129.2, "ADC_ALERT", size=0.45, drill=0.25)
# F.Cu up the gap between C17/fence vias and C14 vias, then left above the TP4 row into pin 29
add_ortho_track([(141.4, 129.2), (141.4, 128.3), (140.45, 128.3), (140.45, pad_xy(u1, "29")[1]), pad_xy(u1, "29")],
                "ADC_ALERT", width=0.15, layer=pcbnew.F_Cu)

# 6. GROUND VIA FENCING (perimeter + analog/digital isolation)
FENCE_X = 137.4
for vy in [88.0 + i * 3.0 for i in range(15)]:
    if vy > Y1 - 7.0:
        continue
    # Skip near p36 (+3V3 via at 137.4, 96.03) and TP3/TP4 F.Cu hops (111, 116)
    if abs(vy - p36[1]) < 1.5 or abs(vy - tp3_xy[1]) < 1.5 or abs(vy - tp4_xy[1]) < 1.5:
        continue
    add_via(FENCE_X, vy, "GND", size=0.55, drill=0.30)

for vx in [X0 + 10.0 + i * 4.0 for i in range(24)]:
    if vx > X1 - 9.0:
        continue
    # Top-edge fence vias under the shifted Pico 2 USB end would land on its pads -> skip them
    if not (PICO_X - 11.5 <= vx <= PICO_X + 11.5):
        add_via(vx, Y0 + 1.8, "GND", size=0.55, drill=0.30)
    add_via(vx, Y1 - 1.8, "GND", size=0.55, drill=0.30)

for vy in [Y0 + 10.0 + i * 4.0 for i in range(11)]:
    if vy > Y1 - 9.0:
        continue
    add_via(X1 - 1.8, vy, "GND", size=0.55, drill=0.30)
    add_via(X0 + 1.8, vy, "GND", size=0.55, drill=0.30)

# 7. PLANES (In1.Cu solid GND, In2.Cu split +3V3 / +5V_VBUS, B.Cu stitched GND pour)
def add_plane_zone(layer, net_name, inset=0.5):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer); z.SetNet(nets[net_name])
    z.SetMinThickness(FromMM(0.2)); z.SetLocalClearance(FromMM(0.2))
    z.SetThermalReliefGap(FromMM(0.25)); z.SetThermalReliefSpokeWidth(FromMM(0.3))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    poly = z.Outline(); poly.NewOutline()
    for px, py in [(X0+inset, Y0+inset), (X1-inset, Y0+inset), (X1-inset, Y1-inset), (X0+inset, Y1-inset)]:
        poly.Append(FromMM(px), FromMM(py))
    b.Add(z)
    return z

def add_rect_zone(layer, net_name, xa, ya, xb, yb, clearance=0.25):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer); z.SetNet(nets[net_name])
    z.SetMinThickness(FromMM(0.2)); z.SetLocalClearance(FromMM(clearance))
    z.SetThermalReliefGap(FromMM(0.25)); z.SetThermalReliefSpokeWidth(FromMM(0.3))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    poly = z.Outline(); poly.NewOutline()
    for px, py in [(xa, ya), (xb, ya), (xb, yb), (xa, yb)]:
        poly.Append(FromMM(px), FromMM(py))
    b.Add(z)
    return z

add_plane_zone(pcbnew.In1_Cu, "GND", inset=0.5)
# In2.Cu split: +3V3 covers readout column + C11-C15 + R5-R6 + Pico 3V3 via; +5V_VBUS covers 8x8 array + C101-C108
add_rect_zone(pcbnew.In2_Cu, "+3V3", 136.5, 82.0, 156.3, 138.6)
add_rect_zone(pcbnew.In2_Cu, "+5V_VBUS", 157.5, 81.0, X1 - 0.8, Y1 - 0.8)
add_plane_zone(pcbnew.B_Cu, "GND", inset=0.5)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())

# 8. BLACKOUT SILKSCREEN (upright, readable, selective refs, pinout labels)
# 8a. Section callouts and bottom title (shared baselines, balanced spacing)
# Title banner (knockout) moved to the left of the bottom band to free room for the QR code
silk_text("8x8 HALL CAMERA", 175.3, 130.75, size=1.0, thick=0.17, bold=True, knockout=True)
silk_text("PICO 2 (RP2350)  ·  REV 1.5", 175.3, 133.15, size=1.0, thick=0.17, bold=True, knockout=True)
silk_text("64x DRV5053OA  ·  5.0 mm PITCH", CX_ARR, Y0 + 4.0, size=0.85, thick=0.15, knockout=True)
silk_text("4x CD74HC4067", MUX_X, Y0 + 4.0, size=0.85, thick=0.15, knockout=True)
# Repository QR code (bottom-right, front silkscreen): 29 x 29 modules x 0.32 mm + 2-module quiet zone = 10.56 mm
_qr_rects, _qr_side = silk_qr(194.2, 132.0, module=0.32, quiet=2)
print(f"QR code: {_qr_side:.2f} mm square, {_qr_rects} silkscreen rectangles, url {QR_URL}")
silk_text("ADS1115", ADC_X + 10.5, Y0 + 51.0, size=0.85, thick=0.15, bold=True, knockout=True)

# 8b. Pico 2 right-edge pinout labels: left-aligned column, each centred on its pad
PIN_LBL_X = 133.05
for pin_no, lbl in [("40", "VBUS"), ("36", "3V3"), ("38", "GND"), ("29", "GP22"), ("27", "SCL"), ("26", "SDA"),
                    ("25", "S3"), ("24", "S2"), ("22", "S1"), ("21", "S0")]:
    px, py = pad_xy(u1, pin_no)
    silk_text(lbl, PIN_LBL_X, py, size=0.80, thick=0.14, hjust=pcbnew.GR_TEXT_H_ALIGN_LEFT)

u1.Reference().SetPosition(pt(PICO_X, pad_xy(u1, "20")[1] + 3.6))
u1.Reference().SetTextAngleDegrees(0)

# 8c. USB-end orientation marker above the Pico 2 USB connector (top edge of the module)
# USB-end orientation dot moved beside the USB receptacle (left), level with its body
silk_dot(PICO_X - 6.0, Y0 + 1.8, dia=0.5)

# 8d. Test-point column: header + centred labels
silk_text("TP", X0 + 39.0, Y0 + 12.3, size=0.80, thick=0.15, bold=True)
for ref, netn, lbl, tx, ty in tp_defs:
    silk_text(lbl, tx, ty - 1.6, size=0.80, thick=0.14)

# 8e. Pin-1 orientation dots (filled) beside the library pin-1 marks of the muxes and the ADC
for i in range(4):
    my = Y0 + 11.0 + i * 10.0
    silk_dot(145.05, my - 3.58, dia=0.5)
silk_dot(146.85, ADC_Y - 1.75, dia=0.5)

# 8f. 8x8 array coordinate indices: C0-C7 above each column, R0-R7 right of each row (5.0 mm pitch)
for c in range(8):
    silk_text(f"C{c}", CX_ARR + (c - 3.5) * 5.0, Y0 + 5.85, size=0.80, thick=0.14)
for r in range(8):
    silk_text(f"R{r}", X1 - 4.75, CY_ARR + (r - 3.5) * 5.0, size=0.80, thick=0.14)

# 8g. Corner brackets around the active 35 x 35 mm sensing area
ax0, ax1 = CX_ARR - 17.5 - 3.4, CX_ARR + 17.5 + 2.1  # left brackets moved out 0.8 mm to clear Col-0 bypass caps
ay0, ay1 = CY_ARR - 17.5 - 2.2, CY_ARR + 17.5 + 2.2
for (px, py, sx, sy) in [(ax0, ay0, 1, 1), (ax1, ay0, -1, 1), (ax0, ay1, 1, -1), (ax1, ay1, -1, -1)]:
    silk_line((px, py), (px + sx * 2.5, py), width=0.2)
    silk_line((px, py), (px, py + sy * 2.5), width=0.2)

# 8h. Back silkscreen: minimal technical spec block in the clear area below the array
BACK = pcbnew.B_SilkS
silk_text("8x8 HALL-EFFECT MAGNETIC CAMERA · REV 1.5", 178.5, 125.95, size=0.80, thick=0.14, layer=BACK, bold=True)
silk_text("64x DRV5053OA (5.0 mm PITCH, +5V VBUS) · 4x CD74HC4067 · ADS1115 (0x48)", 178.5, 127.45, size=0.80, thick=0.14, layer=BACK)
silk_text("USB 5V VIA PICO 2 VBUS · 3V3 READOUT (<2 mA) · OPEN HARDWARE (MIT)", 178.5, 128.95, size=0.80, thick=0.14, layer=BACK)

# 9. VERIFY ZERO DIAGONALS + SAVE
diag_count = 0
track_count = 0
for item in b.GetTracks():
    if isinstance(item, pcbnew.PCB_TRACK) and not isinstance(item, pcbnew.PCB_VIA):
        track_count += 1
        s, e = item.GetStart(), item.GetEnd()
        if s.x != e.x and s.y != e.y:
            diag_count += 1
assert diag_count == 0, f"Found {diag_count} diagonal tracks!"

pcbnew.SaveBoard(OUT_PCB, b)

with open(OUT_PCB, "r", encoding="utf-8") as f:
    pcb_txt = f.read()

stackup_lines = [
    '\t\t(stackup',
    '\t\t\t(layer "F.SilkS" (type "Top Silk Screen") (color "White"))',
    '\t\t\t(layer "F.Paste" (type "Top Solder Paste"))',
    '\t\t\t(layer "F.Mask" (type "Top Solder Mask") (color "Black") (thickness 0.01))',
    '\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))',
    '\t\t\t(layer "dielectric 1" (type "prepreg") (thickness 0.2104) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))',
    '\t\t\t(layer "In1.Cu" (type "copper") (thickness 0.0152))',
    '\t\t\t(layer "dielectric 2" (type "core") (thickness 1.065) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))',
    '\t\t\t(layer "In2.Cu" (type "copper") (thickness 0.0152))',
    '\t\t\t(layer "dielectric 3" (type "prepreg") (thickness 0.2104) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))',
    '\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))',
    '\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (color "Black") (thickness 0.01))',
    '\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))',
    '\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))',
    '\t\t\t(copper_finish "ENIG")',
    '\t\t\t(dielectric_constraints no)',
    '\t\t)',
]
stackup_sexpr = "\n".join(stackup_lines)
# Rev 1.4 schematic-parity cleanup: library-qualified footprint names, and root-sheet '/' prefix on local signal nets.
# Power nets from power symbols (GND, +3V3, +5V_VBUS) are global and carry no '/' in the schematic netlist.
import re
_libmap = {"C_0402_1005Metric": "Capacitor_SMD", "C_0603_1608Metric": "Capacitor_SMD", "C_0805_2012Metric": "Capacitor_SMD",
           "R_0603_1608Metric": "Resistor_SMD", "SOT-23": "Package_TO_SOT_SMD", "TSSOP-24_4.4x7.8mm_P0.65mm": "Package_SO",
           "MSOP-10_3x3mm_P0.5mm": "Package_SO", "RaspberryPi_Pico_SMD": "Module", "TestPoint_Pad_D1.0mm": "TestPoint",
           "MountingHole_3.2mm_M3": "MountingHole"}
_power = {"GND", "+3V3", "+5V_VBUS"}
def _fp_fix(m):
    n = m.group(1)
    return '(footprint "' + _libmap[n] + ':' + n + '"' if n in _libmap else m.group(0)
pcb_txt = re.sub(r'\(footprint "([^:"]+)"', _fp_fix, pcb_txt)
def _net_fix(m):
    n = m.group(1)
    return '(net "' + n + '")' if n in _power else '(net "/' + n + '")'
pcb_txt = re.sub(r'\(net "([^"/][^"]*)"\)', _net_fix, pcb_txt)
_fplibs = sorted(set(_libmap.values()))
with open(os.path.join(HW, "fp-lib-table"), "w", encoding="utf-8") as _f:
    _f.write("(fp_lib_table\n  (version 7)\n" + "".join(
        '  (lib (name "%s")(type "KiCad")(uri "${KICAD10_FOOTPRINT_DIR}/%s.pretty")(options "")(descr ""))\n' % (l, l) for l in _fplibs) + ")\n")
pcb_txt = pcb_txt.replace("$" + "{KICAD10_3DMODEL_DIR}", M3D).replace("$" + "{KICAD9_3DMODEL_DIR}", M3D)
if "(stackup" not in pcb_txt:
    pcb_txt = pcb_txt.replace("\t(setup\n", "\t(setup\n" + stackup_sexpr + "\n", 1)
with open(OUT_PCB, "w", encoding="utf-8") as f:
    f.write(pcb_txt)

pro_data = {
    "meta": {"filename": "hall_array_8x8.kicad_pro", "version": 3},
    "net_settings": {"classes": [{"name": "Default", "clearance": 0.127, "track_width": 0.15, "via_diameter": 0.50, "via_drill": 0.25}]},
    "board": {
        "design_settings": {
            "defaults": {"board_outline_line_width": 0.1, "copper_line_width": 0.15, "silk_line_width": 0.15},
            "rules": {
                "min_clearance": 0.127,
                "min_copper_edge_clearance": 0.30,
                "min_hole_clearance": 0.18,
                "min_silk_clearance": 0.05,
                "min_track_width": 0.127,
                "min_via_annular_width": 0.10,
                "min_via_diameter": 0.45,
                "min_through_hole_diameter": 0.25,
            },
        }
    },
}
with open(OUT_PRO, "w", encoding="utf-8") as f:
    json.dump(pro_data, f, indent=2)

fps = list(b.GetFootprints())
vis_refs = sorted([fp.GetReference() for fp in fps if fp.Reference().IsVisible()])
vias = [t for t in b.GetTracks() if isinstance(t, pcbnew.PCB_VIA)]
print(f"Saved: {OUT_PCB}")
print(f"Footprints: {len(fps)} | Tracks: {track_count} (diagonal: {diag_count}) | Vias: {len(vias)} | Zones: {len(b.Zones())}")
print(f"Visible refs ({len(vis_refs)}): {vis_refs}")
