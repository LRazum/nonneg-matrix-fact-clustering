"""Z4: compare an independent reproduction of C5 with the published C5 records.

Run from the repository root after the reproduction finished::

    python -m experiments.z4_compare <repro run> [...] --cache <repro cache> --out results/z4

Each reproduction run is matched by seed with ``results/c5/runs/<id>/cv_results.json``. The
comparison covers the selected hyperparameters, the per-recording counts (TP, reference and
estimated notes), the micro-F1 per player and the learned templates W of the six outer folds
(``results/c5/templates/seed<s>``). Differences are reported, never hidden or rounded away.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from experiments import cv

PUBLISHED = Path("results", "c5")


def published_runs() -> dict[int, Path]:
    runs = {}
    for path in sorted((PUBLISHED / "runs").glob("*/cv_results.json")):
        results = json.loads(path.read_text(encoding="utf-8"))
        if sorted(results["folds_run"]) != list(range(6)):
            continue  # partial helper run (seed 1, folds 3-5); its folds equal the main run
        runs[results["config"]["seed"]] = path.parent
    return runs


def compare(repro: dict, original: dict) -> dict:
    if repro["data_key"] != original["data_key"]:
        raise ValueError(f"data keys differ: {repro['data_key']} vs {original['data_key']}")
    out = {}
    for name, method in original["methods"].items():
        mine = repro["methods"][name]["folds"]
        selected_equal, counts_differ, f1_diff = True, [], []
        for g, fold in method["folds"].items():
            selected_equal &= mine[g]["selected"] == fold["selected"]
            ours = {r["id"]: r for r in mine[g]["recordings"]}
            for row in fold["recordings"]:
                if any(ours[row["id"]][k] != row[k] for k in ("tp", "n_ref", "n_est")):
                    counts_differ.append(row["id"])
            f1_diff.append(abs(mine[g]["pooled"]["f1"] - fold["pooled"]["f1"]))
        out[name] = {"selected_equal": selected_equal, "recordings_with_different_counts": counts_differ,
                     "max_abs_micro_f1_difference": max(f1_diff)}
    return out


def compare_templates(repro: dict, cache: Path, seed: int) -> dict:
    config = cv.CVConfig.from_dict(repro["config"])
    with np.load(PUBLISHED / "templates" / f"seed{seed}" / "templates.npz") as stored:
        published = dict(stored)
    out = {}
    for objective in ("kl", "frobenius"):
        fingerprint = cv._fingerprint(repro["data_key"], cv.NMFMethod(objective, config).learning_settings())
        diffs = []
        for fold in range(6):
            with np.load(cache / fingerprint / f"W-excl-{fold}.npz") as arrays:
                W = arrays["x"]
            reference = published[f"{objective}_fold{fold}_seed{seed}"]
            diffs.append((float(np.max(np.abs(W - reference))), bool(np.array_equal(W, reference))))
        out[objective] = {"max_abs_difference": max(d for d, _ in diffs),
                          "bitwise_equal_folds": sum(e for _, e in diffs)}
    return out


def markdown(rows: list[dict]) -> str:
    lines = ["# Z4: neovisna reprodukcija C5", "",
             "Izvor: `experiments/z4_compare.py`. Reprodukcija je pokrenuta u čistom klonu, uz praznu "
             "predmemoriju i zaključane ovisnosti, i uspoređena sa zapisima u results/c5. Sve se uči "
             "ispočetka; ništa se ne čita iz izvorne predmemorije. Zapisi reprodukcije (okruženje, git "
             "revizija, rezultati po snimci) su u mapi runs uz ovu datoteku, bez lokalnih putanja.", "",
             "| Sjeme | Reprodukcija | Izvorno | Metoda | Isti parametri | Snimke s različitim brojem nota | "
             "Najveća razlika mikro-$F_1$ | $W$: najveća razlika, bitovno isti foldovi |",
             "|---|---|---|---|---|---|---|---|"]
    for row in rows:
        for name, c in row["scores"].items():
            w = row["templates"].get(name)
            wtext = "—" if w is None else f"{w['max_abs_difference']:.2e}, {w['bitwise_equal_folds']}/6"
            lines.append(f"| {row['seed']} | `{row['repro_run']}` | `{row['original_run']}` | {name} | "
                         f"{'da' if c['selected_equal'] else 'NE'} | {len(c['recordings_with_different_counts'])} | "
                         f"{c['max_abs_micro_f1_difference']:.2e} | {wtext} |")
    envs = {(r["repro_git"]["commit"], r["repro_git"]["dirty"], r["environment"]["python"].split()[0],
             r["environment"]["packages"].get("numpy")) for r in rows}
    lines += ["", "Okruženje reprodukcije (commit, necommitirane promjene, Python, NumPy): "
              + "; ".join(f"`{c[:7]}`, {'da' if d else 'ne'}, {py}, {np_}" for c, d, py, np_ in sorted(envs)) + ".",
              "", "Ograničenje: reprodukcija je izvedena na istom računalu i s istim BLAS-om kao izvorni C5, "
              "pa bitovna jednakost ne dokazuje istu jednakost na drugom procesoru ili BLAS-u."]
    return "\n".join(lines) + "\n"


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path("results", "z4"))
    args = parser.parse_args(argv)
    originals = published_runs()
    rows = []
    for run in args.runs:
        record = json.loads((run / "run.json").read_text(encoding="utf-8"))
        if record["status"] != "ok":
            raise ValueError(f"{run}: status {record['status']!r}")
        repro = json.loads((run / "cv_results.json").read_text(encoding="utf-8"))
        seed = repro["config"]["seed"]
        original = json.loads((originals[seed] / "cv_results.json").read_text(encoding="utf-8"))
        rows.append({"seed": seed, "repro_run": run.name, "original_run": originals[seed].name,
                     "repro_git": record["git"], "environment": record["environment"],
                     "scores": compare(repro, original),
                     "templates": compare_templates(repro, args.cache, seed)})
    rows.sort(key=lambda r: r["seed"])
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "z4_summary.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    (args.out / "README.md").write_text(markdown(rows), encoding="utf-8")
    print(markdown(rows))


if __name__ == "__main__":
    main()
