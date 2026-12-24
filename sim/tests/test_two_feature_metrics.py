"""Targeted tests for hallimg.imaging.two_feature_metrics: noisy, weak profiles must not be
reported as 'two resolved features' because of noise bumps or cubic-spline ripple.
Run: python -m pytest tests -q"""
import sys
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from hallimg.imaging import two_feature_metrics, RAYLEIGH_DIP
from hallimg.sources import MagnetPair, TracePair, MM

XL = np.linspace(-17.5, 17.5, 701) * MM          # fine line used by run_all.py
NOISE_1AVG = 0.49 / 6.6                          # DRV5053OA typical noise, mT rms (as modelled)


def old_metric(prof):
    """The first version used by run_all.py before the fix: 5 % prominence, first and last peak."""
    from scipy.signal import find_peaks
    p = np.asarray(prof, float)
    pk, _ = find_peaks(p, prominence=0.05 * np.ptp(p))
    pk = [i for i in pk if p[i] > 0]
    if len(pk) < 2:
        return False
    a, b = pk[0], pk[-1]
    return bool(p[a:b + 1].min() / min(p[a], p[b]) <= RAYLEIGH_DIP)


def gauss(x_mm, c, s):
    return np.exp(-((x_mm - c) ** 2) / (2 * s ** 2))


def test_noiseless_clear_pair_is_resolved_and_merged_pair_is_not():
    x = XL * 1e3
    clear = gauss(x, -5, 1.5) + gauss(x, 5, 1.5)
    m = two_feature_metrics(XL, clear)
    assert m["resolved"] and m["n_peaks"] == 2
    assert m["peak_sep_mm"] == pytest_approx(10.0, 0.2)
    merged = gauss(x, -2, 4.0) + gauss(x, 2, 4.0)       # one broad lobe
    assert not two_feature_metrics(XL, merged)["resolved"]


def pytest_approx(v, tol):
    import pytest
    return pytest.approx(v, abs=tol)


def test_weak_noisy_merged_magnet_pair_is_not_a_false_positive():
    """Weak magnet pair (Br/3), 1 mm raster, far stand-off: the true field has merged into one lobe.
    Noise bumps on the cubic-spline interpolation fooled the old metric."""
    mp = MagnetPair(separation=10 * MM, br=1.32 / 3)
    xs = (np.arange(36) - 17.5) * 1.0 * MM
    old_hits = new_hits = 0
    for h_mm in (10, 12):
        true_prof = mp.bz(XL, 0.0, h_mm * MM) * 1e3
        assert not two_feature_metrics(XL, true_prof)["resolved"]
        for seed in range(24):
            rng = np.random.default_rng(1000 + seed)
            pr = mp.bz(xs, 0.0, h_mm * MM) * 1e3 + rng.normal(0, NOISE_1AVG, xs.shape)
            f = CubicSpline(xs, pr)(XL)
            old_hits += old_metric(f)
            new_hits += two_feature_metrics(XL, f, noise_rms=NOISE_1AVG, sample_pitch_m=1.0 * MM)["resolved"]
    assert old_hits > 0, "test case no longer reproduces the old false positives"
    assert new_hits == 0


def test_noisy_merged_trace_pair_is_not_a_false_positive():
    """Two traces 8 mm apart, 16 averages, 1 mm raster: inner positive lobes merge beyond ~3-4 mm."""
    tp = TracePair(separation=8 * MM)
    xs = (np.arange(36) - 17.5) * 1.0 * MM
    noise = NOISE_1AVG / 4
    new_hits = 0
    for h_mm in (6, 8, 10, 12):
        true_prof = tp.bz(0.0, XL, h_mm * MM) * 1e3
        assert not two_feature_metrics(XL, true_prof)["resolved"]
        for seed in range(24):
            rng = np.random.default_rng(2000 + seed)
            pr = tp.bz(0.0, xs, h_mm * MM) * 1e3 + rng.normal(0, noise, xs.shape)
            f = CubicSpline(xs, pr)(XL)
            new_hits += two_feature_metrics(XL, f, noise_rms=noise, sample_pitch_m=1.0 * MM)["resolved"]
    assert new_hits == 0


def test_close_pairs_still_resolved_with_noise():
    """The fix must not throw away real separations: close stand-off pairs stay resolved."""
    mp = MagnetPair(separation=10 * MM)
    tp = TracePair(separation=8 * MM)
    xs = (np.arange(36) - 17.5) * 1.0 * MM
    ok_m = ok_t = 0
    for seed in range(24):
        rng = np.random.default_rng(3000 + seed)
        f = CubicSpline(xs, mp.bz(xs, 0.0, 3 * MM) * 1e3 + rng.normal(0, NOISE_1AVG, xs.shape))(XL)
        ok_m += two_feature_metrics(XL, f, noise_rms=NOISE_1AVG, sample_pitch_m=1.0 * MM)["resolved"]
        f = CubicSpline(xs, tp.bz(0.0, xs, 1.5 * MM) * 1e3 + rng.normal(0, NOISE_1AVG / 4, xs.shape))(XL)
        ok_t += two_feature_metrics(XL, f, noise_rms=NOISE_1AVG / 4, sample_pitch_m=1.0 * MM)["resolved"]
    assert ok_m >= 22 and ok_t >= 22
