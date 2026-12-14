"""READ-ONLY: grid evaluation of hypothetical standards of the Flensborg Dreiling (Jesse 427).

Reproduces every [C] figure of docs/research/flensborg_dreiling_427_standards_grid.md.
No project data is read or written: all inputs are the constants below, each taken
from the dossier (§2 data, §3 reference norms, §4 scales).

    .venv/bin/python scripts/maintenance/dreiling_427_grid.py
"""
from __future__ import annotations
import math

M = 233.856                      # Cologne / Lübeck mark, g
TOP, BOT = .759, .675            # Lindahl 1955 s. 76, fineness range
HEAVY, LIGHT = 1.01, 0.92        # Galster 1942 nr 5, group means (32 / 84 ex.)


def step(x, bands):
    for lo, hi, d in bands:
        if lo <= x < hi:
            return d
    return 0.0


def gauss(x, mu, sd):
    return math.exp(-.5 * ((x - mu) / sd) ** 2)


# --- §4.2 S: real fineness (Lot) of the silver the mint counted as 16 ---------------
S_CURATOR = [(13.0, 14.0, .02), (14.0, 14.8, .10), (14.8, 15.0, .60), (15.0, 15.2, 1.0),
             (15.2, 15.3, .60), (15.3, 15.5, .30), (15.5, 15.8, .10), (15.8, 16.0001, .01)]
S_DOSSIER = [(13.0, 14.0, .02), (14.0, 14.4, .05), (14.4, 14.8, .15), (14.8, 15.0, .50),
             (15.0, 15.1, .80), (15.1, 15.4, 1.0), (15.4, 15.6, .50), (15.6, 15.8, .12),
             (15.8, 16.0001, .01)]
SGRID = [13 + i * 0.01 for i in range(301)]


def _mixture(*parts):
    """Scale from (weight, S, sd) points, as 0.01-Lot bands; nothing above pure silver (16)."""
    return [(x - .005, x + .005, sum(w * math.exp(-.5 * ((x - m) / d) ** 2) / d for w, m, d in parts))
            for x in (13 + i * 0.01 for i in range(301))]


# --- §5.6 scales without any old assay (an old assay counts in silver of unknown purity, so it gives no S) ---
S_NO_OLD = {
    "15,16 + 15,36": _mixture((1, 15.16, .4), (1, 15.36, .2)),
    "15,16 only": _mixture((1, 15.16, .4)),
    "15,16 + 15,36 + 15,53": _mixture((1, 15.16, .4), (1, 15.36, .2), (1, 15.53, .4)),
    "flat 14-16": [(14.0, 16.0001, 1.0)],
    "flat 15-16": [(15.0, 16.0001, 1.0)],
}

# --- §4.5 nominal fineness candidates, "roundness" prior ---------------------------
LS = {11: 1, 11.25: .25, 11 + 1 / 3: .25, 11.5: .6, 11.75: .25, 12: 1, 12.25: .25,
      12.5: .6, 12.75: .25, 13: 1, 13.25: .25, 13.5: .6, 14: 1}

# --- §4.4 weight: (norm - group mean) / norm ---------------------------------------
LOSS = [(-.03, -.01, .05), (-.01, 0, .3), (0, .01, .7), (.01, .04, 1.0), (.04, .07, .5),
        (.07, .10, .15), (.10, .15, .03)]


def p_weight(n, mean):
    return step(1 - mean / (M / n), LOSS)


# --- §3 reference values, nominal fine g per 3 Pfennig ------------------------------
def fine(n, lot):
    return M / n * lot / 16


W75 = .75 * fine(176, 13)
W79 = .75 * M / 176 * 16 / 19
W87 = .75 * M / 180 * 16 / 19
W98 = .75 * fine(193, 13)
W03 = .75 * fine(192, 12.5)
VW75, VW79 = 3 * fine(500, 9), 3 * fine(516, 9)
H92, H98 = 3 * fine(558, 9), 3 * fine(576, 9)
D92, S92 = fine(230, 12), .5 * fine(114, 12)


# --- §4.3 value corridors -----------------------------------------------------------
def v_pred(f):
    """Predecessor, c. 1379-1391: better than 1392, about 3 Viertelwitten, hardly above 3/4 Witten."""
    if f <= D92:
        return 0.0
    if f < VW79 * 1.03:
        return 1.0
    if f <= W87 * 1.01:
        return 0.7
    if f <= W79:
        return 0.4
    if f <= W79 * 1.02:
        return 0.15
    return 0.02


def v_succ(f):
    """Successor, c. 1393-1402: worse than 1392, hardly below 3 Hohlpfennig."""
    if f >= D92:
        return 0.0
    if f >= W98:
        return 0.6
    if f >= H92:
        return 1.0
    if f >= H98:
        return 0.5
    if f >= H98 * .97:
        return 0.1
    return 0.02


def lik_assay(lot, f_obs, bands, sd):
    z = sum(step(s, bands) for s in SGRID)
    return sum(step(s, bands) * gauss(f_obs, lot * s / 256, sd) for s in SGRID) / z


def pct(d, cut=.02, key=lambda k: f"{k:.2f}"):
    z = sum(d.values())
    return "  ".join(f"{key(k)}: {100 * v / z:.0f}%" for k, v in sorted(d.items()) if v / z > cut)


def section(t):
    print(f"\n== {t} ==")


def main():
    section("§3 reference values (nominal fine g per 3 Pfennig)")
    print(f"3/4 Witten: 1375 {W75:.4f}  1379 {W79:.4f}  1387 {W87:.4f}  1398 {W98:.4f}  1403 {W03:.4f}")
    print(f"3 Viertelwitten: 1375 {VW75:.4f}  1379 {VW79:.4f}   3 Hohlpfennig: 1392 {H92:.4f}  1398 {H98:.4f}")
    print(f"Dreiling 1392 {D92:.4f}   1/2 Sechsling 1392 {S92:.4f}")

    section("§2 weights as pieces per mark")
    for w in (1.18, 1.05, 1.04, 1.01, 0.98, 0.92, 0.90, 0.84, 0.73):
        print(f"{w:.2f} g -> {M / w:.1f} per mark; vs 230: {100 * (w - M / 230) / (M / 230):+.1f} %")

    for name, bands in (("curator's S scale", S_CURATOR), ("reconciled S scale", S_DOSSIER)):
        for sd in (.006, .012):
            section(f"§5.1 each end of the fineness range alone - {name}, sd {sd}")
            for f in (TOP, BOT, (TOP + BOT) / 2):
                print(f"{f:.3f}:", pct({lot: LS[lot] * lik_assay(lot, f, bands, sd) for lot in LS}))
            section(f"§5.2 both ends with ONE S for the mint - {name}, sd {sd}")
            joint = {}
            for s in SGRID:
                ps = step(s, bands)
                if not ps:
                    continue
                for lp in LS:
                    if lp <= 12:
                        continue
                    a = ps * LS[lp] * gauss(TOP, lp * s / 256, sd)
                    for lq in LS:
                        if lq < 12:
                            joint[(round(s, 2), lp, lq)] = a * LS[lq] * gauss(BOT, lq * s / 256, sd)
            z = sum(joint.values())
            pair, ms = {}, {}
            for (s, lp, lq), p in joint.items():
                pair[(lp, lq)] = pair.get((lp, lq), 0) + p / z
                b = math.floor(s * 10 + 1e-9) / 10
                ms[b] = ms.get(b, 0) + p / z
            print("pairs:", "  ".join(f"{a:.2f}/{b:.2f}: {100 * p:.0f}%"
                                      for (a, b), p in sorted(pair.items(), key=lambda kv: -kv[1])[:6]))
            print("S:", pct(ms, key=lambda k: f"{k:.1f}"))
            best = max(pair, key=pair.get)
            ss = sorted((s, p) for (s, lp, lq), p in joint.items() if (lp, lq) == best)
            zb = sum(p for _, p in ss)
            mean = sum(s * p for s, p in ss) / zb
            cum, lo, hi = 0.0, None, None
            for s, p in ss:
                cum += p / zb
                lo = s if lo is None and cum >= .1 else lo
                hi = s if hi is None and cum >= .9 else hi
            print(f"best pair {best}: S mean {mean:.2f}, 80 % {lo}-{hi}; 12 Lot at that S = {12 * mean / 256:.4f}")

    section("§5.3 one 12-Lot norm for both ends vs the best pair (likelihood ratio)")
    for name, bands in (("curator", S_CURATOR), ("reconciled", S_DOSSIER)):
        zs = sum(step(s, bands) for s in SGRID)
        for sd in (.006, .012, .015):
            one = sum(step(s, bands) * gauss(TOP, 12 * s / 256, sd) * gauss(BOT, 12 * s / 256, sd) for s in SGRID) / zs
            two = max(sum(step(s, bands) * gauss(TOP, lp * s / 256, sd) * gauss(BOT, lq * s / 256, sd)
                          for s in SGRID) / zs for lp in (12.5, 13) for lq in (11.25, 11.5))
            print(f"{name}, sd {sd}: 1 : {two / one:.3g}")
    print("S a single norm would need for .675 / .759:",
          "  ".join(f"{lot}: {BOT * 256 / lot:.2f} / {TOP * 256 / lot:.2f}" for lot in (11.5, 12, 12.5, 13)))

    section("§5.4 count per mark by role and weight group (reconciled S, sd .006)")
    ns = range(195, 275)

    def cells(v, f_obs, mean, lo=195, hi=274):
        return {(n, lot): LS[lot] * v(fine(n, lot)) * p_weight(n, mean) * lik_assay(lot, f_obs, S_DOSSIER, .006)
                for n in ns if lo <= n <= hi for lot in LS}

    for tag, v, f_obs, mean in (("predecessor / heavy", v_pred, TOP, HEAVY), ("predecessor / light", v_pred, TOP, LIGHT),
                                ("successor / heavy", v_succ, BOT, HEAVY), ("successor / light", v_succ, BOT, LIGHT)):
        c = cells(v, f_obs, mean)
        z = sum(c.values())
        top = sorted(c.items(), key=lambda kv: -kv[1])[:5]
        print(f"{tag}: evidence {z / (len(ns) * sum(LS.values())):.5f}; top",
              "  ".join(f"{n}/{lot:.2f} F={fine(n, lot):.4f} {100 * p / z:.0f}%" for (n, lot), p in top))
    zl = len(ns) * sum(LS.values())
    ev = {k: sum(cells(v, f, m).values()) / zl for k, (v, f, m) in
          {"PH": (v_pred, TOP, HEAVY), "PL": (v_pred, TOP, LIGHT), "QH": (v_succ, BOT, HEAVY), "QL": (v_succ, BOT, LIGHT)}.items()}
    a = ev["PL"] * p_weight(230, HEAVY) * ev["QH"]
    b = ev["PH"] * p_weight(230, HEAVY) * ev["QL"]
    print(f"scenario A (light = predecessor) : B (heavy = predecessor) = {100 * a / (a + b):.0f} : {100 * b / (a + b):.0f}")

    section("§5.5 count non-decreasing: N_pred <= 230 <= N_succ")
    for lot in (13, 12.5):
        w = {n: v_pred(fine(n, lot)) * p_weight(n, HEAVY) for n in range(200, 231)}
        print(f"predecessor at {lot}: N", pct(w, .03, key=str), f"| F at 230 = {fine(230, lot):.4f}")
    for lot in (11.5, 11 + 1 / 3, 11.25, 11, 12):
        w = {n: v_succ(fine(n, lot)) * p_weight(n, LIGHT) for n in range(230, 262)}
        bins = {}
        for n, p in w.items():
            bins[(n // 4) * 4] = bins.get((n // 4) * 4, 0) + p
        print(f"successor at {lot:.2f}: N", pct(bins, .03, key=lambda k: f"{k}-{k + 3}"), f"| F at 240 = {fine(240, lot):.4f}")
    print("true fineness / true fine weight at the S each assay needs:")
    for tag, n, lot, f in (("230/13", 230, 13, TOP), ("240/11.5", 240, 11.5, BOT)):
        print(f"  {tag}: S = {f * 256 / lot:.2f}; weight {M / n:.5f} g; true fine {M / n * f:.5f} g")
    for s in (15.0, 15.05):
        print(f"  230/12 at S {s}: {12 * s / 256:.4f}; true fine {M / 230 * 12 * s / 256:.5f} g")
    without_old_assays()


def without_old_assays():
    """§5.6: the result with every old assay taken out of the S evidence."""
    section("§5.6 S scales without old assays")
    for name, bands in S_NO_OLD.items():
        for sd in (.006, .012):
            joint = {}
            for s in SGRID:
                ps = step(s, bands)
                for lp in LS:
                    for lq in LS:
                        if lq < 12 < lp:
                            joint[(s, lp, lq)] = (ps * LS[lp] * LS[lq] * gauss(TOP, lp * s / 256, sd)
                                                  * gauss(BOT, lq * s / 256, sd))
            z = sum(joint.values())
            pair = {}
            for (_, lp, lq), q in joint.items():
                pair[(lp, lq)] = pair.get((lp, lq), 0) + q / z
            print(f"{name}, sd {sd}:", "  ".join(f"{a:.2f}/{b:.2f}: {100 * q:.0f}%"
                  for (a, b), q in sorted(pair.items(), key=lambda kv: -kv[1])[:5]))
            pl = {lp: sum(q for (a, _), q in pair.items() if a == lp) for lp in LS if lp > 12}
            ql = {lq: sum(q for (_, b), q in pair.items() if b == lq) for lq in LS if lq < 12}
            best = max(pair, key=pair.get)
            zb = sum(q for (_, a, b), q in joint.items() if (a, b) == best)
            mean = sum(s * q for (s, a, b), q in joint.items() if (a, b) == best) / zb
            print("   upper:", pct(pl, .04), "| lower:", pct(ql, .04), f"| S of best pair {mean:.2f}")
        zs = sum(step(s, bands) for s in SGRID)
        one = sum(step(s, bands) * gauss(TOP, 12 * s / 256, .015) * gauss(BOT, 12 * s / 256, .015) for s in SGRID) / zs
        two = max(sum(step(s, bands) * gauss(TOP, lp * s / 256, .015) * gauss(BOT, lq * s / 256, .015)
                      for s in SGRID) / zs for lp in (12.5, 13) for lq in (11, 11.25, 11.5))
        ns, ev = range(195, 275), {}
        for k, (v, f, m) in {"PH": (v_pred, TOP, HEAVY), "PL": (v_pred, TOP, LIGHT),
                             "QH": (v_succ, BOT, HEAVY), "QL": (v_succ, BOT, LIGHT)}.items():
            la = {lot: lik_assay(lot, f, bands, .006) for lot in LS}
            ev[k] = sum(LS[lot] * v(fine(n, lot)) * p_weight(n, m) * la[lot] for n in ns for lot in LS)
        a, b = ev["PL"] * ev["QH"], ev["PH"] * ev["QL"]
        print(f"   one 12-Lot norm, sd 0.015: 1 : {two / one:.3g}; order A : B = {100 * a / (a + b):.0f} : {100 * b / (a + b):.0f}")


if __name__ == "__main__":
    main()
