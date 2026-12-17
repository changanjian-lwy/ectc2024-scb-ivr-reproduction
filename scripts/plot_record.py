"""Plot one co-simulation record against time and print its headline numbers.

Five panels share the time axis: input voltage, output voltage with the +-1 % band, the controller's on-time
register, the flying-capacitor ladder (C1-C3), and the current at every high-side turn-off against the 200 A budget
(gate-level records: the physical peak, gate_offs_last i_max_a, plus hollow points for turn-offs the gate record did
not log, at their command-time current; ideal-switch records: highoffs_last i_a). Dashed lines mark the start of
closed-loop control (mode P), the cfg's disturbances and a fault trip.
  python3 scripts/plot_record.py RUN.json                     # -> RUN.png next to the record
  python3 scripts/plot_record.py RUN.json --out F.png --t0 395 --t1 410     # a window in us
  python3 scripts/plot_record.py RUN.json --ref PUBLISHED.json   # also compare with a run of the same cfg
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from scb_ivr.cosim.matrix import step_stats  # noqa: E402

INK, INK2, GRID, AXIS, TEAL = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#00897b"
FONT_DIRS = ["/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts"]
I_BUDGET_A, VDS_LIMIT_V = 200.0, 40.0
UNLOGGED_MIN_A = 1.0   # the start-up's reverse-current turn-offs (|i| < 0.5 A) have no physical edge to log


def events(r):
    """(t_us, label, kind) of the record's marked instants, in time order."""
    c, ev = r["cfg"], []
    if r.get("t_mode_p_s"):
        ev.append((r["t_mode_p_s"] * 1e6, "closed loop", "loop"))
    if c.get("line_step"):
        s = c["line_step"]
        ev.append((s["t_us"], f"Vin {s['dv']:+g} V in {s['slew_us']:g} \u00b5s", "step"))
    for key in ("load_step", "load_step2"):
        if c.get(key):
            ev.append((c[key]["t_us"], f"load {c[key]['i_a']:+g} A", "step"))
    if c.get("load_pulse"):
        p = c["load_pulse"]
        ev.append((p["t_us"], f"load pulses {p.get('f_khz', 0):g} kHz", "step"))
    if c.get("short"):
        ev.append((c["short"]["t_us"], f"short {c['short']['r_mohm']:g} m\u03a9", "short"))
    if r.get("fault"):
        ev.append((r["fault"]["t_s"] * 1e6, f"trip ({r['fault']['cause']})", "trip"))
    return sorted(ev)


def turn_offs(r):
    """(t_us, current A, phase, source, logged) of every recorded high-side turn-off. Gate-level records give the
    physical peak (gate_offs_last i_max_a). A turn-off commanded while its turn-on edge is still active has no entry
    there: the edge ends only once V_DS falls below the gate model's hand-over level, which a high conducting current
    (a short without the trip) prevents. Such a turn-off comes from highoffs_last at its command-time current, with
    logged False. Ideal-switch records: highoffs_last i_a."""
    h = r.get("highoffs_last", [])
    th = np.array([e["t_s"] for e in h]) * 1e6
    ih = np.array([e["i_a"] for e in h])
    ph = np.array([e["phase"] for e in h], dtype=int)
    if not r.get("gate_offs_last"):
        return th, ih, ph, "turn-off current (ideal switch)", np.ones(len(h), bool)
    g = r["gate_offs_last"]
    tg = np.array([e["t_s"] for e in g]) * 1e6
    ig = np.array([e["i_max_a"] for e in g])
    pg = np.array([e["phase"] for e in g], dtype=int)
    gap = np.zeros(len(h), bool)                   # no physical edge of the same phase within 30 ns of the command
    for p in np.unique(ph):
        a, k = np.sort(tg[pg == p]), np.flatnonzero(ph == p)
        j = np.searchsorted(a, th[k] - 1e-6)
        found = (j < len(a)) & (a[np.minimum(j, len(a) - 1)] <= th[k] + 0.03) if len(a) else np.zeros(len(k), bool)
        gap[k[~found]] = True
    gap &= ih > UNLOGGED_MIN_A
    if not gap.any():
        return tg, ig, pg, "gate-level turn-off peak", np.ones(len(g), bool)
    t, i, p = np.concatenate([tg, th[gap]]), np.concatenate([ig, ih[gap]]), np.concatenate([pg, ph[gap]])
    logged = np.concatenate([np.ones(len(g), bool), np.zeros(int(gap.sum()), bool)])
    o = np.argsort(t, kind="stable")
    return t[o], i[o], p[o], "gate-level turn-off peak", logged[o]


def plant_text(c):
    lf = c.get("circuit", {}).get("L")
    parts = [f"gate-level devices ({c['gate'].get('dev', '?')})" if c.get("gate") else "ideal switches"]
    if c.get("loop"):
        parts.append(f"loop {c['loop'].get('l_ph', 0):g} pH")
    if lf:
        parts.append(f"L {lf * 1e9:.2f} nH")
    return ", ".join(parts)


def summary(r, name):
    """Headline numbers and the budget checks, one line each."""
    c = r["cfg"]
    t, i, ph, src, logged = turn_offs(r)
    ev = events(r)
    out = [f"record     {name}  ({r.get('status')}, {r['t_end_s'] * 1e6:.1f} us simulated in {r.get('wall_s', 0):.0f} s)",
           f"plant      {plant_text(c)}"]
    if r.get("t_mode_p_s"):
        out.append(f"control    closed loop from {r['t_mode_p_s'] * 1e6:.1f} us")
    if len(i):
        k = int(np.argmax(i))
        ok = "yes" if i[k] <= I_BUDGET_A else "NO"
        how = src if logged[k] else "current at the turn-off command, no gate record"
        out.append(f"peak       {i[k]:.1f} A  (phase {ph[k]} at {t[k]:.2f} us, {how})"
                   f"   <= {I_BUDGET_A:.0f} A: {ok}")
    if not logged.all():
        out.append(f"gate rec.  {int((~logged).sum())} high-side turn-offs from {t[~logged][0]:.2f} us not logged (commanded"
                   f" during their turn-on edge), taken at the command; largest phase current {r['ipk_a']:.1f} A")
    vds = max(r.get("vds_max_v") or [0.0])
    out.append(f"V_DS max   {vds:.1f} V   <= {VDS_LIMIT_V:.0f} V: {'yes' if vds <= VDS_LIMIT_V else 'NO'}")
    out.append(f"overlaps   {r.get('overlaps', 0)} (shoot-through events)")
    step = next((e for e in ev if e[2] == "step"), None)
    if step:
        s = step_stats(r, step[0] * 1e-6, c.get("vref_v", 1.0))
        back = s["back_within_1pct_us"]
        out.append(f"Vo         after '{step[1]}': {s['extreme_mv']:+.1f} mV at most, back within 1 % in "
                   + ("never" if back == float("inf") else f"{back:.1f} us"))
    short = next((e for e in ev if e[2] == "short"), None)
    trip = next((e for e in ev if e[2] == "trip"), None)
    if short:
        if trip:
            f = r["fault"]
            out.append(f"fault      {short[1]} at {short[0]:.1f} us -> trip ({f['cause']}) {trip[0] - short[0]:.2f} us later,"
                       f" every switch off; after it <= {f['i_max_after_a']:.1f} A, V_DS <= {f['vds_max_after_v']:.1f} V")
        else:
            after = i[t >= short[0]]
            out.append(f"fault      {short[1]} at {short[0]:.1f} us, no trip: up to "
                       f"{after.max() if len(after) else float('nan'):.1f} A after it")
    return out


def compare(r, ref, name):
    """Lines comparing a record with a reference run: cfg, high-side turn-off times and currents, Vo."""
    p, q = r.get("provenance", {}), ref.get("provenance", {})
    out = [f"reference  {name} (commit {q.get('git_commit', '?')[:7]}; this run {p.get('git_commit', '?')[:7]}),"
           f" same cfg: {'yes' if p.get('cfg_sha256') == q.get('cfg_sha256') else 'NO'}"]
    t, i, _, _, _ = turn_offs(r)
    tq, iq, _, _, _ = turn_offs(ref)
    if len(t) == len(tq) and np.array_equal(t, tq):
        out.append(f"           {len(t)} of {len(t)} high-side turn-offs at identical times;"
                   f" largest current difference {np.max(np.abs(i - iq)):.1e} A")
    else:                                          # currents of turn-offs at different times are not comparable
        n = min(len(t), len(tq))
        d = np.flatnonzero(t[:n] != tq[:n])
        out.append(f"           {len(t)} vs {len(tq)} high-side turn-offs; the first {d[0] if len(d) else n}"
                   f" at identical times")
    a = np.array([x["vo"] for x in r["sections"]])
    b = np.array([x["vo"] for x in ref["sections"]])
    if len(a) == len(b):
        out.append(f"           largest Vo difference {np.max(np.abs(a - b)):.1e} V over {len(a)} samples")
    return out


def font():
    from matplotlib import font_manager
    for d in FONT_DIRS:
        for f in Path(d).glob("Calibri*.ttf") if Path(d).is_dir() else []:
            font_manager.fontManager.addfont(str(f))
    names = {f.name for f in font_manager.fontManager.ttflist}
    return "Calibri" if "Calibri" in names else "DejaVu Sans"


def plot(r, name, out, t0=None, t1=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": font(), "font.size": 13, "axes.edgecolor": AXIS, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.titlecolor": INK})
    s, tr = r["sections"], r.get("fault_trace") or []     # after a trip the record goes on in fault_trace
    ts = np.array([x["t_s"] for x in s] + [x["t_s"] for x in tr]) * 1e6
    vin = np.array([x["vin_v"] for x in s] + [s[-1]["vin_v"]] * len(tr))
    vo = np.array([x["vo"] for x in s] + [x["vo"] for x in tr])
    vcs = np.array([x["vcs_v"] for x in s] + [x["vcs"] for x in tr])
    ton = np.array([x["ton_lsb"] * r["lsb_s"] * 1e9 for x in s] + [np.nan] * len(tr))
    tt = np.array([x["t_s"] for x in tr]) * 1e6
    it = np.array([max(abs(v) for v in x["i"]) for x in tr])
    te, ie, _, src, lg = turn_offs(r)
    t0 = ts[0] if t0 is None else t0
    t1 = r["t_end_s"] * 1e6 if t1 is None else t1
    w = (ts >= t0) & (ts <= t1)
    if not w.any():
        raise SystemExit(f"no samples between {t0:g} and {t1:g} us (the record covers {ts[0]:.1f}-{ts[-1]:.1f} us)")
    we = (te >= t0) & (te <= t1)
    vref = r["cfg"].get("vref_v", 1.0)

    fig, ax = plt.subplots(5, 1, figsize=(13, 10), sharex=True,
                           gridspec_kw={"height_ratios": [1, 1.4, 1.1, 1.4, 1.6], "hspace": 0.12})
    for a in ax:
        a.grid(True, color=GRID, lw=0.8)
        a.set_axisbelow(True)
        for side in ("top", "right"):
            a.spines[side].set_visible(False)
    mk = {"marker": "o", "ms": 3.5} if w.sum() < 200 else {}   # a short window shows where the samples are
    ax[0].plot(ts[w], vin[w], color=TEAL, lw=2, **mk)
    ax[0].set_ylabel("Vin (V)")
    ax[1].axhspan(0.99 * vref, 1.01 * vref, color=TEAL, alpha=0.10, lw=0)
    ax[1].plot(ts[w], vo[w], color=TEAL, lw=2, **mk)
    after = vo[w & (ts >= (r.get("t_mode_p_s") or 0) * 1e6)]        # scale to closed-loop operation
    if len(after):
        lo, hi = min(after.min(), 0.99 * vref), max(after.max(), 1.01 * vref)
        pad = max(0.15 * (hi - lo), 0.003)
        ax[1].set_ylim(lo - pad, hi + pad)
    ax[1].text(1.003, 1.01 * vref, "\u00b11 %", transform=ax[1].get_yaxis_transform(), color=INK2, va="center")
    ax[1].set_ylabel("Vo (V)")
    ax[2].plot(ts[w], ton[w], color=TEAL, lw=2, **mk)
    ax[2].set_ylabel("Ton register (ns)")
    for k in range(vcs.shape[1]):
        ax[3].plot(ts[w], vcs[w, k], color=TEAL, lw=2, **mk)
        ax[3].text(1.003, vcs[w, k][-1], f"C{k + 1}", transform=ax[3].get_yaxis_transform(), color=INK, va="center")
    ax[3].set_ylabel("flying caps (V)")
    ax[4].scatter(te[we & lg], ie[we & lg], s=7, color=TEAL, lw=0)
    gw = we & ~lg
    if gw.any():                                   # turn-offs with no gate record, at their command-time current
        ax[4].scatter(te[gw], ie[gw], s=16, facecolors="none", edgecolors=TEAL, lw=1.0)
        k = int(np.argmax(ie[gw]))
        right = te[gw][k] > t0 + 0.7 * (t1 - t0)
        ax[4].text(te[gw][k], ie[gw][k], "turn-offs with no gate record: current at the command  " if right else
                   "  turn-offs with no gate record: current at the command", color=INK, va="bottom",
                   ha="right" if right else "left", fontsize=12)
    wt = (tt >= t0) & (tt <= t1)
    if wt.any():
        ax[4].plot(tt[wt], it[wt], color=TEAL, lw=2)
        right = tt[wt][0] > t0 + 0.7 * (t1 - t0)
        ax[4].text(tt[wt][0], it[wt][0], "largest phase current after the trip  " if right else
                   "  largest phase current after the trip", color=INK, va="bottom", ha="right" if right else "left",
                   fontsize=12)
    ax[4].axhline(I_BUDGET_A, color=INK2, lw=1.2, ls="--")
    ax[4].text(1.003, I_BUDGET_A, f"{I_BUDGET_A:.0f} A", transform=ax[4].get_yaxis_transform(), color=INK2,
               va="center")
    ax[4].set_ylabel("current (A)" if gw.any() or wt.any() else "high-side\nturn-off (A)")
    ax[4].set_xlabel("time (\u00b5s)")
    ax[4].set_xlim(t0, t1)

    groups = []                                    # events closer than 1.5 % of the window share a label
    for tx, label, _ in (e for e in events(r) if t0 <= e[0] <= t1):
        for a in ax:
            a.axvline(tx, color=INK2, lw=1, ls=(0, (4, 3)))
        if groups and tx - groups[-1][1] < 0.015 * (t1 - t0):
            groups[-1][2] += f" \u2192 {label} after {tx - groups[-1][1]:.2f} \u00b5s"
        else:
            groups.append([tx, tx, label])
    row, prev = 0, -np.inf                         # a label within 30 % of the previous one goes one row up
    for tx, _, label in groups:
        row = 1 - row if tx - prev < 0.3 * (t1 - t0) else 0
        prev = tx
        right = tx > t0 + 0.7 * (t1 - t0)
        ax[0].text(tx, 1.04 + 0.3 * row, (label + " ") if right else (" " + label),
                   transform=ax[0].get_xaxis_transform(), color=INK, ha="right" if right else "left",
                   va="bottom", fontsize=12)
    fig.suptitle(f"{name}   |   {plant_text(r['cfg'])}   |   current panel: {src}", x=0.07, ha="left",
                 fontsize=13, color=INK2, y=0.995)
    fig.subplots_adjust(left=0.08, right=0.94, top=0.90, bottom=0.07)
    fig.savefig(out, dpi=150)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("record", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--t0", type=float, help="window start, us")
    ap.add_argument("--t1", type=float, help="window end, us")
    ap.add_argument("--ref", type=Path, help="a run of the same cfg to compare with (e.g. the published record)")
    a = ap.parse_args()
    r = json.loads(a.record.read_text())
    print("\n".join(summary(r, a.record.name)))
    if a.ref:
        print("\n".join(compare(r, json.loads(a.ref.read_text()), a.ref.name)))
    out = a.out or a.record.with_suffix(".png")
    plot(r, a.record.name, out, a.t0, a.t1)
    print(f"figure     {out}")


if __name__ == "__main__":
    main()
