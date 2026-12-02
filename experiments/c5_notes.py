"""Export the estimated notes of every C5 test recording, for error analysis (C6).

Run from the repository root after a finished run::

    python -m experiments.c5_notes results/runs/<run> --out results/c5/notes/seed<s>.json.gz

For every method and outer fold g the cached activations of player g (templates without g)
are read, notes are extracted with the hyperparameters selected in that fold, and the
note-level scores are recomputed and checked against ``cv_results.json``. Activations are
never solved again for the NMF methods: a missing cache entry is an error.
"""
from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path

import numpy as np

from experiments import cv, full_validation
from gitara import data, transcribe


def export(run: Path, root: Path, cache: Path) -> dict:
    results = json.loads((run / "cv_results.json").read_text(encoding="utf-8"))
    config = cv.CVConfig.from_dict(results["config"])
    normalize = json.loads((run / "run.json").read_text(encoding="utf-8"))["config"]["preprocessing"].get("normalize")
    recordings, pitches, key = full_validation.load_mapped_recordings(root, cache, normalize)
    if key != results["data_key"]:
        raise ValueError(f"data key {key} differs from the run's {results['data_key']}")
    by_player = {p: [r for r in recordings if r.player == p] for p in sorted({r.player for r in recordings})}
    out = {"run": run.name, "data_key": key, "seed": config.seed, "methods": {}}
    for name, method_result in results["methods"].items():
        method, _, activations_for, _ = cv.method_stores(name, config, by_player, pitches,
                                                         cache_root=cache, data_key=key)
        if method.uses_templates:
            def missing(*_):
                raise FileNotFoundError(f"{name}: cached activations missing; nothing is re-solved")
            method.activations = missing
        rows = {}
        for g, fold in method_result["folds"].items():
            combo, stored = fold["selected"], {r["id"]: r for r in fold["recordings"]}
            for rec in by_player[int(g)]:
                H = activations_for(None, (int(g),), rec)
                intervals, est = transcribe.extract_notes(
                    H, rec.times, pitches, rec.frame_step, threshold=combo["theta"],
                    min_duration=combo["dmin"], retrigger=combo["delta"])
                scores = cv.score_notes(rec, H, pitches, combo)
                if (scores.tp, scores.n_ref, scores.n_est) != tuple(stored[rec.rec_id][k] for k in ("tp", "n_ref", "n_est")):
                    raise ValueError(f"{name} {rec.rec_id}: recomputed scores differ from cv_results.json")
                rows[rec.rec_id] = {"player": rec.player, "mode": rec.mode, "fold": int(g),
                                    "selected": combo, "f1": stored[rec.rec_id]["f1"],
                                    "onset": np.round(intervals[:, 0], 4).tolist(),
                                    "offset": np.round(intervals[:, 1], 4).tolist(),
                                    "pitch": np.asarray(est).tolist()}
        out["methods"][name] = rows
    return out


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run", type=Path)
    parser.add_argument("--root", type=Path, default=data.DEFAULT_ROOT)
    parser.add_argument("--cache", type=Path, default=Path("results/runs/_full_validation_cache"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    notes = export(args.run, args.root, args.cache)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(args.out, "wt", encoding="utf-8") as file:
        json.dump(notes, file)
    print({m: len(rows) for m, rows in notes["methods"].items()}, "->", args.out)


if __name__ == "__main__":
    main()
