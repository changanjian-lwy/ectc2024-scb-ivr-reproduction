"""Co-simulation bridge: the Verilog controller (rtl/, run by Icarus Verilog through cocotb) closes the loop around
the P24 plant (plant.py, selected by cfg "plant_impl": "kernel2" (default, C step loop), "kernel", "fast" or
"reference"; all bit-identical).
Run through run.py. Configuration: the JSON file named by COSIM_CFG; optional overrides from run.py: COSIM_OUT
(output path), COSIM_T_END_US (stop time), COSIM_PROVENANCE (JSON added to the output). An output path ending in
".gz" is written gzip-compressed. Derived from A94's bridge (see CHANGELOG.md); since C1 one module's
state and window steps are a ModuleSim and the controller's signals go through Ctl.

Time base. Each 4 ns clock cycle n covers the plant window [n*T_clk, (n+1)*T_clk), LSB = T_clk / 2^fb:
1. after the rising edge the bridge reads the controller's gate-edge requests of window n and schedules each at
   t_cmd + t_drv (+ the optional driver model), t_cmd = (window + fine) * LSB;
2. at the falling edge, with HDL time paused, it integrates the plant through the window, applying the edges at
   their times (A73's diode_check; Euler restart after every topology change);
3. it samples the comparators at the window end (current <= target + trim, low/high V_DS <= 0, valley) and writes
   them back; measurements taken at plant edges return as one-cycle pulses in the next window.

Plant (cfg): the circuit of the run named by "init_run" (A79 r1: P24, resistive load), from the all-zero state, phase
1 HIGH and phases 2..N LOW, input ramp over t_ramp, load connection at t_load and handover request at t_hand (cfg
"t_load_us" / "t_hand_us" override them, A103, and "t_ramp_us" the ramp, A115; "ton_s_ns", A184: mode S's Ton, while
"ton_ns" keeps the loop's reset value, scb_vff's seed and the 0.5x / 2x clamps - absent = ton_ns, bit for bit;
"ton_min_ns", A208: the loop's lower Ton limit (cfg_ton_min) as its own value - absent = 0.5 ton_ns, bit for bit;
"ton_lat", A215: clocks the Ton arithmetic gets before the phases' registers load (cfg_ton_lat) - absent = 0, bit for bit;
"skip" {"hi_mv", "lo_mv", "res_ofs_a"}, A216: rounds are skipped at the lower Ton limit while Vo is above vref + hi (lo once skipping);
a paused module's ticks add records to "sections" (key "tick") and sample the ADC; A217: res_ofs_a raises phase 1's
front-end threshold during a resume's low-side interval by that much (the latency of its edges times the current's
slope); A220: zcd_a ends the pause's last low-side intervals at zero current - phase 1's front end and phases 2..N's
own (A133's latches) at the threshold zcd_a (the latency times the slope, so the edge lands at 0 A), needs "async" -
absent = no skipping, bit for bit; "hand_vo_v",
A186: the handover is also requested once a phase-1 Vo sample (the ADC's instant) reaches it, for every module at once;
absent = t_hand only; "hand_lead_us", A230: the sample plus this lead times Vo's slope since the previous sample,
a comparator behind a lead network; absent = the sample alone); "nonlinear_coss" (datasheet Coss(V),
A86) and "rev_drop" (Fig. 8 reverse conduction Vf + R per device, A87; reverse energy and time recorded per section).

Controller-side analog functions modelled here:
- phase 1's asynchronous front end ("async"): while arm1 is high, a latch fires at the plant step where
  i1 <= target + trim; it turns SL1 off at t + t_async + t_drv and SH1 on dt_pred later, and a TDC reports
  t + t_async (a_valid, a_tlo);
- the predictive-valley measurement at each predictive turn-on (and at restart turn-ons with "learn_at_restart"):
  early / flat / valley time after the actual low-side turn-off (m_valid, m_early, m_flat, m_tv) and the error of
  the actual edge against the valley (m_err); with "early_hold_a" (A236) also m_pos, the current at that low-side
  turn-off above this value (a comparator sampled there; the RTL then holds dt_pred on an early report with it);
  "late_hold_a" (A242, RTL cfg_late_hold) sets the same comparator and holds dt_pred on a late report with m_pos
  (with both keys set they must be equal); "hold_wait" (A244, RTL cfg_hold_wait, 0-255, absent = 0) lets both holds
  act only from that many phase-1 turn-ons after mode P's entry; m_rev (A245) is V_DS <= 0 at the turn-on command,
  and "rev_n" (RTL cfg_rev_n, 0-255, absent = 0) lowers the dt_pred of phases 2..N one step per m_rev report from
  that many in a row; "hold_floor_ns" (A246, RTL cfg_hold_floor / cfg_floor_band; absent = off): on phases 2..N a
  report with m_pos that leaves dt_pred (held by A236 / A242, or flat) raises it to the other phases' smallest dt_pred
  minus this band; "dt_fix_ns" (A249, RTL cfg_dt_fix; absent = off): phases 2..N start at these N - 1 delays (ns, in
  place of dt_init_ns) and no report changes them; "dt_hold_periods" (A251, RTL cfg_dt_hold_n, 0-65535, absent = 0):
  from that many phase-1 turn-ons in mode P on, phases 2..N keep the dt_pred they have learnt;
- the rail comparators (A245, cfg "bal" {"band_v", "step_q4", "max_ns"}; absent = off): at each low-side turn-off, the
  phase's rail (the voltage across its switch pair) above Vin / 4 + band_v or below Vin / 4 - band_v (b_valid, b_hi,
  b_lo); RTL cfg_bal trims phases 2..N's Ton by step_q4 / 16 LSB per report, up to +-max_ns (record "bal_final_ns");
  "dt_fall_ns" (A241, RTL cfg_dt_fall; absent or 0 = no limit) caps how far one report lowers dt_pred;
- the zero-crossing TDC of the timed low side ("low_pred", mode P): at each low-side turn-on, early or the crossing
  time after the actual high-side turn-off (ml_valid, ml_early, ml_tv) and the edge's error against the crossing
  (ml_err);
- the residual-current sign at current-decided turn-offs (trim) and a 12-bit ADC sample of Vo at each phase-1
  turn-on (voltage loop);
- the floor (cfg "lo_floor" 1, A118): once phase 1's turn-off is timed, its front end stays armed at i_target + trim
  - "lo_floor_a" (default 2 A); if the current reaches it before the timed edge it makes the turn-off as above,
  reports no residual (the trim holds), and the crossing measurement of i_target is taken first;
- the slave floor (cfg "slave_floor" 1, C06, multi-module): a slave's slotted phase 1 has the same front end armed in
  LOW (mode P) at i_target + trim - "lo_floor_a"; if the current reaches it before the slot it makes the turn-off.
- a late floor report (cfg "floor_late" 1, A141): a floor that fires in the window before the clocked turn-off
  reports after that turn-off was committed; the RTL then takes the floor's earlier turn-on as t_on instead of
  ignoring the report, so Ton counts from the turn-on the plant saw; t_lo (the slaves' ext_ref) keeps the clocked
  edge (scb_phase).
- the phase floors (cfg "ph_floor" 1, A133): phases 2..N each get that front end (arm_n, fa_valid / fa_tlo), armed in
  LOW in mode P at the same threshold (phase 1's trim: the same slope -Vo / L and delays); the plant's extra latches.
- the depth loop (cfg "dep" {von_set_v, wsh, smax, dmin, dmax, ehold}, A132): at phase 1's predictive turn-on a
  V_DS comparator reports V_DS > von_set_v (v_valid, v_high); scb_dep's code moves every use of the target:
  i_target - dep x trim_lsb_a ("dep_log" records its changes);
- the sink mode (cfg "sink" {hi_mv, lo_mv, i_a}, A238): while scb_ctrl's sink is set (a sample above vref + hi_mv at
  the lower Ton limit, until one at or below vref + lo_mv) every use of the target is i_a instead of i_target
  ("sink_log" records (t, sink) at each change);

Driver model ("driver", optional): low-side edges m later than high-side ones, plus independent Gaussian jitter of
sigma per edge (seeded), on every edge or, with "jitter_edges" "high" / "low", on that side's edges only; a turn-on
applied while the same phase's complement conducts is counted, and with "stop_on_overlap" the run ends there.
"hs_on_lead_ns" (A164, < t_drv): predictive high-side turn-ons (t_lo + dt_pred) reach the plant that much earlier, as
if dt_pred could go below zero by the lead, so the valley learning can put a gate-delayed turn-on before the low
side's turn-off command. "lead_mode" "on" (A164, default): only the turn-on moves, so the pulse is wider by the lead
(a faster turn-on path in the driver); "pulse" (A165): that pulse's turn-off and the low side's turn-on after it move
too, as a controller with a signed dt_pred would time them (t_on = t_lo + dt_pred - lead, the rest from t_on).
"lead_ramp_us" (A167): the lead grows linearly from 0 over that time after mode P starts (no on-time step at the
handover). With gate-driven high sides a turn-on commanded against a conducting low side is counted
("overlaps_cmd") but is a shoot-through ("overlaps", stop) only when its channel starts while the low side conducts.
cfg gate "interlock" 1 / "gate" (A170) holds such a turn-on's gate in the driver until the complement stops
conducting, then starts it "t_il_ns" later; "threshold" (A171) lets the gate charge and holds it at the activation
level instead (gate.py); the controller is unchanged.

RTL configuration from cfg: timing (ton, t0, tdead, restarts, dt_init/step/max), trim, fine, voltage loop (ki; kp
from A104), async, low_pred (dtl_init/step/max), blank, the error-based correctors (err_low, err_high, el_tgt_ps,
eh_tgt_ps, err_shift), the slot rules (slot_follow, slot_guard, slot_avg; slot_lo, C02: the following slots from phase
1's low-side turn-off; slot_trim and st_smax, A109: the slots' valley trim, the residual-current sign then reported at
every low-side turn-off) and the timed phase-1 turn-off (lo_pred,
lo_learn, lo_tgt_ps, lo_adm, lo_smax, lo_ff, lo_kff; the bridge then measures phase 1's crossing of i_target and
reports it at the turn-off); keys absent from cfg take the values that reproduce the earlier experiments.

Output (cfg "out"): sections at every phase-1 turn-on (state, Vo, Ton, flying-capacitor voltages, reverse energy),
the last 1000 turn-ons, low-side turn-offs and turn-ons, the controller's final registers, peak V_DS and current,
plant steps and wall time, driver/overlap status (cfg "records_last", default 1000, sets the record lengths).
Load step (cfg "load_step" {"t_us", "i_a"}, A100): i_a drawn from the output from t_us on, on top of the load;
"load_step2" (A216) the same, added to the first (a release and a later re-application in one run).
"t_load_off_us" (A237): the resistive load (r_load) disconnects at that time, so the load steps alone remain: a
release to a constant-current load (a true no load with no step), without r_load's 1 / r_load A/V.
Periodic load (cfg "load_pulse" {"t_us", "t_stop_us", "i_lo_a", "i_hi_a", "f_khz", "duty", "slew_a_us"}, A240): from
t_us a trapezoid current on top of the load, starting at i_hi_a: i_hi_a for duty of each period, down to i_lo_a and
back up at slew_a_us (A/us); i_hi_a again from t_stop_us on. With t_load_off_us = t_us it is the whole load.
Output short (cfg "short" {"t_us", "r_mohm", "t_end_us"}, A259; absent = none): from the first window at or after
t_us until t_end_us (absent = to the end) a resistance r_mohm sits across the output, in parallel with r_load (the
plant's systems are rebuilt at each change). Unlike a load step, its current falls with Vo, so it stays physical after
a shutdown. Record "short_log" (t_s, r_ohm of the whole resistive load).
Cycle-by-cycle peak current limit (cfg "ocp" {"i_a", "t_ns" 0}, A253; absent = off): a comparator in the driver's
path, outside the controller. While a high side is on, the first window end that finds its phase current >= i_a
schedules that high side's turn-off at the crossing (linear between the window ends, ocp_cross) + t_ns + t_drv. If the
on-time ended first it is dropped before the plant steps to its time, so a run in which the limit never acts is the
same bit for bit. Otherwise the controller's own turn-off of that pulse is skipped. Record "ocp_fires" (t_s, phase,
i_a at each limited turn-off). With "n_susp" n (A256; 0 = never): each phase keeps an up/down count of its pulses, +1
for a limited one and -1 for a clean one (floor 0). When a count reaches n, the limit stops cutting pulses on every
phase and hands the overload to the loop: a per-phase limit that keeps setting the on-time unbalances the series
capacitors (A254). While it is suspended, a pulse the limit would have cut still counts +1; it acts again when every
count is back at 0. With "n_cap" m (A258; absent = no cap) a count stops at m, so the limit acts again m clean pulses
after an overload ends, however long it lasted; it needs 0 < n_susp <= m, or the limit could never suspend. Record
"ocp_susp" (t_s, phase, on).
Fault trip (cfg "fault", A259; absent = none): a shutdown in the driver's path, beside "ocp". Each detector is
optional and any of them trips:
- "i_a" with "n" (needs "ocp"): a second level beside the limit that never suspends. A pulse whose phase current
  reaches i_a at a window end while its high side is on is cut like the limit's (crossing + t_ns + t_drv) and counts
  +1 on its phase at the turn-off, a clean pulse -1 (floor 0); n trips (TI TPS546D24A's high-side short circuit:
  pulse-by-pulse limiting for 3 cycles, then both FETs off; its up/down count, default 3).
- "uv_v" with "uv_ns" and "uv_mask_us": Vo below uv_v at every window end for uv_ns trips; it acts from uv_mask_us
  after mode P (TPS546D24A's UV is not active during the soft start).
- "iavg_a" with "avg_us": the sum of the phase currents, averaged over the last avg_us of window ends, above iavg_a
  trips (Renesas ISL68222's total-current fault with a response delay).
At a trip the driver blocks every command scheduled t_drv or later after it and turns every switch off at t_drv
(latched off; no restart). Record "fault" {t_s, cause, phase, value, t_off_s, vds_max_after_v, i_max_after_a} and
"fault_trace" (every 50 ns for 5 us after the trip, then every 1 us: t_s, vo, i, vcs, vds_max).
Zero-voltage valley (cfg "valley_zero" 1, A111; also inside "aux" for A101's branch): the high side's measured
valley stops at its first V_DS <= 0, so the predictive turn-on is corrected toward the node's arrival at the rail
instead of reporting a flat valley; it changes nothing while V_DS stays above zero.
Line step (cfg "line_step" {"t_us", "dv", "slew_us" 0}, A106): the input changes by dv from t_us, linearly over slew_us.
Circuit values (cfg "circuit" {name: value in SI units}, A107): any of CIRCUIT_KEYS (vin, L, R, c_high, c_low, cs, co,
r_load, i_load, g_on, coss_scale, r_core) replaces the init run's value; other names are refused. r_core (A221): ohm
across each phase's inductor, the core's loss and the damping of an idle phase's ring (circuit.py).
Auxiliary commutation branches (cfg "aux" {"lr_nh", "alpha", "rds_on_mohm" 1.3, "r_lr_mohm" 0.2, "cm_uf" 1.0,
"vm0_v" 0.0 (or one per branch), "phases" 1..N, "valley_zero" 0, "t_en_us" 0}, A101, A102): per phase Lr and a
bidirectional switch (2 dies of alpha x EPC2067 in series, 2 RDS(on) / alpha) from Cm (precharged to vm0_v) to x_k,
switched with the low side complemented and opening at zero current; with t_en_us > 0 the branches stay open until
the first window at or after t_en_us and each starts at its next low-side turn-off; with "valley_zero" 1 the high
side's valley measurement stops at its first V_DS <= 0 (in A101 this made the turn-off currents of phases 2-4
unstable; the plain valley measurement is stable). Sections add Cm's voltages and each branch's int i^2 dt and
extremes since the last section. Every run records the phase current (and
the branch current, 0 without one) at each high-side turn-off ("highoffs_last").
Commutation-loop inductance (cfg "loop" {"l_ph", "rp_ohm" 0, "phases" 1..N}, A144): l_ph pH in series with each listed
high-side switch (upstream of its drain) with rp_ohm across it (0: undamped); the switch's V_DS is its own (drain node
behind the inductance). Adds "loop_params" and each turn-off's loop current ("i_loop_a" in highoffs_last).
Late-fire log (cfg "late_log" 1, A162): every section adds "late", the N phases' cumulative late-fire counters (off:
unchanged).
Windowed V_DS peaks (cfg "vds_win" 1, A144): every section adds "vds_win_v", the 2N switches' peak V_DS since the
previous section; "vds_max_v" stays the whole run's peak.
Replay snapshots (cfg "snap_us" [t0, t1] or a list of such windows, A205): at every phase-1 high-side turn-off
command inside a window the
record's "snaps" gets the full plant state (y, input, commanded / physical gates, reverse-conduction flags, each
gate-driven switch's gate voltage); with "debug_edges_us" (every applied edge) that is what an open-loop replay of
the gate commands in another simulator needs. Read-only: the run is bit-identical with and without it. The record
also gets "gate_holds_last" (each interlock hold: t_hold_s, switch, t_release_s) and "snap_circuit".
Finite switching edges (cfg "edge" {"didt_a_ns", "didt_on_a_ns" = didt_a_ns}, A145): a turn-off's channel current falls
at didt_a_ns, a hard turn-on's (V_DS > 0) rises at didt_on_a_ns until V_DS <= 0 (plant.py). Sections add
"edge_energy_j" (each switch's channel int V_DS i dt during its edges since the previous section); the record adds
"edge_params" and "edge_stats" (ramps per switch, Python edge steps, hard turn-on extremes, the whole run's energies).
Gate-driven edges (cfg "gate" {"dev" "EPC2067", "r_on", "r_off" (ohm per device, external + driver), "v_on" 5, "l_cs_ph" 0,
"temp" 25, "dk2" 0, "cg_scale" 1, "v_hand" 0.2, "switches" "high" | "all" | [indices], "meas" "act" | "cmd"}, A163):
the listed switches' edges follow the gate model (gate.py; the vendor library is read at run time). With "meas" "act"
(default) a hard high-side turn-on's valley measurement is taken when its channel starts to conduct (the physical
edge a switch-node detector sees) instead of at the gate command; "cmd" keeps the command. Edge energies go to
"edge_energy_j" as with "edge"; the record adds "gate_params", "gate_stats" and "gate_offs_last" (each physical high-side
turn-off: t_s, phase, i_act_a = the phase current when the channel takes over, i_max_a = its maximum in the edge;
a turn-off commanded while its turn-on edge is still active, with V_DS above v_hand at the conducting current as in
a short without a trip, is not logged: ipk_a holds the run's largest phase current);
turn-ons add "t_act_s" / "vds_act_v" when deferred.
Zero-voltage turn-ons and switch resistances (A206, plant V6; each absent = as before): cfg gate "zvs_edge" 1 makes a
turn-on at V_DS <= 0 an edge (the device's third-quadrant channel while its gate charges; "gate_stats" adds zvs_edges,
zvs_waits, e_zvs_j and active_zvs_s per switch), gate "miller" 1 lets an off gate follow its drain's movement, gate
"r_on_ls" gives the low sides their own turn-on resistance (ohm per device), and "r_sw_mohm" [high side, low side]
makes a conducting switch position that resistance instead of g_on (set circuit "R" to what is left in series with
the inductor); the record adds "r_sw_ohm".
"""
from collections import deque
import gzip
import heapq
from concurrent.futures import ThreadPoolExecutor
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, ReadOnly, RisingEdge

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))                              # src/, for the package
from scb_ivr.cosim.circuit import PROJECT, fit_fig8  # noqa: E402
from scb_ivr.cosim.circuit import CircuitParams as Params  # noqa: E402
from scb_ivr.cosim.plant import FastPlant, KernelPlant, KernelPlant2, Monitors, ReferencePlant, join_nodes  # noqa: E402
CIRCUIT_KEYS = ("vin", "L", "R", "c_high", "c_low", "cs", "co", "r_load", "i_load", "g_on",
                "coss_scale", "r_core")   # A107: cfg "circuit"; A132: coss_scale; A221: r_core
PLANTS = {"kernel": KernelPlant, "kernel2": KernelPlant2, "fast": FastPlant, "reference": ReferencePlant}

N, TW, CW = 4, 32, 8


def pack(values, width):
    out = 0
    for k, v in enumerate(values):
        out |= (int(v) & ((1 << width) - 1)) << (k * width)
    return out


def field(value, k, width):
    return (int(value) >> (k * width)) & ((1 << width) - 1)


def signed(v, width):
    return v - (1 << width) if v & (1 << (width - 1)) else v


def ocp_cross(t0, i0, t1, i1, thr):
    """A253: when a rising current crosses thr between (t0, i0) and (t1, i1), linear; t0 if it was there already."""
    if i0 >= thr or i1 <= i0:
        return t0
    return t0 + (thr - i0) / (i1 - i0) * (t1 - t0)


class Ctl:
    """The controller's signals for one module (C1): get(name) reads a signal as an int, set(name, value) writes it,
    sig(name) is the signal handle. With one module this is the DUT itself. A write of the value last written to the
    same input is skipped: only the bridge drives these inputs, so the signal already holds it."""

    def __init__(self, dut):
        self.dut = dut
        self.last = {}

    def sig(self, name):
        return getattr(self.dut, name)

    def get(self, name):
        return int(getattr(self.dut, name).value)

    def set(self, name, value):
        if self.last.get(name) == value and isinstance(value, int):
            return
        getattr(self.dut, name).value = value
        self.last[name] = value


class MultiCtl:
    """Module m's slice of the M-module wrapper's signals (scb_multi, C3). clk and rst are shared. Writes go through a
    cache of the packed values shared by the M modules, so that their writes in one phase combine; they reach the DUT
    at flush_writes() (once per signal and phase, skipped when unchanged). Reads in a read-only phase come from a
    per-phase cache (cache[READS], cleared by the caller at each read-only phase; absent: read through)."""
    SHARED = ("clk", "rst")

    def __init__(self, dut, m, n_mod, cache):
        self.dut, self.m, self.n_mod, self.cache = dut, m, n_mod, cache

    def sig(self, name):
        return getattr(self.dut, name)

    def _w(self, name):
        key = ("w", name)
        if key not in self.cache:
            self.cache[key] = len(getattr(self.dut, name)) // self.n_mod
        return self.cache[key]

    def get(self, name):
        if name in self.SHARED:
            return int(getattr(self.dut, name).value)
        rc = self.cache.get(READS)
        if rc is None:
            v = int(getattr(self.dut, name).value)
        else:
            v = rc.get(name)
            if v is None:
                v = rc[name] = int(getattr(self.dut, name).value)
        return field(v, self.m, self._w(name))

    def set(self, name, value):
        if name in self.SHARED:
            getattr(self.dut, name).value = value
            return
        w = self._w(name)
        mask = ((1 << w) - 1) << (self.m * w)
        new = (self.cache.get(name, 0) & ~mask) | ((int(value) & ((1 << w) - 1)) << (self.m * w))
        self.cache[name] = new
        self.cache.setdefault(DIRTY, set()).add(name)


READS, DIRTY, LAST = ("_reads",), ("_dirty",), ("_last",)


def flush_writes(dut, cache):
    """Write every packed input changed since the last flush (MultiCtl), once, if it differs from the last written."""
    dirty = cache.get(DIRTY)
    if not dirty:
        return
    last = cache.setdefault(LAST, {})
    for name in sorted(dirty):
        v = cache[name]
        if last.get(name) != v:
            getattr(dut, name).value = v
            last[name] = v
    dirty.clear()


def load_cfg():
    cfg_path = Path(os.environ["COSIM_CFG"])
    cfg = json.loads(cfg_path.read_text())
    init = (cfg_path.parent / cfg["init_run"]).resolve()
    if not init.exists():                                              # presets name it relative to the project
        init = (PROJECT / cfg["init_run"]).resolve()
    return cfg_path, cfg, json.loads(init.read_text())


def make_params(cfg, ref):
    """The plant's parameters: the reference (Python) run's P24 circuit and sequence, with cfg's options."""
    pr = ref["params"]
    keep = ("n", "vin", "L", "R", "c_high", "c_low", "cs", "co", "load_kind", "r_load", "i_load", "g_on", "h",
            "t_ramp", "t_load", "t_hand")
    extra = {}
    circuit = cfg.get("circuit") or {}                                # A107: circuit values as scenario inputs (SI units)
    unknown = set(circuit) - set(CIRCUIT_KEYS)
    if unknown:
        raise ValueError(f"cfg 'circuit': not a circuit value: {sorted(unknown)}")
    extra.update({k: float(v) for k, v in circuit.items()})
    if cfg.get("nonlinear_coss", 0):                                  # A89: device realism of A86-A88
        extra["nonlinear_coss"] = True
    if cfg.get("rev_drop", 0):
        vf, rr, _ = fit_fig8(10.0, 100.0)
        extra.update(rev_drop=True, rev_vf=vf, rev_r=rr)
    for key, name in (("t_load_us", "t_load"), ("t_hand_us", "t_hand"), ("t_ramp_us", "t_ramp")):  # A103, A115: start-up
        if key in cfg:
            extra[name] = float(cfg[key]) * 1e-6
    if cfg.get("line_step"):                                          # A106: an input step
        ls = cfg["line_step"]
        extra.update(vin_step=float(ls["dv"]), t_vstep=float(ls["t_us"]) * 1e-6, t_vslew=float(ls.get("slew_us", 0.0)) * 1e-6)
    if cfg.get("load_step"):                                          # A100: a load current step
        extra.update(i_step=float(cfg["load_step"]["i_a"]), t_step=float(cfg["load_step"]["t_us"]) * 1e-6)
    if cfg.get("load_step2"):                                         # A216: a second one, added to the first
        extra.update(i_step2=float(cfg["load_step2"]["i_a"]), t_step2=float(cfg["load_step2"]["t_us"]) * 1e-6)
    if cfg.get("load_pulse"):                                         # A240: a periodic trapezoid load current
        lp = cfg["load_pulse"]
        lo, hi, per = float(lp["i_lo_a"]), float(lp["i_hi_a"]), 1e-3 / float(lp["f_khz"])
        tr, th = (hi - lo) / (float(lp["slew_a_us"]) * 1e6), float(lp["duty"]) * per
        if not (hi > lo and tr > 0.0 and th + 2 * tr <= per):
            raise ValueError(f"cfg 'load_pulse': needs i_hi_a > i_lo_a and duty x period + 2 edges <= period: {lp}")
        extra.update(pulse_t0=float(lp["t_us"]) * 1e-6, pulse_t1=float(lp["t_stop_us"]) * 1e-6, pulse_lo=lo,
                     pulse_hi=hi, pulse_T=per, pulse_th=th, pulse_tr=tr)
    aux = cfg.get("aux")                                              # A101: auxiliary commutation branches
    if aux:
        r_bds = 2 * aux.get("rds_on_mohm", 1.3) * 1e-3 / aux["alpha"]
        extra.update(aux_phases=tuple(aux.get("phases", range(1, N + 1))), aux_l=aux["lr_nh"] * 1e-9,
                     aux_r=r_bds + aux.get("r_lr_mohm", 0.2) * 1e-3, aux_c=aux.get("cm_uf", 1.0) * 1e-6,
                     aux_vm0=tuple(aux["vm0_v"]) if isinstance(aux.get("vm0_v"), list) else aux.get("vm0_v", 0.0))
    loop = cfg.get("loop")                                            # A144: commutation-loop inductance
    if loop:
        extra.update(loop_phases=tuple(loop.get("phases", range(1, N + 1))), loop_l=float(loop["l_ph"]) * 1e-12,
                     loop_rp=float(loop.get("rp_ohm", 0.0)))
    edge = cfg.get("edge")                                            # A145: finite switching edges
    if edge:
        extra.update(edge_didt_off=float(edge["didt_a_ns"]) * 1e9,
                     edge_didt_on=float(edge.get("didt_on_a_ns", edge["didt_a_ns"])) * 1e9)
    gate = cfg.get("gate")                                            # A163: gate-driven edges
    if gate:
        sw = gate.get("switches", "high")
        idx = tuple(range(N)) if sw == "high" else tuple(range(2 * N)) if sw == "all" else tuple(int(j) for j in sw)
        extra.update(gate_dev=str(gate.get("dev", "EPC2067")), gate_switches=idx, gate_r_on=float(gate["r_on"]),
                     gate_r_off=float(gate["r_off"]), gate_v_on=float(gate.get("v_on", 5.0)),
                     gate_l_cs=float(gate.get("l_cs_ph", 0.0)) * 1e-12, gate_temp=float(gate.get("temp", 25.0)),
                     gate_dk2=float(gate.get("dk2", 0.0)), gate_cg_scale=float(gate.get("cg_scale", 1.0)),
                     gate_v_hand=float(gate.get("v_hand", 0.2)),
                     gate_il={1: "gate", "gate": "gate", "threshold": "threshold"}.get(gate.get("interlock", 0), ""),
                     gate_t_il=float(gate.get("t_il_ns", 0.0)) * 1e-9)
        if "r_on_ls" in gate:                                         # A206: the low sides' own turn-on resistance
            extra["gate_r_on_ls"] = float(gate["r_on_ls"])
        if gate.get("zvs_edge", 0):                                   # A206: turn-ons at V_DS <= 0 as edges
            extra["gate_zvs_edge"] = True
        if gate.get("miller", 0):                                     # A206: off gates follow their drains
            extra["gate_miller"] = True
    if cfg.get("r_sw_mohm"):                                          # A206: resistance of a conducting high / low side
        extra["r_sw"] = tuple(float(x) * 1e-3 for x in cfg["r_sw_mohm"])
    return Params(**{k: pr[k] for k in keep if k not in extra}, diode_check=True, **extra)


class ModuleSim:
    """One module (C1): its plant (from the all-zero state with phase 1 HIGH and phases 2..N LOW, A73's initial state,
    which the controller's reset assumes), the controller-side analog functions and measurements, and its records.
    Per 4 ns window: read_rising (the controller's edge requests), write_falling (measurement pulses, ADC, handover,
    load), run_window (the plant through the window, edges at their times), sample (the comparators)."""

    def __init__(self, cfg, p, ctl, first_high=True):
        self.cfg, self.p, self.ctl = cfg, p, ctl
        self.early_hold = cfg.get("early_hold_a")                    # A236: read by configure()
        self.late_hold = cfg.get("late_hold_a")                      # A242
        if self.early_hold is not None and self.late_hold is not None and self.early_hold != self.late_hold:
            raise ValueError("early_hold_a and late_hold_a set one comparator: they must be equal")
        self.pos_a = self.early_hold if self.early_hold is not None else self.late_hold   # m_pos threshold, None = off
        self.hold_wait = int(cfg.get("hold_wait", 0))                # A244
        if not 0 <= self.hold_wait <= 255:
            raise ValueError("hold_wait is an 8-bit count of phase-1 turn-ons")
        self.rev_n = int(cfg.get("rev_n", 0))                        # A245
        self.hold_floor = cfg.get("hold_floor_ns")                   # A246: None = off
        if self.hold_floor is not None and self.hold_floor < 0:
            raise ValueError("hold_floor_ns is a band >= 0")
        if not 0 <= self.rev_n <= 255:
            raise ValueError("rev_n is an 8-bit count of valley reports")
        self.bal = cfg.get("bal")                                    # A245
        if self.bal is not None and set(self.bal) - {"band_v", "step_q4", "max_ns"}:
            raise ValueError(f"cfg 'bal': unknown keys {sorted(set(self.bal) - {'band_v', 'step_q4', 'max_ns'})}")
        self.short = cfg.get("short")                                # A259: an output short across r_load
        if self.short is not None:
            if set(self.short) - {"t_us", "r_mohm", "t_end_us"} or p.load_kind != "r" or not self.short["r_mohm"] > 0:
                raise ValueError(f"cfg 'short': needs t_us, r_mohm > 0 (t_end_us optional) on a resistive load: {self.short}")
            self.r_base = p.r_load
            self.r_short = 1.0 / (1.0 / p.r_load + 1.0 / (float(self.short["r_mohm"]) * 1e-3))
            end = self.short.get("t_end_us")
            self.t_short = (float(self.short["t_us"]) * 1e-6, float("inf") if end is None else float(end) * 1e-6)
            self.short_log = []
        off = cfg.get("t_load_off_us")                               # A237: the resistive load disconnects
        self.t_load_off = None if off is None else float(off) * 1e-6
        t_clk = cfg["t_clk_ns"] * 1e-9
        self.fb = int(cfg["fb"])
        self.lsb = t_clk / (1 << self.fb)
        self.t_drv = cfg["t_drv_ns"] * 1e-9
        self.i_tgt, self.lsb_a, self.v_hys = cfg["i_target"], cfg["trim_lsb_a"], cfg["v_hys"]
        self.na = na = len(p.aux_phases)
        self.vm0 = list(p.aux_vm0) if isinstance(p.aux_vm0, (list, tuple)) else [p.aux_vm0] * na   # A102: per branch
        nlp = len(p.loop_phases)                                       # A144: + h_k nodes and loop currents
        y0 = [0.0] * (2 * N) + self.vm0 + [0.0] * nlp + [0.0] * N + [0.0] * na + [0.0] * nlp   # 2N node voltages (+ Cm, h
        # nodes), N currents (+ branches, loops)
        g1 = bool(first_high)                                          # C3: a slave resets with phase 1 LOW
        self.first_high = g1                                           # A253: the high sides' reset state
        self.slave_floor = (not g1) and bool(cfg.get("slave_floor", 0))  # C06
        self.plant = PLANTS[cfg.get("plant_impl", "kernel2")](p, y0, gh=[g1] + [False] * (N - 1), gl=[not g1] + [True] * (N - 1))
        self.nv = self.plant.nv
        self.i_out = self.plant.sim.idx["out"]
        c0 = self.plant.sim.ns - nlp                                   # A144: each phase's loop-current column
        self.loop_col = [c0 + p.loop_phases.index(k + 1) if (k + 1) in p.loop_phases else None for k in range(N)]
        self.vds_win = bool(cfg.get("vds_win", 0))
        self.late_log = bool(cfg.get("late_log", 0))                 # A162: per-section snapshot of the late-fire counters
        self.vmax_all = np.full(2 * N, -np.inf)
        self.adc_lsb, self.adc_max = cfg["adc_lsb_v"], (1 << 12) - 1
        # Controller initial registers: the predictive delay starts at half the node resonance period, as in
        # the Python rule; the trim codes start at 0 (threshold = target).
        self.dt_init = [self.to_lsb(cfg["dt_init_ns"] * 1e-9)] * N
        self.dt_fix = cfg.get("dt_fix_ns")                           # A249: phases 2..N keep these delays
        if self.dt_fix is not None:
            if len(self.dt_fix) != N - 1:
                raise ValueError("dt_fix_ns has one delay per phase 2..N")
            self.dt_init[1:] = [self.to_lsb(float(x) * 1e-9) for x in self.dt_fix]
        self.dt_hold = int(cfg.get("dt_hold_periods", 0))            # A251: then phases 2..N keep dt_pred
        if not 0 <= self.dt_hold <= 0xFFFF:
            raise ValueError("dt_hold_periods is 0-65535")
        self.trim_init = [0] * N
        self.t_async = cfg.get("t_async_ns", 1.0) * 1e-9

    def to_lsb(self, s):
        return int(round(s / self.lsb))

    def configure(self):
        cfg, c, to_lsb = self.cfg, self.ctl, self.to_lsb
        c.set("rst", 1)
        c.set("cfg_ton", to_lsb(cfg["ton_ns"] * 1e-9))
        c.set("cfg_ton_s", to_lsb(cfg.get("ton_s_ns", cfg["ton_ns"]) * 1e-9))   # A184: mode S's own Ton (default ton_ns)
        c.set("cfg_rs_high", to_lsb(cfg["rs_high_ns"] * 1e-9))
        c.set("cfg_rs_low", to_lsb(cfg["rs_low_ns"] * 1e-9))
        c.set("cfg_dt_step", max(1, to_lsb(cfg["dt_step_ns"] * 1e-9)))
        c.set("cfg_dt_max", to_lsb(cfg["dt_max_ns"] * 1e-9))
        c.set("cfg_slot", pack([to_lsb(k * cfg["t0_ns"] * 1e-9 / N) for k in range(1, N)], TW))
        c.set("cfg_pred", 1)
        c.set("cfg_zvs_react", 0)
        c.set("cfg_trim", int(cfg["trim"]))
        c.set("cfg_fine", int(cfg["fine"]))
        c.set("dt_init", pack(self.dt_init, TW))
        c.set("trim_init", pack(self.trim_init, CW))
        for s in ("cmp_i", "cmp_zl", "cmp_zh", "cmp_valley", "m_valid", "m_early", "m_flat", "m_pos", "m_rev", "r_valid", "r_below",
                  "b_valid", "b_hi", "b_lo"):
            c.set(s, 0)
        c.set("m_tv", 0)
        c.set("cfg_start_s", 1)
        c.set("hand_req", 0)
        c.set("cfg_t0", to_lsb(cfg["t0_ns"] * 1e-9))
        c.set("cfg_tdead", to_lsb(cfg["tdead_ns"] * 1e-9))
        ton_min = cfg.get("ton_min_ns")                              # A208: the loop's lower Ton limit as its own value
        c.set("cfg_ton_min", to_lsb((0.5 * cfg["ton_ns"] if ton_min is None else float(ton_min)) * 1e-9))
        c.set("cfg_ton_max", to_lsb(2.0 * cfg["ton_ns"] * 1e-9))
        c.set("cfg_vloop", int(cfg["vloop"]))
        c.set("cfg_vref_code", int(round(cfg["vref_v"] / self.adc_lsb)))
        # ki in ns of Ton per V -> Ton LSB per ADC LSB, 16 fractional bits
        c.set("cfg_ki", int(round(cfg["ki_ns_per_v"] * self.adc_lsb / (self.lsb * 1e9) * 65536)))
        c.set("cfg_kp", int(round(cfg.get("kp_ns_per_v", 0.0) * self.adc_lsb / (self.lsb * 1e9) * 65536)))   # A104
        c.set("cfg_kd", int(round(cfg.get("kd_ns_per_v", 0.0) * self.adc_lsb / (self.lsb * 1e9) * 65536)))   # A224: per V of change
        c.set("cfg_kd_db", int(cfg.get("kd_db", 2)))                     # A224: dead band, ADC codes
        c.set("cfg_kd_hold", int(cfg.get("kd_hold", 0)))                 # A227: no d_term while PI is at the lower limit
        c.set("cfg_kd_band", int(round(cfg.get("kd_band_ns", 0.0) / (self.lsb * 1e9))))   # A229: ... or this far above it
        c.set("cfg_ext_ton", 0); c.set("ext_ton", 0); c.set("ext_slot", 0); c.set("ext_ref", 0)   # C2: set per module
        c.set("adc_valid", 0)
        c.set("adc_code", 0)
        c.set("cfg_low_pred", int(cfg.get("low_pred", 0)))            # A89
        c.set("dtl_init", pack([to_lsb(cfg.get("dtl_init_ns", 2.15) * 1e-9)] * N, TW))
        c.set("cfg_dtl_step", max(1, to_lsb(cfg.get("dtl_step_ns", 0.05) * 1e-9)))
        c.set("cfg_dtl_max", to_lsb(cfg.get("dtl_max_ns", 10.0) * 1e-9))
        c.set("ml_valid", 0); c.set("ml_early", 0); c.set("ml_tv", 0)
        c.set("cfg_err_low", int(cfg.get("err_low", 0)))               # A92
        c.set("cfg_err_high", int(cfg.get("err_high", 0)))
        c.set("cfg_early_hold", int(self.early_hold is not None))     # A236
        c.set("cfg_late_hold", int(self.late_hold is not None))       # A242
        c.set("cfg_hold_wait", self.hold_wait)                        # A244
        c.set("cfg_rev_n", self.rev_n)                                # A245
        c.set("cfg_hold_floor", int(self.hold_floor is not None))     # A246
        c.set("cfg_floor_band", to_lsb(self.hold_floor * 1e-9) if self.hold_floor is not None else 0)
        c.set("cfg_dt_fix", int(self.dt_fix is not None))             # A249
        c.set("cfg_dt_hold_n", self.dt_hold)                           # A251
        c.set("cfg_bal", int(self.bal is not None))                   # A245
        c.set("cfg_bal_step", int(self.bal.get("step_q4", 4)) if self.bal is not None else 0)
        c.set("cfg_bal_max", to_lsb(self.bal.get("max_ns", 8.0) * 1e-9) if self.bal is not None else 0)
        c.set("cfg_dt_fall", to_lsb(cfg.get("dt_fall_ns", 0.0) * 1e-9))   # A241: dt_pred's largest fall per report
        c.set("cfg_el_tgt", to_lsb(cfg.get("el_tgt_ps", 0.0) * 1e-12))
        c.set("cfg_eh_tgt", to_lsb(cfg.get("eh_tgt_ps", 0.0) * 1e-12))
        c.set("cfg_err_shift", int(cfg.get("err_shift", 0)))
        c.set("ml_err", 0); c.set("m_err", 0)
        c.set("cfg_slot_follow", int(cfg.get("slot_follow", 0)))        # A93
        c.set("cfg_slot_guard", int(cfg.get("slot_guard", 0)))
        c.set("cfg_slot_avg", int(cfg.get("slot_avg", 0)))              # A97
        c.set("cfg_slot_lo", int(cfg.get("slot_lo", 0)))                # C02
        c.set("cfg_slot_trim", int(cfg.get("slot_trim", 0)))            # A109: valley trim of the slots
        c.set("cfg_st_smax", int(cfg.get("st_smax", 1)))
        c.set("cfg_lo_pred", int(cfg.get("lo_pred", 0)))                # A99: timed phase-1 turn-off
        c.set("cfg_lo_learn", int(cfg.get("lo_learn", 0)))
        c.set("cfg_lo_tgt", to_lsb(cfg.get("lo_tgt_ps", 0.0) * 1e-12))
        c.set("mlo_valid", 0); c.set("mlo_early", 0); c.set("mlo_err", 0)
        c.set("cfg_lo_adm", int(cfg.get("lo_adm", 0)))                  # A100: adaptive dlo step
        c.set("cfg_lo_smax", int(cfg.get("lo_smax", 0)))
        c.set("cfg_lo_ff", int(cfg.get("lo_ff", 0)))                    # A100: Ton feedforward to dlo
        c.set("cfg_lo_kff", int(cfg.get("lo_kff", 0)))
        c.set("cfg_lo_floor", int(cfg.get("lo_floor", 0)))              # A118: the front end as a floor when timed
        c.set("cfg_slave_floor", int(cfg.get("slave_floor", 0)))        # C06: a slave's phase 1, floor before its slot
        c.set("cfg_ph_floor", int(cfg.get("ph_floor", 0)))              # A133: phases 2..N, floors before their slots
        c.set("cfg_floor_late", int(cfg.get("floor_late", 0)))          # A141: a late floor report moves t_on
        c.set("fa_valid", 0); c.set("fa_tlo", 0)
        vff = cfg.get("vff") or {}                                       # A128: Vin feed-forward (extension)
        self.vin_lsb = float(vff.get("vin_lsb_v", 0.02))
        c.set("cfg_vff", int(bool(vff)))
        c.set("cfg_vff_c", pack([int(x) & 0xFFF for x in vff.get("c", [0] * N)], 12))
        c.set("cfg_vff_k", int(vff.get("k", 0))); c.set("cfg_vff_sh2", int(vff.get("sh2", 2)))
        c.set("cfg_vff_sh20", int(vff.get("sh20", 6))); c.set("cfg_vff_vo", int(round(cfg["vref_v"] / self.vin_lsb)))
        c.set("cfg_vff_gth", int(vff.get("gth", 0)))                    # A129: falling-term gate, Vin codes
        c.set("cfg_vff_rel", int(vff.get("rel_q8", 0)))                 # A135: relative phase-1 cap, 1 + mu in Q8 (0: k)
        c.set("cfg_vff_rel_lp", int(vff.get("rel_lp", 0)))              # A136: ... on ton's low-pass
        c.set("cfg_vff_seed", int(vff.get("seed", 0)))                  # A137: restart the low-passes at mode P; C10: 2
        c.set("cfg_vff_rgth", int(vff.get("rel_gate", 0)))              # A223: the relative cap only while Vin rises (codes)
        g = vff.get("vs_g")                                              # A148: phase 1's edge offset, volt-second law
        kvs = round(g * 2 ** 24 * self.vin_lsb / (256 * cfg["vref_v"])) if g else 0
        c.set("cfg_vff_vs_kr", int(vff.get("vs_kr", kvs)) & 0xFFFF); c.set("cfg_vff_vs_kt", int(vff.get("vs_kt", kvs)) & 0xFFFF)
        c.set("vin_valid", 0); c.set("vin_code", 0)
        lat = int(cfg.get("ton_lat", 0))                                 # A215: clocks for the Ton arithmetic (0: direct)
        if not 0 <= lat <= 30:                                           # from 31 the divider's completion starves the load
            raise ValueError("ton_lat must be in [0, 30] (A215: from 31 the registers load only on periods > 32 + M clocks)")
        c.set("cfg_ton_lat", lat)
        sk = cfg.get("skip") or {}                                       # A216: skipped rounds at the lower Ton limit
        self.skip_on, self.fe_inh, self.ticks = bool(sk), False, 0
        self.res_lo, self.res_ofs = False, float(sk.get("res_ofs_a", 0.0))   # A217: the front end's offset in a resume
        c.set("cfg_skip", int(self.skip_on))
        self.zcd_on, self.zcd_thr = "zcd_a" in sk, float(sk.get("zcd_a", 0.0))   # A220: the pause's last intervals
        if self.zcd_on and not cfg.get("async", 0):
            raise ValueError("skip zcd_a needs the asynchronous front end (cfg async)")
        c.set("cfg_zcd", int(self.zcd_on))
        c.set("cfg_skip_hi", int(round(sk.get("hi_mv", 5.0) * 1e-3 / self.adc_lsb)))
        c.set("cfg_skip_lo", int(round(sk.get("lo_mv", 0.0) * 1e-3 / self.adc_lsb)))
        dep = cfg.get("dep") or {}                                       # A132: slow loop on the target (scb_dep)
        self.dep_on, self.v_set, self.i_tgt0 = bool(dep), float(dep.get("von_set_v", 0.0)), self.i_tgt
        c.set("cfg_dep", int(self.dep_on)); c.set("cfg_dep_wsh", int(dep.get("wsh", 0)))
        snk = cfg.get("sink") or {}                                      # A238: sink mode at the lower Ton limit
        self.sink_on, self.i_sink, self.sink_now, self.sink_log = bool(snk), float(snk.get("i_a", 0.0)), False, []
        if self.sink_on and self.dep_on:
            raise ValueError("sink and dep both move the target")
        c.set("cfg_sink", int(self.sink_on))
        c.set("cfg_sink_hi", int(round(snk.get("hi_mv", 20.0) * 1e-3 / self.adc_lsb)))
        c.set("cfg_sink_lo", int(round(snk.get("lo_mv", 0.0) * 1e-3 / self.adc_lsb)))
        c.set("cfg_dep_smax", int(dep.get("smax", 1))); c.set("cfg_dep_ehold", int(dep.get("ehold", 0)))
        c.set("cfg_dep_min", int(dep.get("dmin", 0)) & 0xFF); c.set("cfg_dep_max", int(dep.get("dmax", 0)) & 0xFF)
        c.set("v_valid", 0); c.set("v_high", 0)
        c.set("cfg_blank", to_lsb(cfg.get("blank_ns", 0.0) * 1e-9))     # A89 amendment: comparator blanking
        c.set("cfg_async", int(cfg.get("async", 0)))
        c.set("a_valid", 0)
        c.set("a_tlo", 0)

    def start(self):
        """After the reset: the plant-side bookkeeping for the comparators and the measurements."""
        cfg, p, plant, na = self.cfg, self.p, self.plant, self.na
        self.v_lo = [None] * N; self.t_lo_act = [None] * N
        self.i_lo_act = [0.0] * N                                       # A236
        aux = cfg.get("aux")
        vz = int(aux.get("valley_zero", 0)) if aux else int(cfg.get("valley_zero", 0))  # A111: also without a branch
        self.mon = Monitors(N, vmin_zero=vz)                     # zero-crossing TDC and valley tracking
        #   (shared with KernelPlant2's C loop); A101 option: the high side's minimum stops at its first V_DS <= 0
        self.use_c = hasattr(plant, "attach_monitors")
        if self.use_c:
            plant.attach_monitors(self.mon)
        self.t_en = aux.get("t_en_us", 0.0) * 1e-6 if aux else 0.0     # A102: branches disarmed until t_en
        self.en = {"t": None if self.t_en > 0 else 0.0}
        if self.t_en > 0:
            plant.aux_armed = [False] * na; plant.aux_cmd = [False] * na; plant.aux_on = [False] * na
        self.pend = []                              # heap of (t_apply, seq, j, level, meta)
        self.seq = [0]
        self.meas_m = {}; self.meas_r = {}          # phase -> measurement to deliver
        self.meas_b = {}                            # A245: phase -> (rail high, rail low)
        self.meas_v = None; self.dep_log = []       # A132: phase 1's V_DS > V_set at its predictive turn-on; (t, dep)
        self.adc = []                               # pending ADC sample of Vo (taken at phase 1's turn-on)
        self.adc_vin = []                           # A128: pending Vin sample (same instant)
        self.hand_vo = cfg.get("hand_vo_v")         # A186: request the handover once a phase-1 Vo sample reaches this
        self.hand = {"lat": False, "t": None, "vo": None, "ts": None}   # (or at t_hand); shared by a run's modules
        self.hand_lead = cfg.get("hand_lead_us", 0.0) * 1e-6   # A230: compare Vo + this lead x its slope
        self.st = {"mode_p": 0, "ton": 0, "t_mode_p": None}
        self.lat = {"armed": False, "fired": False, "dt0": 0, "report": None, "fires": 0}   # A81 front end of phase 1
        self.ph_floor = bool(cfg.get("ph_floor", 0))                                      # A133: phases 2..N's floors
        self.flat = [{"armed": False, "fired": False, "dt0": 0, "report": None, "fires": 0} for _ in range(N)]
        self.ph_log = []                                                                 # A133: (t, phase) of each fire
        self.sections, self.turnons, self.lowoffs = [], [], []
        self.highoffs = []                                       # A101: phase (and branch) currents at high-side turn-offs
        self.ocp = cfg.get("ocp")                                 # A253: cycle-by-cycle peak current limit
        if self.ocp is not None:
            if set(self.ocp) - {"i_a", "t_ns", "n_susp", "n_cap"}:
                raise ValueError(f"cfg 'ocp': unknown keys {sorted(set(self.ocp) - {'i_a', 't_ns', 'n_susp', 'n_cap'})}")
            self.ocp_thr, self.ocp_t = float(self.ocp["i_a"]), float(self.ocp.get("t_ns", 0.0)) * 1e-9
            self.hs_on = [self.first_high] + [False] * (N - 1)       # the high sides as commanded
            self.ocp_armed = list(self.hs_on); self.ocp_done = [False] * N
            self.ocp_prev, self.ocp_log = None, []
            self.ocp_n = int(self.ocp.get("n_susp", 0))                  # A256: suspend after a run of limited pulses
            self.ocp_cap = int(self.ocp["n_cap"]) if "n_cap" in self.ocp else None   # A258: the count's ceiling
            if self.ocp_cap is not None and not 0 < self.ocp_n <= self.ocp_cap:   # a ceiling below n_susp never suspends
                raise ValueError(f"cfg 'ocp': n_cap needs 0 < n_susp <= n_cap: {self.ocp}")
            self.ocp_cnt, self.ocp_probe, self.ocp_susp, self.ocp_susp_log = [0] * N, [None] * N, False, []
        self.fault = cfg.get("fault")                             # A259: the fault trip
        if self.fault is not None:
            keys = {"i_a", "n", "uv_v", "uv_ns", "uv_mask_us", "iavg_a", "avg_us"}
            if set(self.fault) - keys or ("i_a" in self.fault and self.ocp is None):
                raise ValueError(f"cfg 'fault': keys {sorted(keys)}, and i_a needs 'ocp': {self.fault}")
            self.flt = {"t": None, "block": None, "rec": None, "hit": [False] * N, "cnt": [0] * N, "uv_t0": None,
                        "q": 0.0, "prev": None, "acc": deque(), "next": 0.0, "trace": [], "vds": 0.0, "imax": 0.0}
        self.im = [plant.sim.idx[f"m{k}"] for k in p.aux_phases]
        self.drv = cfg.get("driver")                             # A91: driver timing model
        if self.drv and not 0.0 <= self.drv.get("hs_on_lead_ns", 0.0) < cfg["t_drv_ns"]:
            raise ValueError("driver hs_on_lead_ns must be in [0, t_drv_ns)")
        self.lead_k = [False] * N                                 # A165: a lead-shifted pulse is open on phase k
        self.rng = np.random.default_rng(int(self.drv.get("seed", 1))) if self.drv else None
        self.ovl = {"count": 0, "first": None, "stop": False, "cmd": 0, "shoot": 0}
        gm = getattr(plant, "gm", None)                           # A164: gate-driven high sides
        self.gated = frozenset(j for j in (gm.sw if gm is not None else ()) if j < N)
        self.meas_l = {}; self.lowons = []
        self.trim_now = list(self.trim_init)
        self.mlo = {"armed": False, "t": None, "report": None, "t_timed": None}   # A99: crossing measurement of phase 1
        self.lo_reports = []
        self.trace = {"path": os.environ.get("COSIM_TRACE"), "h": None, "digests": []}
        if self.trace["path"]:                         # optional process trace: a running hash of the plant state
            import hashlib
            self.trace["h"] = hashlib.blake2b(digest_size=16)
        self.gate_meas_act = (cfg.get("gate") or {}).get("meas", "act") == "act"   # A163
        self.dbg = cfg.get("debug_edges_us")                    # A89 diagnostics only: log every applied edge
        self.edges_log = []
        w = cfg.get("snap_us")                                  # A205: replay snapshots at phase 1's high-side turn-offs
        self.snap_win = ([w] if w and not isinstance(w[0], (list, tuple)) else w) or None   # one window or a list of them
        self.snaps = []

    def lead_s(self, j, level, pred_on):
        """A164 / A165: how much earlier than the other edges this edge reaches the plant (driver hs_on_lead_ns)."""
        drv = self.drv
        if not drv or not drv.get("hs_on_lead_ns"):
            return 0.0
        k, lead = j % N, drv["hs_on_lead_ns"] * 1e-9
        ramp = drv.get("lead_ramp_us", 0.0) * 1e-6                # A167: the lead grows over this after mode P
        if ramp > 0.0:
            t_p = self.st.get("t_mode_p")
            lead *= 0.0 if t_p is None else min(1.0, max(0.0, (self.plant.t - t_p) / ramp))
        if j < N and level:                                     # a high-side turn-on: only a predictive one moves
            self.lead_k[k] = pred_on and drv.get("lead_mode", "on") == "pulse"
            return lead if pred_on else 0.0
        if self.lead_k[k] and (j < N) != bool(level):           # A165: that pulse's turn-off, then the low side's turn-on
            if j >= N:
                self.lead_k[k] = False
            return lead
        return 0.0

    def t_apply(self, t_cmd, j, lead=0.0):
        """A91: the time the plant sees an edge commanded at t_cmd on switch j (lead: lead_s)."""
        drv = self.drv
        if not drv:
            return t_cmd + self.t_drv
        d = self.t_drv + (drv.get("m_ns", 0.0) * 1e-9 if j >= N else 0.0) - lead
        edges = drv.get("jitter_edges", "all")                   # A98: "high" or "low" restricts the jitter
        if drv.get("sigma_ps", 0.0) > 0.0 and (edges == "all" or (edges == "high") == (j < N)):
            d += self.rng.normal(0.0, drv["sigma_ps"] * 1e-12)
        return t_cmd + d

    def floor_on(self):
        """A118: phase 1's turn-off is timed and its front end is armed as a floor; C06: a slave's slotted phase 1
        with "slave_floor" in mode P."""
        if self.slave_floor:
            return bool(self.st.get("mode_p"))
        return bool(self.cfg.get("lo_floor", 0)) and bool(self.st.get("lo_timed"))

    def latch_thr(self):
        thr = self.i_tgt + self.trim_now[0] * self.lsb_a
        if self.res_lo:                                          # A217: a resume's interval ends this much early
            return thr + self.res_ofs
        if self.zcd_on and self.fe_inh:                          # A220: the pause's last interval ends at 0 A
            return self.zcd_thr
        return thr - float(self.cfg.get("lo_floor_a", 2.0)) if self.floor_on() else thr

    def latch_fire(self):                                        # A81 latch fires
        lat, lsb = self.lat, self.lsb
        lat["fired"] = True; lat["fires"] += 1
        t_cmd = self.plant.t + self.t_async
        bind = not self.floor_on() and not (self.zcd_on and self.fe_inh)   # A118, A220: no residual (no trim)
        heapq.heappush(self.pend, (self.t_apply(t_cmd, N + 0), self.seq[0], N + 0, 0, {"how": None, "bind": bind})); self.seq[0] += 1
        if not self.fe_inh:                                      # A216: a skipped turn-on is not made here either
            heapq.heappush(self.pend, (self.t_apply(t_cmd + lat["dt0"] * lsb, 0, self.lead_s(0, 1, True)), self.seq[0], 0, 1, {"how": 0, "bind": False})); self.seq[0] += 1
        lat["report"] = int(round(t_cmd / lsb))

    def ph_fire(self, k):                                        # A133: phase k's floor fires; A220: or its zero-current latch
        f, lsb = self.flat[k], self.lsb
        f["fired"] = True; f["fires"] += 1; self.ph_log.append((self.plant.t, k + 1))
        t_cmd = self.plant.t + self.t_async
        heapq.heappush(self.pend, (self.t_apply(t_cmd, N + k), self.seq[0], N + k, 0, {"how": None, "bind": False})); self.seq[0] += 1
        if self.ph_floor:                                        # A220: a zero-current turn-off makes no turn-on
            heapq.heappush(self.pend, (self.t_apply(t_cmd + f["dt0"] * lsb, k, self.lead_s(k, 1, True)), self.seq[0], k, 1, {"how": 0, "bind": False})); self.seq[0] += 1
        f["report"] = int(round(t_cmd / lsb))

    def ph_latches(self):
        """A133: (state index, threshold, callback) of each armed, unfired phase floor (A220: zero-current latch)."""
        if not (self.ph_floor or self.zcd_on):
            return []
        thr = (self.i_tgt + self.trim_now[0] * self.lsb_a - float(self.cfg.get("lo_floor_a", 2.0))) if self.ph_floor \
            else self.zcd_thr                                    # A220: phases 2..N's zero-current turn-offs
        return [(self.nv + k, thr, lambda k=k: self.ph_fire(k)) for k in range(1, N)
                if self.flat[k]["armed"] and not self.flat[k]["fired"]]

    def mlo_fire(self):                                          # A99: phase 1's current reaches the target
        self.mlo["t"] = self.plant.t

    def on_step(self):
        lat, mlo, plant, nv = self.lat, self.mlo, self.plant, self.nv
        if lat["armed"] and not lat["fired"] and plant.y[nv] <= self.latch_thr():
            self.latch_fire()
        if mlo["armed"] and mlo["t"] is None and plant.y[nv] <= self.i_tgt:
            self.mlo_fire()
        for k1, thr, fire in self.ph_latches():                  # A133
            if plant.y[k1] <= thr:
                fire()
        self.mon.py_step(plant)                                  # A89 zero-crossing TDC, valley tracking

    def integrate_to(self, t_target):
        lat, mlo, plant = self.lat, self.mlo, self.plant
        if self.use_c:
            if not (lat["armed"] and not lat["fired"]) and mlo["armed"] and mlo["t"] is None:
                latch = (True, self.i_tgt, self.mlo_fire)              # A99: measurement only
            elif self.floor_on() and lat["armed"] and not lat["fired"]:
                latch = ([(True, self.i_tgt, self.mlo_fire)] if mlo["armed"] and mlo["t"] is None else []) + \
                        [(True, self.latch_thr(), self.latch_fire)]     # A118: the crossing, then the floor
            else:
                latch = (lat["armed"] and not lat["fired"], self.latch_thr(), self.latch_fire)   # A217: latch_thr's value
            xl = self.ph_latches()                                       # A133
            plant.integrate_to(t_target, None, monitors=self.mon, latch=latch, **({"xlatch": xl} if xl else {}))
        else:
            plant.integrate_to(t_target, self.on_step)
        trace = self.trace
        if trace["h"] is not None:                    # checkpoint: t, y, diode flags, Euler counter
            trace["h"].update(np.float64(plant.t).tobytes() + np.asarray(plant.y, dtype=np.float64).tobytes()
                              + bytes(int(bool(x)) for x in plant.diode) + int(plant.euler_left).to_bytes(4, "little"))
            trace["digests"].append(trace["h"].hexdigest())

    def snapshot(self):
        """A205: the plant at this instant, for an open-loop replay in another simulator: the state y, the input,
        the commanded and the physical gates, the reverse-conduction flags and every gate-driven switch's gate voltage
        (relaxed to now as gate.GateEdges._sync would, without touching the gate model's own state)."""
        plant = self.plant
        gm = plant.gm
        gh, gl = plant.phys_gates()
        gate = {}
        if gm is not None:
            for j, s in gm.st.items():
                v = s["vgs"]
                moving = s["phase"] == "active" or (s["phase"] == "pending" and s["kind"] == "on") \
                    or (s["phase"] == "held" and s.get("frozen"))
                if not moving and plant.t > s["t"]:
                    v = gm._relax(v, s["drv"], plant.t - s["t"], s["vds"], int(j))
                gate[str(j)] = {"phase": s["phase"], "kind": s["kind"], "drv": bool(s["drv"]), "vgs": float(v)}
        return {"t_s": plant.t, "y": [float(x) for x in plant.y], "vin_v": self.p.vin_at(plant.t),
                "gh": [bool(x) for x in plant.gh], "gl": [bool(x) for x in plant.gl], "phys_h": [bool(x) for x in gh],
                "phys_l": [bool(x) for x in gl], "diode": [bool(x) for x in plant.diode], "gate": gate}

    def rails(self):
        """Each phase's rail now: Vin - vcs1, vcs1 - vcs2, ..., vcs(N-1) (the flying capacitors' voltages)."""
        plant = self.plant
        v = [self.p.vin_at(plant.t)] + [float(plant.y[plant.sim.idx[f"a{q}"]] - plant.y[plant.sim.idx[f"x{q}"]])
                                        for q in range(1, N)] + [0.0]
        return [v[q] - v[q + 1] for q in range(N)]

    def section(self, tick=False):
        """The record and the ADC samples (Vo, Vin) at phase 1's turn-on, or at a tick of a paused module (A216)."""
        plant, p, st, nv, na = self.plant, self.p, self.st, self.nv, self.na
        vo, vin = float(plant.y[self.i_out]), p.vin_at(plant.t)
        ia = [plant.sim.idx[f"a{q}"] for q in range(1, N)]; ix = [plant.sim.idx[f"x{q}"] for q in range(1, N)]
        self.sections.append({"t_s": plant.t, "v": plant.y[:nv].tolist(), "i": plant.y[nv:].tolist(),
                              "vo": vo, "vin_v": vin, "mode_p": st["mode_p"], "ton_lsb": st["ton"],
                              "vcs_v": [float(plant.y[a] - plant.y[x]) for a, x in zip(ia, ix)],
                              "rev_energy_j": list(plant.rev_e), "rev_time_s": list(plant.rev_t)})   # A89
        plant.rev_e = [0.0] * (2 * N); plant.rev_t = [0.0] * (2 * N)
        if plant.edges:                                 # A145: channel energy in the edges since the last section
            self.sections[-1]["edge_energy_j"] = list(plant.edge_e)
            plant.edge_e = [0.0] * (2 * N)
        if self.vds_win:                                # A144: peak V_DS since the last section, then restart
            vw = plant._vmax
            self.sections[-1]["vds_win_v"] = vw.tolist()
            np.maximum(self.vmax_all, vw, out=self.vmax_all)
            vw[:] = [plant.vds(q) for q in range(2 * N)]
        if self.late_log:                               # A162: cumulative late fires per phase at this section
            self.sections[-1]["late"] = [field(self.ctl.get("late_fires"), q, 16) for q in range(N)]
        if na:                                          # A101: Cm voltages, branch int i^2 dt and extremes
            self.sections[-1].update(vm_v=[float(plant.y[x]) for x in self.im], aux_i2s=[float(x) for x in plant.aux_e2],
                                     aux_imax_a=[float(x) for x in plant.aux_imax],
                                     aux_imin_a=[float(x) for x in plant.aux_imin])
            plant.aux_e2 = [0.0] * na; plant.aux_imax = [0.0] * na; plant.aux_imin = [0.0] * na
        self.adc.append(min(max(int(round(vo / self.adc_lsb)), 0), self.adc_max))
        self.adc_vin.append(min(max(int(round(vin / self.vin_lsb)), 0), self.adc_max))   # A128
        if self.hand_vo is not None and not self.hand["lat"]:                        # A186
            h = self.hand
            slope = ((vo - h["vo"]) / (plant.t - h["ts"]) if self.hand_lead and h["ts"] is not None and plant.t > h["ts"]
                     else 0.0)                                                     # A230
            if vo + self.hand_lead * slope >= self.hand_vo:
                h.update(lat=True, t=plant.t)
            h.update(vo=vo, ts=plant.t)
        if tick:
            self.sections[-1]["tick"] = 1; self.ticks += 1

    def ocp_count(self, k, hit):
        """A256: phase k's up/down count of limited pulses; n_susp suspends the limit, all counts at 0 re-arm it.
        A258: n_cap, when set, is the count's ceiling."""
        if not self.ocp_n:
            return
        self.ocp_cnt[k] = self.ocp_cnt[k] + 1 if hit else max(self.ocp_cnt[k] - 1, 0)
        if self.ocp_cap is not None:
            self.ocp_cnt[k] = min(self.ocp_cnt[k], self.ocp_cap)
        if not self.ocp_susp and self.ocp_cnt[k] >= self.ocp_n:
            self.ocp_susp = True
            self.ocp_susp_log.append({"t_s": self.plant.t, "phase": k + 1, "on": 1})
        elif self.ocp_susp and not any(self.ocp_cnt):
            self.ocp_susp = False
            self.ocp_susp_log.append({"t_s": self.plant.t, "phase": k + 1, "on": 0})

    def fault_count(self, k):
        """A259: phase k's high side turns off: its pulse counts +1 if it reached the fault level, else -1."""
        f, n = self.flt, int(self.fault["n"])
        f["cnt"][k] = min(f["cnt"][k] + 1, n) if f["hit"][k] else max(f["cnt"][k] - 1, 0)
        f["hit"][k] = False
        if f["cnt"][k] >= n and f["t"] is None:
            self.fault_trip("peak", k + 1, float(self.plant.y[self.nv + k]))

    def fault_trip(self, cause, phase, value):
        """A259: block the driver from t_drv on and turn every switch off then."""
        f, plant = self.flt, self.plant
        f["t"], f["block"] = plant.t, plant.t + self.t_drv
        f["rec"] = {"t_s": plant.t, "cause": cause, "phase": phase, "value": value, "t_off_s": None}
        f["next"] = plant.t
        heapq.heappush(self.pend, (f["block"], self.seq[0], -2, 0, None)); self.seq[0] += 1

    def fault_off(self):
        plant = self.plant
        for j in range(2 * N):
            if plant.gh[j] if j < N else plant.gl[j - N]:
                plant.set_gate(j, 0)
        self.hs_on = [False] * N
        if self.ocp is not None:
            self.ocp_armed = [False] * N
        self.flt["rec"]["t_off_s"] = plant.t

    def fault_check(self):
        """A259: the detectors at a window end, and the record after a trip."""
        f, fc, plant, nv = self.flt, self.fault, self.plant, self.nv
        t, vo = plant.t, float(plant.y[self.i_out])
        i = [float(plant.y[nv + k]) for k in range(N)]
        if f["t"] is not None:
            vds = max(plant.vds(q) for q in range(2 * N))
            f["vds"], f["imax"] = max(f["vds"], vds), max(f["imax"], max(abs(x) for x in i))
            if t >= f["next"]:
                f["trace"].append({"t_s": t, "vo": vo, "i": i, "vds_max": vds,
                                   "vcs": [float(plant.y[plant.sim.idx[f"a{q}"]] - plant.y[plant.sim.idx[f"x{q}"]])
                                           for q in range(1, N)]})
                f["next"] = t + (50e-9 if t - f["t"] < 5e-6 else 1e-6)
            return
        if "i_a" in fc:
            for k in range(N):
                if self.hs_on[k] and i[k] >= fc["i_a"] and not f["hit"][k]:
                    f["hit"][k] = True                           # cut even while the limit is suspended
                    t0, i0 = self.ocp_prev if self.ocp_prev is not None else (t, i)
                    ta = ocp_cross(t0, i0[k], t, i[k], fc["i_a"]) + self.ocp_t + self.t_drv
                    heapq.heappush(self.pend, (ta, self.seq[0], k, 0, {"how": None, "bind": False, "ocp": True, "flt": True}))
                    self.seq[0] += 1
        if "uv_v" in fc and self.st["t_mode_p"] is not None and t >= self.st["t_mode_p"] + fc["uv_mask_us"] * 1e-6:
            if vo >= fc["uv_v"]:
                f["uv_t0"] = None
            elif f["uv_t0"] is None:
                f["uv_t0"] = t
            elif t - f["uv_t0"] >= fc["uv_ns"] * 1e-9:
                return self.fault_trip("uv", None, vo)
        if "iavg_a" in fc:
            s = sum(i)
            if f["prev"] is not None:
                f["q"] += 0.5 * (s + f["prev"][1]) * (t - f["prev"][0])
            f["prev"] = (t, s)
            acc, w = f["acc"], fc["avg_us"] * 1e-6
            acc.append((t, f["q"]))
            while len(acc) > 1 and acc[1][0] <= t - w:
                acc.popleft()
            if t - acc[0][0] >= w and (f["q"] - acc[0][1]) / (t - acc[0][0]) > fc["iavg_a"]:
                return self.fault_trip("avg", None, (f["q"] - acc[0][1]) / (t - acc[0][0]))

    def apply(self, j, level, meta):
        cfg, p, plant, nv, mon, st, mlo, ovl = self.cfg, self.p, self.plant, self.nv, self.mon, self.st, self.mlo, self.ovl
        to_lsb, na = self.to_lsb, self.na
        k = j % N
        if self.fault is not None and "i_a" in self.fault and j < N and not level and self.hs_on[k]:
            self.fault_count(k)                                  # A259 (before the limit's bookkeeping)
        if self.ocp is not None and j < N:                        # A253
            if meta.get("ocp"):                                  # (run_window drops it if the on-time ended first)
                self.ocp_done[k] = True
                self.ocp_log.append({"t_s": plant.t, "phase": k + 1, "i_a": float(plant.y[nv + k])})
                self.ocp_count(k, True)
            elif not level and self.ocp_done[k]:
                return                                           # the controller's own turn-off, after the limit's
            elif level:
                self.ocp_done[k] = False; self.ocp_armed[k] = True; self.ocp_probe[k] = None
            else:                                                # the controller's own: clean unless a suspended
                self.ocp_count(k, self.ocp_probe[k] is not None and self.ocp_probe[k] <= plant.t)   # limit would cut it
            self.hs_on[k] = bool(level)
        if level and j in self.gated and plant.gl[k]:            # A164: counted at the channel's start (shoot_check)
            ovl["cmd"] += 1
        elif level and (plant.gl[k] if j < N else plant.gh[k]):   # A91: turn-on against a conducting complement
            ovl["count"] += 1
            if ovl["first"] is None:
                ovl["first"] = {"t_s": plant.t, "phase": k + 1, "switch": "SH" if j < N else "SL", "mode_p": st["mode_p"]}
            if cfg.get("stop_on_overlap", 0):
                ovl["stop"] = True
        dbg = self.dbg
        if dbg and dbg[0] * 1e-6 <= plant.t <= dbg[1] * 1e-6:
            self.edges_log.append({"t_s": plant.t, "j": j, "level": int(level), "mode_p": st["mode_p"],
                                   "vds": [round(plant.vds(q), 3) for q in range(2 * N)],
                                   "i": [round(float(x), 2) for x in plant.y[nv:]], "gh": list(plant.gh), "gl": list(plant.gl)})
        if j < N and level:                     # high-side turn-on edge
            v = plant.vds(k)
            rec = {"t_s": plant.t, "phase": k + 1, "how": meta["how"], "vds_v": float(v),
                   "i_a": float(plant.y[nv + k])}
            self.turnons.append(rec)
            how_ok = meta["how"] == 0 or (meta["how"] == 3 and cfg.get("learn_at_restart", 0))
            learn = how_ok and mon.vmin_set[k]

            def measure(rec=rec, k=k, learn=learn, deferred=False):
                if deferred:                                     # A164: armed by now if a lead put the command
                    learn = how_ok and mon.vmin_set[k]           # before the low side's turn-off
                if learn:
                    # early: the minimum was lowered by the step that landed on this edge (node still falling),
                    # the same test as A75's "Vds at the edge below the minimum of the previous steps"
                    tv, vm = float(mon.t_vmin[k]), float(mon.vmin[k])
                    early = abs(tv - plant.t) < 1e-15 and tv > self.t_lo_act[k]
                    dip = vm < self.v_lo[k] - self.v_hys and tv > self.t_lo_act[k]
                    err = 0 if early else max(0, to_lsb(plant.t - tv))      # A92: edge - valley
                    pos = self.pos_a is not None and self.i_lo_act[k] > self.pos_a    # A236, A242
                    rev = rec["vds_v"] <= 0.0                                     # A245: at the command
                    self.meas_m[k] = (early, not early and not dip, max(0, to_lsb(tv - self.t_lo_act[k])), err, pos, rev)
                    rec["early"] = bool(early); rec["err_s"] = None if early else plant.t - tv
                    if self.pos_a is not None:
                        rec["lo_pos"] = bool(pos)
                if deferred:                                     # A163: taken at the physical turn-on
                    rec["t_act_s"] = plant.t; rec["vds_act_v"] = float(plant.vds(k))
                mon.vmin_set[k] = 0

            gm = plant.gm
            if gm is not None and j in gm.st and self.gate_meas_act and v > 0.0:
                gm.next_cb[j] = lambda m=measure: m(deferred=True)    # A163: run by the gate model at activation
            else:
                measure()
            if self.dep_on and k == 0 and meta["how"] == 0:              # A132: the V_DS comparator at the edge
                self.meas_v = bool(v > self.v_set)
            if k == 0:
                self.section()
        if j < N and not level:                 # A89: high-side turn-off edge starts the zero-crossing TDC
            if k == 0 and self.snap_win and any(a * 1e-6 <= plant.t <= b * 1e-6 for a, b in self.snap_win):
                self.snaps.append(self.snapshot())               # A205 (read-only)
            mon.hoff_set[k] = 1; mon.t_hoff[k] = plant.t; mon.cross_set[k] = 0; mon.vprev_valid[k] = 0
            ib = [plant.y[c] for a, c in enumerate(plant.aux_col) if plant.aux_k[a] == k]   # A101: and its branch
            self.highoffs.append({"t_s": plant.t, "phase": k + 1, "i_a": float(plant.y[nv + k]),
                                  "i_aux_a": float(ib[0]) if ib else 0.0})
            if self.loop_col[k] is not None:                            # A144: the switch's own current
                self.highoffs[-1]["i_loop_a"] = float(plant.y[self.loop_col[k]])
        if j >= N and level and mon.hoff_set[k]:    # A89: low-side turn-on edge
            crossed = bool(mon.cross_set[k])
            th, tc = float(mon.t_hoff[k]), float(mon.t_cross[k])
            rel = (tc - th) if crossed else None
            self.lowons.append({"t_s": plant.t, "phase": k + 1, "vds_v": float(plant.vds(N + k)), "mode_p": st["mode_p"],
                                "crossed": crossed, "t_cross_rel_s": rel, "t_since_off_s": plant.t - th})
            if cfg.get("low_pred", 0) and st["mode_p"]:
                self.meas_l[k] = (not crossed, 0 if not crossed else max(0, to_lsb(rel)),
                                  0 if not crossed else max(0, to_lsb(plant.t - tc)))      # A92: edge - crossing
            mon.hoff_set[k] = 0; mon.cross_set[k] = 0
        if j == N and level and st.get("lo_timed"):  # A99: phase 1's low side on: measure its crossing
            mlo["armed"] = True; mlo["t"] = None
        if j == N and not level and mlo["armed"]:     # A99: its timed turn-off: report turn-off - crossing
            early = mlo["t"] is None
            mlo["report"] = (early, 0 if early else max(0, to_lsb(plant.t - mlo["t"])))
            self.lo_reports.append({"t_s": plant.t, "early": early, "err_s": None if early else plant.t - mlo["t"],
                                    "i_a": float(plant.y[nv])})
            mlo["armed"] = False
        if j >= N and not level:                # low-side turn-off edge
            i_e = float(plant.y[nv + k])
            self.lowoffs.append({"t_s": plant.t, "phase": k + 1, "i_a": i_e, "bind_cur": meta["bind"]})
            if meta["bind"] or self.cfg.get("slot_trim", 0):    # A109: also at the slots' turn-offs
                self.meas_r[k] = i_e < self.i_tgt
            self.v_lo[k] = plant.vds(k); self.t_lo_act[k] = plant.t; self.i_lo_act[k] = i_e
            if self.bal is not None:                                    # A245: the rail comparators
                r, band = self.rails()[k] - self.p.vin_at(plant.t) / N, float(self.bal.get("band_v", 1.0))
                self.meas_b[k] = (r > band, r < -band)
            mon.vmin_set[k] = 1; mon.vmin[k] = self.v_lo[k]; mon.t_vmin[k] = self.t_lo_act[k]
        plant.set_gate(j, level)

    def read_rising(self):
        """After the rising edge (read-only phase): the controller's state and the edge requests of window w."""
        c, st, lat, mlo, cfg, fb, lsb = self.ctl, self.st, self.lat, self.mlo, self.cfg, self.fb, self.lsb
        w = c.get("win_q")
        how = c.get("on_how"); bind = c.get("lo_bind_cur")
        self.trim_now = [signed(field(c.get("trim"), k, CW), CW) for k in range(N)]
        if self.dep_on:                                                  # A132: the target follows dep
            d = signed(c.get("dep"), 8)
            self.i_tgt = self.i_tgt0 - d * self.lsb_a
            if not self.dep_log or self.dep_log[-1][1] != d:
                self.dep_log.append((w * lsb, d))
        if self.sink_on:                                                 # A238: the sink target while sink is set
            snk = bool(c.get("sink"))
            self.i_tgt = self.i_sink if snk else self.i_tgt0
            if snk != self.sink_now:
                self.sink_log.append((w * lsb, int(snk))); self.sink_now = snk
        st["ton"] = c.get("ton_now")
        if c.get("mode_p") and not st["mode_p"]:
            st["t_mode_p"] = w * lsb
        st["mode_p"] = c.get("mode_p")
        if cfg.get("lo_pred", 0):                                # A99
            st["lo_timed"] = c.get("lo_timed1")
            if st["lo_timed"] and mlo["t_timed"] is None:
                mlo["t_timed"] = w * lsb
        if c.get("arm1"):
            lat["armed"] = True
        else:
            lat["armed"] = False; lat["fired"] = False
        lat["dt0"] = field(c.get("dt_pred"), 0, TW)
        if self.skip_on:                                         # A216
            self.fe_inh = bool(c.get("skip1"))
            self.res_lo = bool(c.get("res1"))                    # A217
            if c.get("smp"):                                     # a tick: the ADC samples where a turn-on would land
                heapq.heappush(self.pend, (w * lsb + self.t_drv, self.seq[0], -1, 0, None)); self.seq[0] += 1
        if self.ph_floor or self.zcd_on:                         # A133, A220
            arm, dts = c.get("arm_n"), c.get("dt_pred")
            for k in range(1, N):
                f = self.flat[k]
                if field(arm, k, 1):
                    f["armed"] = True
                else:
                    f["armed"] = False; f["fired"] = False
                f["dt0"] = field(dts, k, TW)
        gh_ev, gh_lvl, gh_fine = c.get("gh_ev"), c.get("gh_lvl"), c.get("gh_fine")
        gl_ev, gl_lvl, gl_fine = c.get("gl_ev"), c.get("gl_lvl"), c.get("gl_fine")
        for k in range(N):
            for gate, ev, lvl, fine in (("H", gh_ev, gh_lvl, gh_fine), ("L", gl_ev, gl_lvl, gl_fine)):
                if field(ev, k, 1):
                    t_cmd = (w + field(fine, k, fb)) * lsb
                    j = k if gate == "H" else N + k
                    meta = {"how": field(how, k, 3), "bind": bool(field(bind, k, 1))}
                    lv = field(lvl, k, 1)
                    ld = self.lead_s(j, lv, gate == "H" and bool(lv) and meta["how"] == 0)
                    heapq.heappush(self.pend, (self.t_apply(t_cmd, j, ld), self.seq[0], j, lv, meta))
                    self.seq[0] += 1
        return w

    def write_falling(self):
        """After the falling edge: one-cycle measurement pulses from the previous window, the ADC sample, the handover
        request, the load and the branch arming."""
        c, cfg, lat, mlo, p, plant = self.ctl, self.cfg, self.lat, self.mlo, self.p, self.plant
        mv = me = mf = mp = mr = rv = rb = 0; mtv = [0] * N; merr = [0] * N
        for k, (early, flat, tv, err, pos, rev) in self.meas_m.items():
            mv |= 1 << k; me |= int(early) << k; mf |= int(flat) << k; mp |= int(pos) << k; mtv[k] = tv; merr[k] = err
            mr |= int(rev) << k                                                   # A245
        for k, below in self.meas_r.items():
            rv |= 1 << k; rb |= int(below) << k
        ml_v = ml_e = 0; ml_t = [0] * N; ml_r = [0] * N             # A89: zero-crossing reports (A92: + error)
        for k, (early, tv, err) in self.meas_l.items():
            ml_v |= 1 << k; ml_e |= int(early) << k; ml_t[k] = tv; ml_r[k] = err
        self.meas_l.clear()
        c.set("ml_valid", ml_v); c.set("ml_early", ml_e); c.set("ml_tv", pack(ml_t, TW))
        c.set("ml_err", pack(ml_r, TW)); c.set("m_err", pack(merr, TW))
        if cfg.get("lo_pred", 0):                                # A99: one-cycle crossing report
            rep = mlo["report"]; mlo["report"] = None
            c.set("mlo_valid", int(rep is not None))
            c.set("mlo_early", int(rep[0]) if rep else 0)
            c.set("mlo_err", rep[1] if rep else 0)
        bv = bh = bl = 0
        for k, (hi, lo) in self.meas_b.items():                       # A245
            bv |= 1 << k; bh |= int(hi) << k; bl |= int(lo) << k
        self.meas_m.clear(); self.meas_r.clear(); self.meas_b.clear()
        if self.bal is not None:
            c.set("b_valid", bv); c.set("b_hi", bh); c.set("b_lo", bl)
        c.set("m_valid", mv); c.set("m_early", me); c.set("m_flat", mf); c.set("m_tv", pack(mtv, TW))
        c.set("m_pos", mp)                                             # A236
        c.set("m_rev", mr)                                             # A245
        c.set("r_valid", rv); c.set("r_below", rb)
        if self.dep_on:                                              # A132: one-cycle V_DS comparator report
            c.set("v_valid", int(self.meas_v is not None)); c.set("v_high", int(bool(self.meas_v)))
            self.meas_v = None
        c.set("a_valid", int(lat["report"] is not None))
        c.set("a_tlo", lat["report"] or 0)
        lat["report"] = None
        if self.ph_floor or self.zcd_on:                         # A133, A220
            fl = self.flat
            c.set("fa_valid", sum(int(fl[k]["report"] is not None) << k for k in range(N)))
            c.set("fa_tlo", pack([fl[k]["report"] or 0 for k in range(N)], TW))
            for f in fl:
                f["report"] = None
        c.set("adc_valid", int(bool(self.adc)))
        c.set("adc_code", self.adc[-1] if self.adc else 0)
        self.adc.clear()
        c.set("vin_valid", int(bool(self.adc_vin)))                       # A128
        c.set("vin_code", self.adc_vin[-1] if self.adc_vin else 0)
        self.adc_vin.clear()
        c.set("hand_req", int(plant.t >= p.t_hand or self.hand["lat"]))   # A186: or the Vo-triggered request
        plant.load_on = plant.t >= p.t_load and (self.t_load_off is None or plant.t < self.t_load_off)   # A237
        if self.short is not None:                                   # A259
            r = self.r_short if self.t_short[0] <= plant.t < self.t_short[1] else self.r_base
            if r != p.r_load:
                plant.set_r_load(r)
                self.short_log.append({"t_s": plant.t, "r_ohm": r})
        if self.en["t"] is None and plant.t >= self.t_en:        # A102: arm the branches (each starts at its
            plant.aux_armed = [True] * self.na; self.en["t"] = plant.t   # next low-side turn-off)

    def run_window(self, t_win_end):
        """The plant through the window, applying the pending edges at their times. False after a shoot-through stop."""
        pend = self.pend
        while pend and pend[0][0] < t_win_end:
            ta, _, j, lvl, meta = heapq.heappop(pend)
            if self.fault is not None and self.flt["block"] is not None and ta >= self.flt["block"] and j != -2:
                continue                                         # A259: blocked by the trip (no step to its time)
            # A253: the pulse ended first; A256: the limit is suspended (A259: its fault level's cut still acts)
            if meta and meta.get("ocp") and (not self.hs_on[j] or (self.ocp_susp and not meta.get("flt"))):
                if self.hs_on[j]:
                    self.ocp_probe[j] = ta                       # suspended after it was scheduled: counted only
                continue                                         # (no step to its time)
            self.integrate_to(ta)
            if j == -2:                                         # A259: the trip's shutdown
                self.fault_off()
                continue
            if j < 0:                                           # A216: a paused module's tick
                self.section(tick=True)
                continue
            self.apply(j, lvl, meta)
            if self.gated:
                self.shoot_check()
            if self.ovl["stop"]:                                # A91: no integration through a shoot-through
                return False
        self.integrate_to(t_win_end)
        if self.gated:
            self.shoot_check()
        return not self.ovl["stop"]

    def shoot_check(self):
        """A164: a gate-driven high side whose channel started while its low side conducted is a shoot-through."""
        n = sum(self.plant.gm.stats["shoot_on"])
        if n > self.ovl["shoot"]:
            self.ovl["count"] += n - self.ovl["shoot"]; self.ovl["shoot"] = n
            if self.ovl["first"] is None:
                self.ovl["first"] = {"t_s": self.plant.t, "phase": None, "switch": "SH", "mode_p": self.st["mode_p"]}
            if self.cfg.get("stop_on_overlap", 0):
                self.ovl["stop"] = True

    def sample(self):
        """The comparators at the window end."""
        plant, nv, mon, c = self.plant, self.nv, self.mon, self.ctl
        if self.fault is not None:                                   # A259
            self.fault_check()
        ci = czl = czh = cva = 0
        for k in range(N):
            ci |= int(plant.y[nv + k] <= self.i_tgt + self.trim_now[k] * self.lsb_a) << k
            czl |= int(plant.vds(N + k) <= 0.0) << k
            czh |= int(plant.vds(k) <= 0.0) << k
            if mon.vmin_set[k]:
                cva |= int(plant.vds(k) >= float(mon.vmin[k]) + self.v_hys) << k
        c.set("cmp_i", ci); c.set("cmp_zl", czl); c.set("cmp_zh", czh); c.set("cmp_valley", cva)
        if self.ocp is not None:                                     # A253: the limit's comparator
            t1, i1 = plant.t, [float(plant.y[nv + k]) for k in range(N)]
            if self.ocp_prev is not None:
                t0, i0 = self.ocp_prev
                for k in range(N):
                    if self.hs_on[k] and self.ocp_armed[k] and i1[k] >= self.ocp_thr:
                        ta = ocp_cross(t0, i0[k], t1, i1[k], self.ocp_thr) + self.ocp_t + self.t_drv
                        if self.ocp_susp:
                            self.ocp_probe[k] = ta                       # A256: suspended, the pulse is only counted
                        else:
                            heapq.heappush(self.pend, (ta, self.seq[0], k, 0, {"how": None, "bind": False, "ocp": True}))
                            self.seq[0] += 1
                        self.ocp_armed[k] = False
            self.ocp_prev = (t1, i1)

    def result(self, wall_s):
        """The run record."""
        c, cfg, plant, lsb, st, lat, mlo, ovl, p, na = self.ctl, self.cfg, self.plant, self.lsb, self.st, self.lat, self.mlo, self.ovl, self.p, self.na
        keep_n = int(cfg.get("records_last", 1000))                      # A100: longer records on request
        out = {"cfg": cfg, "t_end_s": plant.t, "steps": plant.steps, "wall_s": wall_s,
               "late_fires": [field(c.get("late_fires"), k, 16) for k in range(N)],
               "trim_final": [signed(field(c.get("trim"), k, CW), CW) for k in range(N)],
               "dt_pred_final_ns": [field(c.get("dt_pred"), k, TW) * lsb * 1e9 for k in range(N)],
               "t_mode_p_s": st["t_mode_p"], "ton_final_lsb": c.get("ton_now"), "lsb_s": lsb,
               "vds_max_v": np.maximum(self.vmax_all, plant._vmax).tolist() if self.vds_win else plant.vds_max,
               "ipk_a": plant.ipk, "async_fires": lat["fires"],
               "sections": self.sections, "turnons_last": self.turnons[-keep_n:], "lowoffs_last": self.lowoffs[-keep_n:],
               "dtl_final_ns": [field(c.get("dtl"), k, TW) * lsb * 1e9 for k in range(N)],     # A89
               **({"bal_final_ns": [signed(field(c.get("bal"), k, TW), TW) * lsb * 1e9 for k in range(N)]}
                  if self.bal is not None else {}),                                            # A245
               "edges_log": self.edges_log, "driver": self.drv, "overlaps": ovl["count"], "first_overlap": ovl["first"],
               "status": "OVERLAP_STOP" if ovl["stop"] else "COMPLETED", "lowons_last": self.lowons[-keep_n:],
               "plant_flags": {"nonlinear_coss": p.nonlinear_coss, "rev_drop": p.rev_drop, "rev_vf": p.rev_vf, "rev_r": p.rev_r}}
        if cfg.get("lo_pred", 0):                                    # A99
            out.update(t_lo_timed_s=mlo["t_timed"], dlo1_final_lsb=c.get("dlo1"), lo_reports_last=self.lo_reports[-keep_n:])
        out["highoffs_last"] = self.highoffs[-keep_n:]               # A101
        if self.ocp is not None:
            out["ocp_fires"] = self.ocp_log                          # A253
            if self.ocp_n:
                out["ocp_susp"] = self.ocp_susp_log                  # A256
        if self.snap_win:                                            # A205: the snapshots and the circuit they belong to
            out["snaps"] = self.snaps
            out["snap_circuit"] = {k: getattr(p, k) for k in (
                "n", "vin", "L", "R", "cs", "co", "load_kind", "r_load", "i_load", "t_load", "i_step", "t_step", "vin_step",
                "t_vstep", "t_vslew", "t_ramp", "n_high", "n_low", "loop_l", "loop_rp", "gate_r_on", "gate_r_off",
                "gate_v_on", "gate_l_cs", "gate_temp", "gate_dk2", "gate_cg_scale", "rev_vf", "rev_r")}
            if p.gate_r_on_ls >= 0.0 or p.gate_zvs_edge or p.gate_miller or p.r_sw:   # A206
                out["snap_circuit"].update(gate_r_on_ls=p.gate_r_on_ls, gate_zvs_edge=p.gate_zvs_edge,
                                           gate_miller=p.gate_miller, r_sw=list(p.r_sw))
        if self.hand_vo is not None:                                 # A186
            out["t_hand_req_s"] = self.hand["t"]
        if self.skip_on:                                                 # A216
            out["skip_ticks"] = self.ticks
        if self.zcd_on:                                                  # A220: (t, phase) of each zero-current turn-off
            out["zcd_fires"] = [f["fires"] for f in self.flat]
            out["zcd_log"] = self.ph_log
        if self.gated:                                               # A164
            out["overlaps_cmd"] = ovl["cmd"]
        if self.short is not None:                                   # A259
            out["short_log"] = self.short_log
        if self.fault is not None:                                   # A259
            out["fault"] = None if self.flt["rec"] is None else dict(self.flt["rec"], vds_max_after_v=self.flt["vds"],
                                                                       i_max_after_a=self.flt["imax"])
            out["fault_trace"] = self.flt["trace"]
        if self.dep_on:                                              # A132
            out["dep_log"] = self.dep_log
        if self.sink_on:                                             # A238
            out["sink_log"] = self.sink_log
        if self.ph_floor:                                            # A133
            out["ph_floor_fires"] = [f["fires"] for f in self.flat]
            out["ph_floor_log"] = self.ph_log
        if cfg.get("slot_trim", 0):                                  # A109
            out["slot_ofs_final_lsb"] = [signed(field(c.get("slot_ofs"), k, TW), TW) for k in range(N)]
        if p.loop_phases:                                            # A144
            out["loop_params"] = {"phases": list(p.loop_phases), "l_h": p.loop_l, "rp_ohm": p.loop_rp}
        if p.r_sw:                                                   # A206
            out["r_sw_ohm"] = list(p.r_sw)
        if plant.edges:                                              # A145
            out["edge_params"] = {"didt_off_a_s": p.edge_didt_off, "didt_on_a_s": p.edge_didt_on}
            out["edge_stats"] = plant.edge_stats
        if plant.gm is not None:                                     # A163
            out["gate_params"] = {k: getattr(p, k) for k in ("gate_dev", "gate_switches", "gate_r_on", "gate_r_off",
                                                             "gate_v_on", "gate_l_cs", "gate_temp", "gate_dk2",
                                                             "gate_cg_scale", "gate_v_hand")}
            out["gate_params"]["gate_switches"] = list(p.gate_switches)
            out["gate_params"]["meas"] = "act" if self.gate_meas_act else "cmd"
            if p.gate_il:                                            # A170
                out["gate_params"].update(gate_il=p.gate_il, gate_t_il=p.gate_t_il)
            if p.gate_r_on_ls >= 0.0 or p.gate_zvs_edge or p.gate_miller:   # A206
                out["gate_params"].update(gate_r_on_ls=p.gate_r_on_ls, gate_zvs_edge=p.gate_zvs_edge,
                                          gate_miller=p.gate_miller)
            out["gate_stats"] = plant.gm.summary()
            out["gate_offs_last"] = [{"t_s": a, "phase": b, "i_act_a": c, "i_max_a": d} for a, b, c, d in plant.gm.off_log]
            if self.snap_win:                                        # A205: when the interlock held which gate
                out["gate_holds_last"] = [{"t_hold_s": a, "switch": b, "t_release_s": c} for a, b, c in plant.gm.hold_log]
        if na:
            out["aux_params"] = {"phases": list(p.aux_phases), "l_h": p.aux_l, "r_ohm": p.aux_r, "c_f": p.aux_c,
                                 "vm0_v": self.vm0, "valley_zero": int(self.mon.vmin_zero), "t_en_us": self.t_en * 1e6,
                                 "t_armed_s": self.en["t"]}
        return out


def write_out(cfg_path, cfg, out):
    dest = Path(os.environ.get("COSIM_OUT") or (cfg_path.parent / cfg["out"]))
    text = json.dumps(out)
    if dest.suffix == ".gz":
        with gzip.open(dest, "wt") as fh:
            fh.write(text)
    else:
        dest.write_text(text)


async def cosim_multi(dut, cfg_path, cfg, ref):
    """M modules (C3) on one output: each module is a ModuleSim with the single-module plant (its own Co and load);
    after every window the output nodes are joined by charge conservation (plant.join_nodes: the
    Co-weighted mean; the plain mean when the Co are equal). The master
    (module 0) runs the voltage loop; the system broadcasts its Ton to the slaves (cfg_ext_ton) and gives slave m's
    phase 1 the slot t_ref + m T / (M N) after each master turn-on, T the master's last period (the mean of its last
    two once three turn-ons are seen; cfg t0 before), the reference id its t_ref. With cfg "slot_lo" (C02) the reference
    is the master's phase-1 low-side turn-off instead (t_lo1, both slot base and id), so each slave is the master
    shifted by m T / (M N). cfg "module_circuit" (list, one dict per module) adds per-module circuit values; a load
    step's i_a is the system's, shared equally."""
    n_mod = int(cfg["modules"])
    cache = {}
    mods = []
    for m in range(n_mod):
        cm = dict(cfg)
        circ = dict(cfg.get("circuit") or {})
        circ.update((cfg.get("module_circuit") or [{}] * n_mod)[m] or {})
        cm["circuit"] = circ
        if cfg.get("load_step"):
            cm["load_step"] = dict(cfg["load_step"], i_a=float(cfg["load_step"]["i_a"]) / n_mod)
        if cfg.get("load_pulse"):                                 # A240: shared alike
            lp = cfg["load_pulse"]
            cm["load_pulse"] = dict(lp, **{k: float(lp[k]) / n_mod for k in ("i_lo_a", "i_hi_a", "slew_a_us")})
        if m > 0:
            cm["vloop"] = 0
            if cm.get("driver"):                                  # each module its own jitter sequence
                cm["driver"] = dict(cm["driver"], seed=int(cm["driver"].get("seed", 1)) + 1000 * m)
        mods.append(ModuleSim(cm, make_params(cm, ref), MultiCtl(dut, m, n_mod, cache), first_high=(m == 0)))
    cocotb.start_soon(Clock(dut.clk, cfg["t_clk_ns"], unit="ns").start())
    for mod in mods:
        mod.configure()
    for mod in mods[1:]:
        mod.ctl.set("cfg_ext_ton", 1)
    flush_writes(dut, cache)
    await ClockCycles(dut.clk, 3)
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    for mod in mods:
        mod.start()
    for mod in mods[1:]:                                         # A186: one handover request for the system
        mod.hand = mods[0].hand
    flush_writes(dut, cache)
    t_end = float(os.environ.get("COSIM_T_END_US", cfg["t_end_us"])) * 1e-6
    t0w = time.time()
    master = mods[0]
    nn = n_mod * N
    slot_lo = int(cfg.get("slot_lo", 0))                         # C02
    threads = int(os.environ.get("COSIM_THREADS", "1"))          # execution only: plants integrated in parallel
    pool = ThreadPoolExecutor(max_workers=min(threads, n_mod)) if threads > 1 else None
    sync = {"t_ref": None, "hist": [], "period": master.to_lsb(cfg["t0_ns"] * 1e-9)}
    eq = {"max_v": 0.0, "sum_v": 0.0, "n": 0}
    while master.plant.t < t_end and not any(md.ovl["stop"] for md in mods):
        await RisingEdge(dut.clk)
        await ReadOnly()
        cache[READS] = {}
        ws = [md.read_rising() for md in mods]
        w = ws[0]
        ton_m = master.st["ton"]
        t_ref = master.ctl.get("t_ref")
        t_lo1 = master.ctl.get("t_lo1") if slot_lo else None
        if t_ref != sync["t_ref"]:                               # a master turn-on: the slaves' new slots
            if sync["t_ref"] is not None:
                sync["hist"].append((t_ref - sync["t_ref"]) % (1 << TW))
                h = sync["hist"]
                sync["period"] = h[-1] if len(h) < 2 else (h[-1] + h[-2]) // 2
            sync["t_ref"] = t_ref
        await FallingEdge(dut.clk)
        for md in mods:
            md.write_falling()
        for m, md in enumerate(mods[1:], start=1):
            md.ctl.set("ext_ton", ton_m)
            if sync["t_ref"] is not None:
                ref_m = t_lo1 if slot_lo else sync["t_ref"]
                md.ctl.set("ext_ref", ref_m)
                md.ctl.set("ext_slot", (ref_m + (m * sync["period"]) // nn) % (1 << TW))
        t_win_end = (w + (1 << master.fb)) * master.lsb
        if pool is None:
            stop = not all([md.run_window(t_win_end) for md in mods])
        else:                                                    # the plants in parallel (the kernel releases the GIL)
            stop = not all([f.result() for f in [pool.submit(md.run_window, t_win_end) for md in mods]])
        flush_writes(dut, cache)
        if stop:
            break
        vs = [float(md.plant.y[md.i_out]) for md in mods]           # join the output nodes (charge conservation)
        v_eq = join_nodes(vs, [md.p.co for md in mods])
        dev = max(abs(v - v_eq) for v in vs)
        eq["max_v"] = max(eq["max_v"], dev); eq["sum_v"] += dev; eq["n"] += 1
        for md in mods:
            md.plant.y[md.i_out] = v_eq
        for md in mods:
            md.sample()
        flush_writes(dut, cache)
    if pool is not None:
        pool.shutdown()
    await RisingEdge(dut.clk)
    await ReadOnly()
    cache[READS] = {}
    wall = time.time() - t0w
    out = master.result(wall)
    out["modules_rest"] = [md.result(wall) for md in mods[1:]]
    out["system"] = {"modules": n_mod, "equalisation_max_v": eq["max_v"], "equalisation_mean_v": eq["sum_v"] / max(eq["n"], 1),
                     "windows": eq["n"], "status": "OVERLAP_STOP" if any(md.ovl["stop"] for md in mods) else "COMPLETED",
                     "overlaps": [md.ovl["count"] for md in mods], "ipk_a": [md.plant.ipk for md in mods]}
    out["provenance"] = dict(json.loads(os.environ.get("COSIM_PROVENANCE", "{}")),
                             plant_impl=cfg.get("plant_impl", "kernel2"), t_end_us_override=os.environ.get("COSIM_T_END_US"))
    write_out(cfg_path, cfg, out)


@cocotb.test()
async def cosim(dut):
    prof = None
    if os.environ.get("COSIM_PROFILE"):                                 # optional: cProfile of the whole run
        import cProfile
        prof = cProfile.Profile(); prof.enable()
    cfg_path, cfg, ref = load_cfg()
    if int(cfg.get("modules", 1)) > 1:                                 # C3: the M-module system
        await cosim_multi(dut, cfg_path, cfg, ref)
        if prof is not None:
            prof.disable(); prof.dump_stats(os.environ["COSIM_PROFILE"])
        return
    p = make_params(cfg, ref)
    mod = ModuleSim(cfg, p, Ctl(dut))
    cocotb.start_soon(Clock(dut.clk, cfg["t_clk_ns"], unit="ns").start())
    mod.configure()
    await ClockCycles(dut.clk, 3)
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    mod.start()
    t_end = float(os.environ.get("COSIM_T_END_US", cfg["t_end_us"])) * 1e-6
    t0w = time.time()
    plant = mod.plant
    while plant.t < t_end and not mod.ovl["stop"]:
        await RisingEdge(dut.clk)
        await ReadOnly()
        w = mod.read_rising()
        await FallingEdge(dut.clk)
        mod.write_falling()
        # plant through window [w, w + 2^fb) LSB
        if not mod.run_window((w + (1 << mod.fb)) * mod.lsb):
            break
        mod.sample()

    await RisingEdge(dut.clk)
    await ReadOnly()
    out = mod.result(time.time() - t0w)
    out["provenance"] = dict(json.loads(os.environ.get("COSIM_PROVENANCE", "{}")),
                             plant_impl=cfg.get("plant_impl", "kernel2"), t_end_us_override=os.environ.get("COSIM_T_END_US"))
    if prof is not None:
        prof.disable(); prof.dump_stats(os.environ["COSIM_PROFILE"])
    trace = mod.trace
    if trace["h"] is not None:
        Path(trace["path"]).write_text(json.dumps({"checkpoints": len(trace["digests"]), "digests": trace["digests"]}))
    write_out(cfg_path, cfg, out)
