"""The three known sources used in the demo (design choices, see README)."""
from dataclasses import dataclass
import numpy as np
from . import fields

MM = 1e-3


@dataclass
class Magnet:
    name: str = "NdFeB N42 disc D6.35 x 3.175 mm (K&J D42)"
    br: float = 1.32            # T, Br max 13,200 G (K&J)
    diameter: float = 6.35 * MM
    length: float = 3.175 * MM

    def bz(self, x, y, h):
        """h = distance from the magnet's TOP FACE to the sensor plane."""
        return fields.cylinder_magnet_bz(x, y, np.asarray(h) + self.length / 2, self.br, self.diameter / 2, self.length)


@dataclass
class PlanarCoil:
    name: str = "10-turn flat spiral PCB coil, inner radius 2 mm, outer radius 10 mm, 1 A"
    n_turns: int = 10
    r_inner: float = 2.0 * MM
    r_outer: float = 10.0 * MM
    current: float = 1.0

    def bz(self, x, y, h):
        return fields.planar_coil_bz(x, y, h, self.current, self.n_turns, self.r_inner, self.r_outer)


@dataclass
class Trace:
    """One straight PCB trace along x (e.g. a supply trace on the outer layer)."""
    name: str = "single straight PCB trace, 2 mm wide, 60 mm long, 10 A"
    width: float = 2.0 * MM
    length: float = 60.0 * MM
    current: float = 10.0

    def bz(self, x, y, h):
        return fields.straight_trace_bz(x, y, h, self.current, self.length, self.width)


@dataclass
class TracePair:
    """Two parallel straight PCB traces along x, `separation` centre to centre, SAME current
    direction (e.g. two parallel supply traces). Used for the two-feature resolution test."""
    name: str = "two parallel PCB traces, 1 mm wide, 60 mm long, 10 A each, same direction, 8 mm apart"
    separation: float = 8.0 * MM
    width: float = 1.0 * MM
    length: float = 60.0 * MM
    current: float = 10.0

    def bz(self, x, y, h):
        d = self.separation / 2
        a = fields.straight_trace_bz(x, y, h, self.current, self.length, self.width, y0=-d)
        b = fields.straight_trace_bz(x, y, h, self.current, self.length, self.width, y0=+d)
        return a + b


@dataclass
class MagnetPair:
    """Two identical small NdFeB discs (axially magnetised, same pole up), `separation` apart."""
    name: str = "two NdFeB N42 discs D3 x 1.5 mm, 10 mm apart"
    br: float = 1.32
    diameter: float = 3.0 * MM
    length: float = 1.5 * MM
    separation: float = 10.0 * MM

    def bz(self, x, y, h):
        d = self.separation / 2
        zc = np.asarray(h) + self.length / 2
        return (fields.cylinder_magnet_bz(np.asarray(x) + d, y, zc, self.br, self.diameter / 2, self.length)
                + fields.cylinder_magnet_bz(np.asarray(x) - d, y, zc, self.br, self.diameter / 2, self.length))


def fine_grid(half_mm=19.0, step_mm=0.25):
    c = np.arange(-half_mm, half_mm + 1e-9, step_mm) * MM
    return c, np.meshgrid(c, c)
