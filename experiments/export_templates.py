"""C5 -> B6: export the learned templates W of the six outer folds, labelled.

Run from the repository root after the final cross-validation (C5) finished for every seed::

    uv run python -m experiments.export_templates --run results/runs/<cv run id> --seeds 0 1 2

The C4 cache already stores each learned ``W`` next to the fingerprint of the data and of the
learning settings (objective, background, ``max_iter``, ``tol``, ``seed``). This script does not learn
anything: for every objective, seed and outer fold ``g`` it reads ``W-excl-g`` from the cache,
checks it, and writes one file with all of them plus a manifest with the labels (objective,
fold = held-out player, seed), the data key, the learning settings and their fingerprint, the
stored diagnostics and a SHA-256 of every matrix. A missing or invalid matrix is an error that
lists every problem; nothing is learned, substituted or skipped. B6 (cosine similarity across
seeds and folds, issue #28) reads ``templates.npz`` instead of learning the models a second time.

Outputs go to the provenance directory ``results/runs/<id>/`` (``run.json``, ``templates.npz``,
``manifest.json``); the matrices stay local, like the other bulk outputs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from experiments import cv
from gitara import provenance

OBJECTIVES = ("kl", "frobenius")


def matrix_name(objective: str, fold: int, seed: int) -> str:
    return f"{objective}_fold{fold}_seed{seed}"


def sha256_of(W: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(W, dtype=np.float64).tobytes()).hexdigest()


def collect(config: cv.CVConfig, cache: Path, data_key: str, seeds, folds,
            objectives=OBJECTIVES, shape: tuple[int, int] | None = None):
    """Read ``W-excl-<fold>`` for every (objective, seed, fold); return matrices and manifest rows.

    Raises one ``ValueError`` that lists every missing or invalid matrix.
    """
    matrices: dict[str, np.ndarray] = {}
    rows: list[dict] = []
    problems: list[str] = []
    for objective in objectives:
        for seed in seeds:
            method = cv.NMFMethod(objective, replace(config, seed=seed))
            settings = method.learning_settings()
            fingerprint = cv._fingerprint(data_key, settings)
            for fold in folds:
                path = Path(cache) / fingerprint / f"W-excl-{fold}.npz"
                label = matrix_name(objective, fold, seed)
                if not path.is_file():
                    problems.append(f"{label}: missing {path}")
                    continue
                with np.load(path) as stored:
                    W = np.asarray(stored["x"], dtype=np.float64)
                    diagnostics = (json.loads(str(stored["diagnostics"]))
                                   if "diagnostics" in stored else None)
                if W.ndim != 2 or not np.isfinite(W).all() or (W < 0).any():
                    problems.append(f"{label}: not a finite nonnegative matrix ({path})")
                    continue
                if shape is not None and W.shape != shape:
                    problems.append(f"{label}: shape {W.shape}, expected {shape}")
                    continue
                matrices[label] = W
                rows.append({"name": label, "objective": objective, "fold": fold,
                             "held_out_player": fold, "seed": seed, "shape": list(W.shape),
                             "learning_settings": settings, "fingerprint": fingerprint,
                             "diagnostics": diagnostics, "sha256": sha256_of(W)})
    if problems:
        raise ValueError("cannot export templates:\n  " + "\n  ".join(problems))
    sizes = {W.shape for W in matrices.values()}
    if len(sizes) > 1:
        raise ValueError(f"matrices have different shapes: {sorted(sizes)}")
    return matrices, rows


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m experiments.export_templates",
                                     description=__doc__.splitlines()[0])
    parser.add_argument("--run", type=Path, required=True,
                        help="provenance directory of the C5 cv run (data_key and CVConfig are read from it)")
    parser.add_argument("--cache", type=Path, default=cv.DEFAULT_CACHE)
    parser.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    parser.add_argument("--folds", type=int, nargs="+", default=list(range(6)))
    args = parser.parse_args(argv)
    if len(set(args.seeds)) != len(args.seeds) or len(set(args.folds)) != len(args.folds):
        raise ValueError("seeds and folds must be distinct")

    source = json.loads((args.run / "run.json").read_text(encoding="utf-8"))
    run_config = source["config"]
    config = cv.CVConfig.from_dict(run_config["cv"])
    data_key = run_config["data_key"]
    record = provenance.start_run(
        "export_templates",
        {"source_run": source["id"], "data_key": data_key, "cv": config.to_dict(),
         "objectives": list(OBJECTIVES), "seeds": args.seeds, "folds": args.folds,
         "preprocessing": run_config.get("preprocessing"), "cache": str(args.cache)},
        seeds=args.seeds)
    directory = Path(record["dir"])
    try:
        matrices, rows = collect(config, args.cache, data_key, args.seeds, args.folds)
        np.savez_compressed(directory / "templates.npz", **matrices)
        cv._save_json(directory / "manifest.json", {"source_run": source["id"], "data_key": data_key,
                                                    "templates": rows})
    except BaseException as error:
        provenance.finish_run(record, "failed", errors=[repr(error)])
        raise
    provenance.finish_run(record, "ok", {"n_matrices": len(matrices), "files": ["templates.npz", "manifest.json"]})
    print(f"Exported {len(matrices)} matrices to {directory}")


if __name__ == "__main__":
    main()
