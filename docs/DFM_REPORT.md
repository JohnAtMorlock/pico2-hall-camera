# Design for Manufacturing (DFM) Report: 8×8 Hall Camera with Raspberry Pi Pico 2

**Board:** `hall_array_8x8.kicad_pcb` (**Rev 1.5**, 108.0 × 60.0 mm, fabrication-ready)  
**Date:** Wednesday, December 23, 2026 (America/Denver)

## 1. Process & Stackup

| Item | Specification |
|---|---|
| Layers | 4 (`F.Cu` / `In1.Cu` solid GND / `In2.Cu` split `+3V3` & `+5V_VBUS` / `B.Cu` routing + GND pour) |
| Stackup | Standard 1.6 mm FR-4 (e.g. JLCPCB `JLC04161H-7628`) |
| Copper | 1 oz (35 µm) outer, 0.5 oz (15.2 µm) inner |
| Surface Finish | ENIG (lead-free, flat pads for castellations & 0.5 mm MSOP-10) |
| Soldermask / Silkscreen | Matte black / white upright blackout legend |
| Min Trace / Space | 0.127 mm / 0.127 mm (5/5 mil JLCPCB standard 4-layer rule; signal traces routed at 0.13–0.18 mm) |
| Vias | Through-hole only: 0.25 mm drill / 0.45–0.50 mm pad (signal/power), 0.30 mm drill / 0.55–0.60 mm pad (GND/power fences); 327 vias |
| Mounting | 4× M3 NPTH (3.2 mm drill), 5.0 mm corner inset |

## 2. Justification of Special Processes

- **4-layer stackup:** Keeps one solid, uninterrupted ground reference plane (`In1.Cu`) directly beneath all 64 analog Hall-sensor lines and digital buses, while isolating the 5 V sensor power plane from the 3.3 V ADC/mux readout plane on `In2.Cu`.
- **ENIG finish:** Provides coplanar pads for the 0.5 mm pitch `ADS1115` (MSOP-10), 0.65 mm pitch `CD74HC4067PWR` (TSSOP-24), and the castellated Raspberry Pi Pico 2 module (`Module:RaspberryPi_Pico_SMD`).
- **No exotic/cost-driving processes:** No blind/buried vias, no via-in-pad plugging, no controlled impedance, no heavy copper, and no specialty laminate. Single-sided top-only SMD assembly (94 machine-placed parts on `F.Cu`; `U1` Pico 2 is DNP and hand-soldered after reflow).

## 3. Assembly, Inspection & Bring-Up Checklist

- **Orientation:** Mount `U1` (Pico 2) with the USB Micro-B connector toward the top edge; verify pin 1 (top-left) against the silkscreen. `U1` is marked **DNP / manual post-reflow**: solder the castellated module by hand after the machine reflow pass. Confirm pin-1 marks on `U65`–`U69` and uniform orientation of all 64 SOT-23 `DRV5053OA` sensors (`U101`–`U164`).
- **Rev 1.5 parts:** Verify `U65`–`U68` are `CD74HC4067PWR` (TSSOP-24). Place `C16` (4.7 µF 16 V 0805, `+5V_VBUS`, next to `U1` pin 40), `C17` (10 µF 10 V 0805, `+3V3`, next to `U69`), and the eight 0402 `C201`–`C208` (100 nF, left edge of sensor column 0).
- **Castellations:** Inspect solder fillets on both the vertical castellation wall and top carrier pad of `U1`, especially pins 40 (`VBUS`), 36 (`3V3`), 38 (`GND`), 21–27 and 29 (`GP22`, `ADC_ALERT`).
- **Pre-power checks:** Verify no shorts (>10 kΩ) between `TP1` (`3V3`)–`TP2` (`GND`), `TP5` (`5V`)–`TP2` (`GND`), and `TP1`–`TP5`.
- **Power-on bring-up:** Power via Pico 2 USB Micro-B. Confirm ~5.0 V at `TP5` (`5V`), 3.30 V ± 3% at `TP1` (`3V3`), ~3.3 V idle on `TP3` (`SDA`) and `TP4` (`SCL`), and ~1.00 V quiescent at any `DRV5053OA` pin 2.
- **Firmware bring-up:** Drive internal Pico 2 `GP23` HIGH for 1 MHz PWM mode, probe I²C address `0x48` (`ADS1115`), and sweep `MUX_S0`–`S3` (`GP16`–`GP19`) across all 16 addresses to read all 64 sensors. Optionally configure the `ADS1115` conversion-ready signal on `ALERT/RDY` (pin 2), which Rev 1.5 routes to Pico 2 pin 29 (`GP22`).
- **Verification status:** KiCad 10.0.8 DRC (`--severity-all`) passes with **0 errors, 0 warnings, 0 unconnected items, 0 diagonal tracks**; ERC (`--severity-all`) and `kicad-schematic-linter` pass with **0 errors, 0 warnings, and 0 aesthetic violations**; schematic parity (`pcb drc --schematic-parity`) reports **0 issues**.

## 4. Rev 1.5 Fabrication Outputs

| File (`fab/`) | Contents |
|---|---|
| `hall_array_8x8_rev1.5_gerbers.zip` | 11 Gerbers (copper, mask, paste, silk, outline) + job file, separate `hall_array_8x8-PTH.drl` (327 plated vias) and `hall_array_8x8-NPTH.drl` (4× M3), one drill map each |
| `hall_array_8x8_rev1.5_bom.csv` | JLCPCB BOM with `LCSC Part #`: `DRV5053OAQDBZR` = `C165150`; other lines `TBD (verify before JLCPCB order)`; `U1` = `DNP / manual post-reflow` |
| `hall_array_8x8_rev1.5.step` | Complete 3D STEP assembly export (`kicad-cli pcb export step --subst-models`, 0 missing 3D models across all 95 fitted footprints) |
| `hall_array_8x8_rev1.5_cpl.csv` | JLCPCB CPL, headers `Designator,Mid X,Mid Y,Layer,Rotation`, 94 top-side placements (`U1` excluded) |
| `hall_array_8x8_ibom.html` | Interactive HTML BoM regenerated from the Rev 1.5 board |

PTH and NPTH drills are split so the fabricator can plate the vias and leave the M3 mounting holes unplated. The LCSC codes marked `TBD` must be confirmed in the JLCPCB parts library before ordering.
