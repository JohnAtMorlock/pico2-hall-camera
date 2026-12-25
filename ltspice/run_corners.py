#!/usr/bin/env python3
"""Run the Rev 1.5 ngspice corner suite and write sim_metrics.json + figures/fig06_ltspice_corners.png."""
import json, os, subprocess, itertools
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "..", "docs", "figures", "fig06_ltspice_corners.png")
WORK = os.path.join(HERE, "runs")
os.makedirs(WORK, exist_ok=True)
NG = os.environ.get("NGSPICE", "/workspace/pcb-magnetics/bin/ngspice")

def run(deck, params, tag):
    src = open(os.path.join(HERE, deck)).read()
    lines = src.splitlines()
    # override .param values
    out = []
    for ln in lines:
        if ln.startswith(".param"):
            for k, v in params.items():
                import re
                ln = re.sub(rf"\b{k}=\S+", f"{k}={v}", ln)
        if ln.startswith("wrdata out.dat"):
            ln = ln.replace("out.dat", f"{tag}.dat")
        out.append(ln)
    cir = os.path.join(WORK, f"{tag}.cir")
    open(cir, "w").write("\n".join(out) + "\n")
    p = subprocess.run([NG, "-b", cir], cwd=WORK, capture_output=True, text=True)
    dat = os.path.join(WORK, f"{tag}.dat")
    if not os.path.exists(dat):
        raise RuntimeError(p.stdout + p.stderr)
    return np.loadtxt(dat)

ver = subprocess.run([NG, "--version"], capture_output=True, text=True).stdout.split("\n")[1].strip("* ")
metrics = {"simulator": ver, "assumptions": {
    "DRV5053OA_R_out_ohm": "50 nominal / 100 worst case (assumed; not specified in TI SLIS153)",
    "CD74HC4067_R_on_ohm_at_3V3": "150 nominal / 300 worst case (estimate; datasheet specifies R_on only at 4.5 V and 6 V)",
    "mux_capacitance": "5 pF per selected input, 50 pF common output",
    "adjacent_off_switch": "1 GOhm off resistance, 1 pF off feedthrough (assumed)",
    "ADS1115_input": "4.9 MOhm differential || 6 MOhm common-mode = 2.697 MOhm single-ended load at PGA +/-2.048 V",
    "usb_source": "5 V behind 0.25 Ohm + 1 uH cable/connector impedance (assumed); host ramp 20 us",
}}

# ---------- (a) analog chain ----------
LSB = 4.096 / 65536  # ADS1115 +/-4.096 V range
RLOAD = 1 / (1 / 4.9e6 + 1 / 6e6)
A = {}
fig_a = []
for (rn, rout), (mn, ron), cin, ccom in itertools.product([("nom", 50), ("wc", 100)], [("nom", 150), ("wc", 300)], [5e-12], [50e-12]):
    tag = f"a_rout{rout}_ron{ron}"
    d = run("a_analog_chain.cir", {"ROUT": rout, "RON": ron}, tag)
    t, vc = d[:, 0], d[:, 1]
    tsw = 2e-6
    m = t >= tsw
    tt, vv = t[m] - tsw, vc[m]
    vfin = vv[-1]
    gain_ideal = RLOAD / (RLOAD + rout + ron)
    gain_err_ppm = (1 - vfin / 1.8) * 1e6
    err = np.abs(vv - vfin)
    def settle(th):
        idx = np.where(err > th)[0]
        return 0.0 if len(idx) == 0 else float(tt[idx[-1] + 1] if idx[-1] + 1 < len(tt) else tt[-1])
    ts_lsb = settle(LSB)
    ts_01 = settle(0.001 * (vfin - vv[0]))
    # adjacent-channel crosstalk: static error from the off channel (difference of final value vs ideal with no leakage)
    ideal_noleak = 1.8 * gain_ideal
    A[tag] = {
        "R_out_ohm": rout, "R_on_ohm": ron,
        "final_V": float(vfin), "ideal_gain": gain_ideal,
        "dc_gain_error_ppm": float(gain_err_ppm),
        "dc_gain_error_LSB_4V096": float((1.8 - vfin) / LSB),
        "settling_to_1LSB_ns": ts_lsb * 1e9,
        "settling_to_0.1pct_ns": ts_01 * 1e9,
    }
    fig_a.append((tag, tt, vv, vfin))
# adjacent-channel crosstalk: adjacent channel switches 0.2 -> 1.8 V while selected channel is read (worst-case R)
metrics["a_analog_chain"] = A

# crosstalk deck variant: selected held at 1.0 V, adjacent steps 0.2 -> 1.8 at 2 us, measure disturbance at ADC
XT = {}
def xt_deck(rout, ron, coff):
    src = open(os.path.join(HERE, "a_analog_chain.cir")).read()
    src = src.replace("VSEL sel_i 0 PULSE({VLO} {VHI} {TSW} 1n 1n 1 2)", "VSEL sel_i 0 1.0")
    src = src.replace("VADJ adj_i 0 {VLO}", "VADJ adj_i 0 PULSE({VLO} {VHI} {TSW} 1n 1n 1 2)")
    src = src.replace("VSW sc 0 PULSE(0 3.3 {TSW} 1n 1n 1 2)", "VSW sc 0 3.3")
    src = src.replace("ROUT=50 RON=150", f"ROUT={rout} RON={ron}").replace("COFF=1p", f"COFF={coff}")
    return src
fig_x = []
for rout, ron, coff in [(50, 150, 1e-12), (100, 300, 1e-12), (100, 300, 5e-12)]:
    tag = f"x_rout{rout}_ron{ron}_coff{coff*1e12:g}p"
    cir = os.path.join(WORK, tag + ".cir")
    open(cir, "w").write(xt_deck(rout, ron, coff).replace("wrdata out.dat", f"wrdata {tag}.dat"))
    subprocess.run([NG, "-b", cir], cwd=WORK, capture_output=True, text=True)
    d = np.loadtxt(os.path.join(WORK, f"{tag}.dat"))
    t, vc = d[:, 0], d[:, 1]
    base = vc[t < 2e-6][-1]
    mm = t >= 2e-6
    peak = float(np.max(np.abs(vc[mm] - base)))
    resid = float(vc[-1] - base)
    XT[tag] = {"R_out_ohm": rout, "R_on_ohm": ron, "C_off_pF": coff * 1e12,
               "peak_disturbance_uV": peak * 1e6, "peak_disturbance_LSB_4V096": peak / LSB,
               "residual_after_58us_uV": resid * 1e6}
    fig_x.append((tag, (t - 2e-6) * 1e9, (vc - base) * 1e6))
metrics["a_adjacent_channel_crosstalk"] = XT

# ---------- (b) I2C ----------
B = {}
fig_b = []
for cb in [10e-12, 50e-12]:
    tag = f"b_cbus{cb*1e12:g}p"
    d = run("b_i2c_rise.cir", {"CBUS": cb}, tag)
    t, v = d[:, 0], d[:, 1]
    vdd = 3.3
    m = t >= 1e-6
    tt, vv = t[m], v[m]
    t30 = np.interp(0.3 * vdd, vv, tt)
    t70 = np.interp(0.7 * vdd, vv, tt)
    tr = float(t70 - t30)
    tr_theory = 0.8473 * 4.7e3 * cb
    B[tag] = {"C_bus_pF": cb * 1e12, "rise_30_70_ns": tr * 1e9, "rc_theory_ns": tr_theory * 1e9,
              "spec_100kHz_max_ns": 1000, "spec_400kHz_max_ns": 300,
              "pass_100kHz": tr <= 1e-6, "pass_400kHz": tr <= 300e-9,
              "margin_400kHz_ns": (300e-9 - tr) * 1e9}
    fig_b.append((tag, (tt - 1e-6) * 1e9, vv))
metrics["b_i2c_rise_time"] = B

# ---------- (c) VBUS ----------
C = {}
fig_c = []
for cb, il in itertools.product([4.7e-6, 0.0], [0.1728, 0.2304]):
    tag = f"c_bulk{cb*1e6:g}u_load{il*1e3:.1f}mA"
    d = run("c_vbus_inrush.cir", {"CBULK": cb, "ILOAD": il}, tag)
    t, v, i = d[:, 0], d[:, 1], -d[:, 3]
    start = t >= 10e-6
    ipk = float(i[start].max())
    tpk = float(t[start][np.argmax(i[start])])
    vpk = float(v.max())
    # inrush charge into capacitors: integral of source current above steady load during startup
    steady = (t > 0.8e-3) & (t < 0.95e-3)
    vsteady = float(v[steady].mean())
    mstart = (t >= 10e-6) & (t <= 300e-6)
    q_cap = float(np.trapezoid(i[mstart], t[mstart]))
    step = (t >= 1.0e-3) & (t <= 1.3e-3)
    vstep_min = float(v[step].min())
    C[tag] = {"C_bulk_uF": cb * 1e6, "local_5V_capacitance_uF": cb * 1e6 + 2.1,
              "sensor_load_mA": il * 1e3,
              "peak_inrush_current_mA": ipk * 1e3, "t_peak_inrush_us": (tpk - 10e-6) * 1e6,
              "peak_vbus_V": vpk, "steady_vbus_V": vsteady,
              "steady_drop_from_5V_mV": (5 - vsteady) * 1e3,
              "charge_drawn_10_to_300us_uC": q_cap * 1e6,
              "load_step_plus20pct_min_vbus_V": vstep_min,
              "load_step_droop_mV": (vsteady - vstep_min) * 1e3}
    fig_c.append((tag, (t - 10e-6) * 1e6, i * 1e3, v))
metrics["c_vbus_startup"] = C
metrics["c_vbus_startup"]["usb_limit_note"] = "USB 2.0 inrush limit: capacitive load <= 10 uF; local +5V_VBUS capacitance is 4.7 + 2.1 = 6.8 uF"

json.dump(metrics, open(os.path.join(HERE, "sim_metrics.json"), "w"), indent=2)

# ---------- figure ----------
plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": 0.3, "figure.dpi": 160})
fig, ax = plt.subplots(2, 2, figsize=(11, 7.6))
a0 = ax[0, 0]
for tag, tt, vv, vfin in fig_a:
    e = (vv - vfin) * 1e6
    a0.plot(tt * 1e9, e, label=tag.replace("a_", "").replace("_", ", "))
a0.axhline(LSB * 1e6, color="k", ls=":", lw=0.8); a0.axhline(-LSB * 1e6, color="k", ls=":", lw=0.8)
a0.set_xlim(0, 400); a0.set_ylim(-3000, 3000)
a0.set_xlabel("time after channel select (ns)"); a0.set_ylabel("settling error at ADS1115 input (µV)")
a0.set_title("(a) Mux channel settling, 0.2 → 1.8 V step (±1 LSB dotted)"); a0.legend(fontsize=7)

a1 = ax[0, 1]
for tag, tt, e in fig_x:
    a1.plot(tt, e, label=tag.replace("x_", "").replace("_", ", "))
a1.set_xlim(-20, 300)
a1.set_xlabel("time after adjacent channel steps 0.2 → 1.8 V (ns)"); a1.set_ylabel("selected-channel disturbance (µV)")
a1.set_title("(a) Adjacent-channel crosstalk through off-switch C"); a1.legend(fontsize=7)

b0 = ax[1, 0]
for tag, tt, vv in fig_b:
    b0.plot(tt, vv, label=tag.replace("b_", "").replace("cbus", "C_bus ").replace("p", " pF"))
b0.axhline(0.3 * 3.3, color="k", ls=":", lw=0.8); b0.axhline(0.7 * 3.3, color="k", ls=":", lw=0.8)
b0.axvline(300, color="r", ls="--", lw=0.8, label="400 kHz limit 300 ns")
b0.set_xlim(0, 700); b0.set_xlabel("time after driver release (ns)"); b0.set_ylabel("bus voltage (V)")
b0.set_title("(b) I²C rise with 4.7 kΩ pull-ups to 3.3 V"); b0.legend(fontsize=7)

c0 = ax[1, 1]
for tag, tt, im, v in fig_c:
    c0.plot(tt, im, label=tag.replace("c_", "").replace("_", ", "))
c0.set_xlim(-5, 300); c0.set_xlabel("time after USB 5 V starts (µs)"); c0.set_ylabel("USB source current (mA)")
c0.set_title("(c) +5V_VBUS startup inrush, 64× DRV5053OA"); c0.legend(fontsize=7)
fig.suptitle("8×8 Hall camera Rev 1.4 — ngspice worst-case corner checks", fontsize=11)
fig.tight_layout()
fig.savefig(FIG)
print("wrote", FIG)
