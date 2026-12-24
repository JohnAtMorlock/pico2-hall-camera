"""Calibration (per-pixel offset and gain), interpolation, downward continuation, and the
two-feature (two-peak) resolution test."""
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import gaussian_filter


def calibrate_two_point(code_zero, code_ref, b_ref_mt, adc_lsb_v):
    """Per-pixel offset (zero-field frame) and gain (uniform reference field b_ref_mt).
    Returns offset_code and gain_code_per_mt for each pixel."""
    off = np.asarray(code_zero, float)
    gain = (np.asarray(code_ref, float) - off) / b_ref_mt
    return off, gain


def apply_calibration(code, off, gain):
    return (np.asarray(code, float) - off) / gain


def interp_map(coords_1d, values, fine_1d, method="cubic"):
    f = RegularGridInterpolator((coords_1d, coords_1d), values, method=method, bounds_error=False, fill_value=None)
    X, Y = np.meshgrid(fine_1d, fine_1d)
    return f(np.stack([Y, X], -1))


def downward_continue(bz, dx, dz, snr_reg=1e-3, pad=4, taper=True):
    """Propagate a Bz map measured at height h down by dz (dz>0 = towards the source).
    In a source-free half-space each spatial Fourier component obeys B(k, z) ~ exp(-|k| z), so
    downward continuation multiplies by exp(+|k| dz). A Wiener-type factor
    exp(+k dz) / (1 + snr_reg * exp(+2 k dz)) limits the noise blow-up at high k."""
    ny, nx = bz.shape
    py, px = ny * pad, nx * pad
    # taper edges to zero smoothly to reduce wrap-around ringing
    work = bz.copy()
    P = np.zeros((py, px))
    oy, ox = (py - ny) // 2, (px - nx) // 2
    P[oy:oy + ny, ox:ox + nx] = work
    ky = 2 * np.pi * np.fft.fftfreq(py, dx)
    kx = 2 * np.pi * np.fft.fftfreq(px, dx)
    KX, KY = np.meshgrid(kx, ky)
    K = np.hypot(KX, KY)
    g = np.exp(K * dz)
    w = g / (1 + snr_reg * g ** 2)
    out = np.real(np.fft.ifft2(np.fft.fft2(P) * w))
    return out[oy:oy + ny, ox:ox + nx]


def fwhm_1d(x, y):
    """Full width at half maximum of a single-peaked curve (linear interpolation of crossings)."""
    y = np.asarray(y, float)
    x = np.asarray(x, float)
    half = 0.5 * (y.max() - min(0.0, y.min()))
    above = y >= half
    idx = np.where(np.diff(above.astype(int)) != 0)[0]
    if len(idx) < 2:
        return np.nan
    def cross(i):
        return x[i] + (half - y[i]) * (x[i + 1] - x[i]) / (y[i + 1] - y[i])
    return cross(idx[-1]) - cross(idx[0])


RAYLEIGH_DIP = 0.81   # saddle / smaller peak at or below this = two peaks resolved (Rayleigh-like)


def two_feature_metrics(x, prof, noise_rms=0.0, sample_pitch_m=None, smooth_sigma_m=0.5e-3):
    """Two-peak resolution test on a line profile (same units as noise_rms).

    Looks at lobes of the dominant (positive) sign: two positive peaks separated by a saddle.
    Returns dict(n_peaks, peak_sep_mm, dip_ratio, dip_depth, resolved).

    Changes vs the first version (which had false positives on weak, noisy, merged profiles):
    * only peaks whose prominence exceeds max(5 % of the peak-to-peak range, 4 x noise_rms) count,
      so noise bumps on a flat merged lobe are ignored;
    * the two MOST PROMINENT peaks are tested, not the first and last peak found (edge noise bumps
      used to be paired across the whole line, giving a deep 'saddle' and dip_ratio < 0.81);
    * the saddle must lie at least 3 x noise_rms below the smaller peak;
    * when the profile was interpolated from samples spaced <= 1.5 mm (sample_pitch_m), it is
      smoothed with a Gaussian of sigma 0.5 mm before peak finding, which removes cubic-spline
      ringing between densely spaced noisy samples. Coarser pitches are not smoothed because
      smoothing fills in the shallow saddle that a coarse grid can still show.
    noise_rms = 0 and sample_pitch_m = None reproduce the plain geometric test for noiseless
    calculated profiles.
    """
    from scipy.signal import find_peaks
    from scipy.ndimage import gaussian_filter1d
    x = np.asarray(x, float)
    p = np.asarray(prof, float)
    if sample_pitch_m is not None and sample_pitch_m <= 1.5e-3 and smooth_sigma_m > 0 and len(x) > 2:
        p = gaussian_filter1d(p, smooth_sigma_m / (x[1] - x[0]))
    noise_rms = float(noise_rms or 0.0)
    out = dict(n_peaks=0, peak_sep_mm=np.nan, dip_ratio=np.nan, dip_depth=np.nan, resolved=False)
    if np.ptp(p) == 0:
        return out
    thr = max(0.05 * np.ptp(p), 4.0 * noise_rms)
    pk, props = find_peaks(p, prominence=thr)
    keep = [(i, pr) for i, pr in zip(pk, props["prominences"]) if p[i] > 0]
    out["n_peaks"] = len(keep)
    if len(keep) < 2:
        return out
    top = sorted(keep, key=lambda t: -t[1])[:2]
    a, b = sorted(i for i, _ in top)
    sad = p[a:b + 1].min()
    small = min(p[a], p[b])
    dip = float(sad / small)
    depth = float(small - sad)
    out.update(peak_sep_mm=float(abs(x[b] - x[a]) * 1e3), dip_ratio=dip, dip_depth=depth,
               resolved=bool(dip <= RAYLEIGH_DIP and depth >= 3.0 * noise_rms))
    return out


