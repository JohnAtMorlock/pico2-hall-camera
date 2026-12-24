# Design for Manufacturing (DFM) Report: 8×8 Hall Camera with Raspberry Pi Pico 2

**Board:** `hall_array_8x8.kicad_pcb` (**Rev 1.3**, 108.0 × 60.0 mm, fabrication-ready)  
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
| Vias | Through-hole only: 0.25 mm drill / 0.45–0.50 mm pad (signal/power), 0.30 mm drill / 0.55–0.60 mm pad (GND/power fences) |
| Mounting | 4× M3 NPTH (3.2 mm drill), 5.0 mm corner inset |

## 2. Justification of Special Processes

- **4-layer stackup:** Keeps one solid, uninterrupted ground reference plane (`In1.Cu`) directly beneath all 64 analog Hall-sensor lines and digital buses, while isolating the 5 V sensor power plane from the 3.3 V ADC/mux readout plane on `In2.Cu`.
- **ENIG finish:** Provides coplanar pads for the 0.5 mm pitch `ADS1115` (MSOP-10), 0.65 mm pitch `CD74HC4067` (TSSOP-24), and the castellated Raspberry Pi Pico 2 module (`Module:RaspberryPi_Pico_SMD`).
- **No exotic/cost-driving processes:** No blind/buried vias, no via-in-pad plugging, no controlled impedance, no heavy copper, and no specialty laminate. Single-sided top-only SMD assembly (all 85 BOM parts on `F.Cu`).

## 3. Assembly, Inspection & Bring-Up Checklist

- **Orientation:** Mount `U1` (Pico 2) with the USB connector toward the top edge; verify pin 1 (top-left) against the silkscreen. Confirm pin-1 marks on `U65`–`U69` and uniform orientation of all 64 SOT-23 `DRV5053OA` sensors (`U101`–`U164`).
- **Castellations:** Inspect solder fillets on both the vertical castellation wall and top carrier pad of `U1`, especially pins 40 (`VBUS`), 36 (`3V3`), 38 (`GND`), and 21–27.
- **Pre-power checks:** Verify no shorts (>10 kΩ) between `TP1` (`3V3`)–`TP2` (`GND`), `TP5` (`5V`)–`TP2` (`GND`), and `TP1`–`TP5`.
- **Power-on bring-up:** Power via Pico 2 USB micro-B. Confirm ~5.0 V at `TP5` (`5V`), 3.30 V ± 3% at `TP1` (`3V3`), ~3.3 V idle on `TP3` (`SDA`) and `TP4` (`SCL`), and ~1.00 V quiescent at any `DRV5053OA` pin 2.
- **Firmware bring-up:** Drive internal Pico 2 `GP23` HIGH for 1 MHz PWM mode, probe I²C address `0x48` (`ADS1115`), and sweep `MUX_S0`–`S3` (`GP16`–`GP19`) across all 16 addresses to read all 64 sensors.
- **Verification status:** KiCad 10.0.8 DRC passes with **0 errors, 0 warnings, 0 unconnected items**; ERC passes with **0 errors**. Ready for JLCPCB fabrication using `fab/hall_array_8x8_rev1.3_gerbers.zip`, `fab/hall_array_8x8_rev1.3_cpl.csv`, and `fab/hall_array_8x8_rev1.3_bom.csv`.
