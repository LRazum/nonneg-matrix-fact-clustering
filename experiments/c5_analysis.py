"""C5 tables and paired comparisons from finished cross-validation runs (ADR-0007).

Run from the repository root::

    python -m experiments.c5_analysis results/runs/<seed-0 run> [<seed-1 run> ...] --out results/c5

Every input is a run directory with ``cv_results.json`` and ``run.json``. Seeds are shown
separately and never combined or chosen. The player is the unit of inference; statistics
are descriptive (ADR-0007, "Mjere, hipoteze i izvještavanje").
"""
from __future__ import annotations

import argparse
from itertools import combinations
import json
from math import comb
from pathlib import Path

import numpy as np

COMPARISONS = (("kl", "frobenius"), ("kl", "peaks"))
BOOTSTRAP_RESAMPLES = 10_000
BOOTSTRAP_SEED = 20261201


def sign_test(differences) -> dict:
    """Two-sided exact sign test; zero differences are dropped and counted."""
    d = [x for x in differences if x != 0]
    n, positive = len(d), sum(x > 0 for x in d)
    k = min(positive, n - positive)
    p = min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0
    return {"n": n, "positive": positive, "negative": n - positive,
            "zeros": len(differences) - n, "p": p}


def holm(pvalues: list[float]) -> list[float]:
    """Holm step-down adjusted p-values, in the input order."""
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    adjusted, running = [0.0] * len(pvalues), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(pvalues) - rank) * pvalues[i]))
        adjusted[i] = running
    return adjusted


def bootstrap_mean(differences, resamples=BOOTSTRAP_RESAMPLES, seed=BOOTSTRAP_SEED) -> dict:
    """Percentile interval of the mean over resampled players (coarse: few distinct samples)."""
    d = np.asarray(differences, dtype=float)
    rng = np.random.default_rng(seed)
    means = d[rng.integers(0, len(d), size=(resamples, len(d)))].mean(axis=1)
    low, high = np.percentile(means, [2.5, 97.5])
    return {"low": float(low), "high": float(high), "resamples": resamples, "seed": seed,
            "distinct_samples": comb(2 * len(d) - 1, len(d))}


def describe(values) -> dict:
    v = np.asarray(values, dtype=float)
    return {"mean": float(v.mean()), "min": float(v.min()), "max": float(v.max()),
            "std": float(v.std(ddof=1)) if len(v) > 1 else None}


def analyse(results: dict) -> dict:
    """Per-player micro-F1, per-recording F1 by mode, paired differences and tests."""
    methods = results["methods"]
    players = sorted(int(g) for g in next(iter(methods.values()))["folds"])
    out = {"players": players, "methods": {}, "comparisons": {}}
    recordings = {}
    for name, method in methods.items():
        folds = method["folds"]
        if sorted(int(g) for g in folds) != players:
            raise ValueError(f"{name}: folds {sorted(folds)} differ from {players}")
        micro = [folds[str(g)]["pooled"]["f1"] for g in players]
        rows = [r for g in players for r in folds[str(g)]["recordings"]]
        recordings[name] = {r["id"]: r for r in rows}
        out["methods"][name] = {
            "micro_f1_by_player": dict(zip(map(str, players), micro)),
            "micro_f1": describe(micro),
            "mean_recording_f1": {m: float(np.mean([r["f1"] for r in rows if r["mode"] == m]))
                                  for m in ("comp", "solo")},
            "n_recordings": len(rows),
            "selected": {str(g): folds[str(g)]["selected"] for g in players},
            "grid_rounds": {str(g): folds[str(g)]["grid_rounds"] for g in players},
            "at_bound": {str(g): folds[str(g)]["at_bound"] for g in players},
            "unresolved_edges": {str(g): folds[str(g)]["unresolved_edges"] for g in players},
        }
    present = [(a, b) for a, b in COMPARISONS if a in methods and b in methods]
    tests = {}
    for a, b in present:
        ma, mb = out["methods"][a]["micro_f1_by_player"], out["methods"][b]["micro_f1_by_player"]
        by_player = [ma[str(g)] - mb[str(g)] for g in players]
        if set(recordings[a]) != set(recordings[b]):
            raise ValueError(f"{a} and {b} were scored on different recordings")
        by_recording = {i: recordings[a][i]["f1"] - recordings[b][i]["f1"] for i in sorted(recordings[a])}
        tests[f"{a}-{b}"] = sign_test(by_player)
        out["comparisons"][f"{a}-{b}"] = {
            "by_player": dict(zip(map(str, players), by_player)),
            "by_player_summary": describe(by_player),
            "by_recording_summary": {**describe(list(by_recording.values())),
                                     "positive": sum(x > 0 for x in by_recording.values()),
                                     "negative": sum(x < 0 for x in by_recording.values()),
                                     "n": len(by_recording)},
            "by_recording": by_recording,
            "sign_test": tests[f"{a}-{b}"],
            "bootstrap_players": bootstrap_mean(by_player),
        }
    # ADR-0007 corrects the two main comparisons together; with only one (extra seeds) there is none.
    adjusted = holm([t["p"] for t in tests.values()]) if len(tests) == len(COMPARISONS) else [None] * len(tests)
    for key, value in zip(tests, adjusted):
        out["comparisons"][key]["sign_test"]["p_holm"] = value
    return out


def _f(x) -> str:
    return "—" if x is None else f"{x:.3f}".replace(".", ",")


def _p(x) -> str:
    """p-values without rounding away exact values: 2/2**6 = 0.03125 and Holm's 0.0625."""
    return "—" if x is None else f"{x:.5f}".rstrip("0").rstrip(".").replace(".", ",")


def markdown(runs: list[dict]) -> str:
    lines = ["# C5: rezultati unakrsne provjere s izostavljenim gitaristom", "",
             "Izvor: `experiments/c5_analysis.py` nad zapisima pokretanja navedenima uz svaku "
             "tablicu. Glavna mjera je mikro-$F_1$ po testnom gitaristu (ADR-0007). Statistika "
             "je opisna; sjemena se prikazuju zasebno i ne biraju se.", ""]
    for run in runs:
        a, players = run["analysis"], run["analysis"]["players"]
        lines += [f"## Sjeme {run['seed']} — pokretanje `{run['run_id']}`", "",
                  "| Metoda | " + " | ".join(f"g={g}" for g in players)
                  + " | prosjek | raspon | st. dev. |",
                  "|---|" + "---|" * (len(players) + 3)]
        for name, m in a["methods"].items():
            d = m["micro_f1"]
            lines.append(f"| {name} | " + " | ".join(_f(m["micro_f1_by_player"][str(g)]) for g in players)
                         + f" | {_f(d['mean'])} | {_f(d['min'])}–{_f(d['max'])} | {_f(d['std'])} |")
        lines += ["", "Sporedno, srednji $F_1$ po snimci:", "", "| Metoda | comp | solo |", "|---|---|---|"]
        lines += [f"| {n} | {_f(m['mean_recording_f1']['comp'])} | {_f(m['mean_recording_f1']['solo'])} |"
                  for n, m in a["methods"].items()]
        if a["comparisons"]:
            lines += ["", "Uparene razlike mikro-$F_1$ po gitaristu:", "",
                      "| Usporedba | prosjek | raspon | +/−/0 | p (predznak) | p (Holm) | bootstrap 95 % (gitaristi) | snimke +/− |",
                      "|---|---|---|---|---|---|---|---|"]
            for key, c in a["comparisons"].items():
                s, b, r, d = c["sign_test"], c["bootstrap_players"], c["by_recording_summary"], c["by_player_summary"]
                lines.append(f"| {key} | {_f(d['mean'])} | {_f(d['min'])}–{_f(d['max'])} | "
                             f"{s['positive']}/{s['negative']}/{s['zeros']} | {_p(s['p'])} | {_p(s['p_holm'])} | "
                             f"[{_f(b['low'])}, {_f(b['high'])}] | {r['positive']}/{r['negative']} od {r['n']} |")
        unresolved = {f"{n} g={g}": e for n, m in a["methods"].items()
                      for g, e in m["unresolved_edges"].items() if e}
        lines += ["", f"Neriješeni rubovi mreže: {unresolved or 'nema'}.", ""]
    return "\n".join(lines)


def check_runs(runs: list[dict]) -> None:
    """All seeds must come from one data key and one set of learning settings except seed and methods."""
    if len({r["data_key"] for r in runs}) != 1:
        raise ValueError(f"runs use different data keys: {sorted({r['data_key'] for r in runs})}")
    def settings(run):
        return {k: v for k, v in run["config"].items() if k not in ("seed", "methods")}
    if any(settings(r) != settings(runs[0]) for r in runs):
        raise ValueError("runs differ in learning or selection settings other than seed and methods")
    if len({r["seed"] for r in runs}) != len(runs):
        raise ValueError("each seed must come from exactly one run")


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, default=Path("results", "c5"))
    args = parser.parse_args(argv)
    runs = []
    for directory in args.runs:
        record = json.loads((directory / "run.json").read_text(encoding="utf-8"))
        if record.get("status") != "ok":
            raise ValueError(f"{directory}: run status is {record.get('status')!r}, not 'ok'")
        results = json.loads((directory / "cv_results.json").read_text(encoding="utf-8"))
        runs.append({"run_id": directory.name, "seed": results["config"]["seed"],
                     "data_key": results["data_key"], "config": results["config"],
                     "analysis": analyse(results)})
    check_runs(runs)
    runs.sort(key=lambda r: r["seed"])
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "c5_summary.json").write_text(json.dumps(runs, indent=1), encoding="utf-8")
    (args.out / "README.md").write_text(markdown(runs), encoding="utf-8")
    print(markdown(runs))


if __name__ == "__main__":
    main()
