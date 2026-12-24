#!/usr/bin/env python3
"""Run the whole Hall-array demo: forward fields, simulated readout, calibration, resolution,
aliasing, frame rates, downward continuation. Writes results/results.json and results/maps.npz.
Software only: everything is simulated or calculated from datasheet/literature values."""
import sys, json
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from hallimg import fields
from hallimg.sources import Magnet, PlanarCoil, Trace, TracePair, MagnetPair, fine_grid, MM
from hallimg.readout import Sensor, ADC, ArrayGeom, PixelErrors, draw_pixel_errors, sensor_voltage, adc_codes, codes_to_volts, PP_TO_RMS
from hallimg.imaging import calibrate_two_point, apply_calibration, interp_map, downward_continue, fwhm_1d, two_feature_metrics

RES = ROOT / "results"; RES.mkdir(exist_ok=True)
SEED = 20261209
sensor, adc = Sensor(), ADC()
arr = ArrayGeom(8, 5.0 * MM)
AX, AY = arr.coords()
ac = (np.arange(arr.n) - (arr.n - 1) / 2) * arr.pitch_m
fc, (FX, FY) = fine_grid(17.5, 0.25)   # same 35 mm span as the arrays
scan = ArrayGeom(36, 1.0 * MM)          # one-sensor raster scan, 1 mm steps, same 35 mm span
SX, SY = scan.coords()
sc = (np.arange(scan.n) - (scan.n - 1) / 2) * scan.pitch_m

# stand-off: distance from the source's top surface to the Hall element.
# minimum physical stand-off = element height above the package bottom (0.7 mm) when the
# package touches the source (sensor mounted on the underside of the array PCB).
H_MIN = sensor.element_height_m
B_REF_MT = 10.0        # uniform calibration field (e.g. Helmholtz pair), design choice
N_CAL = 16             # frames averaged for each calibration frame

sources = {"magnet": Magnet(), "coil": PlanarCoil(current=2.0, name="10-turn flat spiral PCB coil, inner radius 2 mm, outer radius 10 mm, 2 A"), "trace": Trace()}
H_SRC = {"magnet": 8.0 * MM, "coil": 2.0 * MM, "trace": 2.0 * MM}   # stand-off used for the maps of each source
AVG = {"magnet": 1, "coil": 16, "trace": 16}                           # conversions averaged per pixel
R = {"seed": SEED, "sensor": sensor.name, "adc": adc.name}
maps = {}


def measure(b_true_t, err, rng, averages=1):
    v = sensor_voltage(b_true_t, err, sensor, rng, averages)
    code = adc_codes(v, adc, rng)
    return codes_to_volts(code, adc)


def chain(src, X, Y, h, rng, averages=1, spread=True, err=None):
    """Return dict with true, raw (uncalibrated, nominal constants), calibrated maps in mT."""
    if err is None:
        err = draw_pixel_errors(X.shape, sensor, rng, spread)
    b_true = src.bz(X, Y, h)
    # calibration frames: zero field and uniform B_REF
    z = np.mean([measure(np.zeros_like(b_true), err, rng) for _ in range(N_CAL)], axis=0)
    ref = np.mean([measure(np.full_like(b_true, B_REF_MT * 1e-3), err, rng) for _ in range(N_CAL)], axis=0)
    v = measure(b_true, err, rng, averages)
    raw = (v - sensor.vq_typ) / sensor.sens_typ                  # mT (sens in V/mT), datasheet typical constants
    off, gain = calibrate_two_point(z, ref, B_REF_MT, adc.lsb_v)
    cal = apply_calibration(v, off, gain)
    # clip flags: sensor output rail
    sat = (b_true * 1e3 > sensor.bsat_mt) | (b_true * 1e3 < -sensor.bsat_mt) | (v <= sensor.vout_min + 1e-9) | (v >= sensor.vout_max - 1e-9)
    return dict(true=b_true * 1e3, raw=raw, cal=cal, sat=sat, err=err)


def rmse(a, b, mask=None):
    d = (a - b) if mask is None else (a - b)[mask]
    return float(np.sqrt(np.mean(d ** 2)))



def measured_line(src_line_true_t, xs, rng, averages=1, n_rep=1):
    """Simulate one calibrated line of sensors at positions xs (1-D): returns list of calibrated profiles (mT)."""
    outs = []
    for _ in range(n_rep):
        e = draw_pixel_errors(xs.shape, sensor, rng)
        b = src_line_true_t(xs)
        z = np.mean([measure(np.zeros_like(b), e, rng) for _ in range(N_CAL)], 0)
        ref = np.mean([measure(np.full_like(b, B_REF_MT * 1e-3), e, rng) for _ in range(N_CAL)], 0)
        v = measure(b, e, rng, averages)
        outs.append(apply_calibration(v, *calibrate_two_point(z, ref, B_REF_MT, adc.lsb_v)))
    return outs


# ---------------------------------------------------------------- 1. maps of the three sources
rng = np.random.default_rng(SEED)
array_err = draw_pixel_errors(AX.shape, sensor, rng)                  # one fixed set of 64 sensors
scan_err = draw_pixel_errors((1,), sensor, rng, spread=False)         # raster scan: one typical sensor
res_sources = {}
for key, src in sources.items():
    h = H_SRC[key]; avg = AVG[key]
    m = chain(src, AX, AY, h, rng, averages=avg, err=array_err)
    s = chain(src, SX, SY, h, rng, averages=avg, err=scan_err)
    fine = src.bz(FX, FY, h) * 1e3
    fine_close = src.bz(FX, FY, H_MIN) * 1e3
    interp = interp_map(ac, m["cal"], fc, "cubic")
    s_interp = interp_map(sc, s["cal"], fc, "cubic")
    for nm, d in (("array", m), ("scan", s)):
        maps[f"{key}_{nm}_true"] = d["true"]; maps[f"{key}_{nm}_raw"] = d["raw"]; maps[f"{key}_{nm}_cal"] = d["cal"]
        maps[f"{key}_{nm}_sat"] = d["sat"]
    maps[f"{key}_fine_true"] = fine; maps[f"{key}_fine_close"] = fine_close
    maps[f"{key}_array_interp"] = interp; maps[f"{key}_scan_interp"] = s_interp
    sig = float(np.max(np.abs(fine)))
    noise_eff = sensor.noise_mt_rms / np.sqrt(avg)
    res_sources[key] = dict(
        name=src.name, standoff_mm=h * 1e3, averages_per_pixel=avg,
        peak_abs_true_at_standoff_mT=sig,
        peak_abs_true_at_min_standoff_mT=float(np.max(np.abs(fine_close))),
        array_raw_rmse_mT=rmse(m["raw"], m["true"]),
        array_cal_rmse_mT=rmse(m["cal"], m["true"]),
        scan_raw_rmse_mT=rmse(s["raw"], s["true"]),
        scan_cal_rmse_mT=rmse(s["cal"], s["true"]),
        array_interp_rmse_vs_fine_mT=rmse(interp, fine),
        scan_interp_rmse_vs_fine_mT=rmse(s_interp, fine),
        saturated_pixels_array=int(m["sat"].sum()),
        effective_noise_mT_rms=noise_eff,
        snr_peak_over_effective_noise=sig / noise_eff,
    )
R["sources"] = res_sources
maps["array_pixel_vq"] = array_err.vq; maps["array_pixel_sens"] = array_err.sens

# close magnet: saturation demo (8x8 array at minimum stand-off)
rng_s = np.random.default_rng(SEED + 5)
mc = chain(sources["magnet"], AX, AY, H_MIN, rng_s, err=array_err)
maps["magnet_close_array_true"] = mc["true"]; maps["magnet_close_array_cal"] = mc["cal"]; maps["magnet_close_array_sat"] = mc["sat"]
R["magnet_close_array"] = dict(standoff_mm=H_MIN * 1e3, saturated_pixels=int(mc["sat"].sum()),
                               peak_true_mT=float(np.abs(mc["true"]).max()))

# ---------------------------------------------------------------- 2. magnet peak vs stand-off and saturation limits
hs = np.arange(0.7, 20.01, 0.1) * MM
mag = sources["magnet"]
peak_axis = np.array([float(mag.bz(0.0, 0.0, h)) for h in hs]) * 1e3
def h_at(level):
    return float(np.interp(-level, -peak_axis, hs)) * 1e3
# linear range limited by output rails 0.2 V .. 1.8 V and the pixel's own VQ and S
def lin_limit(S_mV, vq):
    S = abs(S_mV) * 1e-3          # V/mT
    return (vq - sensor.vout_min) / S, (sensor.vout_max - vq) / S   # mT
lim_typ = lin_limit(-11, 1.02)
lim_worst = min(lin_limit(-17.5, 0.9)[0], lin_limit(-17.5, 1.15)[1])
R["magnet_saturation"] = dict(
    bsat_typical_mT=sensor.bsat_mt,
    linear_range_typical_pos_mT=lim_typ[0], linear_range_typical_neg_mT=lim_typ[1],
    linear_range_worst_case_mT=lim_worst,
    standoff_at_typical_bsat_mm=h_at(sensor.bsat_mt),
    standoff_at_worst_case_limit_mm=h_at(lim_worst),
    peak_at_min_standoff_mT=float(peak_axis[0]),
    surface_field_centre_mT=float(fields.cylinder_magnet_axis_bz(mag.length / 2, mag.br, mag.diameter / 2, mag.length) * 1e3),
    peak_vs_standoff=dict(h_mm=(hs * 1e3).tolist(), peak_mT=peak_axis.tolist()))

# ---------------------------------------------------------------- 3. resolution vs stand-off (two-feature tests)
xl = np.linspace(-17.5, 17.5, 701) * MM
hs_res = [0.7, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 7, 8, 10, 12]
pitches = (5.0, 2.5, 1.0)
N_REP = 24
res = {}
# (name, object, line direction, averages, clip level mT for "readable" pixels)
tests = (("trace_pair_8mm_same_direction", TracePair(separation=8 * MM), "y", 16),
         ("magnet_pair_10mm", MagnetPair(separation=10 * MM), "x", 1),
         ("magnet_pair_10mm_x3_weaker", MagnetPair(separation=10 * MM, br=1.32 / 3, name="two N42 discs D3 x 1.5 mm, 10 mm apart, Br/3 (scaled)"), "x", 1))
def prof_of(obj, axis, h):
    return (obj.bz(xl, 0.0, h) if axis == "x" else obj.bz(0.0, xl, h)) * 1e3
for tname, tobj, axis, avg in tests:
    entry = {"true": [], "line_axis": axis, "averages": avg}
    for h_mm in hs_res:
        prof = prof_of(tobj, axis, h_mm * MM)
        m = two_feature_metrics(xl, prof)          # noiseless calculated profile: plain geometric test
        entry["true"].append(dict(h_mm=h_mm, n_peaks=m["n_peaks"], peak_sep_mm=m["peak_sep_mm"], dip_ratio=m["dip_ratio"],
                                  resolved=m["resolved"],
                                  peak_abs_mT=float(np.abs(prof).max()),
                                  clipped_typical_sensor=bool(np.abs(prof).max() > sensor.bsat_mt)))
    for p_mm in pitches:
        npts = int(round(35 / p_mm))
        xs = (np.arange(npts + 1) - npts / 2) * p_mm * MM
        rr = np.random.default_rng(SEED + int(p_mm * 10))
        lst = []
        for h_mm in hs_res:
            if axis == "x":
                line_true = lambda x, h=h_mm: tobj.bz(x, 0.0, h * MM)
            else:
                line_true = lambda x, h=h_mm: tobj.bz(0.0, x, h * MM)
            profs = measured_line(line_true, xs, rr, averages=avg, n_rep=N_REP)
            ok = 0
            clipped = bool(np.abs(line_true(xs) * 1e3).max() > 0)  # placeholder, replaced below
            vt = line_true(xs)
            vv = sensor_voltage(vt, PixelErrors(np.full(xs.shape, sensor.vq_typ), np.full(xs.shape, sensor.sens_typ)), sensor)
            clipped = bool(np.any((vv <= sensor.vout_min + 1e-12) | (vv >= sensor.vout_max - 1e-12)))
            noise_eff = sensor.noise_mt_rms / np.sqrt(avg)   # effective rms noise of one calibrated sample
            for pr in profs:
                f = CubicSpline(xs, pr)(xl)
                m = two_feature_metrics(xl, f, noise_rms=noise_eff, sample_pitch_m=p_mm * MM)
                amp = np.abs(f).max()
                if m["resolved"] and amp > 5 * noise_eff:
                    ok += 1
            lst.append(dict(h_mm=h_mm, resolved_fraction=ok / N_REP, pitch_mm=p_mm, typical_sensor_clips=clipped))
        entry[f"pitch_{p_mm:g}mm"] = lst
    res[tname] = entry
R["resolution"] = res

fw = []
for h_mm in hs_res:
    prof = mag.bz(0.0, xl, h_mm * MM) * 1e3
    fw.append(dict(h_mm=h_mm, fwhm_mm=float(fwhm_1d(xl * 1e3, prof)), peak_mT=float(prof.max())))
R["magnet_fwhm_vs_standoff"] = fw
for i, h_mm in enumerate((0.7, 2, 5, 8)):
    maps[f"tp_prof_h{h_mm:g}"] = TracePair(separation=8 * MM).bz(0.0, xl, h_mm * MM) * 1e3
    maps[f"mp_prof_h{h_mm:g}"] = MagnetPair(separation=10 * MM).bz(xl, 0.0, h_mm * MM) * 1e3
maps["xl"] = xl

# ---------------------------------------------------------------- 4. aliasing: spectrum of a single-trace profile vs stand-off
def spectrum_1d(prof, dx):
    p = prof - prof.mean()
    w = np.hanning(len(p))
    F = np.abs(np.fft.rfft(p * w))
    k = np.fft.rfftfreq(len(p), dx) * 1e-3   # cycles per mm
    return k, F / F.max()
ali = {}
tr = sources["trace"]
for h_mm in (0.7, 2, 5, 10):
    prof = tr.bz(0.0, xl, h_mm * MM)
    k, F = spectrum_1d(prof, xl[1] - xl[0])
    kn = 1 / (2 * 5.0)
    ali[f"h_{h_mm:g}mm"] = dict(fraction_above_nyquist_5mm=float(F[k > kn].sum() / F.sum()),
                                fraction_above_nyquist_1mm=float(F[k > 0.5].sum() / F.sum()))
    maps[f"alias_k_h{h_mm:g}"] = k; maps[f"alias_F_h{h_mm:g}"] = F
ali["nyquist_5mm_pitch_cycles_per_mm"] = 0.1
ali["nyquist_1mm_scan_cycles_per_mm"] = 0.5
R["aliasing"] = ali
rng2 = np.random.default_rng(SEED + 1)
m_al = chain(tr, AX, AY, H_MIN, rng2, averages=16, err=array_err)
s_al = chain(tr, SX, SY, H_MIN, rng2, averages=16, err=scan_err)
maps["alias_demo_array_cal"] = m_al["cal"]
maps["alias_demo_scan_cal"] = s_al["cal"]
maps["alias_demo_fine_true"] = tr.bz(FX, FY, H_MIN) * 1e3
maps["alias_demo_array_interp"] = interp_map(ac, m_al["cal"], fc, "cubic")
maps["alias_demo_scan_interp"] = interp_map(sc, s_al["cal"], fc, "cubic")
R["aliasing"]["demo_standoff_mm"] = H_MIN * 1e3
R["aliasing"]["demo_array_interp_rmse_mT"] = rmse(maps["alias_demo_array_interp"], maps["alias_demo_fine_true"])
R["aliasing"]["demo_scan_interp_rmse_mT"] = rmse(maps["alias_demo_scan_interp"], maps["alias_demo_fine_true"])

# ---------------------------------------------------------------- 5. noise budget
lsb_mT = adc.lsb_v / abs(sensor.sens_typ)
adc_noise_mT = adc.noise_uv_rms * 1e-6 / abs(sensor.sens_typ)
R["noise_budget"] = dict(
    sensor_noise_mTpp=sensor.noise_mt_pp, pp_to_rms_assumed=PP_TO_RMS, sensor_noise_mT_rms=sensor.noise_mt_rms,
    sensor_noise_avg16_mT_rms=sensor.noise_mt_rms / 4,
    adc_lsb_uV=adc.lsb_v * 1e6, adc_lsb_mT=lsb_mT, adc_quant_noise_mT_rms=lsb_mT / np.sqrt(12),
    adc_noise_mT_rms=adc_noise_mT, lsb_12bit_3v3_mV=3.3 / 4096 * 1e3,
    lsb_12bit_3v3_mT=3.3 / 4096 / abs(sensor.sens_typ))
R["pixel_spread_datasheet"] = dict(
    offset_span_V=sensor.vq_max - sensor.vq_min,
    offset_span_mT_equiv=(sensor.vq_max - sensor.vq_min) / abs(sensor.sens_typ),   # sens in V/mT
    sensitivity_min_mV_per_mT=sensor.sens_min * 1e3, sensitivity_max_mV_per_mT=sensor.sens_max * 1e3,
    sensitivity_ratio_max_over_min=sensor.sens_min / sensor.sens_max)

# ---------------------------------------------------------------- 6. frame rate / timing
n_pix = arr.n ** 2
settle_s = 5 / (2 * np.pi * sensor.bandwidth_hz)    # 5 time constants of a 1st-order 20 kHz bandwidth (assumed model)
ads_conv = 1 / adc.max_sps
t_slow = n_pix * (ads_conv + settle_s)
t_fast = n_pix * (settle_s + 1e-6)                   # MCU 12-bit SAR, 1 us conversion (assumed)
scan_pts = scan.n ** 2
R["timing"] = dict(
    pixels_array=n_pix, sensor_settling_5tau_us=settle_s * 1e6,
    ads1115_conversion_ms=ads_conv * 1e3,
    array_frame_ads1115_ms=t_slow * 1e3, array_fps_ads1115=1 / t_slow,
    array_frame_ads1115_avg16_s=16 * t_slow,
    array_frame_fast_12bit_ms=t_fast * 1e3, array_fps_fast_12bit=1 / t_fast,
    raster_points_1mm=scan_pts,
    raster_readout_time_ads1115_s=scan_pts * (ads_conv + settle_s),
    note_raster="plus mechanical move and settle time per step, not modelled",
    supply_current_array_mA=n_pix * sensor.supply_current_a * 1e3)

# ---------------------------------------------------------------- 7. downward continuation (1 mm raster of the single trace)
rng3 = np.random.default_rng(SEED + 2)
h_meas, h_target = 5.0 * MM, 2.0 * MM
s_dc = chain(tr, SX, SY, h_meas, rng3, averages=16, err=scan_err)
target = tr.bz(SX, SY, h_target) * 1e3
best = None; curve = []
for reg in [1e-5, 1e-4, 1e-3, 3e-3, 1e-2, 3e-2, 1e-1]:
    d = downward_continue(s_dc["cal"], scan.pitch_m, h_meas - h_target, snr_reg=reg)
    e = rmse(d, target)
    curve.append(dict(reg=reg, rmse_mT=e))
    if best is None or e < best[0]:
        best = (e, reg, d)
maps["dc_measured_5mm"] = s_dc["cal"]; maps["dc_target_2mm"] = target; maps["dc_result"] = best[2]
maps["dc_true_5mm"] = s_dc["true"]
kk = np.linspace(0, 1.0, 200)  # cycles per mm
K = 2 * np.pi * kk * 1e3
dz = h_meas - h_target
for reg in (1e-3, 1e-2, 3e-2):
    maps[f"dc_gain_reg{reg:g}"] = np.exp(K * dz) / (1 + reg * np.exp(2 * K * dz))
maps["dc_gain_k"] = kk
R["downward_continuation"] = dict(
    source="single trace 10 A, 16 averages", measured_standoff_mm=5.0, target_standoff_mm=2.0, grid="1 mm raster scan",
    rmse_measured_vs_target_mT=rmse(s_dc["cal"], target),
    best_reg=best[1], rmse_continued_vs_target_mT=best[0],
    peak_target_mT=float(np.max(np.abs(target))), peak_measured_mT=float(np.max(np.abs(s_dc["cal"]))),
    peak_continued_mT=float(np.max(np.abs(best[2]))), reg_curve=curve)

json.dump(R, open(RES / "results.json", "w"), indent=1, default=float)
np.savez_compressed(RES / "maps.npz", ac=ac, fc=fc, sc=sc, **maps)
print("ok")
