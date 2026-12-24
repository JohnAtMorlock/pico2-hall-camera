<h1 align="center">Pico 2 8×8 Hall-Effect Magnetic Camera</h1>

<p align="center">
  <img src="docs/figures/fig00_pcb_3d_render.png" alt="Pico 2 8x8 Hall-Effect Magnetic Camera Rev 1.4" width="100%">
</p>

<p align="center">
  <img src="docs/figures/fig00d_expected_interpolated_field.png" alt="Expected interpolated Bz maps: NdFeB disc magnet and 10 A PCB trace" width="100%">
</p>

**Expected interpolated field (simulated).** Each panel is what the camera is expected to output: the 64 readings of the 8×8 `DRV5053OA` array (5.0 mm pitch, 35 × 35 mm active area) are simulated with the Biot–Savart forward model and the sensor/ADC readout, corrected by two-point per-pixel calibration, and interpolated onto a 0.25 mm grid with a 2-D cubic spline. Open circles mark the 64 sensor positions; dashed lines mark the source outline projected onto the sensor plane.

- **A — Permanent magnet:** NdFeB N42 disc, **Ø6.35 × 3.175 mm** (Br = 1.32 T), axially magnetised, held **8 mm** above the Hall elements (stand-off measured from the magnet face). Peak field ≈ 21 mT, well inside the ±73 mT typical linear range.
- **B — PCB trace:** single straight trace, **2.0 mm wide × 60 mm long**, carrying **10 A**, **2 mm** above the Hall elements (stand-off measured from the trace surface; 16 conversions averaged per pixel). The field reverses sign across the trace, giving the red/blue pair of lobes.

<p align="center">
  <strong>64× DRV5053OA Hall sensors (5 mm pitch) · Raspberry Pi Pico 2 (RP2350) · 4× CD74HC4067PWR · 16-bit ADS1115 · 4-layer Rev 1.4</strong>
</p>

An open-hardware 8×8 magnetic field imaging board (35 × 35 mm active area) paired with a Python Biot–Savart forward simulator, two-point per-pixel calibration pipeline, and regularized downward-continuation solver.

## Hardware overview (Rev 1.4)

| Item | Specification |
|---|---|
| **Board** | 108.0 × 60.0 mm, 4-layer FR-4 (1.6 mm), matte-black soldermask, white silkscreen, ENIG |
| **Controller** | Drop-in Raspberry Pi Pico 2 (`SC1631`, RP2350) |
| **Sensor array** | 64× TI `DRV5053OA` (`SOT-23`), 5.0 mm pitch (35 × 35 mm active area), −11 mV/mT, 1.0 V zero-field output |
| **Readout** | 4× `CD74HC4067PWR` 16:1 analog multiplexers (`U65`–`U68`) into 1× `ADS1115` 16-bit ADC (`U69`, I²C `0x48`) |
| **Power rails** | Split `In2.Cu` plane: `+5V_VBUS` (Pico 2 pin 40) feeds the 64× Hall sensors (`172.8 mA` typ / `230.4 mA` max); `+3V3` (Pico 2 pin 36) feeds only the muxes, ADC, and I²C pull-ups (`< 2 mA` worst-case vs 300 mA limit) |
| **Stackup & routing** | `F.Cu` (all 64 Hall outputs, 0 vias, 0 crossings), `In1.Cu` (solid uninterrupted `GND` plane), `In2.Cu` (split `+3V3` / `+5V_VBUS`), `B.Cu` (orthogonal mux/I²C spines + stitched `GND` pour). 649 orthogonal track segments, 0 diagonal tracks |
| **Verification** | KiCad 10.0.8 DRC (`--severity-all`): **0 errors, 0 warnings, 0 unconnected**; KiCad 10 ERC: **0 errors**; schematic parity: **0 issues** |

### Why split the power rails?

The Pico 2's onboard `RT6150B` 3.3 V regulator is rated for 300 mA max external load on `3V3(OUT)`. Running all 64 `DRV5053OA` sensors from `3V3(OUT)` would pull 173–230 mA and leave thin margin. Because each `DRV5053OA` has an internal voltage regulator accepting 2.5–38 V while keeping its analog output strictly within 0.2–1.8 V (1.0 V at 0 mT), powering the sensor array directly from USB `VBUS` (5 V) drops the `3V3(OUT)` load to `< 2 mA` (>150× margin) with no level shifting needed on the 3.3 V mux/ADC chain.

## 4-layer stackup and schematic

![4-Layer Copper Stackup](docs/figures/fig00b_pcb_4layers.png)


![Matching KiCad 10 Schematic](docs/figures/fig00c_schematic.png)

## Fabrication & assembly

Ready-to-order manufacturing files are in [`fab/`](fab/):

- [`fab/hall_array_8x8_rev1.4_gerbers.zip`](fab/hall_array_8x8_rev1.4_gerbers.zip) — 11 Gerber layers + separate `hall_array_8x8-PTH.drl` and `hall_array_8x8-NPTH.drl` Excellon drills + drill maps (4-layer JLCPCB standard rules, 0.15 mm min trace/space, 0.30/0.60 mm vias).
- [`fab/hall_array_8x8_rev1.4_bom.csv`](fab/hall_array_8x8_rev1.4_bom.csv) — JLCPCB BOM with `LCSC Part #` column; `U1` Pico 2 marked DNP / manual post-reflow.
- [`fab/hall_array_8x8_rev1.4_cpl.csv`](fab/hall_array_8x8_rev1.4_cpl.csv) — JLCPCB pick-and-place CPL (94 top-side placements, `U1` excluded).
- [`fab/hall_array_8x8_ibom.html`](fab/hall_array_8x8_ibom.html) — Interactive HTML BoM (generated with KiCad PCM `InteractiveHtmlBom`) for hand-solder or bench inspection.

Full engineering documentation—theory of operation, channel mapping, power budget, worst-case V/I/P/T derating tables, and fabrication checks—is in [`docs/DESIGN_REPORT.pdf`](docs/DESIGN_REPORT.pdf) and [`docs/DFM_REPORT.pdf`](docs/DFM_REPORT.pdf).

### Regenerating the KiCad board and schematic from source

Both the PCB and schematic are generated deterministically by Python scripts in [`hardware/scripts/`](hardware/scripts/) using KiCad 10's bundled Python (`pcbnew`):

```bash
cd hardware/scripts
python3 make_hall_array_pcb.py
python3 make_hall_array_sch.py
```

Set `KICAD_FOOTPRINT_DIR` and `KICAD_3DMODEL_DIR` if your KiCad 10 libraries live in a non-default path.

## Simulation & field reconstruction

The [`sim/`](sim/) package models Biot–Savart fields from magnets, planar coils, and PCB trace pairs, simulates per-pixel offset/gain errors and 16-bit ADC quantization, applies two-point calibration, and evaluates Rayleigh resolution limits and regularized downward continuation versus standoff distance.

```bash
cd sim
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

PYTHONPATH=src python3 run_all.py      # run forward & inverse simulations -> sim/results/
PYTHONPATH=src python3 figs.py         # regenerate analysis figures
PYTHONPATH=src python3 hero_interp_field.py   # regenerate the interpolated-field figure above
PYTHONPATH=src pytest -q tests         # run 17 unit & consistency tests
```

![True, Measured, and Calibrated Magnetic Field Maps](docs/figures/fig02_true_measured_calibrated_maps.png)

## Repository layout

```text
hardware/
  hall_array_8x8.kicad_pcb             KiCad 10 4-layer board (Rev 1.4)
  fp-lib-table                         Footprint library table (portable ${KICAD10_FOOTPRINT_DIR})
  hall_array_8x8.kicad_sch             Matching KiCad 10 schematic (0 ERC errors)
  hall_array_8x8.kicad_pro             KiCad 10 project & DRC rules
  scripts/                             Deterministic PCB and schematic generators
fab/
  hall_array_8x8_rev1.4_gerbers.zip    Gerbers + separate PTH/NPTH drills
  hall_array_8x8_rev1.4_bom.csv        JLCPCB Bill of Materials (U1 DNP)
  hall_array_8x8_rev1.4_cpl.csv        Pick-and-place CPL (top side)
  hall_array_8x8_ibom.html             Interactive HTML BoM
docs/
  DESIGN_REPORT.pdf / .md              Design report with V/I/P/T derating tables
  DFM_REPORT.pdf / .md                 Design-for-manufacturability checklist
  figures/                             3D renders, 4-layer plot, schematic, sim plots
ltspice/
  *.cir, run_corners.py                ngspice-44.2 worst-case corner suite (sim_metrics.json)
sim/
  src/hallimg/                         Biot–Savart, readout, calibration & inversion
  tests/                               17 pytest unit & consistency tests
  run_all.py, figs.py                  Simulation and figure drivers
  hero_interp_field.py                 README interpolated-field figure (docs/figures/fig00d_…)
```

## License

MIT — see [`LICENSE`](LICENSE).
