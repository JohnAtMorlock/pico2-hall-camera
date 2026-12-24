"""Sensor + readout-chain model: Hall IC -> analog mux -> ADC -> codes.

Sensor: TI DRV5053OA (datasheet SLIS153D): S = -11 mV/mT typ (-17.5 .. -5), VQ = 1.02 V (0.9 .. 1.15),
input-referred noise 0.49 mTpp typ, bandwidth 20 kHz, saturation field 73 mT, Hall element 0.7 mm
above the bottom of the SOT-23 (DRV5053-Q1 datasheet, device markings).
ADC: TI ADS1115 16-bit, up to 860 SPS.  Mux: CD74HC4067 16:1.
All distributions of unit-to-unit spread are ASSUMED uniform within the datasheet min..max.
"""
from dataclasses import dataclass, field
import numpy as np

PP_TO_RMS = 6.6   # assumed crest factor: rms = peak-to-peak / 6.6 (Gaussian noise)


@dataclass
class Sensor:
    name: str = "DRV5053OA"
    sens_typ: float = -11.0e-3          # V/mT
    sens_min: float = -17.5e-3
    sens_max: float = -5.0e-3
    vq_typ: float = 1.02                # V
    vq_min: float = 0.9
    vq_max: float = 1.15
    noise_mt_pp: float = 0.49           # mTpp input-referred
    bandwidth_hz: float = 20e3
    bsat_mt: float = 73.0
    vout_min: float = 0.2               # output rails when |B| > BSAT
    vout_max: float = 1.8
    element_height_m: float = 0.7e-3    # above package bottom
    supply_current_a: float = 2.7e-3

    @property
    def noise_mt_rms(self):
        return self.noise_mt_pp / PP_TO_RMS


@dataclass
class ADC:
    name: str = "ADS1115"
    bits: int = 16
    fsr_v: float = 4.096                # +/-4.096 V range (PGA)
    max_sps: float = 860.0
    noise_uv_rms: float = 125.0         # input-referred, +/-4.096 V, datasheet table 6-1

    @property
    def lsb_v(self):
        return 2 * self.fsr_v / 2 ** self.bits


@dataclass
class ArrayGeom:
    n: int = 8
    pitch_m: float = 5.0e-3

    def coords(self):
        c = (np.arange(self.n) - (self.n - 1) / 2) * self.pitch_m
        return np.meshgrid(c, c)   # X, Y


@dataclass
class PixelErrors:
    """Fixed per-pixel offset (V) and sensitivity (V/mT)."""
    vq: np.ndarray
    sens: np.ndarray


def draw_pixel_errors(shape, sensor: Sensor, rng, spread=True):
    if not spread:
        return PixelErrors(np.full(shape, sensor.vq_typ), np.full(shape, sensor.sens_typ))
    vq = rng.uniform(sensor.vq_min, sensor.vq_max, shape)
    sens = rng.uniform(sensor.sens_min, sensor.sens_max, shape)
    return PixelErrors(vq, sens)


def sensor_voltage(b_t, err: PixelErrors, sensor: Sensor, rng=None, averages=1):
    """Output voltage for field b_t (tesla). Sensor noise is input-referred (in the field).
    `averages` = number of averaged conversions (white noise / sqrt(N)); sensor bandwidth assumed
    wide enough that successive conversions are independent (assumed)."""
    b_mt = np.asarray(b_t, float) * 1e3
    if rng is not None:
        b_mt = b_mt + rng.normal(0, sensor.noise_mt_rms / np.sqrt(averages), b_mt.shape)
    v = err.vq + err.sens * b_mt
    # output saturation: rails 0.2 V / 1.8 V (equivalently |B| beyond BSAT for a typical part)
    return np.clip(v, sensor.vout_min, sensor.vout_max)


def adc_codes(v, adc: ADC, rng=None):
    """Quantise voltage to 16-bit two's-complement codes (LSB = 2*FSR/2^16)."""
    if rng is not None:
        v = v + rng.normal(0, adc.noise_uv_rms * 1e-6, np.shape(v))
    code = np.round(np.asarray(v) / adc.lsb_v)
    lim = 2 ** (adc.bits - 1)
    return np.clip(code, -lim, lim - 1)


def codes_to_volts(code, adc: ADC):
    return np.asarray(code, float) * adc.lsb_v
