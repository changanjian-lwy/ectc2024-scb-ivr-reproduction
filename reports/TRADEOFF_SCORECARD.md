# Trade-off map - the P24 module and system, through A152, C14 and D67

2026-10-03, updated 2026-10-08 (current state, Sections 5-8). Supersedes the 2026-10-01 scorecard (A92-A100), which is
kept as Appendix A.

**Purpose:**
- record every trade-off found so far;
- show how they connect into one loop, and which links are measured;
- say which way to move when a requirement or an assumed value
  changes.

**Every number comes from a registered experiment.**
- **Conditions,** unless a row says otherwise:
  - one P24 module (4 phases, 250 W, 48 V → 1 V);
  - Verilog RTL co-simulated with A88's plant (datasheet Coss(V),
    reverse conduction), 25 C;
  - statistics over the last 200 periods.
- **Losses:** D62's middle case on each run's measured waveforms.

**Words used here:**
- **lever:** a design value we choose;
- **constraint:** pass/fail;
- **objective:** better/worse;
- **the valley margin:** I_th − i_neg, the distance from the
  negative-current target to D57's zero-voltage threshold (phase 1's
  node).

## Current state (2026-10-06)

- **Adopted and frozen, one module:** 2.5 MHz, L 2.933 nH, Cs 6 µF, i_neg 12.5 % (margin 7.9 A), timed phase-1
  turn-off with a 2 A floor, PI loop at 100 kHz, Vin feed-forward with slope gate and low-pass cap, floor_late,
  lo_learn 4 (A124, A129, A136, A137, A141, A143). **Efficiency superseded by D83 (2026-10-15):** with the HBS1 units
  [10] actually measured (IND048, 376 µΩ/nH; D72's power law joined HBS1 to an HPE1 unit) and [10]'s core-loss
  normalisation, 2.5 MHz at 25 °C without package is 84.0 % before core loss, 75.2-77.5 % at κ 1 and 59.0-63.4 % at
  [10]'s measured κ (3.07). Was: 86.6-87.7 % (D72), 90.61 % (D62 middle R/L). **D85 (2026-10-16): with the gate-level semiconductor books in place of A124's ideal-switch terms, 82.4 % / 73.9-76.1 % / 58.2-62.5 % at 25 °C (no package), 79.2 / 71.4-73.4 / 56.6-60.7 % at 85 °C; the items rose one by one, no offset hid behind D83's total. Corrected 2026-10-21: one item was counted twice, the inductor ripple at R_DC (9.38 W, in the copper and inside the core term); counted once, 58-76 % over κ 1 to 3.07.**
- **Four modules, frozen:** C12 + lo_learn 4 (C13); passive sharing needs inductor matching within about ±5 %
  (D66, C14). **Since A234 (2026-10-16) on plant V7 with the one-module final controller (no skipping): +4.8 V / 1 µs,
  +250 A, −8 V / 10 µs at 169.1 / 173.3 / 159.2 A, identical modules.**
- **Package, gate level (D79, A163-A172, 2026-10-08):** with EPC's EPC2067 model on all eight switches and the
  datasheet spread, the drive is resistances plus a driver interlock.
  - Turn-on ~3.0 Ω ± 20 % and turn-off ≤ 0.3 Ω per device; ±30 % has no single-resistor window.
  - The controller must absorb a 1.5-16 ns turn-on delay. Two pieces do that:
    - a per-board start-up trim (Vo at the handover 1.035 V);
    - a high-side turn-on lead of 8 ns, enabled over ~20 µs after the handover (A167; switched on at once it is an
      on-time step, 219 A at L × 0.7). A fixed lead removes the dt_pred ≥ 0 interlock: pre runs shot through when
      dt_pred collapsed. A per-board lead of the shortest delay − 1 ns is safe but too small after rising steps
      (A166). A signed dt_pred emulated as a pulse shift slows L × 0.7's recovery (A165).
  - With gate-driven low sides (turn-off ≤ 2.9 + 1.8 ns) that lead shoots through where dt_pred collapses (A169:
    L x 0.7, slow corner). A threshold-form driver interlock (a channel waits until its complement stops, 0.5 ns)
    removes it at no cost (A171). The gate form, which holds the gate at 0 V, serialises the delays (A170: 214 A).
    Final plant: L x 0.7 re-trimmed 199.7 A after the step (0.3 A margin), four modules 184.2 A (A172).
  - Coverage of the final plant (A173-A176, reports/FINAL_SPEC_COVERAGE.md): nominal devices on A152's whole 13-row
    matrix, the corners on +4.8 V / 1 µs, load step and falling ramps, four modules nominal / ss / ±5 % L spread
    (196.5 A). No run above 38.4 V; L x 0.7 is 199.5-201.5 A over five step phases (A174), at the 200 A edge;
    L x 0.75 / 0.8 <= 198.3 / 194.7 A (A178, nominal devices; tested points, not a range); slow devices + L x 0.75
    fail (A181: start-up 202-207 A, handover 278 A) -> tolerance per device corner. 25 C trim holds at 125 C (A181).
    Start-up rebuilt (A183-A188, adopted A188): the 400 ns mode S split the ladder on slow boards. Now mode S runs at
    200 ns with its own trim (RTL cfg_ton_s), the loop gets a bumpless seed, and the handover comes at Vo >= 1.045 V
    or 144 us. Slow L x 0.75 at 25 C: 135.7 / 161.8 / <= 192.7 A. Hot overshoot <= 48 mV. L0 handover minima lose
    5-9 mV. Slow devices at 125 C exceeded 200 A after +4.8 V / 1 us at 2 of 6 step positions with L x 0.75 and
    0.8 (A187, valley-timing limit in mode P); a 9.5 ns lead on slow boards holds all six (A191 with the 1.03 V handover request <= 196.9 A; A197 with the adopted 1.045 V <= 196.3 / 194.8 A) and
    passes their other rows, at a 25 C cost of S75 197.1 A and 3-5 mV deeper dips (A192, T23). Cold, S75 holds the same
    row: <= 195.0 A at -40 C, <= 197.8 A at 0 C (A193). Below 25 C a per-corner trim table keeps the start-up (A189 / A190:
    -40 / 0 C hold-out boards <= 166.3 A; without it slow boards reach 278 A at -40 C).
    Open, no current or voltage consequence: falling steps restart the valley prediction on phases 2-4 (needs the
    lead plus the gate-driven low sides, A176); the slow corner's post-ramp Vo dips 3-5 mV deeper. The interlock is
    idealised; its release time is a timing spec (no delay up to 8.3 ns changed a peak or V_DS). Fixed 1.0 V reference
    (8.3 ns): slow corner late +26-90 %, four modules ×2 with NEW 8 -> 82 (A174); per-board reference (1.4 ns): close
    to ideal, but -8 V late fires ~50 at 2 of 4 step positions (A177 / A179) -> release <= 1.0 ns (A179; the load
    step's spike count scatters 7-27, open). Edge loss +1.7-3.9 W per module, 0.4-1.2 efficiency points; thermal
    conclusions unchanged (D80).
  - Loop ≤ 50 pH (A168: 60 pH at 3.0 Ω gives the fast corner 40.3 V; 3.5 Ω or 75 pH / 4.0 Ω lose the slow corner's
    timing or the line step's Vo). The ramp-model window (≤ 3.2 V / L, ≥ ~20 A/ns, 125-150 pH) is superseded.
  - The slow corner (threshold, Q_G max, +20 %) holds peaks and V_DS but fires late after the handover and rising
    steps.
  - Edge power ~2.5 W per module, +1.0-1.9 W over the loss budget's ideal edges.
  - Ring Q ≤ 30 with an ideal parallel damper, physical source open (A157 / A158, D70). The lateral output copper
    is the largest loss (D65).
  - Ramp-model results (A145-A162) were judged on command-time currents; the physical peaks are 5-8 A higher.
- **Still a choice:** Section 6. **Still unknown:** Section 8. Sections 2 and 4 are the record of the comparisons
  as they were made; the 1 and 5 MHz columns stay for that reason.

## 0. In one paragraph

The design is pulled between switching loss and robustness by one
quantity, **the valley margin**:
- **Efficiency pushes i_neg up toward I_th.** The high side's hard
  turn-on loss falls to zero at I_th.
- **Transients push it down.** When a transient deepens a valley past
  I_th, the node clamps at the rail. The predictive turn-on then loses
  its target and the timing breaks down (A110 30%, A112 25%, A115).
- **The switching frequency sets I_th itself** (∝ V_rail √(C_node / L),
  L ∝ 1/f by Eq. (4)): 33.4 A at 5 MHz, 14.9 A at 1 MHz.
  - Lower f: zero voltage is cheap in ripple.
  - But the inductor's copper (∝ L) and the loop's sample delay (∝ 1/f)
    grow.
- **That closes the loop:**
  - the inductor technology decides whether a lower f pays;
  - the transient specification decides how much margin to keep;
  - the margin decides how close to I_th, and so how efficient, the
    design can run.

## 1. The levers

| # | lever | tried | current choice (2026-10-06) | evidence |
|---|---|---|---|---|
| L1 | **switching frequency / filter L** (Eq. (4), L ∝ 1/f) | 5 MHz, 1.4667 nH; 1 MHz, 7.333 nH | 2.5 MHz, 2.933 nH (A124) | A110, A115, A124, D64, D67 |
| L2 | **negative-current target i_neg** (% of the 125 A peak) | 2-30% at 5 MHz; 5-12.5% at 1 MHz | 12.5 % (margin 7.9 A, A124) | D47, A110-A115, A124 |
| L3 | **series capacitor Cs** | 0.6-8.7 µF (5 MHz); 15 µF (1 MHz) | 6 µF (A117 window, A124) | A107, A115, A117, A124 |
| L4 | **voltage-loop bandwidth** | I-only 7.5 kHz; PI 30-150 kHz | 100 kHz | A104, A115, A116, A124 |
| L5 | **phase 1's low-side turn-off** | comparator (I1); timed dlo ±1 / ADM32 (I2); dlo feed-forward | timed (I2) + 2 A floor, floor_late, lo_learn 4 | A99, A100, A105, A113, A114, A116, A118, A141, A143 |
| L6 | **slot rule, phases 2-4** | fixed; follow; 2-period average; `slot_lo`; valley trim | average + `slot_lo` | A92-A97, C02, A109 |
| L7 | **start-up sequence** | load at t = 0, handover, mode S Ton; input ramp ∝ √(L Cs); mode-S period t0 200 / 250 / 300 / 400 / 500 ns; mode S's own Ton (cfg_ton_s); loop seed; handover at 144 us or on Vo (1.03 / 1.045 V) | A103's sequence; vff seed 2 at mode P; since A188: t0 200 ns + per-board mode-S trim + bumpless seed T_ss + (kp + ki)(Vo_entry - 1 V) + handover at Vo >= 1.045 V or 144 us | A103, A107, A115, A137, C10, A152, A183-A188 |
| L8 | **modules and interleave** | 1-4 modules; T/16 grid | 4 modules, slot_lo (uniform T/16), slave_floor, vff seed 2, floor_late: C12 + lo_learn 4, frozen | C01-C13 |
| L9 | **node devices** (high + low side per phase) | 2 + 3 EPC2067 (P24 Table 3) | 2 + 3; P24 Sec. IV's 1 + 2 not run | D57 only |
| L10 | **auxiliary commutation branch** (extension) | Lr 0.75-1.25 nH | not adopted (extension) | A101, A102 |
| L11 | **capacitor ladder + clamp to the series nodes** (extension, LSCB, Tong et al. VLSI 2026) | none; diode 0.7 / 3.0 V; switch every LS interval; switch in a window opened at the step (ideal) or by a detector (0.75 / 1.5 V, 0.1-1.0 µs); C_DC 6 / 20 / 60 µF | not adopted (extension, line closed) | A180, A182 |

**Environment, not levers:**
- the input slew (bus), A106 / A108;
- the load-step size;
- the inductor technology's R/L.

## 2. The design points, scored on one table

| metric | **5 MHz, 5%, I2** (adopted: A105/C02) | 5 MHz, 20%, I2 (A110/A112) | 5 MHz, 25%, comparator (A114 c25) | 1 MHz, 10%, I2, 60 kHz (A115) | 1 MHz, 10%, comparator, 60 kHz (A116 c60) | 1 MHz, 10%, I2 + floor, Cs 6 µF (A118 f6) | **2.5 MHz, 12.5%, I2 + floor, Cs 6 µF (A124, recommended)** |
|---|---|---|---|---|---|---|---|
| **valley margin** I_th − i_neg (at 43.2 / 48 V) | 27.1 A | 8.4 A | 2.1 A | 0.95 / **2.4 A** | 0.95 / 2.4 A | 0.95 / 2.4 A, but phase 1 held at the floor | **7.9 A** |
| high-side turn-on V_DS | 8.9-9.1 V | 2.2-3.0 V | −0.13-+0.88 V | 0.9-1.9 V | 0.85-1.86 V | 1.17-2.36 V | 3.26-3.93 V |
| hard turn-on loss | 8.93 W | 0.66 W | ~0 | 0.05 W | 0.04 W | 0.05 W | 0.66 W |
| **efficiency, D62 middle / ideal inductor** | 87.92 / 88.74% | **90.17 / 91.18%** | 90.15 / ~91.2% | 88.98 / **93.57%** | 88.97 / 93.57% | 88.97 / 93.57% | **90.61 / 92.51%** |
| inductor copper (middle R/L) | 2.64 W | 3.05 W | 3.23 W | **13.78 W** | 13.8 W | 13.8 W | 5.66 W |
| **ripple per phase, peak − valley** | 140.6 A | 177.3 A | 190.0 A | 152.7 A | 152.9 A | 153.7 A | 159.0 A |
| output current pk-pk (one module) | 100.9 A | 122.6 A | 133.7 A | 107.8 A | 108.2 A | 109.2 A | 110.0 A |
| Vo ripple (Co 4.672 mF) | 0.19 mV | 0.27 mV | 0.31 mV | 1.00 mV | 1.00 mV | 1.01 mV | 0.44 mV |
| ±62.5 A load step | +11.6 / −14.7 mV, ≤ 10 µs | within the 5% design's | ≤ 11 µs | −19.9 mV / 13.7 µs; **−62.5 A runs away** | +28.0 / −28.6 mV, 16 / 22 µs | +25.6 / −19.1 mV, 32 / 13 µs | **+15.9 / −12.0 mV, 6.6 / 3.6 µs** |
| −4.8 V / 1 µs | −18.5 mV | −25.7 mV, 75 µs | +15.8 mV, 2.8 µs | **runs away (495 A)** ✗ | +94 mV, 44 µs, **206 A** ✗ | +34.9 mV, 26 µs, **201 A** ✗ (by 1 A) | 216 A ✗; with vff + slope gate 174 A (A129) |
| +4.8 V / 1 µs, peak | 207 A ✗ | 199 A | **287 A ✗** | **runs away (546 A)** ✗ | **341 A** ✗, back in 52 µs | **206 A** ✗ (by 6 A), no runaway | 218 A ✗; with vff 182 A (A128/A129) |
| ±4.8 V / 5 µs, peak | - | - | - | - | 201 A ✗ (−4.8 V, A117) | **191 / 193 A** | 174 / **210 A** ✗; with vff + gate 174 / 175 A |
| turn-off sd, 30 ps jitter (0 ps) | 0.49-0.53 A | 0.36-0.48 A | 0.59-0.68 A | 0.13-0.16 A (0.00) | not run (0.11-0.12) | 0.14-0.17 A (0.00) | 0.23-0.27 A (0.01), A129 |
| start-up peak | 170 A | 170 A | 204 A ✗ | 158 A | 158 A | 157 A | 163 A |

**Notes:**
- **"I2":** A105's timed phase-1 turn-off; **"comparator":** A105's I1.
- **The 20% and 25% rows use the 100 kHz loop.**
- **The 5 MHz 5% row** is the reference for every "within" entry.
- **✗** marks a hard-constraint miss (peak > 200 A).

**Reading the table:**
1. **No column dominates.**
   - 5 MHz 20% is the best efficiency with today's inductor
     assumption, at a margin of 8.4 A.
   - 1 MHz 10% is the best with a low-R/L inductor and the lowest
     ripple for its turn-on voltage, but it has the smallest margin.
2. **Every column with margin ≤ 2.5 A fails a transient.**
   - With the timed turn-off: load decrease, falling line.
   - With the comparator: rising line.
   - At 1 MHz both directions of the 1 µs line step fail, because the
     ladder is also 5× slower (Cs 15 µF).
3. **The column with 8.4 A passes everything but the line-step edges
   (199-204 A).**
4. **At 1 MHz the timed turn-off with a comparator floor and Cs 6 µF
   (A118) is the candidate.**
   - It meets the load steps and the ±4.8 V steps over ≥ 5 µs at no
     steady-state cost.
   - The 1 µs steps miss by 1 and 6 A.
   - Three independent routes pointed to it before A118 ran: D63's map,
     A120's surrogate search, and A122's reinforcement learning.
   - **D64 then showed 1 MHz is not the efficiency optimum at P24's
     in-package scale. A124's 2.5 MHz design is better:** 90.61%, a
     7.9 A margin, load steps as at 5 MHz, falling line steps pass.
     Rising line steps faster than ~10 µs per 4.8 V remain open at every
     frequency (205-218 A).
   - **On the full standard matrix (A119)** the 1 MHz candidate passes:
     - every driver row (j30 sd 0.17 A, 0.01 over);
     - ±25 A; the 10 µs line steps.
     - **Misses:** −8 V / 10 µs at 205 A, and the 1 µs steps.
     - **At 40 V input the floor also removes the low-line limit cycle**
       (the target is past the threshold there).

## 3. The trade-offs

Status:
- **resolved:** a choice was made with data;
- **open:** measured, no choice yet;
- **estimate:** not yet measured.

Loop risk: whether fixing it tends to undo another.

| # | trade-off (lever) | gain ↔ cost, with evidence | status | loop risk |
|---|---|---|---|---|
| T1 | **Start-up starvation ↔ mid-band jitter** (L6) | A92 starves at m3n (827 A). A93 fixes it but doubles the two-cycle dither (×1.93). A97 removes the peak at 1.2-1.4× A92's mid-band jitter. | resolved: A97 (+ C02 `slot_lo`) | high if reopened (Appendix A) |
| T2 | **Early high-side turn-ons ↔ reverse conduction** (corrector gain) | A98 g/4: half the early turn-ons, P_rev 89 → 172 mW at 100 ps | resolved: gain 1/2 | medium |
| T3 | **Early-step size ↔ protection** | D53: smaller steps, more early turn-ons | resolved: 0.2 ns (×√5 at 1 MHz) | low |
| T4 | **Phases 2-4 period jitter ↔ phase 1's turn-off current** (L5) | A99/A100: phases 2-4 −24 to −38%; phase 1's spread 0.17 → 0.4-1.2 A | resolved for 5%: I2 (A105) | medium; see T13 |
| T5 | **Load-step tracking ↔ jitter** (dlo rule) | ADM32: tracking 19-23 → 1.4-1.7 A for +7-13% spread at 30 ps | resolved: ADM32 | coupled to T6, T13 |
| T6 | **Loop speed ↔ droop ↔ Ton dither ↔ stability** (L4) | A104: ±62.5 A from ±12% (I-only) to ±1.7% (100 kHz), dither 1-9 LSB, +6-15% spread. **At 1 MHz the ADC samples once per period:** 100 kHz gives a 53° margin and overflows the 16-bit ki, so 60 kHz is the ceiling (A115). **C09 (2.5 MHz, 4 modules):** one ADC code (0.5 mV) is a 5.69-LSB Ton kick; when the steady Vo sits at a ±0.25 mV decision level the loop cycles between adjacent Ton codes (turn-off current sd 0.11 A vs 0.01, Vo ±0.28 mV). Whether a run cycles depends on where the start-up leaves Vo in the code (C06 ls_p10, C08/C09 m3n); open, small (Vo within 0.03 %). | resolved at 5 MHz (100 kHz). **At 1 MHz: 60 kHz with the comparator** (A116). 30 kHz only turns the timed design's runaway into a 200 µs oscillation (H1), and costs ±48 mV against ±28 mV. | resolved; the loop is not the trigger |
| T7 | **Prediction ↔ reaction** (a pattern) | each predicted edge removes a comparator's noise, needs learning, and moves the error elsewhere | structural | - |
| **T8** | **High-side turn-on voltage ↔ circulating current ↔ ripple** (L2) | 5 MHz (A110): 5% → 20% saves 8.3 W of hard turn-on, costs +1.9 W of conduction and +26% ripple (140.6 → 177.3 A). The optimum is 20%: 90.17%. Zero voltage at 25%, +35% ripple. 1 MHz (A115): 10% gives 0.05 W at +8.6% ripple. | open: 20% robust at 5 MHz; 1 MHz pending A116 | feeds T12 |
| T9-T11 | **Auxiliary commutation branch** (extension) | saves 2.6-3.4 W net at 5% (A102); +10-12% switch area | open, outside the reproduction | `extensions/aux_commutation_branch/README.md` |
| **T12** | **Valley margin ↔ timing robustness** (L2 with L1) | **The unifying limit.** Margin ≤ 2.5 A fails transients: A112 p25 (2.1 A: −62.5 A step 183 µs, falling line 182 µs); A115 n10 (2.4 A: −62.5 A runaway, 554 A); A115 n12p5 (−0.6 A: ±45 mV oscillation until the turn-off is timed). Margin 8.4 A (A112 p20) passes except the line-step edges. Margin 27 A (5%) passes everything but +4.8 V / 1 µs. A111's zero-voltage valley measurement, a fix by measurement, is falsified. **A116 confirms the trigger (H1):** with a 30 kHz loop the timed design's valleys still reach −54 A; the loop's speed decides only between a runaway and a slow oscillation. A short ~3 A crossing (c60, +62.5 A) is tolerated. **The margin moves with the input** (D57: I_th 13.45 / 14.90 / 16.32 A at 43.2 / 48 / 52.8 V). The timed design needs more than ~1 A at the lowest input (t30 at 43.2 V: ±18 mV limit cycle); the comparator design does not. **A132 (L × C_node ±30%):** the margin scales with √(C/L) (D57, exact to 0.01 A): the fixed 15.625 A keeps 1.67 A at C −30% / L +30% (phase 4 −0.10 A) and wastes 0.43 points at C +30% / L −30%. A V_DS-comparator loop holding V_on 3.9 V reaches D57's depth in cosim (+22.5 codes, +0.36 points) but its deeper target costs +11-12 A on the +4.8 V rows (207 A): not adopted as built. | **open: the binding constraint** | **the loop closes here** (Section 4) |
| **T13** | **Timed ↔ comparator phase-1 turn-off in transients** (L5) | Mirror failures at large i_neg. Timed: phase 1's valley rises on falling steps and deepens on load decreases (A112, A115). Comparator: phase 1 stays at its boundary, stretches on rising steps, and the slotted phases follow its period (A114: 246-290 A). dlo feed-forward k = 11 fixes load steps but wrecks line steps (A113). | **1 MHz: resolved by the floor** (A118). The timed edge stays, and a comparator floor 2 A below the target stops phase 1's valley at −14.5 A. The load decrease and falling steps no longer break the timing (no floor: 671 A runaway, A118 t6). Found by D63, the A120 search and A122's RL; confirmed in the co-simulation. | **high:** fixing one direction breaks the other; needs an architecture change (each phase on its own boundary) or a slew limit |
| **T14** | **Switching frequency ↔ inductor ↔ loop** (L1) | 5 → 1 MHz (A115): switching losses 16.84 → 1.59 W; I_th 33.4 → 14.9 A; inductor copper 2.64 → 13.78 W (middle R/L); Vo ripple ×5 (Co unchanged); loop ceiling 100 → 60 kHz. **Break-even (D62, measured waveforms):** 1 MHz 10% beats 5 MHz 5% below 103 µΩ/nH (0.75 mΩ per phase at 7.33 nH), and 5 MHz 20% below 51 µΩ/nH (0.38 mΩ). | **resolved in the model by D64**, a first-principles stripline inductor: R_dc/L = 2ρ/(μ0 h t), R_ac/L = 2ρ/(μ0 h δ). At P24's in-package scale (≤ 2 cm² per phase, h ≤ 2 mm) the best frequency is **2-5 MHz, never 1 MHz** (1 MHz: 46-86%; best: 84.5-89.3%). 1 MHz wins only with a bulky inductor (~6 cm² × 4 mm per phase). The likely sweet spot is 2-3 MHz with a 10-15% target (margin 5-10 A). **D67:** that holds for an air-core with >= 1-2 cm² per phase; in Fig. 5's 0.25-0.63 cm² the air-core optimum is 5 MHz (2.5 MHz 2-9 points worse). The adopted 2.5 MHz rests on A124 with an MPC-class R/L (79 µΩ/nH), P24's own inductor family; the inductor technology is a question for Mihai. | medium; it redirects the frequency choice |
| **T15** | **Cs: switching quality ↔ ladder speed ↔ large-transient stability** (L3) | A107 at 5 MHz: 0.6 µF costs ~1 V of high-side turn-on (Q/Cs 1.8 V); 8.7 µF raises the start-up to 215 A and fast line steps to 244 A. The fix is a parameter: the input ramp ∝ √(L Cs). At 1 MHz, Cs ×5 keeps Q/Cs, but the ladder relaxes 5× slower (τ ∝ Cs). | resolved at 5 MHz: Q/Cs ≈ 3% of the rail, ramp ∝ √(L Cs). **Reopened at 1 MHz:** A116's 1 µs line steps fail in both directions while V_Cs1 takes ~15 µs to follow. **A117 at 1 MHz: 3 µF passes the fast line steps** (timed +4.8 V / 1 µs 188 A; comparator +4.8 V / 20 µs 174 A). The efficiency is unchanged, and the in-cycle ripple moves the turn-ons ±1 V. **A118: 6 µF is inside the window** (start-up 157 A; ±4.8 V / 5 µs 191 / 193 A with the floor; 15 µF reaches 211 / 241 A). **The 3 µF failure:** the 5× faster ladder couples with the loop in large fast transients: the handover oscillates ~1.1 ms to 517 A (not reproduced by D63: the in-cycle ripple is suspected), and a 5 µs rising step runs away with the comparator (D63 predicted it). So Cs has a window: too large, slow ladder; too small, unstable large transients. | **high at 1 MHz:** the window, and the handover's softness, are the next design variables |
| **T16** | **Slotted phases ↔ their own valley** (L6) | Phases 2-4 have no correction from their own current. Input drift costs phases 3-4 zero voltage (A108: falling ≥ 0.1 V/µs), and slaves' valleys float with R spread (C04: ±2.2 A). The per-phase valley trim of the slot is falsified (A109: the slot does not control the valley; it winds up). **C05-C06 (final design, 4 modules):** a slave's slotted phase 1 ran away after the handover (valley to −96 / −130 A, Ton to its cap; m1n / m3n / j100 failed); A118's floor on it (`slave_floor`) bounds it: 18/18 rows without overlap, ≤ 185 A; residual transient late fires (m1n 19, m3n 68). Phases 2-4 stay unfloored. **A132:** L +30% (with or without C −30%) leaves phases 2-4 in a ladder limit cycle (one module): rails 13.6 / 11.5 V, valleys −24 A at V_DS < 0, Vo ±6 mV, > 100 late fires, +4.8 V peaks 251 A, whatever the depth. **A133:** C06's floor on phases 2-4 is invalid in the ladder: a floored phase turns on inside the previous phase's high interval and the rails add (nominal +4.8 V / 5 us: 368 A; matrix 0/8 from the handover) - not adopted; it does not remove the cycle either. Without it the design holds L only within about -30 % / +10 %: L x 1.2 is bistable (balanced after start-up, s_p62 throws it into the cycle: 212 A, Vo -95 mV); D63 does not see the cycle. **A134-A137 (correction, 2026-10-04):** the "limit cycle" is a lock made by scb_vff's absolute phase-1 cap (A128, k = L0 x 180 A): when the steady Ton a load needs crosses it (s_p62 at L x 1.05-1.1, n0 at L x 1.3) phase 1 sits at the cap, rail 1 -> 16.5 V, the slotted phases saturate the loop, Vo -90 mV; D63 with the cap reproduces it, k = 0 or k x L/L0 removes it. With that cap the design held 200 A only at L0 (rising rows 206-214 A at L x 0.7-0.9, locked at 1.1). A133's L x 1.3 step rows were in phase 1's learning phase (timed at 818 us). A136's cap on Ton's low-pass (vff rel_q8 320, rel_lp 1; equal to A128's at L0, idle in steady state) holds L x 0.7-1.3 in operation (every A124 row <= 189 A, no lock; four modules at L x 1.2 lock with the old cap and hold with it, C08). Its handover regression (late fires, start-up peaks) is removed at L0 / L x 1.3 by restarting the low-passes at mode P (A137, seed 1; adopted by user decision, L x 0.7's handover stays mode S's). **C09:** with four modules the restart fixes the master only: the slaves enter mode P after the master's first ADC sample has kicked the broadcast Ton (1136 → 683) and seed there, lock ~35 µs (rail 1 13.8-15.4 V, peaks to 203.5 A); the four-module design keeps C06's absolute cap until C10 seeds every module independently of its entry time. **C10 (adopted by user decision, 2026-10-05):** every module seeds the low-pass with the Ton before mode P (vff seed 2): slave rail 1 <= 12.36 V on 18 rows, steady rows <= 180 A, post-step peaks within 4.2 A of C06 (max 188.7 A), single-module records unchanged (18/18); residuals: handover late fires m1n 25 / m3n 90 (C06 19 / 68), one late fire on s_m62 after the step. Four-module final design = C06 + vff {rel_q8 320, rel_lp 1, seed 2}. **C11:** it holds L x 1.2 / 1.3 with the handover inside the limits (rail 1 <= 12.87 V, <= 188 A, no lock; C08 without the restart reached 212.8 A at L x 1.2). **C12:** + A141's floor_late 1 on all 22 four-module rows: 0 floor-first duplicates, peaks <= 188.0 A, rail 1 <= 12.87 V; four-module final design = C10 + floor_late 1. **C13:** 30 random draws on C12 + lo_learn 4: no NEW events, all settle, rail 1 <= 12.53 V; one 11 ps floor-first tie (K5, harmless); > 200 A only on falling ramps outside A139's table (one module within 1-11 A). Four-module design frozen. | open (phases 2-4); slave phase 1 bounded by the floor; L+ cap lock closed in operation (A136); four-module handover lock closed (C10) | high: the same gap behind T13's comparator failure |
| **T17** | **Interleave ↔ slave valleys** (L8) | Uniform T/16 (C02) cuts the 16-phase output ripple ×5 pk-pk and ×7 rms. Slaves run at the master's timing, so ±10% L in a slave costs ±9% sharing and +0.5 V of turn-on, and stays soft-switched (C03). | resolved: `slot_lo`; ±10% L tolerated only for a larger-L module. **D66:** the smaller-L module binds the peak (+12-18 % loss at ±5 %; C14 co-simulation: ±5 % worst case 194 A, one module at −10 % 195 A, ±10 % worst case 208 A, so the 200 A crossing is near ±7 %; D66's transient was 2-7 A pessimistic); an i_neg trim (D61 B) drives its valley margin to ≤ 2.7 A, so sharing is an inductor-matching specification; final design (C06): ±10% L −8.8% sharing, low side −0.74 V; spread Cs ±20% / R ±30% / L ±5% (C07): ≤ 193 A, valleys ±1.7 A, floor needed (off: 265 A) but quiet in steady state; per-cycle spacing ≤ 0.05 ns steady but up to ~35 ns through steps (65 ns with the floor), back < 0.5 ns within 100-150 µs | low |
| **T18** | **Input slew ↔ peak and soft switching** (environment) | The 200 A limit holds from 2.4 V/µs rising; zero-voltage valleys need ≤ 0.24 V/µs rising, and falling fails even at 0.096 V/µs (A108). | open: needs the bus specification. At 1 MHz 4.8 V/µs fails every variant (A116); the tolerated slew is A117's question. | coupled to T13, T15 and T16 **Update (A126-A128, 2.5 MHz):** rising/falling line steps now close with a Vin sensor and the RTL feed-forward `scb_vff.v` (cfg "vff"; distilled 6-parameter rule from the anchored A127 policy): every A124 row <= 200 A (worst 188 A); +4.8 V 1/5 us 181.5/175.4 A, -4.8 V 1 us 175.5 A; steady state and loads unchanged, vff off bit-identical. **A129-A130 spec (gth 100, cosim):** <= 4.8 V steps >= 1 us (4.8 V/us); -8 V >= 6 us (1.33 V/us; 5 us = 208 A); +8 V >= 10 us (0.8 V/us, 198 A marginal). **Cost:** -8 V/10 us peak 168.5 -> 188.2 A, Vo -28 -> +38 mV (the registered no-harm Vo criterion misses; +4.8 V/5 us by 0.2 mV). The bus-slew spec (>= 5 us) stays. **A138-A139 (GP map over L / Cs x 0.7-1.3, cosim-verified):** the peak is not monotone in slew - falling -4.8 V peaks at 2-4 us (192.2 A at 2.3 us, L x 0.9 / Cs x 1.05, vs 173.5 A at 1 us nominal), rising steps at L x 0.7 grow with slower slew (+4.8 V: 205.9 A at 20 us) - so the bus needs a slew window or a design fix, not a minimum slew; A139's 95 % table names the certified cells. **A140 (why):** falling = the slope gate shutting (-4.8 V: 162 A at 2 us open, 192 A at 2.5 us shut); gth 50 flattens -4.8 V but raises -6.4 V to 214 A and L x 1.3 -8 V/10 us to 198 A, so gth stays 100 and the falling spec is windows; rising = mostly a duplicate phase-1 turn-on restarting the Ton timer (+20-38 A; L x 0.7 +4.8 V <= 194 A without it) - an RTL defect (A141), not a slew trend. **A141:** the floor's late report (cfg floor_late 1) removes it: L x 0.7 +4.8 V <= 191.6 A at 1-40 us (rising spec open), +8 V 210.1 A at 20 us / 182.1 A at 50 us; adopted on one module and, by C12, on four modules. A126's PPO gamed the reward (invalid). **A129:** a latched Vin-slope gate (cfg vff "gth", 2 V) removes that cost (−8 V/10 us 170.9 A, |Vo| 28.6 mV) and keeps −4.8 V/1 us at 173.6 A; the standard matrix passes with and without it. Adopted: steps ≤ 4.8 V close at any tested slew ≥ 1 us; −8 V/5 us is 208 A (gate closed, as without feed-forward), so 8 V falls still need ≥ 10 us. **A134-A136:** the phase-1 cap's k was fixed at L0 and locks the ladder at L > L0 (T16); A136 replaces it with the relative cap on Ton's low-pass (same value at L0): +4.8 V rows 181 / 177 A at L0, <= 189 A at L x 0.7-1.3; +8 V / 10 us 194 A at L0 (A128's 198 A). **A142 (random stimuli):** the certified rising cells hold only in timed mode; in the mode-P comparator phase (the first 0.4-0.7 ms after the handover) a rising step at 4-5 us oscillates (+4.8 V nominal: 254 / 247 A; +6.4 V: 388 A). **A143:** lo_learn 1024 -> 4 ends the comparator phase ~1.5 us after the handover: those rows 176-196 A, handover better, matrix and four modules within noise; the floor sits 2-4.5 A deeper (trim not converged). The certified rising cells now hold from ~2 us after the handover. |
| **T19** | **Package copper ↔ loss** (package layer) | D65: Fig. 5 routes every phase sideways to one central Vo / GND strip; one 35 µm layer each costs 30.7 W per 250 W module (12.3 %, more than the converter's 25.9 W); 1 / 2 / 5 % needs 429 / 215 / 86 µm per stack. Vias, strip, Cs ESR ≤ 0.5 mΩ: < ~1 % together | open: needs the package's copper stack or a vertical output (Mihai); D65 | low: efficiency only |
| **T20** | **Commutation loop ↔ switch voltage** (package layer) | D65 energy bound: high-side turn-off at 143 A allows ≤ 141 pH for 40 V (91 pH at 80 %), at 200 A 72 pH, C13's 260 A falling ramp 37 pH; published loops (D82, each with its conditions): 0.4 nH on a board with a 40 V EPC device at 12 V / 20 A, 0.23-1.03 nH in 200-650 V modules - none is a 40 V in-package loop; 50 pH needs <= 40 um-squares between the planes ; A144 (plant, Q 7): steady SH1 17 / 27 / 34 / 52 V at 50 / 100 / 150 / 300 pH, but a hard turn-on of phase k-1 rings SH_k to 24 + 1.7 dV regardless of L (start-up 46-47 V, +4.8 V / 1 us 57-58.5 V); loop energy 7.7 W per 100 pH (1 % -> ~30 pH) | A144: controller holds at Q 7 up to 300 pH, fails undamped; voltage fails at every L with instantaneous edges. A145 (1-2 ns edges): still fails at every L (best 50 pH / 2 ns 41.8 V after +4.8 V / 1 us), steady <= 33.9 V to 150 pH; measured loop loss 1.4 / 3.8 / 6.4 W at 50 / 100 / 150 pH -> 1 % at ~70 pH; edges alone 1.2 / 2.7 W; hard-turn-on overshoot is a control problem; D65, A144, A145. **A148-A150: control path closed.** Phase-1 edge laws (rail term gr, Ton term gt) reach <= 40 V at 50 pH / 2 ns only on a narrow band (A150 GP-BO: gr 0.675-0.725, gt 0.175-0.35; 39.85 V, robust to step position), and there they excite A143's dt_pred oscillation on +4.8 V / 2-4 us and 5 us at L x 1.3 (203-275 A, NEW events). Even without it the price is Vo back 41 / 31 / 52 us and dip -28 / -20 / -38 mV at L x 1 / 0.7 / 1.3 (frozen 8 / 15 / 9 us): SCB charge balance (A149). **A151: solved by the driver, not the controller.** A slow hard turn-on with the fast turn-off kept (separate turn-on drive; Dymond et al. 2018) holds every switch <= 40 V (the continuous rating) incl. start-up: 50 pH at 36 A/ns 37.1 V, 100 pH at 18 A/ns 36.4 V, 150 pH at 18 A/ns 38.0 V; price at 18 A/ns +0.12-0.36 W channel edge power, load-step Vo back +1.9 us; 9 A/ns too slow (NEW event, Vo 44 us at 150 pH). A 5 us bus slew does not help (41.5 / 49.1 V). EPC2067 also allows 48 V transients (EPC Phase 16: <= 120 % for <= 1 % of life, extrapolated from 100 V parts). The binding loop limit is now loss (~70 pH for 1 %, A145). **A152: spec corrected and checked.** A151's 18 A/ns missed 200 A at the start-up handover (224 A at 100 pH: open-loop mode S loses on-time on slow hard turn-ons, Vo 0.958 V, the loop's P term adds 15 ns); start-up ton_ns 35.5 + 36 A / turn-on di/dt fixes it (155 A). With that, 50 pH / 36 A/ns / 36.5 ns passes 13 rows (falling steps, L x 0.7 / 1.3, +4.8 V over 2-10 us) and four modules: <= 37.6 V, start-up <= 198 A, post-step <= 180 A. 100 pH / 18 A/ns / 37.5 ns gives the same, except 6 late fires on -8 V / 10 us (no peak or V_DS consequence). 300 pH fails at any turn-on rate: the 72 A/ns turn-off ring alone gives 48.8 V steady (31.1 V at 150 pH). **D68 + A153-A155: formulas, tested prospectively.** The overshoot depends on x = L·di/dt_on only (ramp ends when node swing + L·di/dt reaches the rail): ≤ 40 V for x ≤ 3.2 V (A153: 75 / 125 pH within −0.1..+0.6 V). Above 150 pH a slow turn-off peaks near V_rail + 2 L·di/dt_off: x_off ≤ ~10 V holds 40 V to 300 pH (A154) at +7 / +11 / +20 / +28 W channel loss per module (200 / 250 / 300 / 300 pH at 48 / 40 / 32 / 24 A/ns). Start-up Ton: 15.8 d_on^-½ + 6.0 ns/nH − 9.8 d_off^-½ (A155: 151-152 A at 175-300 pH). So the loop should be bounded (~150 pH) by layout, not by the drive. **A156:** at x_on 3.0 V (125 pH × 24 A/ns) A152's matrix and four modules stay ≤ 40 V (39.5 V worst), but late fires on −8 V / 10 µs grow with the loop (0 / 6 / 16 at 50 / 100 / 125 pH): adopted x_on ≤ 1.8 V. D69: the turn-off must be named (~1.2 Ω sink for 72 A/ns; none gives ~160 A/ns and a ~60 pH limit). **A157:** ring Q 15 / 30 change nothing at S50; an undamped loop loses the valley tracking from start-up (8600+ late fires, 58-69 V) whatever the drive: the spec adds Q ≤ 30. **A158:** Q 15 / 30 hold at 100 pH too, Q 100 / 300 fail at 50 and 100 pH: the boundary is between Q 30 and 100, independent of L. **A159:** at 150 pH the adopted x_on 1.8 V needs 12 A/ns, and that slow turn-on costs regulation (load dip −16.1 mV, +4.8 V / 10 µs back 46 µs, 33 late fires): the recommended loop bound comes down to 125 pH. **A161:** with 20 A/ns at 150 pH the matrix stays ≤ 39.4 V and the regulation recovers: the turn-on window ~20 A/ns ≤ di/dt_on ≤ 3.0 V / L closes at 150 pH, the bound. **D79 + A163-A166 (gate level, EPC's model, datasheet spread):** resistances 3.0 Ω ± 20 % on / ≤ 0.3 Ω off per device; the 1.5-16 ns turn-on delay needs a per-board start-up trim and a high-side lead with an interlock (fixed 8 ns: shoot-through when dt_pred collapses; per board shortest delay − 1 ns: safe, line-step late fires); slow corner fires late after the handover and rising steps; ±30 % has no window. **A168-A172:** loop bound 50 pH (60 pH at 3.0 Ω: fast corner 40.3 V; at 3.5 Ω the slow corner and L x 0.7 lose margin; 75 pH at 4.0 Ω loses line-step Vo and the slow corner's timing); with gate-driven low sides the lead shoots through where dt_pred collapses (A169); a driver interlock in threshold form (a channel waits until its complement stops, 0.5 ns) fixes it without cost (A171), while the gate form serialises the delays (A170: 214 A); final plant L x 0.7 199.7 A, four modules 184.2 A (A172); **A173-A176:** the final plant on the rest of the matrix and four-module cases passes on current and voltage except L x 0.7 at one step phase (201.5 A); falling-step restarts (lead + gate-driven low sides); a fixed interlock reference costs the slow corner's timing |  high: loop Q decides the comparators; hard turn-ons (T12 margin) set SH2-4's voltage |
| **T21** | **Line-step sharing ↔ clamp current ↔ trigger speed** (extension lscb_ladder; open-loop LTspice, one module, no controller) | A180: a ladder with a clamp switched in a window halves rail 1's +4.8 V / 1 µs jump (4.64 → 2.17 V, peak 243 → 161 A at C_DC 20 µF; 1.68 V at 60 µF; 6 µF = Cs only 2.96 V); LSCB's passive 0.7 V diode takes the GaN dead-time current (phase spread 11.3 %, +3.43 V); closed in every LS interval it costs 4.59 W per module. A182: a detector at 0.75 V (2.6 × the 0.29 V steady deviation) with ≤ 0.3 µs delay keeps the ideal trigger's benefit (+2.15 / +2.16 V, 161 A; dn1 −2.48 V) at twice the clamp current (289 vs 146 A, resistance-limited); 1.0 µs loses it (+4.27 V / 206 A, dn1 −4.44 V, clamp 376-519 A); a 1.5 V threshold loses it at 0.3 µs (+3.33 V); 5 µs ramps tolerate 1 µs | resolved: not adopted. Needs ≤ ~0.45 µs total trigger latency, a clamp rated ~2× or current-limited, four 20-60 µF capacitors and three floating switches per module; closed loop not run (user 2026-10-09) | low (extension) |
| **T22** | **Start-up: mode-S ladder balance ↔ handover smoothness ↔ temperature** (L7) | The open-loop mode S does not regulate valleys. At 400 ns, valleys that straddle the turn-on thresholds split the ladder on slow / small-L boards (S75: 15.6 / 14.8 / 8.9 / 8.7 V, open loop 202 A, handover 278 A; A181). At 200 ns every turn-on is hard and the ladder balances (1.006-1.028, A183). But the valleys end +25..+47 A above mode P's -15.6 A, and mode P's period at L0 is ~520 ns, so the handover dips 5-9 mV more on the L0 boards (A185). Every phase's hard turn-on also makes the locked trim temperature-sensitive (+91 / +95 mV at 125 C on slow boards, A184). The trim also set the loop seed and clamps (A183), fixed by the cfg_ton_s register and a bumpless seed (A184 / A185). A Vo request at 1.03 V fires while Vo still rises at 25 C (A186); at 1.045 V it fires only hot (A188).  Below 25 C the same temperature sensitivity drops slow boards under the cliff (-40 C 0.956 V, 278 A; A189). | resolved by A188's spec (t0 200 ns, mode-S trim, bumpless seed, request at 1.045 V) + A190's cold trim table per corner: slow L x 0.75 at 25 C <= 192.7 A, hot overshoot <= 48 mV, -40 / 0 C hold-out boards <= 166.3 A; cost 5-9 mV deeper handover on L0 boards | medium: the slots before the period is known still use k t0 / N (the period jump) |
| **T23** | **High-side lead on slow devices: 125 °C post-step margin ↔ 25 °C margin** (drive / controller) | At 125 °C the slow gates' delay eats the valley after +4.8 V / 1 µs. With the 8 ns lead, phases 3-4 lose their valley for ~25 µs, and L × 0.75 / 0.8 reach 207.2 / 217.1 A (A187). A 9.5 ns lead (bound < t_drv 10 ns) holds both at all six positions (≤ 196.9 / 192.8 A, A191, run with A186's 1.03 V handover request; ≤ 196.3 / 194.8 A with the adopted 1.045 V, A197). At 25 °C the same lead deepens the valleys (traced by A195: slow boards alternate between two valleys every cycle, and the pair's mean moves): 1.3 A deeper in steady state and 15-23 A deeper after the step, so S75 +4.8 V / 1 µs rises from 191.5-192.7 to 195.8-197.1 A, four modules from 180-183 to 185.2 A, and dips deepen 3-5 mV. Late fires fall everywhere (A192). | adopted: 9.5 ns on slow boards (class from the 25 °C trim), 8 ns elsewhere. Worst S75 over 25 / 125 °C is 197.1 A (8 ns: 207.2 A). A temperature-scheduled lead would not beat 8 ns's own 25 °C spread (198.7 A, A181), so it is not run | medium: S75 margin 2.2 A (0 °C, A193) / 2.9 A (25 °C) at three positions per temperature; −40 °C 195.0 A. 0.8 L0 at and below 25 °C, and other rows cold, not run with 9.5 ns |
| **T24** | **Turn-on corrector on slow devices: steady alternation and post-step margin ↔ handover** (controller registers) | Slow-device boards alternate by 3.7-7.2 A (valley) / 4.0-7.9 A (peak) from one cycle to the next in every record since A164; nominal / fast ≤ 0.9 A (A195, 22 records). The high-side turn-on corrector hunts: an early report adds 0.28 ns, a late one removes half the error, and with an 8-11 ns gate delay the plant amplifies it. Step 0.0625 ns with late gain 1/4 cuts it to 0.3-0.85 A on S0 (neither register alone). On S75, +4.8 V / 1 µs: alternation 0.84-1.40 A, worst post-step 194.4 / 194.7 A at 0 / 25 °C (reference 197.8 / 197.1 A), but the handover rises to 177.5-177.7 A (reference 150.7-154.0 A) in the first 3.4 µs on phases 3-4 (A196) | not adopted (A196 fails as registered: c4 1.0 A missed; the handover costs 23.5-27 A for 2.4-3.4 A after the step). The specification states the orbit as a slow-corner property | medium: the handover and the steady state want different corrector settings; a setting switched after the handover (host register write, or RTL) is not run. 125 °C with this setting not run (handover already 184.5 A, A194) |
| **T25** | **Line step right after the handover ↔ start-up length** (start-up / controller) | The handover has its own current peak (184.5 A on S75 at 125 °C, about 19 µs after mode P's entry) while the loop's on-time is raised. A +4.8 V / 1 µs step in that window puts phase 1's rail jump (12.5 → 16.5 V) on top: S75 at 125 °C 202.8 / 214.4 / 217.3 A with the step 2 / 10 / 20 µs after the entry, S75 at 25 °C 206.1 A at 20 µs (phase 1's valley +28.6 A), N0 ≤ 193.7 A. At 40 and 80 µs all three boards pass (≤ 195.3 A) (A198). A194's 14 random early events (37-145 µs, milder) all pass | stated, not fixed: the row is specified from 40 µs after the handover, a condition on the input bus (about 185 µs after enable; a line step during the open-loop start-up is not run either). A smoother handover or a faster loop settling would shorten it; neither is run | medium: five instants on three board / temperature points; the boundary lies between 20 and 40 µs; other boards, falling steps and load steps in the window not run |
| **T26** | **Low-side turn-on resistance: zero-voltage turn-on loss ↔ hard turn-on of the low side** (drive; found by the LTspice replay) | The drive specification put 3.0 Ω on every gate to slow the high sides' hard turn-on. A low side turns on at zero voltage; with 3.0 Ω its gate needs about 10 ns and the device conducts in reverse at up to 2.8 V meanwhile: 11.8 nVs and 1.6 µJ per turn-on, 12.9 W per module in those windows, 3.3 A of phase current per turn-on (LTspice, EPC model, settled N0, 25 °C). The plant makes that turn-on instantaneous and books 0 W. With 1.0 / 0.3 Ω on the low sides in LTspice: 6.6 / 4.2 W. Whole semiconductor loss 27.4 / 21.5 / 19.2 W against the plant's 14.8-15.3 W (A205) | **decided (A206, plant V6): 0.3 Ω on the low sides** (× the board's drive factor; high sides stay at 3.0 Ω). The effect is in the plant (V6 = V5 + zero-voltage turn-on and reverse-current turn-off as gate edges, the off gate following its drain, on-resistance in the switches) and agrees with LTspice within 0.7 A per period and 0.7 % of loss (nominal devices, 25 °C). Semiconductor loss per module, settled N0, switches at the datasheet maximum: 29.6 / 22.6 / 20.2 W at 3.0 / 1.0 / 0.3 Ω (V5 booked 15.8 W), i.e. 89.4 / 91.7 / 92.5 % as P_out / (P_out + loss). 3.0 Ω also fails the handover on V6 (206.4 A). Start-up re-trimmed (−0.28 / −0.26 / +0.29 ns on N0 / N75 / S75); the twelve binding rows hold: ≤ 197.6 A, smallest margin 2.4 A (slow 0.75 L0, 125 °C) | medium: the price of 0.3 Ω is the low sides' hard turn-ons, at most 77 per run, all but one or two in start-up and handover, low-side V_DS ≤ 19.6 V, whole-run V_DS ≤ 33.7 V. Open: V6 is 1.5-2.3 A high at 0.75 L0's step peak (a high side's node passing the rail before its gate reaches threshold; not fixed); slow devices, 125 °C and 0 °C not replayed in LTspice, and the binding row is there; fast devices (0.24 Ω), four modules and V5's other rows not run on V6 |
| **T27** | **Load range ↔ the loop's Ton limits ↔ light-load frequency** (control; found when LSCB's phase shedding was looked at) | The loop regulates through Ton with the valley held at −15.6 A, so less load means a shorter Ton and a higher frequency (period about 12 on-times). The RTL limits Ton to [cfg_ton_min, cfg_ton_max]; the bridge tied both to the loop seed, which grew for the handover, and a module stopped regulating below about 70 % (A207). With the lower limit as its own value (A208: cfg ton_min_ns, RTL unchanged) nominal L0 regulates to 20 %, nominal 0.75 L0 to about 26 %, slow 0.75 L0 to 20 % (A210). The price is the frequency: 4.3-5.8 MHz at 30 %, and each edge of a slow device costs more: 4.2 W (N0), 6.5 W (N75), 15.8-19.1 W (S75) of semiconductor loss at 30 % | **partly closed: ton_min_ns = 4.0 ns (A208); below the limit a module skips rounds (A216-A222, adopted on nominal boards, plant V7): no minimum load on N0 / N75, valleys in band at 10 %, N0 no load 1.2 A outside it. The resume needed three fixes found on the way: phase 1's comparator latency (A217), the plant's undamped idle ring (V7's core loss, A221) and a short slots' period after a zero-current pause (A220's own flaw, A221). Slow boards do not skip (their Ton stays at 5.4-7.1 ns) and keep 30 %.** Open: the slow board's efficiency at light load (88.7 % at full load, 81 % at 30 %; A211). **Shedding whole modules is worth building for slow-device boards (A211, composed): two modules on instead of four save 19 / 31 / 41 % of the loss at 50 / 40 / 30 % of the system's load and reach down to 7.5 %; on nominal boards 7-21 %.** A single phase cannot be shed: with phase 4 stopped at full load its Cs rail drifts 12.0 -> 22.3 V in 20 µs (A218, LSCB extension, open-loop LTspice), so shedding means whole modules, as LSCB sheds whole columns. A module restarting after an idle in which its Cs drifted 2 / 4 V peaks at 188 / 257 A; a switched clamp that holds Cs through the idle restarts it at 157 A (A218). Both need RTL, the user's decision | medium-high: a processor rail idles below 30 %; on slow boards 15-19 W per module at light load is also a thermal load; the slow board's 20 % row runs with high sides that never finish turning on, a regime not checked against LTspice |
| **T28** | **Clock period ↔ logic depth ↔ process node** (controller as a circuit; A209) | The cosim clocks the controller at 4 ns with 32-bit time words and places edges on a 31.25 ps grid. Synthesis estimate (yosys + ABC, plain mapping, no wires): one module's controller is 125 821 generic cells, 55 % of it scb_vff; longest path 47.0 ns in sky130 (130 nm) and 10.5 ns at 45 nm, from the loop's accumulator through scb_vff into phase 1's edge logic; one phase's per-clock logic alone 10 ns / 2.4 ns. As written the RTL also fails yosys's front end on one port expression (A148) | **partly closed (A215, RTL reopened 2026-10-14): the one-token fix, and registers between the Ton arithmetic and the phases (cfg ton_lat 16, 68 ns from the sample; adopted, nine V6 rows pass, peaks -6.3..+1.1 A).** No arithmetic path reaches a phase register within a clock; at 45 nm the phase logic fits 4 ns (3.08 ns) and one path is still over it, ton_acc -> scb_vff's divider numerator (5.14 ns), multi-cycle in operation. ton_lat 32 fails (starved registers at 30 % load; 202-203 A on two binding rows), tested bound 17 clocks. Open for a 130-180 nm node: the phase logic (13.5 ns in sky130); a 16 ns clock with a 9-bit fine delay regulated on one row (+62.5 A) | medium: estimates good to a factor; the analog assumptions (31.25 ps placement, comparators, TDCs, ADC) are untouched; every added register or pipeline stage must be re-verified in cosim |
| **T29** | **Live 48 V bus ↔ switch voltage before the first pulse** (start-up / hot-plug; LSCB extension, A219) | With its switches off on a live bus, P24's SH1 settles at 48.0 V, above EPC2067's 40 V (open-loop LTspice, 40 ms). A switched 4 × 1 kΩ divider with diodes holds SH1 at 23.7 V on a 20 ms bus ramp, but lags a 10 µs edge (47.9 V for 1.2 ms); with LSCB's 4 × 20 µF capacitor ladder as well the edge gives 21.4 V | stated, not built into the main line: the project's start-up ramps Vin with the module switching (A180), which keeps every switch under 40 V; a hot-plug onto a live bus needs the divider + ladder (or a slower bus edge). Soft start from the pre-charged state: 147 A against 169 A | low-medium: open loop, one module, no leakage model; the divider's 5 ms time constant sets how slow a bus ramp it follows |
| **T30** | **Inductor material ↔ efficiency ↔ footprint** (inductor; D83, found by the interview-prep reading of [10]) | HBS1, the only material in [10] usable in power conversion (the flake materials saturate at ~100 mA), has units of 18.8-71 nH and at best 376 µΩ/nH (IND048). Arrays keep R/L, so copper ∝ 1/f: 14.7 / 27.3 / 66.3 W per module at 5 / 2.5 / 1 MHz. Its embedded core loss with [10] Eq. (1) and Table V's κ (3.07-4.81) costs 89-241 W per module; 2.5 MHz lands at 59.0-63.4 % (κ 1: 75.2-77.5 %). Areas 0.6-6.7 cm² per phase on one layer. | **Open, and outside the controller: the design needs a better core material or a lower ripple (larger L); no source gives κ at our duty, DC and ripple. D86 (2026-10-22): the group's other three materials (Murali et al., ECTC 2022: Panasonic XVSZ2-4) do not change it - per nH their small- and large-signal losses at 2 MHz, D 0.075 sit within −7..+18 % of HBS1's; the best, XVSZ4 in Murali's IND 1, reaches 58.3 % on Murali's large-signal data (HBS1 56.5 %, κ 1: 79-80 % for all four), mostly through its lower R_DC per nH (136 against 376 µΩ/nH), at 6.8-9.2 cm² per phase. 80 % needs a large-signal loss of ≤ 0.36-0.40 mΩ/nH, a 5-6 × cut. D87 (2026-10-22): an air-core single-turn parallel plate per phase avoids the core; its loss is set by the gap h (DC and ripple) and the copper (DC only). 80 % needs h ≥ about 0.6 mm with 300 µm copper (0.75-0.8 mm with 105 µm) on the 2.5 or 5 MHz design; 1 mm / 300 µm gives 83.9 % at 2.5 MHz (same L, same controller) and 82.9-84.2 % at 5 MHz in half the area. Unbuilt in any source; P24 gives no gap or copper; light-load damping (A221) would need rechecking. D88: no existing air-core unit fits - the published package ones (Intel FIVR, TSMC InFO: 4.8-16 mΩ/nH) give 17-54 %; board-level catalogue coils (Würth WE-ACHC, Coilcraft SQ: 13-135 µΩ/nH) give 82-87 % but need 8-185 cm² per phase. Thermally (D84): 85 °C needs h ≥ 5·10⁴ W/(m²K) and 1.5-2.7 % glass-1 vias at κ 1; nothing tested meets it at [10]'s κ.** | D83, D84, D86, D87, D88, [10] |
| **T31** | **Damping large load steps ↔ the skipping valley band** (control; item 9, A223-A229) | Re-applying 200-250 A from light load reached 214-248 A: scb_vff's cap held phase 1, and the loop rang at ~2.9 µs because phase 1's low-side learner (≤ 2 ns per period) lets the current integrate Ton's excess. Gating the cap to rising Vin plus a derivative term (kd 355 ns/V, dead band 2 codes) brings them to 149-164 A, but the term kicks Ton inside skipping bursts and lifts the 10 % rows' upper valley by 1.4-2.8 A (A228); holding it within 4 ns above the lower Ton limit removes that (A229, 8 of 8 runs in band). kd has a ceiling at S75's hot handover (530 ns/V: 276.6 A). | **Adopted (A229): rel_gate 25, kd 355, kd_hold, kd_band 4 ns; one module only.** | A223, A224, A228, A229 |
| **T32** | **Handover timing ↔ light-load overshoot ↔ hot slow dip** (start-up; item 6, A230-A231) | The Vo-requested handover (1.045 V) fires while Vo still rises at 8-14 mV/µs, and the currents turn round ~0.7 µs after the entry: the lighter the load, the higher the overshoot (N0: 1.0510 V at 30 %, 1.0565 V at 10 %). A 0.7 µs slope lead in the comparator removes ~5 mV (nominal 20-100 % pass), but hands slow boards over earlier and deeper (S75 125 °C 30 %: 0.9827 V), so it is per corner. Below 20 % neither is enough, and with a true no load a paused module cannot pull an overshoot back (no sink). | **Adopted per corner (A231); < 20 % and a true no load open (item 6b).** | A214, A225, A230, A231 |
| **T33** | **Phase 1's low-side learner speed ↔ rising-step peak ↔ load-step late fires** (control; A233) | Phase 1's timed low-side edge learns at most 2 ns per decision (lo_smax 64). After a rising line step it takes ~14 µs to find the valley again, and early after the handover phase 1 runs at +2..+7 A valleys and 196-200 A peaks (item 2). Faster learning (4 / 8 ns) raises the rising-step peaks instead (item 2 to 232 A, binding row to 201 A, +4.8 V / 2 µs to 191 A) and removes the re-applications' late fires (to 0) at the price of 11-16 A on two of them. | **lo_smax stays 64; item 2 keeps its 40 µs hold-off.** | A223, A225, A233 |
| **T34** | **The turn-on corrector ↔ a falling line's valley loss** (control; item 3, A232, A235, A236) | After a falling line step the rails take ~80 µs to share it; the slotted phase with the highest rail turns its low side off at +1..+5 A (no reversed current) for 25-30 µs. Every hard turn-on reports "early" and dt_pred climbs 0.28 ns per period: on N75 / N13 past cfg_rs_high (a restart), and the restored valley then meets a delay ~8 ns too long, so the body diode conducts first (a 12-18 A spike, ≤ 165 A). Holding dt_pred on early reports whose low-side current had not reversed (A236, early_hold_a 0) removes the restart and the spike on every falling row, but the ratchet's late turn-ons were also adding charge: four modules' −8 V / 10 µs undershoot is 3 mV deeper (+2.6 A), and inside item 2's hold-off one trajectory turns into a two-period alternation (three 10-12 A spikes). | **Not adopted (A236 as registered): item 3 stays, traced and within the limits (peaks ≤ 165 A, Vo back within 1 %).** | A232, A235, A236 |
| **T35** | **Pausing at light load ↔ sinking an overshoot ↔ a minimum load** (control; item 6b, A230, A237) | Below its lower Ton limit a module pauses with every switch off: no switching loss at light load, but nothing can sink current. Every light-load row since A216 kept the 4 mΩ base, which sinks 250 A/V above 1 V and pulled the overshoot back. With a true constant-current load (A237, V7, final configuration) a release from full load to 0 A peaks +57.6 mV and stays at 1.0576 V (N0; N75 1.0460 V); 5 A returns within 1 % in 47.5 µs; 25 A is as before. Options: a stated minimum load (5 A = 5 W per module at 1 V), a sink mode at the Ton floor (switching and circulating loss), an output discharge path. | **Minimum load ~2 % per module (A237); sink mode not adopted (A238).** A deeper valley target at the Ton limit returns N0 from 0 A in 10.7 µs but latches on N75 (Vo to 1.28 V): phases 2-4 are slotted and do not follow phase 1's target in reverse, the ripple at the limit is 90-110 A. A working sink needs each phase's own reverse valley. Re-applications with the current load 152.6-171.1 A. **Closed for operation (A239): >= 5 A per module on nominal boards at 25-125 C; after a release Vo returns within 1 % in Co (V_pk - 1.01 V) / I (within 0.2 us of the records); skipping valleys to -22.7 A on N75.** | A221, A222, A230, A237, A238, A239 |
| **T36** | **Handover timing at light load ↔ the ladder during the input ramp** (start-up; item 6c, A239) | Below full load Vo reaches the 1.045 V request before the input ramp ends (at 34-41 V of 48 V). In mode P the module pauses (skipping) or does not follow the ramp, and rail 1 takes the rest of it: 5 A 18.5-22.5 V, nominal 20-30 % 14.0-16.3 V, slow S75 into 30 % (adopted plain request) 17.4-18.7 V and 4.6-5.2 V off balance 200 us later; phases 2-4 run valleys of -41..-103 A while the ladder rebalances (N75 125 C into 5 A: Vo 0.990-1.019 V at 220 us). The imbalance eats the switch-voltage margin: SH2's maximum (rail 1 + rail 2 at a hard turn-on, A144) is 36.7 V into 5 A, 32.4 V on S75 into 30 %, against 29.8 V for a full-load start-up; peaks <= 146 A. Full-load start-ups hand over after the ramp (0.2 V). No start-up criterion ever looked at the ladder. Candidates: hold the handover (or skipping) until the ramp ends; a ladder-balance condition on the request. | **Open (found 2026-10-23).** Figure `A239_p24_minimum_load/a239_minimum_load.png`, record `A239_p24_minimum_load/cosim/run_u5_N75h.json` (release records-a239); A230 `run_u_S75_30_base.json`. | A230, A231, A239 |
| **T37** | **Turn-on-delay prediction ↔ repeated load steps** (control; items 10 and 3, A240-A246) | A 1 kW accelerator as repeated constant-current steps (250 <-> 25 A per module, 1250 A/us, 10 kHz-1 MHz, at Co). Every release drives a slotted phase's valleys deep (-72..-128 A) and its error-based turn-on delay falls to 1.0-7.7 ns; 54 % of the falls over 0.5 ns come from reports whose low-side turn-off current had not reversed (the edge's ring read as a late valley). The next re-application finds that phase early (+70..+112 A): N75 210.3 / 203.3 A at 100 / 200 kHz, N0 196.5 / 195.7 A at 60 / 100 kHz (one re-application 161.5-171.1 A); the 10 kHz late fires (N0 496) are the same delay's, not phase 1's learner. Phase 1's timed low-side edge sets N0's dip (0.937-0.941 V at 30-60 kHz). Fixes, each fixing 10-200 kHz (<= 161.1 A): a fall limit (A241) ratchets the delay up where the valley stays positive (restarts, item 2 +5 / +11 A, overshoot +4-6 mV); holding late reports without reversal (A242) leaves item 3's climb unopposed (173.7 A); holding every report without reversal (A243) also clears item 3 and costs N0 1.0513 V for <= 0.92 us, but its holds at the handover leave rail 1 +0.3 V when item 2's step comes 20 us later (+2..+5.6 A at three positions) and move the release rows' NEW counts by 1-4. A244 lets the holds act only from phase 1's 32nd turn-on in mode P: every run equals its reference before its disturbance, 10-200 kHz <= 190.5 A, item 3 fixed, stage 2's misses scatter; what remains is the lock after a reversed collapse (N0 100 kHz: a -61 A release valley takes phase 4's delay 15 -> 8 ns, the holds keep it while the current is positive, 178-190 A per re-application; A240 locks the same way, 195.7 A). 1 MHz is the ladder (the load beating the slots), not the delay: N75 237.5-289.0 A in every arm. A246 lifts such a delay: a report with positive low-side current that leaves dt_pred raises it to the other slotted phases' least minus 3 ns (with positive current the node cannot swing, so a shorter delay only gives volt-seconds). N0 100 kHz 190.5 -> 150.9-156.4 A at three step positions (A244 locks at two); 36 / 46 rows bit for bit; the price is S75h 100 kHz's dip, 1.5-2.1 mV deeper, because A244's collapsed phase 4 helped that step with the same imbalance. | **Closed at 10-200 kHz (A246 adopted by user decision on 2026-10-25, despite g8 (detector) and g9 / c1 (S75h 100 kHz dip)); 1 MHz closed by T39 (A256, 2026-10-27).** A241-A243 not adopted; A244 adopted on 2026-10-24 (item 3 closed). Figures `A240_p24_accelerator_load/a240_accelerator_load.png`, `A244_p24_holds_after_handover/a244_holds_after_handover.png`, `A246_p24_held_report_floor/a246_held_report_floor.png`; records `A240_p24_accelerator_load/cosim/run_p_N75_100k.json`, `A246_p24_held_report_floor/cosim/run_h_p_N0_100k.json` against A244's `cosim/run_w_p_N0_100k.json` (releases records-a240 to records-a246). | A143, A236, A240-A244, A246 |
| **T38** | **Turn-on-delay learning ↔ the ladder after a light-load start-up** (control; item 6c, A239, A245) | Below full load the ladder lags the 137 us input ramp in mode S; in mode P the low rail's phase can lock: it turns on after its node has finished swinging (V_DS <= 0 at the command on 69-946 reports in a row), conducts in reverse, gains volt-seconds and keeps its rail low, while its valley report reads on target (the minimum of a node creeping to the reverse-conduction voltage is the last sample). S75 into 30 % stayed 4.6-5.4 V off at 300 us; history decides it. Ton trims after Wei et al. (JSSC 2021) overshoot (pilot). rev_n 16 (phases 2..N lower dt_pred one step per such report from the 16th in a row; basis TI SLUA281 2003, Sun et al. 2024): every one of 20 start-ups ends within 1 V (locked rows 0.1 V by 152-168 us), Vo minimum >= 0.9931 V (an unaided release dips to 0.9827 V), peaks <= 125 A, 5 A rows' V_DS 36.7 -> 27.6 V, locked rows' loss 3.2-6.5 W lower; full load and A244's rows unchanged. Cost: late fires and spikes during the release; one skipping-pause order hit on N0 at 10 / 20 %. | **Closed by A245, adopted by user decision on 2026-10-25 despite g2 on N0 10 / 20 %; tested: >= 5 A on N0 / N75, 30 % on S75, 25 / 125 C, one module.** Figure `A245_p24_reverse_conduction_delay/a245_reverse_conduction.png`; records `A245_p24_reverse_conduction_delay/cosim/run_[fr]_u_S75h_30.json` (release records-a245). | A230, A239, A245 |
| **T39** | **A per-phase peak limit ↔ the ladder's balance under overload** (control; item 10 at 1 MHz, A249-A258) | At 1 MHz the load beats against the slots and slotted phases peak at 211-245 A. A held turn-on delay is not the lever: a short one takes N75 from 244.6 to 207.6 A but turns phases 2-4 on hard at 12.5 V in steady state, and holding the learner after the start-up costs the fast transients (A249-A252; the learner stays). A per-phase peak limit at 200 − 5 − 14 − 69 × 2.2 / L (110 / 125 / 140 A; A253's measured 49-69 A rise in the 11 ns path, +8-14 A in the gate record) takes N75 / S75h at 1 MHz to 193.2 / 182.7 A with no-fire rows bit for bit (A254). But under 125 % load (+62.5 A) it acts every period, which is peak current control: the ladder collapses (rails ~3.5 / 25 / 3.5 / 15 V, Vo 757 / 731 / 637 mV on N0 / N75 / S75h; A254 / A255). This matches Abdelhamid et al. (TPEL 2019 / 2020; three-level flying-capacitor buck, 16.5 → 3.3 V, 0.5 A, 500 kHz). A per-phase up/down count suspends the limit at 6 (Renesas ISL68222 / 68233 count 6 cycles, then latch or retry; the hand-back to the loop is ours): every 125 % row suspends 2.0-2.9 µs after its first fire and runs as the final configuration (N0 181.3 A, ladder 0.40 V); the 1 MHz rows count ≤ 2 and keep 193.2 / 182.7 A. Price: the hand-back kick (the loop's Ton rose 1.1 ns while cut: +11-14 A on S75h, 174.6 A, 2 NEW spikes); a_S75h_d20's ladder 7 mV over for one section (the limit's own cuts); the item-2 rows suspend, so the limit no longer lowers them (211.8 / 201.0 A). The count had no ceiling, so after 90 µs at 125 % the limit stayed off 81.6-84.5 µs and a 1 MHz train in that window reached 276.9 / 209.3 A on N75 / S75h; with each count stopped at 6 (n_cap 6, A258) it re-arms 2.9 / 3.9 µs after the release and the train holds 198.0 / 187.3 A (N75 margin 2.0 A, train 10 µs after the release). | **Closed at 1 MHz (A256 adopted by user decision on 2026-10-27 despite s2 (hand-back NEW) and s3 (7 mV)); tested: plant V7, 110 A on 2.2 nH and 125 A on 2.933 nH, 140 A on 3.813 nH (A257: 125 % suspends after 16 fires, 181.0 A; +4.8 V no fire), one module + four on +250 A, 125 % load; count ceiling n_cap 6 joined by A258's registered rule (2026-10-28; t0-t3 pass); from records (D89): overload rating about 136 % (the suspended loop's peak rises 0.54 A per A and reaches 200 A at 136.4-139.5 %); a train that starts while the limit is suspended re-arms it 2.2 µs in; not run: > 125 % in co-simulation, a train 0-10 µs after an overload ends, a real fault (no hiccup path modelled).** Figures `A254_p24_peak_limit_measured_level/a254_peak_limit.png`, `A256_p24_limit_suspends_on_overload/a256_limit_suspends.png`, `A258_p24_limit_count_cap/a258_count_cap.png`, `symbolic_derivations/03_P24_native/diagnostics/D89_overload_rating.png`; records `A256_p24_limit_suspends_on_overload/cosim/run_s_o125_S75h.json` against `A255_p24_overload_on_2p2nh/cosim/run_l_o125_S75h.json` (releases records-a249 to records-a258). | A240, A249-A258 |
| **T40** | **A fault trip ↔ carrying overloads up to the rating** (protection; item 10's limit beyond 125 %, A259, D89) | Once the limit suspends, the loop carries the overload: D89 puts the rating at about 136 % (the peak rises 0.54 A per A of load and reaches 200 A at 136.4-139.5 %). Without a fault path a short or a 200 % load runs into that suspension 2.4-2.75 µs in, and the Ton the loop built while cut drives the first uncut pulse to 322-390 A (559-1151 A, V_DS 53.6-82.0 V, ladder 4-7 V off; A259 arm d). A latched trip (TPS54A20 / TPS546D24A / ISL68222 practice) with three detectors: under-voltage 0.9 V for 400 ns catches the shorts 0.52-0.91 µs in, before the suspension (174-175 A); a 220 A fault level that cuts even while the limit is suspended, counted up / down to 3, catches 200 % at 3.38 µs (283.3 A); the 10 µs mean over 350 A catches 150 % at 8.8 µs (227.7 / 258.6 A). The fault level must sit above the final configuration's own 211.8 A (a_S75h_d2's handover), so between the rating and the trip the peaks pass 200 A for up to 8.8 µs. After the shutdown the currents decay in 0.1-0.2 µs and the ladder holds (no leakage in the plant). | **Latched trip joined by A259's registered rule (2026-10-28; f1-f4 pass); tested: plant V7, one module, N75 / S75h, faults from full load at 400 µs; not run: restart (hiccup with the flying capacitors pre-charged, stage 2), N0 / N13, four modules, faults in start-up or transients, 125-150 % in co-simulation.** Figure `A259_p24_fault_trip/a259_fault_trip.png`, `symbolic_derivations/03_P24_native/diagnostics/D89_overload_rating.png`; records `A259_p24_fault_trip/cosim/run_f_ov200_N75.json` against `run_d_ov200_N75.json` (release records-a259). | D89, A259 |

## 4. The loop

```mermaid
flowchart LR
  F["L1 frequency ↓<br/>(L ↑, Eq. 4)"] -->|"I_th ∝ V√(C/L) ↓ (D57, measured)"| TH["zero-voltage threshold I_th"]
  F -->|"∝ f (A115, measured)"| SW["switching loss ↓"]
  F -->|"∝ L × R/L (D62; R/L assumed)"| CU["inductor copper ↑"]
  F -->|"one ADC sample per period (A115)"| LP["loop ceiling ↓ (60 kHz at 1 MHz)"]
  N["L2 i_neg ↑"] -->|"D57 (measured, ±0.23 V)"| HS["high-side turn-on V ↓"]
  HS --> SW
  N -->|"ΔI = 2(I + i_neg) (D58, measured)"| RP["ripple, conduction ↑"]
  TH --> M["valley margin<br/>I_th − i_neg"]
  N --> M
  M -->|"margin ≤ 2.5 A fails (A112, A115)"| TR["transient robustness"]
  LP -->|"droop ∝ 1/(fc·Co) (D59)"| DR["load-step droop ↑"]
  LP -->|"decides runaway vs slow oscillation, not the trigger (A116)"| TR
  CS["L3 Cs ↑"] -->|"ladder τ ∝ Cs (D60, A107, A116)"| TR
  CS -->|"Q/Cs ↓: turn-on V ↓ (A107)"| HS
  T13["L5 phase-1 turn-off<br/>timed ↔ comparator (T13)"] --> TR
  SL["bus slew (T18)"] --> TR
  TR -->|"keep margin: limits i_neg"| N
  SW --> EF["efficiency"]
  CU --> EF
  RP --> EF
  EF -->|"push i_neg toward I_th"| N
  CU -->|"R/L decides if lower f pays"| F
```

**The two feedbacks that close it:**
1. **Efficiency ↔ robustness through i_neg:**
   - efficiency pushes i_neg toward I_th;
   - robustness keeps a margin below it.
   - The two meet at i_neg = I_th − (worst transient valley excursion).
2. **Frequency through the inductor and the loop:**
   - a lower f lowers I_th (zero voltage at low ripple) and the
     switching loss;
   - it raises the copper and lowers the loop's ceiling, which raises
     the droop and changes the transient excursion that sets the
     margin.

**What closes the loop numerically, and what does not yet:**

| link | status |
|---|---|
| f → I_th | **measured.** D57 against the co-simulation: phases 1-3 within 0.2 V at 5 MHz (A110); every phase within 0.23 V of its own node at 1 MHz (A115). |
| i_neg → turn-on V, ripple, conduction | **measured** (A110, A115) |
| f → switching loss | **measured** (A115) |
| f → copper | **modelled.** D62 with an assumed R/L; the R/L itself is open. |
| f → loop ceiling → droop | **measured.** With the comparator, D59 is exact within 4% at 1 MHz (A116). With the timed turn-off the extremes are ~30% smaller: its frozen interval adds gain (A115). |
| margin → transient robustness | **measured, and now modelled (D63, the cycle-by-cycle valley map).** D63's peaks are within 10% on 11 co-simulated line and load steps (A116, A117), and it reproduces every load step with the comparator. Its outcome rule is refitted on 10 phase-1 crossings: slow or runaway when the crossing is deeper than ~12 A for ~25 periods or more (fitted, to be tested). **Its weak domain:** the timed 60 kHz design on 1 µs steps (the controller's learning loops). |
| Cs → ladder → line-step excursion | **measured and modelled at 1 MHz** (A116, A117, D63). 15 µF: slow ladder, line-step peaks. 3 µF: line steps pass (timed +4.8 V / 1 µs 188 A), but the handover oscillates (517 A). The window between is mapped by D63 next. |
| bus slew → robustness | measured at 1 MHz (A117). The comparator at 15 µF fails rising steps up to 50 µs: phase 1 stretches with its rail, not a slew effect. Timed falling steps are slow until ~50 µs. |

**The loop is now closed in structure and in every link.** The last
link, the transient valley excursion, is D63
(`symbolic_derivations/03_P24_native/D63_P24_VALLEY_MAP.md`): a
self-built, cycle-by-cycle model validated against 37 co-simulated
transients.
- **What it does:** it maps the design space before any run.
  - Its peak current is trusted to ~10%.
  - Its crossing rule is a fitted indicator.
- **One domain still needs the co-simulation:** the timed 60 kHz design
  on fast line steps.

## 5. How every change is scored from now on

1. **The standard matrix** (`scb_ivr.cosim.matrix.ROWS`), the same for
   every candidate:
   - n0;
   - driver mismatch m ±1 and ±3.4 ns;
   - jitter 30 and 100 ps;
   - load steps ±25 and ±62.5 A;
   - line steps ±4.8 V over 1 and 10 µs, and −8 V over 10 µs.
   - **At 1 MHz:** the step times ×5; the line-step slews stay physical
     (the bus does not change with the converter).
2. **Hard constraints** (pass/fail):
   - no cross-conduction;
   - peaks ≤ 200 A, the start-up included. The limit is a project convention since A92 (1.6 × P24's 125 A
     nominal phase peak), not the device's (EPC2067: 409 A pulsed per die). It stands for the inductor's
     saturation current (≥ 40 HBS1-class units of > 5 A per phase, D67) and the turn-off energy (D65: 72 pH
     for 40 V at 200 A);
   - every switch's V_DS ≤ 40 V over the whole run (EPC2067 continuous rating; since A144);
   - the low side at zero voltage in steady state;
   - every step recovers (`step_stats` finite).
3. **Objectives,** scored on Section 2's rows:
   - efficiency (D62 middle and ideal inductor);
   - ripple (per phase, output current, Vo);
   - load-step and line-step extremes and recovery;
   - jitter spread;
   - start-up;
   - RTL size.
4. **Report the valley margin** (I_th − i_neg, D57) with every design.
   A margin below ~2.5 A is a known failure region (T12).
5. **The mathematical model maps the curve before a choice** (D57,
   D58, D59, D62). One point is then chosen, with the weights.
6. **The acceptance gate** (`scripts/acceptance.py`) holds every
   registered criterion. Each miss is documented in its RESULTS.
7. **Registered bands are conformal** (A125, from the next experiment
   on): D63's point prediction with the Mondrian and signed 80% bands
   calibrated on every registered row so far (`register_band`). The
   recovery time gets a log band (D63 is good to ×3), the Vo extreme
   both excursions.

## 6. Decisions needed (priorities)

For the user and Mihai. Settled by experiment since the 2026-10-03 version: the frequency under an MPC-class
inductor (2.5 MHz, A124), the loop bandwidth (100 kHz), phase 1's turn-off (timed + floor, A118 / A124), the
four-module design (C13) and the package drive (A152). What is left rests on values P24 does not publish:
1. **The inductor technology and footprint (T14, T30, D67, D76, D83).** With real HBS1 units (D83) 2.5 MHz leads or
   ties at every κ (1 MHz now loses on copper: 66 W per module), but the material fails the design: core loss 34.5-44.1 W
   per module at κ 1, 106-136 W at [10]'s measured κ, efficiency 58-76 % (D85, corrected 2026-10-21), and a 2 × 41-unit
   array per phase needs 1.2-4.2 cm² against P24's 0.25-0.63 cm². [10] itself asks for a new material (µr 45-65, κ 4).
   The group's other measured materials (XVSZ2-4, D86) do not change this: best 58.3 % (XVSZ4) on their own large-signal
   data; the missing measurement is the large-signal loss per nH at D 0.075, about ±2 A ripple and 1.5-2 A DC per unit.
   An air-core parallel plate (D87) reaches 80 %+ with a gap of about 0.6-0.8 mm; the package's gap and copper decide it. Superseded: D76's 7.5-30 W
   (rms ripple = one third of [10] Eq. (1), toroid data, κ 1-4).
   Its saturation current must cover the 200 A transient peak.
2. **The transient specification (T12, T18).** Load-step size and slew, and the bus slew window (A139's
   certified table). They fix the valley margin to keep.
3. **Inductor matching across modules (T17, D66).** About ±5 % worst case keeps 200 A; ±10 % does not.
4. **The package (T19, T20):** copper thickness or a vertical output; the loop inductance; a gate driver with a
   separate turn-on path; the derating rule for ns-scale overshoot (40 V continuous used, 48 V transient
   available).
5. **The complexity budget.** A100 is +9 % cells over A97; the PI +5.8 %; scb_vff and the floor add more.
6. **The auxiliary branch.** An extension: its own README, Section 3.

## 7. Which way to move (rules for later adjustment)

| if this changes | move | because |
|---|---|---|
| a magnetic (MPC-class) inductor array | 2.5 MHz, 12.5 % (A124); saturation ≥ 200 A per phase | T14 (D67) |
| the inductor's footprint per phase is fixed (in-package, air-core) | D64: ≤ 0.5 cm² → 5 MHz; 1-2 cm² → 2-3 MHz with a 10-15% target; never 1 MHz below ~6 cm² | T14 (D64) |
| a bulky off-package inductor is allowed (h·t ≳ 0.5 mm², ~6 cm² per phase) | toward 1-1.5 MHz, i_neg 7.5-10% with the floor (A118) | T14 (D64) |
| only high-R/L inductors | 5 MHz, i_neg 15-20% | T8 optimum; margin 8-14 A |
| the transient specification tightens | lower i_neg (more margin), or the comparator turn-off plus a bus slew limit | T12, T13 |
| the timed turn-off is kept | keep the margin above ~1 A at the lowest input voltage (I_th ∝ the rail) | T12 (A116 t30 at 43.2 V) |
| a bus slew of ≥ 5 µs can be specified | at 1 MHz: the floor with Cs 6 µF, **confirmed in the co-simulation** (A118: every load and ±4.8 V / ≥ 5 µs step within 200 A) | T13, T15, T18 (A118, A120) |
| fast line steps must be met at 1 MHz | a Cs inside the window (between 3 and 15 µF: D63 maps the line steps, the co-simulation the handover), with a softer handover; and the floor turn-off for the falling steps. A slew limit alone does not save the comparator's rising steps (A117: 225 A at 50 µs). | T13, T15, T18 |
| the bus slew is limited to ≲ 2.4 V/µs | the +4.8 V / 1 µs peak stops binding | T18 |
| Co may grow | the droop at the 1 MHz loop ceiling falls ∝ 1/Co | T6 |
| a smaller node (P24 Sec. IV's 1 + 2 devices) | I_th falls (D57: 9.5-12.8% at 1 MHz), so the margin grows at the same i_neg | T12; not yet run |
| a hotter junction (85 °C design point, D73; 125 °C a bound) | R_on × 1.35 / 1.59 (A90): conduction grows, so the optimum i_neg moves down | T8 |
| the thermal path is known (R_th per module, coolant temperature) | D73's fixed point gives the hot efficiency; D74: the inductor layer binds through glass 1, ~2 % copper fill (κ 1, ~4 % at κ 4) under the columns, stacked and landing on copper; D77: with microchannels the coolant flow sets it (≥ 0.44 / 1.1 g/s per module at a 25 / 45 °C inlet); D78: the processor side must stay ≲ 85 °C | D73, D74, D77, D78 |
| the gate drivers' high-to-low mismatch can exceed the node's fall (~1-2 ns) | budget ~0.25 points per ns at 1 MHz: +3.4 ns cost 0.85 points (A119 m3p) | driver (A91, A119) |
| more modules | interleave per C02; inductor matching within about ±5 % worst case (the 200 A crossing is near ±7 %); the final design needs the slave floor (C06) | T16, T17 (D66, C14) |
| the package loop L is known | gate level: ≤ 50 pH with 3.0 Ω ± 20 % on / ≤ 0.3 Ω off per device, a high-side turn-on lead, a per-board start-up trim and a threshold-form driver interlock releasing within 1.0 ns at the slow corner (D79, A163-A179; coverage reports/FINAL_SPEC_COVERAGE.md); inductor tolerance -25 % for 200 A (A178); the ramp formulas (turn-on ≤ 3.2 V / L, turn-off ≤ 10 V / L above 150 pH) stay as conservative bounds; the loop's own loss limit is ~70 pH for 1 % | T20 (D79, A163-A172; D68, A151-A155) |

## 8. Not yet known

- **Hardware.** Every number is simulated; the first measurements would be a double-pulse V_DS capture (loop L, Q,
  di/dt by A146's CNN-then-fit procedure), steady efficiency and valley current, and V_DS through line steps.
- **Gate dynamics.** Edges are linear current ramps (A145): no gate model, no Miller plateau; which gate
  resistor gives 18-36 A/ns on EPC2067 is open (A151).
- **Above 150 pH:** only the +4.8 V / 1 µs row and start-up were run (A154, A155); corners and four modules not.
- **Output path and load side (D70, D71):** the module-to-load path (63-628 pH by Fig. 5's geometry) is not in the
  plant; its common motion drops L/4 · di/dt at the load (16-157 mV at 1 kA/µs) unless the processor-side decoupling or
  the load slew covers it; the co-simulated load-step Vo is at the modules' node. Interface items, not converter levers.
- **Loop damping.** The runs use an ideal parallel damper (Q 7); Q 15 / 30 behave the same, Q 100 / 300 and undamped
  lose the valley tracking, so the boundary is Q 30-100 independent of L (A144, A157, A158). Which physical element
  gives Q ≤ 30 (~4-8 mΩ series at the ring frequency, D70) is open.
- **Temperature (D73).** The co-simulations run at 25 °C. A lumped electrothermal fixed point in the form of the
  team's framework (Krishnakumar et al. 2026; Choi et al. 2025, threshold 85 °C), on D72's buildable array: at 85 °C the
  2.5 MHz converter is 83.9-86.3 % (all copper hot / switches only; 86.6-87.7 % at 25 °C), package-inclusive 78-84 %,
  if each 1 cm² module's path to a 25 °C coolant is ≤ 0.8-1.0 K·cm²/W (0.5-0.7 at 45 °C; the hottest module, +5 %
  current). The inductor array makes 28-44 % of the heat inside glass 2, away from the dies' spreader: its path binds,
  not the GaN (hottest die 1.3 W, 0.5 K above its case). Stable: runaway only above 5 K·cm²/W. Hot, 2.5 MHz leads
  5 MHz by 0-0.5 points. A hot R_on also moves the optimum i_neg down.
  **D74-D78** (3D conduction verified against closed forms; stack values assumed; a 250 W module on two P24 sites, D75;
  core loss by HBS1's R_acx metric, κ 1-4, D76): the inductor layer is the hottest in every case; with no via copper glass 1
  takes 35 of 72 K (κ 1, h 2·10⁴, 25 °C coolant: inductor 96.6 °C, junction 42.9 °C); ~2 % copper fill (≈ 5,700 × 30 µm
  vias per module) holds 85 °C to a 45 °C coolant at κ 1 (κ 4: ~4 % and h ≥ 5·10⁴), provided the vias land on copper and
  every ABF dielectric has ≥ 1-2 % copper. With microchannels (D77) h is 4-26·10⁴ and the coolant's rise sets the flow:
  ≥ 0.44 / 1.1 g/s per module at a 25 / 45 °C inlet (κ 1), < 0.5 W of pumping per package. The processor side (D78) is a
  second path when cooler than the IVR, a source when warmer; it binds only at κ 4 with a warm coolant (≤ 55-83 °C).
  **Superseded by D84 (2026-10-16), which reruns these cases with D83's inductor losses (61.8-71.4 W per module at κ 1,
  133.3-162.9 W at [10]'s κ):** the headline case reaches 184.5-206.8 °C at κ 1; 85 °C needs h ≥ 5·10⁴ and 1.5-2.7 %
  glass-1 fill (25 °C coolant) and ≥ 3.4 g/s per module; nothing tested meets it at [10]'s κ; the processor side binds
  at κ 1 (≤ 53-77 °C). **Rerun 2026-10-23 with the core counted once (D85; 52.4-62.0 / 123.9-153.6 W):** headline
  162.8-185.1 °C at κ 1; 85 °C needs 2.6-7.1 % fill at h 2·10⁴ or 0.6-1.6 % at h ≥ 5·10⁴ (25 °C coolant) and 1.6-3.5 g/s;
  still nothing at [10]'s κ; the processor side binds at κ 1 (≤ 67-82 °C).
- **Coss spread and per-module driver delay** (C04 Section 3).
- **Losses not modelled:** saturation (core loss: D76, bounded by κ 1-4), Coss hysteresis, AC resistance, driver quiescent power,
  output-capacitor ESR; Cs ESL.
- **P24 Sec. IV's node** (1 + 2 devices) and **Table I's 13.44 nH point** (~0.5 MHz): not run.
- **Falling ramps outside A139's table** exceed 200 A (C13); the bus slew window is a specification, not a fix.

The 1 MHz items of the 2026-10-03 list are superseded by the 2.5 MHz design (A124, D64, D67).

## 中文摘要

**现状（2026-10-08）：** 单模块和四模块设计都已冻结（2.5 MHz、12.5 %、定时关断 + 地板、100 kHz、前馈；C13）。
封装规格改到栅极层（D79、A163–A166）：每个器件开通 3.0 Ω ± 20 %、关断 ≤ 0.3 Ω；
器件分布让开通延迟在 1.5–16 ns 之间。这需要两样东西：
- 每块板单独标定启动导通时间；
- 高边开通提前量 8 ns，在交接后约 20 µs 内逐渐加满（A167）。一次性加上会在交接时造成导通时间跳变，L×0.7 冲到 219 A。
  固定提前量在 dt_pred 掉到 0 时会直通；按"最短延迟 − 1 ns"取的每板提前量安全，但不够（A166）。

A168–A172：回路上限定为 50 pH（60 pH 用 3.0 Ω 时快角点 40.3 V；换 3.5 Ω 或 75 pH / 4.0 Ω 会丢慢角点时序或线阶跃 Vo）。
低侧也用栅极模型后（关断 ≤ 2.9 + 1.8 ns），dt_pred 塌下去的地方会直通（A169：L×0.7、慢角点），提前量设上限修不了。
驱动器互锁：把栅极扣在 0 V 的形式让两段延迟串联（A170：214 A，不采用）；"阈值式"（栅极照常充电，沟道要开时互补还导通就停在阈值等，
0.5 ns）没有代价（A171），最终装置 L×0.7 重新标定后阶跃 199.7 A（余量 0.3 A）、四模块 184.2 A（A172）。RTL 不动。
A173–A176（外部评审后补测，覆盖表 reports/FINAL_SPEC_COVERAGE.md）：最终装置补跑了其余各行和四模块工况，电流、电压都没超限，只有一处例外：
L×0.7 换 5 个阶跃相位是 199.5–201.5 A，卡在 200 A 边上。下降阶跃会让相 2–4 的谷底预测重启（A176 支持提前量和低侧真实栅极同时存在这一解释；每个变体只测了一个阶跃相位）；
慢角点线路斜坡后 Vo 多下陷 3–5 mV。互锁是理想功能，它的放行时间是时序指标而不是安全指标（0.5–8.3 ns 都不改变峰值和电压）：固定 1.0 V 参考（慢角点 8.3 ns）
迟发多 26–90 %（四模块翻倍、新事件 8 → 82）；按板标定参考（1.4 ns）接近理想，但 −8 V 斜坡后在 4 个阶跃相位里有 2 个迟发到约 50 次 → 慢角点放行时间要 ≤ 1.0 ns（A179；负载阶跃的单周期尖峰数随相位散布 7–27，没有趋势，列为遗留）。
电感：L×0.75 / 0.8 五个相位都 ≤ 198.3 / 194.7 A（A178，标称器件；是测过的点，不是区间，峰值对 L 不单调）；慢器件 + L×0.75 不行（A181：启动 202–207 A、25 °C 交接冲到 278 A）→ 电感容差要按器件角点写。25 °C 定的启动校准值锁定后到 125 °C 仍可用（A181）。边沿损耗每模块多 1.7–3.9 W，效率降 0.4–1.2 个百分点（10-09 更正：原写的 0.7–1.6 是损耗占输出的百分比），热结论不变（D80）。
斜坡模型的 125–150 pH 作废；振铃 Q ≤ 30。斜坡时代判的峰值都是指令时刻电流，物理峰值高 5–8 A。
热和磁芯损耗见 D73–D78。
下面是比较各设计时的记录。

**一句话：** 所有 trade-off 最后都汇到一个量上，就是**谷底裕量**（I_th − i_neg）：负电流目标离 ZVS 门槛还差多少安培。

**闭环怎么形成：**
1. **效率往上推 i_neg：** 越接近门槛，高侧硬开通损耗越小。
2. **瞬态往下压 i_neg：** 瞬态一旦把谷底推过门槛，节点被钳在轨电压上，预测开通失去目标，时序就会崩。
   - 实测：裕量 ≤2.5 A 的设计都在某个瞬态上失败（A112 25%、A115 10%）。
   - 裕量 8.4 A（5 MHz 20%）只在线电压阶跃的边缘出问题。
3. **频率决定门槛本身：** 5 MHz 时 33.4 A，1 MHz 时 14.9 A。
   - 降频：ZVS 更便宜，纹波小。
   - 代价：电感铜损按 L 增长，电压环的采样延迟变长。
   - 所以降频值不值，看电感的 R/L：
     - < 51 µΩ/nH：1 MHz 全面胜出；
     - > 103 µΩ/nH：留在 5 MHz。

**A116 证实了这个机理：**
- 把电压环降到 30 kHz，定时关断的谷底仍被推到 −54 A，只是从失控变成 200 µs 的慢振荡。所以根源是越过门槛，环路快慢不是触发点。
- 比较器关断（c60）在 1 MHz 下修好了负载阶跃（+28/−28.6 mV，16/22 µs），稳态零代价。它是 1 MHz 的暂定控制器。
- **但 1 µs 的 ±4.8 V 线电压阶跃，所有变体都过不了 200 A**（c60 是 341/206 A，不过都能在约 50 µs 内恢复）。原因是 Cs 放大到 15 µF 后，阶梯分压慢了 5 倍。
- 裕量还随输入电压变化：43.2 V 时只剩 0.95 A，定时关断会持续振荡，比较器关断不会。

**闭环里还没量化的一环：** 瞬态时谷底会偏多少（取决于关断方式、电压环、阶梯速度），还需要一个小模型。

**闭环最后一环也补上了（D63，自建的逐周期谷底模型）：**
- 用 37 个 cosim 瞬态验证过，峰值电流误差在约 10% 以内。
- A117 用它事先登记的预测检验：峰值全中；结局分类规则判错 6 行，已按 10 个越界案例重新拟合，下次先登记再检验。
- 它的盲区是定时关断 + 60 kHz 下的快阶跃。

**A117 新发现：** Cs 有一个窗口。
- 15 µF：阶梯太慢，线电压阶跃峰值高；
- 3 µF：线电压阶跃过了（定时关断 +4.8 V/1 µs 188 A），但交接时振荡到 517 A。

**A118 确认了 1 MHz 的候选设计：** 定时关断 + 2 A 比较器地板 + Cs 6 µF。
- 负载阶跃，以及压摆 ≥5 µs 的 ±4.8 V 线电压阶跃，峰值全部在 200 A 以内；
- 启动 157 A，效率 88.97%；
- 1 µs 的快阶跃只超 1–6 A。

这个方案先后由三条独立路径找到：D63 的设计图、神经网络代理模型的搜索（A120）、强化学习（A122）。然后 cosim 证实。

**A119：候选设计跑完了整个标准矩阵。**
- 驱动失配、抖动、±25 A、10 µs 的线电压阶跃都通过；
- 剩下 −8 V/10 µs（205 A）和 1 µs 快阶跃（201/206 A）各超几安培；
- 输入降到 40 V 时，地板还消除了低输入下的极限环。

**下一步：**
1. 用地板深度、电压环带宽（最高约 68 kHz）把最后几安培压下来；
2. 1 MHz 的四模块系统。

**D64（电感的第一性原理模型）把“频率选哪个”这一环也闭上了：**
- 用平行板空心电感推出 R/L = 2ρ/(μ0·h·t)，只取决于电感高度和铜厚。
- 在 P24 那种封装内集成的尺度（每相 ≤2 cm²、高度 ≤2 mm）下，最优频率是 2–5 MHz，1 MHz 一次都不是最优。
- 1 MHz 要胜出，电感得做到每相约 6 cm²、4 mm 高，那就不是集成方案了。
- 最可能的甜点：2–3 MHz、负电流 10–15%，离 ZVS 门槛还有 5–10 A 的裕量，瞬态比 1 MHz 更好处理。

**A124（2.5 MHz、负电流 12.5%）验证了 D64 的方向：**
- 效率 90.61%，是项目里最高的（5 MHz 最优 90.17%，1 MHz 候选 88.97%）；
- 离 ZVS 门槛 7.9 A，负载阶跃和 5 MHz 一样好，下降的线电压阶跃都通过；
- 剩下的是上升的快线电压阶跃（5 µs 内 +4.8 V 时 210 A），这一条在每个频率下都存在，靠母线压摆规格、更小的 Cs 或输入前馈解决。

**以后怎么调：** 先定两件事，其余跟着走。
1. **电感工艺：** 决定选哪个频率。
2. **瞬态指标：** 负载阶跃大小，母线压摆率。决定要留多少裕量。


**封装回路（T20，A148–A150）：** 靠控制压开关过冲这条路已经关闭。A150 用 GP 贝叶斯优化在 (gr, gt) 上搜，50 pH、2 ns 下能做到 ≤ 40 V 的只有一条窄带（gr 0.675–0.725），而且在那里 2–4 µs 的上升斜坡和 L×1.3 的 5 µs 斜坡会激起 A143 的 dt_pred 振荡（203–275 A）。就算没有振荡，Vo 的代价也是恢复 41 / 31 / 52 µs、跌落 −28 / −20 / −38 mV（L×1 / 0.7 / 1.3）。**A151 换了思路，问题在驱动层面解决了：** 只放慢硬开通、关断保持快速，就能让所有开关在启动、负载阶跃和线电压阶跃下都 ≤ 40 V（连续额定），回路电感一直到 150 pH 都成立（50 pH 用 36 A/ns，100–150 pH 用 18 A/ns）。代价是稳态多 0.12–0.36 W，负载阶跃后 Vo 恢复慢约 1.9 µs。放慢母线斜率没有用。另外 EPC2067 允许 48 V 的瞬态（EPC Phase 16 可靠性报告），给了额外余量。现在限制回路电感的是损耗（约 70 pH 对应 1 %），不再是电压。**A152 补上了一个漏洞，并跑了稳健性矩阵：** A151 的 18 A/ns 在启动切换时峰值达到 224 A。原因是启动段开环、慢开通少导通，Vo 只到 0.958 V，闭环接管时 Ton 被一下加了 15 ns。把启动 Ton 加上 36 A ÷ 开通 di/dt 之后降到 155 A。这样 50 pH / 36 A/ns 在 13 行（下降阶跃、L×0.7 / 1.3、2–10 µs 斜坡）和四模块上全部通过（≤ 37.6 V，≤ 198 A）。100 pH / 18 A/ns 只在 −8 V / 10 µs 上多出 6 次迟发，没有造成后果。300 pH 不管开通多慢都不行，因为 72 A/ns 的关断振铃本身就有 48.8 V。
**电容阶梯钳位（T21，扩展 lscb_ladder，A180 / A182，开环 LTspice 单模块）：** 照搬 LSCB 的被动 0.7 V 二极管不行（GaN 死区电流被抢，相电流不均 11.3%）；开窗开关钳位能把 +4.8 V / 1 µs 阶跃时第 1 级的跳变减半（4.64 → 2.17 V，243 → 161 A，C_DC 20 µF）。换成真实检测器（A182）：0.75 V 阈值、延迟 ≤ 0.3 µs 时效果和理想触发一样，但钳位电流翻倍（289 对 146 A，只受电阻限制，是上限）；延迟 1 µs 或阈值 1.5 V 就失效。结论：不采用，这条线结束；要用需要总触发延迟 ≤ 约 0.45 µs、钳位开关按 2 倍电流选或加限流，每模块多 4 个 20–60 µF 电容和 3 个浮动开关。

## Appendix A. The A92-A100 controller scorecard (2026-10-01)

Kept as the record of T1-T5. Conditions: 5 MHz, 5% (−6.25 A), ~250 A
resistive load, last 200 cycles; I-only voltage loop (before A104).

**Its Section 0 found** that the high side turns on at its resonance
valley (~9 V of 12 V), not at zero voltage. That loss was larger than
every loss the A92-A100 changes moved, which led to T8 and
A110-A116.

### A.1 The designs

| design | what it changed | status |
|---|---|---|
| **A92** | error-based correctors (94 ps targets, gain 1/2), fixed slots | was adopted |
| **A93** | slots follow the last period (T/nP) | not adopted |
| **A97** | slots from the two-period average, with the missed-slot guard | adopted (the slot rule today) |
| A98 g4 | A97 with corrector gain 1/4 | not adopted |
| A99 | A97 with phase 1's turn-off timed, dlo ±1 LSB | not adopted |
| **A100** | A99 with an adaptive dlo step (cap 32 LSB) | adopted as A105's I2 |

### A.2 The scorecard

**Hard constraints:** no cross-conduction, peaks ≤ 200 A. Every design
listed meets them in every run made.

| metric | A92 | A93 | **A97** | A98 g4 | A99 | **A100** |
|---|---|---|---|---|---|---|
| **start-up:** peak current at m = -3.4 ns (handover) | **827 A** | 172 A | 156 A | - | 156 A¹ | 156 A¹ |
| **steady state:** windowed dither, no jitter | 0.49 A | 1.31 A | 0.57 A | - | **0.04 A** | **0.04 A**² |
| turn-off current spread, phases 2-4, no jitter | 0.16-0.17 A | 0.28-0.55 A | 0.18-0.21 A | - | **0.018 A** | **0.021 A**² |
| **30 ps jitter:** spread, phases 2-4 | 0.52-0.61 A | 0.71-0.98 A | 0.56-0.66 A | 0.56-0.62 A | **0.39-0.42 A** | 0.42-0.47 A |
| 30 ps: period spread | 0.60 ns | 0.57 ns | 0.59 ns | 0.59 ns | **0.19 ns** | 0.37 ns |
| 30 ps: high-side turn-ons before the valley, phases 2-4 | 21-27% | 29-37% | 22-26% | **12-16%** | 16-18% | 17-18% |
| **100 ps jitter:** spread, phases 2-4 | 1.39-1.61 A | 1.95-2.69 A | 1.59-1.79 A | 1.65-1.88 A | **1.02-1.16 A** | 1.03-1.20 A |
| 100 ps: reverse-conduction loss P_rev | 91 mW | 89 mW | 89 mW | **172 mW** | 74 mW | 74 mW |
| 100 ps: early low-side turn-on loss (A91's estimate) | 31-102 mW | 30-102 mW | 31-102 mW | **12-39 mW** | 30-99 mW | 30-99 mW |
| **phase 1's own turn-off current spread**, 30 / 100 ps | **0.17 / 0.19 A** | 0.17 / 0.19 A | 0.17 / 0.19 A | 0.17 / 0.19 A | 0.39 / 1.13 A | 0.43 / 1.16 A |
| **load steps ±25 A / ±62.5 A:** phase 1's largest turn-off current deviation | (comparator: 0.37 A) | - | 0.37 A | - | **19-23 A** (±62.5 A) | 0.6-0.7 / 1.4-1.7 A |
| load steps: Vo excursion ±25 A / ±62.5 A (I-only loop) | - | - | 50 / 122-127 mV | - | 83-103 mV³ | 49-50 / 120-126 mV |
| **driver mismatch m = ±1, +3.4 ns** | tolerated | tolerated | tolerated | - | not tested | not tested |
| **RTL size** (cells) | 38 456 | 39 571 | 40 296 | 40 296 | 41 605 | 43 924 |

**Notes:**
1. Bit-identical to A97 before phase 1's switch to timed mode (A99's
   gate).
2. From the 300-400 µs interval of A100's step runs, before the step and
   without jitter.
3. Smaller only because phase 1 runs far from its operating point
   (turn-off current +16.9 / −24.9 A).

### A.3 Real improvements and trades (D53/D54)

**Phase 4's turn-off current per unit edge jitter, ratio to A97,
against frequency:**

| ω/π | 0.12 | 0.25 | 0.33 | 0.5 | 0.67 | 0.75 | 1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| A92 fixed slots | 0.93 | 0.82 | 0.76 | **0.71** | 0.76 | 0.82 | 1.00 |
| A93 follow slots | 0.98 | 0.96 | 0.97 | 1.07 | 1.29 | 1.45 | **1.93** |
| A99 timed phase 1 | 0.74 | 0.63 | 0.58 | **0.54** | 0.57 | 0.61 | 0.74 |

- **A move along the curve** (the slot rule, A92 → A93 → A97) shifts
  gain between bands. Bode's sensitivity integral limits it.
- **A structural change lowers the whole curve.** A99's timed turn-off
  removes phase 1's comparator amplification (×10.5); its costs appear
  in other metrics (T4, T13).
