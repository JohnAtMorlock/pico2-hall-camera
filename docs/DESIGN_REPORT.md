# Design Report: 8×8 Hall-Effect Magnetic Camera PCB (Raspberry Pi Pico 2 / RP2350 + DRV5053OA)

**Project:** Open Hardware (MIT) — 8×8 Hall-sensor array magnetic imaging  
**Board:** `hall_array_8x8.kicad_pcb` & `hall_array_8x8.kicad_sch` (**Rev 1.5**, 108.0 × 60.0 mm, 4-layer FR-4, fabrication-ready)  
**Date:** Wednesday, December 23, 2026 (America/Denver)  
**Ambient assumption:** 25 °C. IC junction ceiling ≤ 100 °C.

![KiCad 10 3D render of the Rev 1.5 carrier board](figures/fig00_pcb_3d_render.png)

## 1. Overview & Requirements

The carrier board integrates a drop-in **Raspberry Pi Pico 2** module (`U1`, MPN `SC1631`, RP2350A + 4 MB flash + crystal + RT6150B 3.3 V regulator + USB micro-B + BOOTSEL) with an **8×8 array of TI DRV5053OA linear Hall sensors** (`U101`–`U164`) on an exact 5.0 × 5.0 mm grid, read through **four CD74HC4067 16:1 analog multiplexers** (`U65`–`U68`) into one **TI ADS1115 16-bit I²C ADC** (`U69`).

**Rev 1.5 QA-Gated Engineering Release (Drop-In Compatible with Rev 1.4):** Preserves the exact 108.0 × 60.0 mm board outline, 4× M3 mounting hole pattern, USB-edge Pico 2 placement, 5.0 mm-pitch 8×8 Hall array geometry, and 100% orthogonal 4-layer routing of Rev 1.4, while closing every schematic, silkscreen, zone-island, and build-automation audit item: (1) resolved all 24 `kicad-schematic-linter` aesthetic/geometric violations (including the `C17` wire-through-body error, `C15`/`R5`/`R6` label collisions, `U65`–`U68` inter-mux power-label overlaps, and `U101`–`U157` pin-3 text overlaps) and eliminated all 301 `lib_symbol_issues` ERC warnings via a self-contained `HallCamera.kicad_sym` library; (2) added explicit sensor-to-mux-to-ADC analog transfer-function equations directly on the schematic; (3) corrected `C16` and `C17` silkscreen reference designators from 90° to 0° for 100% single-direction silkscreen orientation and upgraded the `ADS1115` block header to knockout text; (4) enforced `ISLAND_REMOVAL_MODE_ALWAYS` on all four copper zones; and (5) introduced a single-command deterministic rebuild pipeline (`build_all.py`) regenerating schematic, PCB, QA gates, Gerbers, BOM/CPL, 3D STEP (0 missing models), 2D/3D renders, ngspice corners, and A4 PDF reports together.  

**Prior Rev 1.4 Baseline:** Keeps the Rev 1.3 100% orthogonal routing and adds the pre-fabrication audit fixes: corrected multiplexer order code `CD74HC4067PWR` (`U65`–`U68`), a 4.7 µF `+5V_VBUS` bulk capacitor `C16` next to Pico 2 pin 40, a 10 µF `+3V3` bulk capacitor `C17` next to `U69`, eight 0402 100 nF column-0 bypass capacitors `C201`–`C208` on the left edge of sensor column 0, and the `ADS1115` `ALERT/RDY` output (pin 2) routed to Pico 2 pin 29 (`GP22`). KiCad 10.0.8 reports **0 DRC errors, 0 DRC warnings, 0 unconnected items, 0 diagonal tracks, 0 ERC errors and 0 schematic-parity issues**.

| Parameter | Specification |
|---|---|
| Outline | 108.0 × 60.0 mm, 3.0 mm corner radius, 4× M3 NPTH corner holes at 5.0 mm inset |
| Stackup | 4-layer FR-4 (1.6 mm): `F.Cu` signals, `In1.Cu` solid uninterrupted GND, `In2.Cu` split `+3V3` / `+5V_VBUS`, `B.Cu` control/ADC routing + stitched GND pour |
| Finish & Style | Matte-black soldermask, white upright blackout silkscreen, ENIG; selective visible refs (`U1`, `U65`–`U69`) |
| Design Rules | JLCPCB 4-layer 5/5 mil (`0.127 mm` min trace/space, `0.25/0.45 mm` min signal via) |
| Controller | Raspberry Pi Pico 2 (`U1`, `Module:RaspberryPi_Pico_SMD`), vertical on left, USB at top |
| Sensors | 64× `DRV5053OAQDBZR` (SOT-23) on 5.0 mm pitch (35 × 35 mm active area), powered from `+5V_VBUS` |
| Readout | 4× `CD74HC4067PWR` (`U65`–`U68`), 1× `ADS1115IDGSR` (`U69`), 2× 4.7 kΩ I²C pull-ups (`R5`–`R6`), 5× test points (`5V`, `3V3`, `GND`, `SDA`, `SCL`) |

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
| 29 | GP22 | `ADC_ALERT` (`ADS1115` `ALERT/RDY`, pin 2) | `GP22` |

## 2. Theory of Operation & Channel Mapping

USB 5 V enters the Pico 2. **VBUS** (pin 40) feeds the `+5V_VBUS` zone on `In2.Cu` via a 0.5 mm orthogonal trace on `B.Cu` (tapping `TP5` on `F.Cu`), powering all 64 DRV5053OA sensors and their eight 100 nF row bypass capacitors (`C101`–`C108`), the eight 0402 100 nF column-0 bypass capacitors (`C201`–`C208`), and the 4.7 µF 0805 bulk capacitor `C16` placed next to pin 40. **3V3(OUT)** (pin 36) feeds the `+3V3` zone on `In2.Cu` via a 0.35 mm trace and via, powering only the readout column (`U65`–`U69`, `C11`–`C15`, `R5`–`R6`, `TP1`) plus the 10 µF 0805 bulk capacitor `C17` next to `U69`.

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

- **Raspberry Pi Pico 2 (`SC1631`):** Drop-in castellated module replaces discrete RP2350A, QSPI flash, 12 MHz crystal, buck-boost LDO, USB Micro-B receptacle, and buttons with one reflowable assembly.
- **Sensors on `+5V_VBUS`:** Offloads 172.8 mA typ / 230.4 mA max from Pico 2 `3V3(OUT)` (300 mA limit), boosting `3V3(OUT)` margin from 1.29× to **>150×**.
- **100 nF 16 V X7R 0603 decoupling (`C11`–`C15`, `C101`–`C108`):** 3.0× voltage derating on 5.25 V VBUS and 4.6× on 3.45 V `+3V3`, retaining >80% effective capacitance under DC bias.
- **4.7 kΩ 1% 0603 I²C pull-ups (`R5`, `R6`):** Standard 1% thick-film parts suffice (rise-time budget tolerates ±10%); <3 mW peak dissipation vs. 100 mW rating (>30× margin).
- **Bulk and column-0 capacitors (Rev 1.4):** `C16` 4.7 µF 16 V X7R 0805 on `+5V_VBUS` (3.05× voltage derating at 5.25 V) keeps the total local `+5V_VBUS` capacitance at 4.7 µF + 21 × 100 nF = 6.8 µF, below the 10 µF USB inrush limit. `C17` 10 µF 10 V X7R 0805 on `+3V3` (2.9× at 3.45 V) stiffens the readout supply. `C201`–`C208` 100 nF 16 V X7R 0402 give each column-0 sensor a local bypass.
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
| `U101`–`U164` | `DRV5053OAQDBZR` | `V_CC` / dissipation | 5.25 V / 18 mW | 38 V abs max | 7.2× V | ~35–42 °C local array temperature in still air (estimate) |
| `U65`–`U68` | `CD74HC4067PWR` | `V_CC` / dissipation | 3.45 V / < 1 mW | 6.0 V | 1.74× V | ~25.5 °C |
| `U69` | `ADS1115IDGSR` | `V_DD` / dissipation | 3.45 V / 1.0 mW | 5.5 V | 1.59× V | ~25.5 °C |
| `C101`–`C108` | 100 nF 16 V X7R 0603 | DC bias voltage | 5.25 V | 16 V | 3.05× V | ~26 °C |
| `C11`–`C15` | 100 nF 16 V X7R 0603 | DC bias voltage | 3.45 V | 16 V | 4.64× V | ~26 °C |
| `R5`, `R6` | 4.7 kΩ 1% 0603 | Power dissipation | < 3 mW | 100 mW | > 30× P | ~26 °C |
| `C16` | 4.7 µF 16 V X7R 0805 | DC bias voltage | 5.25 V | 16 V | 3.05× V | ~26 °C |
| `C17` | 10 µF 10 V X7R 0805 | DC bias voltage | 3.45 V | 10 V | 2.90× V | ~26 °C |
| `C201`–`C208` | 100 nF 16 V X7R 0402 | DC bias voltage | 5.25 V | 16 V | 3.05× V | ~35–42 °C (inside the array area) |

No power MOSFETs or wound magnetics are present on this carrier board. The 64 sensors together dissipate about 0.86 W typical / 1.15 W maximum inside the 35 × 35 mm array, so the local still-air temperature of `U101`–`U164` is estimated at **~35–42 °C** at 25 °C ambient; readout ICs stay near ambient. All temperatures remain far below the 100 °C ceiling.

## 5. 4-Layer Copper Stackup, SI/PI & Verification Summary

![4-layer copper stackup composite of Rev 1.5](figures/fig00b_pcb_4layers.png)


- **Reference plane integrity (Bogatin SI):** `In1.Cu` is one solid, uninterrupted `GND` plane directly adjacent to `F.Cu`, providing a continuous low-inductance return path under all 64 analog Hall traces and digital I²C/mux lines. `In2.Cu` carries the split power plane (`+3V3` from `x = 136.5` to `156.3 mm`; `+5V_VBUS` from `x = 157.5 mm` to right edge; `1.2 mm` isolation gap). `B.Cu` carries orthogonal control/ADC routing inside a stitched `GND` pour.
- **Via fencing & geometry:** 327 through-hole vias including perimeter and analog/digital isolation ground fences; **647 orthogonal track segments (0 diagonal)**; 90° rotations only; 104 footprints (95 BOM parts + 4× M3 + 5× test points); 8 selective visible refs (`U1`, `U65`–`U69`, `C16`, `C17`).
- **KiCad 10.0.8 PCB DRC (`--severity-all`):** **0 errors, 0 warnings, 0 unconnected items**.
- **KiCad 10.0.8 Schematic ERC (`--severity-all`) & `kicad-schematic-linter` QA Gate:** **0 ERC errors, 0 ERC warnings, 0 aesthetic/geometric violations, 0 wire crossings** (down from 24 aesthetic/geometric violations and 301 `lib_symbol_issues` ERC warnings in Rev 1.4, resolved via layout cleanup and the self-contained `HallCamera.kicad_sym` + `sym-lib-table` library; matching schematic shown below).
- **KiCad 10.0.8 schematic parity (`pcb drc --schematic-parity`):** **0 issues**. PCB footprints carry their library nicknames (resolved through the project `fp-lib-table`), and PCB net names match the schematic netlist: power nets `GND`, `+3V3`, `+5V_VBUS` without a prefix, local labels such as `/I2C_SDA` with the root-sheet `/`.

![KiCad 10 schematic of the Rev 1.5 board](figures/fig00c_schematic.png)
- **Fabrication package (`fab/`):** `hall_array_8x8_rev1.5_gerbers.zip` (11 Gerbers + job file, separate `hall_array_8x8-PTH.drl` and `hall_array_8x8-NPTH.drl` Excellon drills with one drill map each), JLCPCB `hall_array_8x8_rev1.5_bom.csv` (with `LCSC Part #` column) and `hall_array_8x8_rev1.5_cpl.csv` (`Designator,Mid X,Mid Y,Layer,Rotation`), plus Interactive HTML BoM `fab/hall_array_8x8_ibom.html`. `U1` (Pico 2) is marked **DNP / manual post-reflow** in the BOM and left out of the CPL, because the castellated module is soldered by hand after reflow. `DRV5053OAQDBZR` is LCSC `C165150`; the other LCSC codes are marked `TBD (verify before JLCPCB order)`.

## 6. Analog Readout Corners, I²C Rise Time & VBUS Inrush (ngspice-44.2)

The corner suite in `ltspice/` (`a_analog_chain.cir`, `b_i2c_rise.cir`, `c_vbus_inrush.cir`, run by `run_corners.py`, metrics in `ltspice/sim_metrics.json`) checks the readout chain, the I²C bus and the `+5V_VBUS` startup.

**Multiplexer on-resistance at `V_CC` = 3.3 V:** the TI `CD74HC4067` datasheet specifies `R_on` only at `V_CC` = 4.5 V and 6 V (about 70 Ω typ / 160 Ω max at 4.5 V, 25 °C). At 3.3 V, `R_on` is **estimated at 150 Ω nominal to 300 Ω worst case**. The `DRV5053OA` output resistance is not specified by TI, so **50 Ω nominal / 100 Ω worst case is assumed**. Mux capacitances are 5 pF per selected input and 50 pF at the common output. The `ADS1115` input at PGA ±2.048 V is 4.9 MΩ differential in parallel with 6 MΩ common-mode (2.70 MΩ single-ended).

| Check | Corner | Result |
|---|---|---|
| DC gain error, 1.8 V input | `R_out` 50 Ω, `R_on` 150 Ω | 74.2 ppm (2.14 LSB on ±4.096 V) |
| DC gain error | `R_out` 50 Ω, `R_on` 300 Ω | 129.8 ppm (3.74 LSB) |
| DC gain error | `R_out` 100 Ω, `R_on` 150 Ω | 92.8 ppm (2.67 LSB) |
| DC gain error | `R_out` 100 Ω, `R_on` 300 Ω | 148.4 ppm (4.27 LSB) |
| Settling to 1 LSB after channel select (0.2 → 1.8 V) | four corners above | 105 ns to 209 ns |
| Adjacent-channel crosstalk peak (adjacent 0.2 → 1.8 V in 1 ns) | 1 pF off-switch feedthrough (assumed) | 7.00–7.02 mV (112 LSB), < 0.2 µV after 58 µs |
| Adjacent-channel crosstalk peak | 5 pF off-switch feedthrough (assumed), worst case | 32.6 mV (522 LSB), decays within ~150 ns |
| I²C rise time 30–70 %, 4.7 kΩ pull-ups | 10 pF bus | 39.8 ns |
| I²C rise time 30–70 % | 50 pF bus | 199.1 ns |
| `+5V_VBUS` peak inrush | 4.7 µF bulk + 2.1 µF bypass | 2.25 A (0.80 A without `C16`) |
| `+5V_VBUS` peak / steady | 172.8 mA typ / 230.4 mA max sensor load | 5.30 V peak; 4.957 V / 4.942 V steady |
| `+5V_VBUS` droop on +20 % load step | with `C16` | 15.3–20.5 mV (25.2–33.6 mV without `C16`) |

The I²C rise times pass both the 1000 ns limit at 100 kHz and the 300 ns limit at 400 kHz (100 ns margin at 50 pF). The DC gain error is a fixed, calibratable scale factor of at most 0.015 %. Channel settling of ≤ 209 ns is negligible next to the 1.16 ms ADS1115 conversion period, so adjacent-channel edges only matter if a conversion starts within ~150 ns of a neighbour changing. The USB source is modelled behind an assumed 0.25 Ω + 1 µH cable and connector impedance with a 20 µs ramp, so the inrush peak depends on that assumption; the 6.8 µF local capacitance stays under the 10 µF USB limit.

![ngspice-44.2 worst-case corner checks](figures/fig06_ltspice_corners.png)

