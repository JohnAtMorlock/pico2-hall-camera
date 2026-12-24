# Design Report: 8×8 Hall-Effect Magnetic Camera PCB (Raspberry Pi Pico 2 / RP2350 + DRV5053OA)

**Project:** Open Hardware (MIT) — 8×8 Hall-sensor array magnetic imaging  
**Board:** `hall_array_8x8.kicad_pcb` & `hall_array_8x8.kicad_sch` (**Rev 1.3**, 108.0 × 60.0 mm, 4-layer FR-4, fabrication-ready)  
**Date:** Wednesday, December 23, 2026 (America/Denver)  
**Ambient assumption:** 25 °C. IC junction ceiling ≤ 100 °C.

![KiCad 10 3D render of the Rev 1.3 carrier board](figures/fig00_pcb_3d_render.png)

## 1. Overview & Requirements

The carrier board integrates a drop-in **Raspberry Pi Pico 2** module (`U1`, MPN `SC1631`, RP2350A + 4 MB flash + crystal + RT6150B 3.3 V regulator + USB micro-B + BOOTSEL) with an **8×8 array of TI DRV5053OA linear Hall sensors** (`U101`–`U164`) on an exact 5.0 × 5.0 mm grid, read through **four CD74HC4067 16:1 analog multiplexers** (`U65`–`U68`) into one **TI ADS1115 16-bit I²C ADC** (`U69`).

**Rev 1.3 Fabrication Release:** Completes 100% orthogonal routing of all 64 Hall-sensor outputs, all 4 mux-to-ADC lines, and all local supply/pull-up/test-point connections to achieve **0 DRC errors, 0 DRC warnings, 0 unconnected items, and 0 diagonal tracks** in KiCad 10.0.8, paired with a matching KiCad 10 schematic (`0` ERC errors), added `TP5` (`5V`) test point, and complete JLCPCB fabrication outputs (Gerbers, Excellon drills, CPL, BOM).

| Parameter | Specification |
|---|---|
| Outline | 108.0 × 60.0 mm, 3.0 mm corner radius, 4× M3 NPTH corner holes at 5.0 mm inset |
| Stackup | 4-layer FR-4 (1.6 mm): `F.Cu` signals, `In1.Cu` solid uninterrupted GND, `In2.Cu` split `+3V3` / `+5V_VBUS`, `B.Cu` control/ADC routing + stitched GND pour |
| Finish & Style | Matte-black soldermask, white upright blackout silkscreen, ENIG; selective visible refs (`U1`, `U65`–`U69`) |
| Design Rules | JLCPCB 4-layer 5/5 mil (`0.127 mm` min trace/space, `0.25/0.45 mm` min signal via) |
| Controller | Raspberry Pi Pico 2 (`U1`, `Module:RaspberryPi_Pico_SMD`), vertical on left, USB at top |
| Sensors | 64× `DRV5053OAQDBZR` (SOT-23) on 5.0 mm pitch (35 × 35 mm active area), powered from `+5V_VBUS` |
| Readout | 4× `CD74HC4067SM96` (`U65`–`U68`), 1× `ADS1115IDGSR` (`U69`), 2× 4.7 kΩ I²C pull-ups (`R5`–`R6`), 5× test points (`5V`, `3V3`, `GND`, `SDA`, `SCL`) |

### Module Pin Assignment (Pico 2 Right Edge)

| Pico Pin | Function | Net | Silkscreen Label |
|---:|---|---|---|
| 40 | VBUS (5 V USB) | `+5V_VBUS` | `VBUS` |
| 36 | 3V3(OUT) | `+3V3` | `3V3` |
| 38 (+3,8,13,18,23,28,33) | Ground | `GND` | `GND` |
| 21 | GP16 | `MUX_S0` | `S0` |
| 22 | GP17 | `MUX_S1` | `S1` |
| 24 | GP18 | `MUX_S2` | `S2` |
| 25 | GP19 | `MUX_S3` | `S3` |
| 26 | GP20 | `I2C_SDA` | `SDA` |
| 27 | GP21 | `I2C_SCL` | `SCL` |

## 2. Theory of Operation & Channel Mapping

USB 5 V enters the Pico 2. **VBUS** (pin 40) feeds the `+5V_VBUS` zone on `In2.Cu` via a 0.5 mm orthogonal trace on `B.Cu` (tapping `TP5` on `F.Cu`), powering all 64 DRV5053OA sensors and their eight 100 nF row bypass capacitors (`C101`–`C108`). **3V3(OUT)** (pin 36) feeds the `+3V3` zone on `In2.Cu` via a 0.35 mm trace and via, powering only the readout column (`U65`–`U69`, `C11`–`C15`, `R5`–`R6`, `TP1`).

Because the DRV5053OA contains an internal voltage regulator (operating from 2.5 V to 38 V), its analog output remains bounded to **0.2–1.8 V** (1.0 V quiescent at 0 mT, −11 mV/mT typical) regardless of whether `V_CC` is 3.3 V or 5 V. Running the 64 sensors from `+5V_VBUS` removes 173–230 mA from the Pico 2's onboard 3.3 V buck-boost converter while keeping every sensor output safely within the 3.3 V input range of the CD74HC4067 multiplexers and ADS1115 ADC.

The RP2350 drives the shared 4-bit address bus (`MUX_S0`–`S3`) to select one channel simultaneously on all four multiplexers, and reads the four analog outputs sequentially through the ADS1115 (I²C address `0x48`, `ADDR` tied to `GND`, PGA ±2.048 V FSR, 62.5 µV/LSB ≈ 5.7 µT/LSB).

### Multiplexer & ADC Channel-to-Sensor Mapping (Zero-Crossing Geometry)

To route all 64 Hall-sensor outputs 100% on `F.Cu` with zero vias and zero crossings, each multiplexer `U65`–`U68` receives its **even** sensor row on its right-side pins (`C8`–`C15`) and its **odd** sensor row through the inter-IC gap onto its left-side pins (`C0`–`C7`), while `MUX_OUT0`–`3` feed `ADS1115` `AIN3`–`AIN0` monotonically on `B.Cu`:

| Mux Ref | Mux Output Net | ADS1115 Input (Pin) | Channels `C0..C7` (Pins 9..2, `S3=0`) | Channels `C8..C15` (Pins 23..16, `S3=1`) |
|---|---|---|---|---|
| `U65` | `MUX_OUT0` | `AIN3` (Pin 7) | `HALL_R1C0` .. `HALL_R1C7` (Row 1, Cols 0–7) | `HALL_R0C0` .. `HALL_R0C7` (Row 0, Cols 0–7) |
| `U66` | `MUX_OUT1` | `AIN2` (Pin 6) | `HALL_R3C0` .. `HALL_R3C7` (Row 3, Cols 0–7) | `HALL_R2C0` .. `HALL_R2C7` (Row 2, Cols 0–7) |
| `U67` | `MUX_OUT2` | `AIN1` (Pin 5) | `HALL_R5C0` .. `HALL_R5C7` (Row 5, Cols 0–7) | `HALL_R4C0` .. `HALL_R4C7` (Row 4, Cols 0–7) |
| `U68` | `MUX_OUT3` | `AIN0` (Pin 4) | `HALL_R7C0` .. `HALL_R7C7` (Row 7, Cols 0–7) | `HALL_R6C0` .. `HALL_R6C7` (Row 6, Cols 0–7) |

## 3. Component Selection, Tolerance & Derating Justification

- **Raspberry Pi Pico 2 (`SC1631`):** Drop-in castellated module replaces discrete RP2350A, QSPI flash, 12 MHz crystal, buck-boost LDO, USB-C receptacle, and buttons with one reflowable assembly.
- **Sensors on `+5V_VBUS`:** Offloads 172.8 mA typ / 230.4 mA max from Pico 2 `3V3(OUT)` (300 mA limit), boosting `3V3(OUT)` margin from 1.29× to **>150×**.
- **100 nF 16 V X7R 0603 decoupling (`C11`–`C15`, `C101`–`C108`):** 3.0× voltage derating on 5.25 V VBUS and 4.6× on 3.45 V `+3V3`, retaining >80% effective capacitance under DC bias.
- **4.7 kΩ 1% 0603 I²C pull-ups (`R5`, `R6`):** Standard 1% thick-film parts suffice (rise-time budget tolerates ±10%); <3 mW peak dissipation vs. 100 mW rating (>30× margin).
- **TI `DRV5053OAQDBZR`:** Widest linear magnetic range (±73 mT typical) in the DRV5053 family; per-pixel two-point software calibration removes part-to-part offset and gain spread.

## 4. Power Analysis & V/I/P/T Derating Table (25 °C Ambient)

### `3V3(OUT)` Rail (Pico 2 Pin 36 — Readout Column Only)

| Load | Typical (25 °C) | Worst-Case Max | Notes |
|---|---:|---:|---|
| 4× `CD74HC4067` | < 0.10 mA | 0.64 mA | 8 µA max @ 25 °C, 160 µA max over temp |
| 1× `ADS1115` | 0.15 mA | 0.30 mA | Continuous conversion (TI SBAS444E) |
| 2× 4.7 kΩ I²C pull-ups | < 0.50 mA | 1.40 mA | Peak with both lines pulled low |
| **Total external `3V3(OUT)`** | **< 1.0 mA** | **< 2.0 mA** | **Pico 2 limit: 300 mA (>150× margin)** |

*Ripple note:* Firmware should drive internal Pico 2 pin **GP23 HIGH** to force the onboard RT6150B-33GQW buck-boost converter into 1 MHz fixed-frequency PWM mode (avoiding PFM burst ripple during 16-bit ADC conversions).

### `+5V_VBUS` Rail (Pico 2 Pin 40 — Hall Array + Module USB Budget)

| Load | Typical (25 °C) | Worst-Case Max | Notes |
|---|---:|---:|---|
| 64× `DRV5053OA` | 172.8 mA (0.864 W) | 230.4 mA (1.152 W) | 2.7 mA typ / 3.6 mA max @ 125 °C (TI SLIS153) |
| Pico 2 module (RP2350 + 3V3 rail) | ~25–50 mA | ~50 mA | Active polling + USB CDC |
| **Total USB 5 V draw** | **~200–225 mA** | **~280 mA** | **Inside 500 mA USB 2.0 port budget** |

### Full Component V/I/P/T Derating Table

| Ref | Part | Stress Parameter | Worst Case | Rated Limit | Margin | Est. Junction Temp (25 °C amb) |
|---|---|---|---|---|---|---|
| `U1` | Raspberry Pi Pico 2 | `3V3(OUT)` current | < 2 mA | 300 mA | > 150× | ~32 °C (regulator lightly loaded) |
| `U1` | Raspberry Pi Pico 2 | USB `VBUS` total draw | 280 mA | 500 mA (USB 2.0) | 1.79× | ~32 °C |
| `U101`–`U164` | `DRV5053OAQDBZR` | `V_CC` / dissipation | 5.25 V / 18 mW | 38 V abs max | 7.2× V | ~28 °C each (well below 100 °C) |
| `U65`–`U68` | `CD74HC4067SM96` | `V_CC` / dissipation | 3.45 V / < 1 mW | 6.0 V | 1.74× V | ~25.5 °C |
| `U69` | `ADS1115IDGSR` | `V_DD` / dissipation | 3.45 V / 1.0 mW | 5.5 V | 1.59× V | ~25.5 °C |
| `C101`–`C108` | 100 nF 16 V X7R 0603 | DC bias voltage | 5.25 V | 16 V | 3.05× V | ~26 °C |
| `C11`–`C15` | 100 nF 16 V X7R 0603 | DC bias voltage | 3.45 V | 16 V | 4.64× V | ~26 °C |
| `R5`, `R6` | 4.7 kΩ 1% 0603 | Power dissipation | < 3 mW | 100 mW | > 30× P | ~26 °C |

No power MOSFETs or wound magnetics are present on this carrier board; all IC temperatures remain under 35 °C at 25 °C ambient (well below the 100 °C hard ceiling).

## 5. 4-Layer Copper Stackup, SI/PI & Verification Summary

![4-layer copper stackup composite of Rev 1.3](figures/fig00b_pcb_4layers.png)

- **Reference plane integrity (Bogatin SI):** `In1.Cu` is one solid, uninterrupted `GND` plane directly adjacent to `F.Cu`, providing a continuous low-inductance return path under all 64 analog Hall traces and digital I²C/mux lines. `In2.Cu` carries the split power plane (`+3V3` from `x = 136.5` to `156.3 mm`; `+5V_VBUS` from `x = 157.5 mm` to right edge; `1.2 mm` isolation gap). `B.Cu` carries orthogonal control/ADC routing inside a stitched `GND` pour.
- **Via fencing & geometry:** 314 through-hole vias including perimeter and analog/digital isolation ground fences; **596 orthogonal track segments (0 diagonal)**; 90° rotations only; 94 footprints (85 BOM parts in 7 groups + 4× M3 + 5× test points); 6 selective visible refs (`U1`, `U65`–`U69`).
- **KiCad 10.0.8 PCB DRC (`--severity-all`):** **0 errors, 0 warnings, 0 unconnected items**.
- **KiCad 10.0.8 Schematic ERC (`--severity-all`):** **0 errors** (matching 1:1 schematic in `hall_array_8x8.kicad_sch`, exported to `figures/fig00c_schematic.png`).
- **Fabrication package (`kicad/fab/`):** `hall_array_8x8_rev1.3_gerbers.zip` (11 Gerbers + Excellon drill + drill map), `hall_array_8x8_rev1.3_cpl.csv`, `hall_array_8x8_rev1.3_bom.csv`, and Interactive HTML BoM `kicad/bom/hall_array_8x8_ibom.html`.
