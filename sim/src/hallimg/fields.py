"""Forward models of the perpendicular field Bz (tesla) from three known sources.

All lengths in metres, currents in amperes, B in tesla.
* straight_trace_bz : finite straight PCB trace / wire, Biot-Savart closed form (uniform current
  across the trace width by averaging n_w filaments).
* loop_bz           : circular filament loop, elliptic-integral closed form.
* planar_coil_bz    : N concentric circular turns (a flat spiral approximated by concentric rings).
* cylinder_magnet_bz: axially magnetised cylinder = stack of current-sheet loops (K = Br/mu0).
"""
import numpy as np
from scipy.special import ellipk, ellipe

MU0 = 4e-7 * np.pi


def straight_trace_bz(x, y, z, current, length, width=0.0, n_w=21, y0=0.0):
    """Bz at (x, y, z) from a trace along x, centred at x=0, y=y0, lying in z=0.

    Biot-Savart for a finite straight wire: the field is azimuthal about the wire,
        B_phi = mu0 I / (4 pi rho) * (cos a1 + cos a2),
    and its z component is B_phi * (y - y_wire)/rho, which gives
        Bz = mu0 I (y-yw) / (4 pi rho^2) * [(x + L/2)/r_left - (x - L/2)/r_right].
    width > 0 spreads the current uniformly across the trace width (n_w filaments).
    """
    x, y, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(z, float))
    offs = np.array([0.0]) if width <= 0 else (np.arange(n_w) + 0.5) / n_w * width - width / 2
    out = np.zeros(x.shape)
    for o in offs:
        yw = y - y0 - o
        rho2 = yw ** 2 + z ** 2
        rho2 = np.where(rho2 == 0, np.nan, rho2)
        xl = x + length / 2
        xr = x - length / 2
        term = xl / np.sqrt(xl ** 2 + rho2) - xr / np.sqrt(xr ** 2 + rho2)
        out += MU0 * current / (4 * np.pi) * yw / rho2 * term
    return np.nan_to_num(out / len(offs))


def loop_bz(x, y, z, current, radius, cx=0.0, cy=0.0):
    """Bz of a circular filament loop of given radius in the plane z=0, centred (cx, cy)."""
    x, y, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(z, float))
    rho = np.hypot(x - cx, y - cy)
    a = radius
    alpha2 = a ** 2 + rho ** 2 + z ** 2 - 2 * a * rho
    beta2 = a ** 2 + rho ** 2 + z ** 2 + 2 * a * rho
    k2 = 1 - alpha2 / beta2
    C = MU0 * current / np.pi
    with np.errstate(divide="ignore", invalid="ignore"):
        bz = C / (2 * alpha2 * np.sqrt(beta2)) * ((a ** 2 - rho ** 2 - z ** 2) * ellipe(k2) + alpha2 * ellipk(k2))
    return bz


def planar_coil_bz(x, y, z, current, n_turns, r_inner, r_outer):
    radii = np.linspace(r_inner, r_outer, n_turns) if n_turns > 1 else np.array([(r_inner + r_outer) / 2])
    out = 0.0
    for r in radii:
        out = out + loop_bz(x, y, z, current, r)
    return out


def cylinder_magnet_bz(x, y, z, br, radius, length, n_slices=400, z_center=0.0):
    """Axially magnetised cylinder: equivalent azimuthal surface current K = Br/mu0 (A/m).
    Integrated with the midpoint rule over n_slices loops along the length."""
    zs = z_center + (np.arange(n_slices) + 0.5) / n_slices * length - length / 2
    dI = br / MU0 * length / n_slices
    out = 0.0
    z = np.asarray(z, float)
    for zz in zs:
        out = out + loop_bz(x, y, z - zz, dI, radius)
    return out


def cylinder_magnet_axis_bz(z, br, radius, length, z_center=0.0):
    """Analytic on-axis field of an axially magnetised cylinder (z measured from its centre)."""
    z = np.asarray(z, float) - z_center
    zp = z + length / 2
    zm = z - length / 2
    return br / 2 * (zp / np.sqrt(zp ** 2 + radius ** 2) - zm / np.sqrt(zm ** 2 + radius ** 2))
