"""Tests for the Hall-array demo. Run: python -m pytest tests -q"""
import sys, json
from pathlib import Path
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from hallimg import fields
from hallimg.sources import Magnet, PlanarCoil, Trace, TracePair, MagnetPair, MM
from hallimg.readout import Sensor, ADC, PixelErrors, sensor_voltage, adc_codes, codes_to_volts
from hallimg.imaging import calibrate_two_point, apply_calibration, downward_continue, fwhm_1d

MU0 = 4e-7 * np.pi


def test_finite_wire_matches_infinite_wire_limit():
    # long wire: B_perp = mu0 I / (2 pi rho); Bz = B_perp * y / rho
    I, y, z = 10.0, 3e-3, 4e-3
    rho2 = y * y + z * z
    expect = MU0 * I / (2 * np.pi * rho2) * y
    got = fields.straight_trace_bz(0.0, y, z, I, 20.0)   # 20 m long
    assert got == pytest.approx(expect, rel=1e-5)


def test_trace_bz_is_zero_directly_above_and_antisymmetric():
    assert fields.straight_trace_bz(0.0, 0.0, 2e-3, 10.0, 0.06) == pytest.approx(0.0, abs=1e-15)
    a = fields.straight_trace_bz(0.0, 2e-3, 2e-3, 10.0, 0.06)
    b = fields.straight_trace_bz(0.0, -2e-3, 2e-3, 10.0, 0.06)
    assert a == pytest.approx(-b)
    # peak of |Bz| beside a long wire is at lateral offset = height: mu0 I / (4 pi h)
    h = 2e-3
    assert fields.straight_trace_bz(0.0, h, h, 10.0, 20.0) == pytest.approx(MU0 * 10 / (4 * np.pi * h), rel=1e-5)


def test_trace_width_average_close_to_filament_when_far():
    fil = fields.straight_trace_bz(0.0, 3e-3, 10e-3, 10.0, 0.06)
    wide = fields.straight_trace_bz(0.0, 3e-3, 10e-3, 10.0, 0.06, width=2e-3)
    # finite width: lateral offsets up to +-1 mm change rho; expect agreement within 1.5 % at 10 mm height
    assert wide == pytest.approx(fil, rel=1.5e-2)


def test_loop_centre_field():
    a, I = 5e-3, 1.0
    assert fields.loop_bz(0.0, 0.0, 0.0, I, a) == pytest.approx(MU0 * I / (2 * a), rel=1e-9)
    z = 3e-3
    assert fields.loop_bz(0.0, 0.0, z, I, a) == pytest.approx(MU0 * I * a * a / (2 * (a * a + z * z) ** 1.5), rel=1e-9)


def test_magnet_surface_field_matches_kj_d42():
    # K&J Magnetics D42 (N42, 1/4 x 1/8 in = 6.35 x 3.175 mm): surface field 4667 G = 466.7 mT
    m = Magnet()
    b = float(fields.cylinder_magnet_axis_bz(m.length / 2, m.br, m.diameter / 2, m.length)) * 1e3
    assert b == pytest.approx(466.7, rel=2e-3)


def test_current_sheet_model_matches_analytic_on_axis():
    m = Magnet()
    for z in (m.length / 2, 5e-3, 10e-3, 20e-3):
        num = float(fields.cylinder_magnet_bz(0.0, 0.0, z, m.br, m.diameter / 2, m.length))
        ana = float(fields.cylinder_magnet_axis_bz(z, m.br, m.diameter / 2, m.length))
        assert num == pytest.approx(ana, rel=1e-5)


def test_magnet_far_field_is_dipole():
    m = Magnet()
    z = 0.2
    moment = m.br / MU0 * np.pi * (m.diameter / 2) ** 2 * m.length
    dip = MU0 / (4 * np.pi) * 2 * moment / z ** 3
    num = float(fields.cylinder_magnet_bz(0.0, 0.0, z, m.br, m.diameter / 2, m.length))
    assert num == pytest.approx(dip, rel=2e-3)


def test_sensor_output_and_clipping():
    s = Sensor()
    e = PixelErrors(np.array([1.02]), np.array([-11e-3]))
    assert sensor_voltage(np.array([0.010]), e, s)[0] == pytest.approx(1.02 - 0.110)
    assert sensor_voltage(np.array([0.5]), e, s)[0] == pytest.approx(0.2)     # +500 mT -> low rail
    assert sensor_voltage(np.array([-0.5]), e, s)[0] == pytest.approx(1.8)    # high rail


def test_adc_lsb_and_quantisation():
    adc = ADC()
    assert adc.lsb_v == pytest.approx(125e-6)
    v = np.array([1.0, 0.2, 1.8])
    back = codes_to_volts(adc_codes(v, adc), adc)
    assert np.all(np.abs(back - v) <= adc.lsb_v / 2 + 1e-12)
    lsb_mT = adc.lsb_v / 11e-3 * 1e3
    assert 11.3 < lsb_mT < 11.4      # uT


def test_two_point_calibration_recovers_field_despite_spread():
    s, adc = Sensor(), ADC()
    rng = np.random.default_rng(1)
    e = PixelErrors(rng.uniform(0.9, 1.15, 64), rng.uniform(-17.5e-3, -5e-3, 64))
    b = rng.uniform(-20, 20, 64)            # mT, within linear range
    def meas(bm):
        return codes_to_volts(adc_codes(sensor_voltage(bm * 1e-3, e, s), adc), adc)
    z = np.mean([meas(np.zeros(64)) for _ in range(64)], 0)
    r = np.mean([meas(np.full(64, 10.0)) for _ in range(64)], 0)
    cal = apply_calibration(meas(b), *calibrate_two_point(z, r, 10.0, adc.lsb_v))
    assert np.sqrt(np.mean((cal - b) ** 2)) < 0.02      # mT, well below the sensor noise (0.074 mT rms)


def test_downward_continuation_of_a_pure_spatial_harmonic():
    # Bz = cos(kx) exp(-k z): continuing down by dz multiplies by exp(k dz)
    n, L = 256, 0.064
    x = (np.arange(n) - n / 2) * L / n
    lam = 0.008
    k = 2 * np.pi / lam
    dz = 0.001
    upper = np.tile(np.cos(k * x), (n, 1)) * np.exp(-k * 0.005)
    lower_true = upper * np.exp(k * dz)
    out = downward_continue(upper, L / n, dz, snr_reg=0.0, pad=1)
    c = slice(n // 4, 3 * n // 4)
    assert np.max(np.abs(out[c, c] - lower_true[c, c])) < 0.02 * np.max(np.abs(lower_true))


def test_fwhm_of_gaussian():
    x = np.linspace(-20, 20, 4001)
    sigma = 2.0
    y = np.exp(-x ** 2 / (2 * sigma ** 2))
    assert fwhm_1d(x, y) == pytest.approx(2 * np.sqrt(2 * np.log(2)) * sigma, rel=1e-3)


def test_results_exist_and_are_consistent():
    R = json.load(open(ROOT / "results" / "results.json"))
    src = R["sources"]
    assert set(src) == {"magnet", "coil", "trace"}
    for k, v in src.items():
        assert v["array_cal_rmse_mT"] < v["array_raw_rmse_mT"] / 20     # calibration removes the fixed pattern
    assert R["magnet_saturation"]["surface_field_centre_mT"] == pytest.approx(466.7, rel=2e-3)
    assert 12 < R["timing"]["array_fps_ads1115"] < 14
