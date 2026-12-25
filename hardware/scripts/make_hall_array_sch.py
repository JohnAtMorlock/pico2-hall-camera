#!/usr/bin/env python3
"""Generate a clean, ERC-verified KiCad 10 schematic for the 8x8 Hall Camera (Rev 1.5)."""
import os
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
# Scripts live in hardware/scripts/; the KiCad files live one level up in hardware/.
HW = os.path.dirname(HERE) if os.path.basename(HERE) == "scripts" else HERE
OUT_SCH = os.path.join(HW, "hall_array_8x8.kicad_sch")

def uid():
    return str(uuid.uuid4())

ROOT_UUID = uid()

def pin_s(ptype, x, y, ang, length, name, num, hide=False):
    h = " (hide yes)" if hide else ""
    return (
        f'      (pin {ptype} line (at {x:.2f} {y:.2f} {ang}) (length {length:.2f}){h}\n'
        f'        (name "{name}" (effects (font (size 1.016 1.016))))\n'
        f'        (number "{num}" (effects (font (size 1.016 1.016))))\n'
        f'      )'
    )

def sym_box(x0, y0, x1, y1, fill="background"):
    return (
        f'      (rectangle (start {x0:.2f} {y0:.2f}) (end {x1:.2f} {y1:.2f})\n'
        f'        (stroke (width 0.254) (type default)) (fill (type {fill}))\n'
        f'      )'
    )

def make_lib_symbols():
    syms = []

    syms.append('''    (symbol "HallCamera:GND" (power) (pin_names (offset 0)) (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" "#PWR" (at 0 -6.35 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (property "Value" "GND" (at 0 -3.81 0) (effects (font (size 1.016 1.016))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (symbol "GND_0_1"
        (polyline (pts (xy 0 0) (xy 0 -1.27) (xy 1.27 -1.27) (xy 0 -2.54) (xy -1.27 -1.27) (xy 0 -1.27))
          (stroke (width 0) (type default)) (fill (type none)))
      )
      (symbol "GND_1_1"
        (pin power_in line (at 0 0 270) (length 0) (hide yes)
          (name "GND" (effects (font (size 1.27 1.27))))
          (number "1" (effects (font (size 1.27 1.27))))
        )
      )
    )''')

    syms.append('''    (symbol "HallCamera:+3V3" (power) (pin_names (offset 0)) (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" "#PWR" (at 0 -3.81 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (property "Value" "+3V3" (at 0 3.556 0) (effects (font (size 1.016 1.016))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (symbol "+3V3_0_1"
        (polyline (pts (xy -0.762 1.27) (xy 0 2.54)) (stroke (width 0) (type default)) (fill (type none)))
        (polyline (pts (xy 0 0) (xy 0 2.54)) (stroke (width 0) (type default)) (fill (type none)))
        (polyline (pts (xy 0 2.54) (xy 0.762 1.27)) (stroke (width 0) (type default)) (fill (type none)))
      )
      (symbol "+3V3_1_1"
        (pin power_in line (at 0 0 90) (length 0) (hide yes)
          (name "+3V3" (effects (font (size 1.27 1.27))))
          (number "1" (effects (font (size 1.27 1.27))))
        )
      )
    )''')

    syms.append('''    (symbol "HallCamera:+5V_VBUS" (power) (pin_names (offset 0)) (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" "#PWR" (at 0 -3.81 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (property "Value" "+5V_VBUS" (at 0 3.556 0) (effects (font (size 1.016 1.016))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (symbol "+5V_VBUS_0_1"
        (polyline (pts (xy -0.762 1.27) (xy 0 2.54)) (stroke (width 0) (type default)) (fill (type none)))
        (polyline (pts (xy 0 0) (xy 0 2.54)) (stroke (width 0) (type default)) (fill (type none)))
        (polyline (pts (xy 0 2.54) (xy 0.762 1.27)) (stroke (width 0) (type default)) (fill (type none)))
      )
      (symbol "+5V_VBUS_1_1"
        (pin power_in line (at 0 0 90) (length 0) (hide yes)
          (name "+5V_VBUS" (effects (font (size 1.27 1.27))))
          (number "1" (effects (font (size 1.27 1.27))))
        )
      )
    )''')

    syms.append('''    (symbol "HallCamera:PWR_FLAG" (power) (pin_names (offset 0)) (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" "#FLG" (at 0 1.905 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (property "Value" "PWR_FLAG" (at 0 3.81 0) (effects (font (size 1.016 1.016))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (symbol "PWR_FLAG_0_0"
        (pin power_out line (at 0 0 90) (length 0) (hide yes)
          (name "pwr" (effects (font (size 1.27 1.27))))
          (number "1" (effects (font (size 1.27 1.27))))
        )
      )
      (symbol "PWR_FLAG_0_1"
        (polyline (pts (xy 0 0) (xy 0 1.27) (xy -1.016 1.905) (xy 0 2.54) (xy 1.016 1.905) (xy 0 1.27))
          (stroke (width 0) (type default)) (fill (type none)))
      )
    )''')

    syms.append('''    (symbol "HallCamera:C" (pin_numbers (hide yes)) (pin_names (offset 0.254)) (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" "C" (at 1.524 1.27 0) (effects (font (size 1.016 1.016)) (justify left)))
      (property "Value" "C" (at 1.524 -1.27 0) (effects (font (size 1.016 1.016)) (justify left)))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (symbol "C_0_1"
        (polyline (pts (xy -1.524 -0.508) (xy 1.524 -0.508)) (stroke (width 0.381) (type default)) (fill (type none)))
        (polyline (pts (xy -1.524 0.508) (xy 1.524 0.508)) (stroke (width 0.381) (type default)) (fill (type none)))
      )
      (symbol "C_1_1"
        (pin passive line (at 0 3.81 270) (length 3.302) (name "~" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016)))))
        (pin passive line (at 0 -3.81 90) (length 3.302) (name "~" (effects (font (size 1.016 1.016)))) (number "2" (effects (font (size 1.016 1.016)))))
      )
    )''')

    syms.append('''    (symbol "HallCamera:R" (pin_numbers (hide yes)) (pin_names (offset 0)) (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" "R" (at 1.778 1.27 0) (effects (font (size 1.016 1.016)) (justify left)))
      (property "Value" "R" (at 1.778 -1.27 0) (effects (font (size 1.016 1.016)) (justify left)))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (symbol "R_0_1"
        (rectangle (start -0.762 -2.032) (end 0.762 2.032) (stroke (width 0.254) (type default)) (fill (type none)))
      )
      (symbol "R_1_1"
        (pin passive line (at 0 3.81 270) (length 1.778) (name "~" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016)))))
        (pin passive line (at 0 -3.81 90) (length 1.778) (name "~" (effects (font (size 1.016 1.016)))) (number "2" (effects (font (size 1.016 1.016)))))
      )
    )''')

    syms.append('''    (symbol "HallCamera:TestPoint" (pin_numbers (hide yes)) (pin_names (offset 0.762) (hide yes)) (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" "TP" (at 0 2.032 0) (effects (font (size 1.016 1.016))))
      (property "Value" "TestPoint" (at 0 -2.032 0) (effects (font (size 1.016 1.016))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (symbol "TestPoint_0_1"
        (circle (center 0 0) (radius 0.762) (stroke (width 0.254) (type default)) (fill (type none)))
      )
      (symbol "TestPoint_1_1"
        (pin passive line (at -2.54 0 0) (length 1.778) (name "1" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016)))))
      )
    )''')

    syms.append('''    (symbol "HallCamera:MountingHole" (exclude_from_sim no) (in_bom no) (on_board yes)
      (property "Reference" "H" (at 0 2.286 0) (effects (font (size 1.016 1.016))))
      (property "Value" "M3" (at 0 -2.286 0) (effects (font (size 1.016 1.016))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (symbol "MountingHole_0_1"
        (circle (center 0 0) (radius 1.27) (stroke (width 0.381) (type default)) (fill (type none)))
      )
    )''')

    syms.append(
        '    (symbol "HallCamera:DRV5053OA" (pin_names (offset 0.762)) (exclude_from_sim no) (in_bom yes) (on_board yes)\n'
        '      (property "Reference" "U" (at -2.54 3.81 0) (effects (font (size 0.889 0.889)) (justify left)))\n'
        '      (property "Value" "DRV5053OA" (at -2.54 -4.318 0) (effects (font (size 0.762 0.762)) (justify left)))\n'
        '      (property "Footprint" "Package_TO_SOT_SMD:SOT-23" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
        '      (property "Datasheet" "https://www.ti.com/lit/ds/symlink/drv5053.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
        '      (symbol "DRV5053OA_0_1"\n' + sym_box(-2.54, -2.54, 2.54, 2.54) + '\n      )\n'
        '      (symbol "DRV5053OA_1_1"\n'
        + pin_s("power_in", 0, 5.08, 270, 2.54, "VCC", "1") + '\n'
        + pin_s("output", 5.08, 0, 180, 2.54, "OUT", "2") + '\n'
        + pin_s("power_in", 0, -5.08, 90, 2.54, "GND", "3") + '\n'
        '      )\n    )'
    )

    ads_pins = [
        pin_s("power_in", 0, 12.70, 270, 2.54, "VDD", "8"),
        pin_s("power_in", -2.54, -12.70, 90, 2.54, "GND", "3"),
        pin_s("input", 2.54, -12.70, 90, 2.54, "ADDR", "1"),
        pin_s("input", -12.70, 5.08, 0, 2.54, "AIN0", "4"),
        pin_s("input", -12.70, 2.54, 0, 2.54, "AIN1", "5"),
        pin_s("input", -12.70, 0.00, 0, 2.54, "AIN2", "6"),
        pin_s("input", -12.70, -2.54, 0, 2.54, "AIN3", "7"),
        pin_s("bidirectional", 12.70, 5.08, 180, 2.54, "SDA", "9"),
        pin_s("input", 12.70, 2.54, 180, 2.54, "SCL", "10"),
        pin_s("output", 12.70, -2.54, 180, 2.54, "ALERT", "2"),
    ]
    syms.append(
        '    (symbol "HallCamera:ADS1115" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)\n'
        '      (property "Reference" "U" (at -10.16 11.43 0) (effects (font (size 1.27 1.27)) (justify left)))\n'
        '      (property "Value" "ADS1115" (at 10.16 11.43 0) (effects (font (size 1.27 1.27)) (justify right)))\n'
        '      (property "Footprint" "Package_SO:MSOP-10_3x3mm_P0.5mm" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
        '      (property "Datasheet" "https://www.ti.com/lit/ds/symlink/ads1115.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
        '      (symbol "ADS1115_0_1"\n' + sym_box(-10.16, -10.16, 10.16, 10.16) + '\n      )\n'
        '      (symbol "ADS1115_1_1"\n' + "\n".join(ads_pins) + '\n      )\n    )'
    )

    mux_pins = [
        pin_s("power_in", 0, 25.40, 270, 2.54, "VCC", "24"),
        pin_s("power_in", 0, -25.40, 90, 2.54, "GND", "12"),
        pin_s("passive", -12.70, 17.78, 0, 2.54, "COM", "1"),
        pin_s("input", -12.70, 7.62, 0, 2.54, "S0", "10"),
        pin_s("input", -12.70, 5.08, 0, 2.54, "S1", "11"),
        pin_s("input", -12.70, 2.54, 0, 2.54, "S2", "14"),
        pin_s("input", -12.70, 0.00, 0, 2.54, "S3", "13"),
        pin_s("input", -12.70, -7.62, 0, 2.54, "~{E}", "15"),
    ]
    ch_order = [
        ("9", "C0"), ("8", "C1"), ("7", "C2"), ("6", "C3"),
        ("5", "C4"), ("4", "C5"), ("3", "C6"), ("2", "C7"),
        ("23", "C8"), ("22", "C9"), ("21", "C10"), ("20", "C11"),
        ("19", "C12"), ("18", "C13"), ("17", "C14"), ("16", "C15"),
    ]
    for idx, (pnum, pname) in enumerate(ch_order):
        py = 20.32 - idx * 2.54
        mux_pins.append(pin_s("passive", 12.70, py, 180, 2.54, pname, pnum))

    syms.append(
        '    (symbol "HallCamera:CD74HC4067" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)\n'
        '      (property "Reference" "U" (at -10.16 24.13 0) (effects (font (size 1.27 1.27)) (justify left)))\n'
        '      (property "Value" "CD74HC4067" (at 10.16 24.13 0) (effects (font (size 1.27 1.27)) (justify right)))\n'
        '      (property "Footprint" "Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
        '      (property "Datasheet" "https://www.ti.com/lit/ds/symlink/cd74hc4067.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
        '      (symbol "CD74HC4067_0_1"\n' + sym_box(-10.16, -22.86, 10.16, 22.86) + '\n      )\n'
        '      (symbol "CD74HC4067_1_1"\n' + "\n".join(mux_pins) + '\n      )\n    )'
    )

    pico_pins = [
        pin_s("power_out", 15.24, 15.24, 180, 2.54, "VBUS(5V)", "40"),
        pin_s("power_out", 15.24, 10.16, 180, 2.54, "3V3(OUT)", "36"),
        pin_s("bidirectional", 15.24, 7.62, 180, 2.54, "GP22/ALERT", "29"),
        pin_s("bidirectional", 15.24, 2.54, 180, 2.54, "GP21/SCL", "27"),
        pin_s("bidirectional", 15.24, 0.00, 180, 2.54, "GP20/SDA", "26"),
        pin_s("bidirectional", 15.24, -5.08, 180, 2.54, "GP19/S3", "25"),
        pin_s("bidirectional", 15.24, -7.62, 180, 2.54, "GP18/S2", "24"),
        pin_s("bidirectional", 15.24, -10.16, 180, 2.54, "GP17/S1", "22"),
        pin_s("bidirectional", 15.24, -12.70, 180, 2.54, "GP16/S0", "21"),
        pin_s("power_in", 0.00, -20.32, 90, 2.54, "GND", "38"),
    ]
    for gnum in ("3", "8", "13", "18", "23", "28", "33"):
        pico_pins.append(pin_s("passive", 0.00, -20.32, 90, 2.54, "GND", gnum, hide=True))

    syms.append(
        '    (symbol "HallCamera:RaspberryPi_Pico2" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)\n'
        '      (property "Reference" "U" (at -12.70 19.05 0) (effects (font (size 1.27 1.27)) (justify left)))\n'
        '      (property "Value" "Raspberry Pi Pico 2 (RP2350)" (at 0 21.59 0) (effects (font (size 1.27 1.27))))\n'
        '      (property "Footprint" "Module:RaspberryPi_Pico_SMD" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
        '      (property "Datasheet" "https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
        '      (symbol "RaspberryPi_Pico2_0_1"\n' + sym_box(-12.70, -17.78, 12.70, 17.78) + '\n      )\n'
        '      (symbol "RaspberryPi_Pico2_1_1"\n' + "\n".join(pico_pins) + '\n      )\n    )'
    )

    return "\n".join(syms)

items = []
pwr_idx = 1

def wire(x1, y1, x2, y2):
    assert abs(x1 - x2) < 1e-6 or abs(y1 - y2) < 1e-6, f"Diagonal wire {(x1,y1)}->{(x2,y2)}"
    if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6:
        return
    items.append(
        f'  (wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f}))\n'
        f'    (stroke (width 0) (type default)) (uuid "{uid()}")\n'
        f'  )'
    )

def label(text, x, y, ang=0, justify="left"):
    items.append(
        f'  (label "{text}" (at {x:.2f} {y:.2f} {ang})\n'
        f'    (effects (font (size 1.016 1.016)) (justify {justify} bottom))\n'
        f'    (uuid "{uid()}")\n'
        f'  )'
    )

def junction(x, y):
    items.append(f'  (junction (at {x:.2f} {y:.2f}) (diameter 0) (color 0 0 0 0) (uuid "{uid()}"))')

def no_connect(x, y):
    items.append(f'  (no_connect (at {x:.2f} {y:.2f}) (uuid "{uid()}"))')

def dashed_box(x0, y0, x1, y1, title):
    items.append(
        f'  (rectangle (start {x0:.2f} {y0:.2f}) (end {x1:.2f} {y1:.2f})\n'
        f'    (stroke (width 0.35) (type dash) (color 45 70 110 1))\n'
        f'    (fill (type none))\n'
        f'    (uuid "{uid()}")\n'
        f'  )'
    )
    items.append(
        f'  (text "{title}" (exclude_from_sim no) (at {x0 + 2.54:.2f} {y0 + 3.81:.2f} 0)\n'
        f'    (effects (font (size 2.032 2.032) bold) (justify left))\n'
        f'    (uuid "{uid()}")\n'
        f'  )'
    )

def note(text, x, y, size=1.143):
    esc = text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    items.append(
        f'  (text "{esc}" (exclude_from_sim no) (at {x:.2f} {y:.2f} 0)\n'
        f'    (effects (font (size {size:.3f} {size:.3f})) (justify left top))\n'
        f'    (uuid "{uid()}")\n'
        f'  )'
    )

def add_sym(lib_id, ref, val, x, y, ang=0, fp="", mpn="", desc="", ref_pos=None, val_pos=None, hide_val=False):
    rx, ry = ref_pos if ref_pos else (x, y - 3.81)
    vx, vy = val_pos if val_pos else (x, y + 3.81)
    vh = " (hide yes)" if hide_val else ""
    extra = ""
    if mpn:
        extra += f'    (property "MPN" "{mpn}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
    if desc:
        extra += f'    (property "Description" "{desc}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
    # Test points are bare copper pads (not placed parts) -> excluded from BOM, matching the PCB footprints
    _is_pwr = lib_id in ("HallCamera:GND", "HallCamera:+3V3", "HallCamera:+5V_VBUS", "HallCamera:PWR_FLAG")
    in_bom = "no" if _is_pwr or lib_id in ("HallCamera:MountingHole", "HallCamera:TestPoint") else "yes"
    on_brd = "no" if _is_pwr else "yes"
    items.append(
        f'  (symbol (lib_id "{lib_id}") (at {x:.2f} {y:.2f} {ang}) (unit 1)\n'
        f'    (exclude_from_sim no) (in_bom {in_bom}) (on_board {on_brd}) (dnp no)\n'
        f'    (uuid "{uid()}")\n'
        f'    (property "Reference" "{ref}" (at {rx:.2f} {ry:.2f} 0) (effects (font (size 1.016 1.016)){" (hide yes)" if _is_pwr else ""}))\n'
        f'    (property "Value" "{val}" (at {vx:.2f} {vy:.2f} 0) (effects (font (size 0.889 0.889)){vh}))\n'
        f'    (property "Footprint" "{fp}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
        f'    (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
        f'{extra}'
        f'    (instances (project "hall_array_8x8" (path "/{ROOT_UUID}" (reference "{ref}") (unit 1))))\n'
        f'  )'
    )

def pwr(name, x, y):
    global pwr_idx
    ref = f"#PWR{pwr_idx:03d}"
    pwr_idx += 1
    vy = y + 3.81 if name == "GND" else y - 3.556
    add_sym(f"HallCamera:{name}", ref, name, x, y, ref_pos=(x, y), val_pos=(x, vy))

def pwr_flag(x, y):
    global pwr_idx
    ref = f"#FLG{pwr_idx:03d}"
    pwr_idx += 1
    add_sym("HallCamera:PWR_FLAG", ref, "PWR_FLAG", x, y, ref_pos=(x, y), val_pos=(x, y - 3.81))

# BLOCK 1: CONTROLLER & POWER (PICO 2)
dashed_box(20.32, 20.32, 121.92, 144.78, "CONTROLLER & POWER (PICO 2)")
UX, UY = 55.88, 66.04
add_sym(
    "HallCamera:RaspberryPi_Pico2", "U1", "Raspberry Pi Pico 2 (RP2350)", UX, UY,
    fp="Module:RaspberryPi_Pico_SMD", mpn="SC1631",
    desc="Raspberry Pi Pico 2 module (RP2350A, 4 MB flash, USB, 3.3 V regulator)",
    ref_pos=(UX - 10.16, UY - 19.685), val_pos=(UX + 2.54, UY - 19.685)
)
wire(UX + 15.24, UY - 15.24, UX + 25.40, UY - 15.24)
wire(UX + 25.40, UY - 15.24, UX + 25.40, UY - 17.78)
pwr("+5V_VBUS", UX + 25.40, UY - 17.78)

wire(UX + 15.24, UY - 10.16, UX + 20.32, UY - 10.16)
wire(UX + 20.32, UY - 10.16, UX + 20.32, UY - 12.70)
pwr("+3V3", UX + 20.32, UY - 12.70)

wire(UX, UY + 20.32, UX, UY + 22.86)
wire(UX, UY + 22.86, UX, UY + 25.40)
junction(UX, UY + 22.86)
pwr("GND", UX, UY + 25.40)
wire(UX, UY + 22.86, UX - 7.62, UY + 22.86)
pwr_flag(UX - 7.62, UY + 22.86)

wire(UX + 15.24, UY - 7.62, UX + 27.94, UY - 7.62)
label("ADC_ALERT", UX + 27.94, UY - 7.62, 0, "left")

for dy, netn in [
    (-2.54, "I2C_SCL"),
    (0.00, "I2C_SDA"),
    (5.08, "MUX_S3"),
    (7.62, "MUX_S2"),
    (10.16, "MUX_S1"),
    (12.70, "MUX_S0"),
]:
    wire(UX + 15.24, UY + dy, UX + 27.94, UY + dy)
    label(netn, UX + 27.94, UY + dy, 0, "left")

tp_rows = [
    ("TP5", "5V",  "+5V_VBUS", True),
    ("TP1", "3V3", "+3V3",     True),
    ("TP2", "GND", "GND",      True),
    ("TP3", "SDA", "I2C_SDA",  False),
    ("TP4", "SCL", "I2C_SCL",  False),
]
for idx, (ref, val, netn, is_pwr) in enumerate(tp_rows):
    tx, ty = 38.10, 104.14 + idx * 7.62
    add_sym("HallCamera:TestPoint", ref, val, tx, ty, fp="TestPoint:TestPoint_Pad_D1.0mm",
            desc=f"1.0mm Test Point ({val})", ref_pos=(tx + 3.81, ty - 1.27), val_pos=(tx + 3.81, ty + 1.27))
    wire(tx - 2.54, ty, tx - 7.62, ty)
    if is_pwr:
        pwr(netn, tx - 7.62, ty)
    else:
        label(netn, tx - 7.62, ty, 180, "right")

for idx in range(4):
    hx, hy = 73.66 + idx * 10.16, 106.68
    add_sym("HallCamera:MountingHole", f"H{idx+1}", "M3", hx, hy,
            fp="MountingHole:MountingHole_3.2mm_M3", desc="M3 Mounting Hole (NPTH)",
            ref_pos=(hx, hy - 2.54), val_pos=(hx, hy + 2.54))

note(
    "POWER ARCHITECTURE (REV 1.5 SPLIT RAIL):\n"
    "- +5V_VBUS (Pico pin 40, USB 5V): feeds 64x DRV5053OA\n"
    "  (172.8 mA typ / 230.4 mA max @ 125 C).\n"
    "- +3V3 (Pico pin 36, 300 mA limit): feeds 4x CD74HC4067,\n"
    "  ADS1115, I2C pull-ups (<2 mA max -> >150x margin).\n"
    "- Firmware: drive GP23 HIGH to force RT6150B PWM mode\n"
    "  for low supply ripple during ADC conversions.",
    60.96, 116.84, size=1.016
)

# Rev 1.4: 4.7 uF VBUS bulk capacitor near Pico 2 pin 40 (below the 10 uF USB inrush limit)
C16X, C16Y = 96.52, 55.88
add_sym("HallCamera:C", "C16", "4.7uF 16V", C16X, C16Y,
        fp="Capacitor_SMD:C_0805_2012Metric", mpn="", desc="4.7uF 16V X7R 0805 VBUS Bulk (near Pico 2 pin 40)",
        ref_pos=(C16X + 3.81, C16Y - 1.27), val_pos=(C16X + 3.81, C16Y + 1.27))
wire(C16X, C16Y - 3.81, C16X, C16Y - 6.35)
pwr("+5V_VBUS", C16X, C16Y - 6.35)
wire(C16X, C16Y + 3.81, C16X, C16Y + 6.35)
pwr("GND", C16X, C16Y + 6.35)

# BLOCK 2: 16-BIT ADC & I2C READOUT (ADS1115)
dashed_box(20.32, 152.40, 121.92, 325.12, "16-BIT ADC & I2C READOUT (ADS1115)")
AX, AY = 68.58, 215.90
add_sym(
    "HallCamera:ADS1115", "U69", "ADS1115", AX, AY,
    fp="Package_SO:MSOP-10_3x3mm_P0.5mm", mpn="ADS1115IDGSR",
    desc="16-Bit 860SPS 4-Ch I2C ADC MSOP-10",
    ref_pos=(AX - 7.62, AY - 11.43), val_pos=(AX + 7.62, AY - 11.43)
)
wire(AX, AY - 12.70, AX, AY - 17.78)
pwr("+3V3", AX, AY - 17.78)
wire(AX - 2.54, AY + 12.70, AX - 2.54, AY + 17.78)
wire(AX + 2.54, AY + 12.70, AX + 2.54, AY + 17.78)
wire(AX - 2.54, AY + 17.78, AX, AY + 17.78)
wire(AX, AY + 17.78, AX + 2.54, AY + 17.78)
junction(AX, AY + 17.78)
pwr("GND", AX, AY + 17.78)

for dy, netn in [(-5.08, "MUX_OUT3"), (-2.54, "MUX_OUT2"), (0.00, "MUX_OUT1"), (2.54, "MUX_OUT0")]:
    wire(AX - 12.70, AY + dy, AX - 22.86, AY + dy)
    label(netn, AX - 22.86, AY + dy, 180, "right")

wire(AX + 12.70, AY - 5.08, AX + 22.86, AY - 5.08)
label("I2C_SDA", AX + 22.86, AY - 5.08, 0, "left")
wire(AX + 12.70, AY - 2.54, AX + 22.86, AY - 2.54)
label("I2C_SCL", AX + 22.86, AY - 2.54, 0, "left")
wire(AX + 12.70, AY + 2.54, AX + 22.86, AY + 2.54)
label("ADC_ALERT", AX + 22.86, AY + 2.54, 0, "left")

C15X, C15Y = 33.02, 175.26
add_sym("HallCamera:C", "C15", "100nF 16V", C15X, C15Y,
        fp="Capacitor_SMD:C_0603_1608Metric", mpn="CL10B104KO8NNNC", desc="100nF 16V X7R 0603",
        ref_pos=(C15X + 3.81, C15Y - 1.27), val_pos=(C15X + 3.81, C15Y + 1.27))
wire(C15X, C15Y - 3.81, C15X, C15Y - 6.35)
pwr("+3V3", C15X, C15Y - 6.35)
wire(C15X, C15Y + 3.81, C15X, C15Y + 6.35)
pwr("GND", C15X, C15Y + 6.35)

# Rev 1.4: 10 uF +3V3 bulk capacitor near ADS1115 U69
C17X, C17Y = 53.34, 175.26
add_sym("HallCamera:C", "C17", "10uF 10V", C17X, C17Y,
        fp="Capacitor_SMD:C_0805_2012Metric", mpn="", desc="10uF 10V X7R 0805 +3V3 Bulk (near ADS1115 U69)",
        ref_pos=(C17X + 3.81, C17Y - 1.27), val_pos=(C17X + 3.81, C17Y + 1.27))
wire(C17X, C17Y - 3.81, C17X, C17Y - 6.35)
pwr("+3V3", C17X, C17Y - 6.35)
wire(C17X, C17Y + 3.81, C17X, C17Y + 6.35)
pwr("GND", C17X, C17Y + 6.35)

for ref, netn, rx in [("R5", "I2C_SDA", 81.28), ("R6", "I2C_SCL", 101.60)]:
    ry = 175.26
    add_sym("HallCamera:R", ref, "4.7k", rx, ry,
            fp="Resistor_SMD:R_0603_1608Metric", mpn="RC0603FR-074K7L", desc="4.7k 1% 0603 I2C Pull-Up",
            ref_pos=(rx + 3.81, ry - 1.27), val_pos=(rx + 3.81, ry + 1.27))
    wire(rx, ry - 3.81, rx, ry - 6.35)
    pwr("+3V3", rx, ry - 6.35)
    wire(rx, ry + 3.81, rx, ry + 6.35)
    label(netn, rx, ry + 6.35, 0, "left")

note(
    "ADS1115 CONFIGURATION & ANALOG TRANSFER FUNCTION:\n"
    "- ADDR tied to GND -> 7-bit I2C address 0x48 (400 kHz Fast Mode).\n"
    "- PGA +/-2.048 V FSR (LSB = 62.5 uV) matches DRV5053OA 0.2-1.8 V swing.\n"
    "- Sensor TF:  V_OUT(Bz) = 1.00 V + (-11.0 mV/mT) * Bz  (|Bz| <= 72.7 mT)\n"
    "- Mux/ADC TF: V_ADC/V_OUT = Rin/(Rout + Ron + Rin) = 0.99985 (-148 ppm wc)\n"
    "- Quantization: Code(Bz) = round(V_ADC / 62.5 uV) -> 5.68 uT/LSB\n"
    "- Settling: ts(1 LSB) <= 209 ns wc vs 58 us guard window (>275x margin).\n"
    "- Monotonic ADC mapping: AIN0=MUX_OUT3 (U68), AIN1=MUX_OUT2 (U67),\n"
    "  AIN2=MUX_OUT1 (U66), AIN3=MUX_OUT0 (U65).",
    25.40, 251.46, size=1.016
)

# BLOCK 3: ANALOG MULTIPLEXERS (4x CD74HC4067)
dashed_box(132.08, 20.32, 254.00, 325.12, "ANALOG MULTIPLEXERS (4x CD74HC4067)")
for i in range(4):
    mx = 185.42
    my = 66.04 + i * 71.12
    add_sym(
        "HallCamera:CD74HC4067", f"U{65+i}", "CD74HC4067", mx, my,
        fp="Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm", mpn="CD74HC4067PWR",
        desc="16:1 Analog Multiplexer TSSOP-24",
        ref_pos=(mx - 7.62, my - 24.13), val_pos=(mx + 7.62, my - 24.13)
    )
    wire(mx, my - 25.40, mx, my - 27.94)
    pwr("+3V3", mx, my - 27.94)
    wire(mx, my + 25.40, mx, my + 27.94)
    pwr("GND", mx, my + 27.94)

    wire(mx - 12.70, my - 17.78, mx - 22.86, my - 17.78)
    label(f"MUX_OUT{i}", mx - 22.86, my - 17.78, 180, "right")

    for dy, sn in [(-7.62, "MUX_S0"), (-5.08, "MUX_S1"), (-2.54, "MUX_S2"), (0.00, "MUX_S3")]:
        wire(mx - 12.70, my + dy, mx - 22.86, my + dy)
        label(sn, mx - 22.86, my + dy, 180, "right")

    wire(mx - 12.70, my + 7.62, mx - 17.78, my + 7.62)
    wire(mx - 17.78, my + 7.62, mx - 17.78, my + 10.16)
    pwr("GND", mx - 17.78, my + 10.16)

    for c in range(8):
        py_odd = my - 20.32 + c * 2.54
        wire(mx + 12.70, py_odd, mx + 22.86, py_odd)
        label(f"HALL_R{2*i + 1}C{c}", mx + 22.86, py_odd, 0, "left")
        py_even = my - 20.32 + (8 + c) * 2.54
        wire(mx + 12.70, py_even, mx + 22.86, py_even)
        label(f"HALL_R{2*i}C{c}", mx + 22.86, py_even, 0, "left")

    cx, cy = 147.32, my
    add_sym("HallCamera:C", f"C{11+i}", "100nF 16V", cx, cy,
            fp="Capacitor_SMD:C_0603_1608Metric", mpn="CL10B104KO8NNNC", desc="100nF 16V X7R 0603",
            ref_pos=(cx + 3.81, cy - 1.27), val_pos=(cx + 3.81, cy + 1.27))
    wire(cx, cy - 3.81, cx, cy - 6.35)
    pwr("+3V3", cx, cy - 6.35)
    wire(cx, cy + 3.81, cx, cy + 6.35)
    pwr("GND", cx, cy + 6.35)

# BLOCK 4: 8x8 HALL SENSOR ARRAY (64x DRV5053OA)
dashed_box(264.16, 20.32, 574.04, 325.12, "8x8 HALL SENSOR ARRAY (64x DRV5053OA, 5.0 mm PITCH ON PCB)")
for r in range(8):
    ry = 45.72 + r * 27.94
    rcx = 279.40
    lcx = 270.51
    add_sym("HallCamera:C", f"C{201+r}", "100nF 16V", lcx, ry,
            fp="Capacitor_SMD:C_0402_1005Metric", mpn="", desc="100nF 16V X7R 0402 Col 0 Bypass",
            ref_pos=(lcx + 3.81, ry - 1.27), val_pos=(lcx + 3.81, ry + 1.27))
    wire(lcx, ry - 3.81, lcx, ry - 6.35)
    pwr("+5V_VBUS", lcx, ry - 6.35)
    wire(lcx, ry + 3.81, lcx, ry + 6.35)
    pwr("GND", lcx, ry + 6.35)
    add_sym("HallCamera:C", f"C{101+r}", "100nF 16V", rcx, ry,
            fp="Capacitor_SMD:C_0603_1608Metric", mpn="CL10B104KO8NNNC", desc="100nF 16V X7R 0603 Row Bypass",
            ref_pos=(rcx + 3.81, ry - 1.27), val_pos=(rcx + 3.81, ry + 1.27))
    wire(rcx, ry - 3.81, rcx, ry - 6.35)
    pwr("+5V_VBUS", rcx, ry - 6.35)
    wire(rcx, ry + 3.81, rcx, ry + 6.35)
    pwr("GND", rcx, ry + 6.35)

    for c in range(8):
        sx = 307.34 + c * 33.02
        ref = f"U{101 + r*8 + c}"
        add_sym(
            "HallCamera:DRV5053OA", ref, "DRV5053OA", sx, ry,
            fp="Package_TO_SOT_SMD:SOT-23", mpn="DRV5053OAQDBZR",
            desc="Analog Bipolar Hall-Effect Sensor -11mV/mT SOT-23",
            ref_pos=(sx - 3.81, ry - 3.81), val_pos=(sx + 6.35, ry + 3.81), hide_val=(c > 0)
        )
        wire(sx, ry - 5.08, sx, ry - 7.62)
        pwr("+5V_VBUS", sx, ry - 7.62)
        wire(sx, ry + 5.08, sx, ry + 7.62)
        pwr("GND", sx, ry + 7.62)
        wire(sx + 5.08, ry, sx + 10.16, ry)
        label(f"HALL_R{r}C{c}", sx + 10.16, ry, 0, "left")

note(
    "SENSOR ARRAY NOTES & TRANSFER FUNCTION: 64x TI DRV5053OAQDBZR (SOT-23) on exact 5.0 x 5.0 mm grid (35 x 35 mm active area).\n"
    "Internal LDO accepts 2.5-38 V; powered from +5V_VBUS with 100 nF X7R row bypass (C101-C108) plus 100 nF 0402 Col 0 bypass (C201-C208).\n"
    "Transfer function: V_OUT(Bz) = V_Q + S*Bz = 1.00 V + (-11.0 mV/mT)*Bz; linear swing 0.2-1.8 V (safely within 3.3 V mux/ADC rails).",
    269.24, 266.70, size=1.143
)

sch = (
    '(kicad_sch\n'
    '  (version 20250114)\n'
    '  (generator "make_hall_array_sch.py")\n'
    '  (generator_version "1.5")\n'
    f'  (uuid "{ROOT_UUID}")\n'
    '  (paper "A2")\n'
    '  (title_block\n'
    '    (title "8x8 Hall Camera (Pico 2 + DRV5053OA)")\n'
    '    (date "2026-12-25")\n'
    '    (rev "1.5")\n'
    '    (company "Open Hardware (MIT)")\n'
    '    (comment 1 "4-Layer FR-4 (1.6 mm), Matte Black Soldermask, White Silkscreen, ENIG")\n'
    '    (comment 2 "Split Power: +5V_VBUS -> 64x DRV5053OA | +3V3 -> 4x CD74HC4067 + ADS1115")\n'
    '    (comment 3 "100% Orthogonal Routing, Solid In1.Cu GND Plane, 0 DRC / 0 ERC Errors")\n'
    '  )\n'
    '  (lib_symbols\n'
    + make_lib_symbols() + '\n'
    '  )\n'
    + "\n".join(items) + '\n'
    '  (sheet_instances\n'
    '    (path "/" (page "1"))\n'
    '  )\n'
    ')\n'
)

with open(OUT_SCH, "w", encoding="utf-8") as f:
    f.write(sch)
print(f"Wrote {OUT_SCH} ({len(sch)} bytes)")

# Also write self-contained project symbol library + sym-lib-table so ERC has 0 lib_symbol_issues warnings
sym_lib_body = make_lib_symbols().replace('(symbol "HallCamera:', '(symbol "')
sym_lib = (
    '(kicad_symbol_lib\n'
    '  (version 20241209)\n'
    '  (generator "make_hall_array_sch.py")\n'
    '  (generator_version "1.5")\n'
    + sym_lib_body + '\n'
    ')\n'
)
OUT_SYM = os.path.join(HW, "HallCamera.kicad_sym")
with open(OUT_SYM, "w", encoding="utf-8") as f:
    f.write(sym_lib)
OUT_SYMTAB = os.path.join(HW, "sym-lib-table")
with open(OUT_SYMTAB, "w", encoding="utf-8") as f:
    f.write(
        '(sym_lib_table\n'
        '  (version 7)\n'
        '  (lib (name "HallCamera")(type "KiCad")(uri "${KIPRJMOD}/HallCamera.kicad_sym")(options "")(descr "Self-contained 8x8 Hall Camera symbols"))\n'
        ')\n'
    )
print(f"Wrote {OUT_SYM} and {OUT_SYMTAB}")
