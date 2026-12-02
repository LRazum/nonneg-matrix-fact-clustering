"""Full-corpus budget/Z3 validation and B6 stability, without changing the NMF method.

Run with one BLAS/OMP/MKL thread. ``budget`` times a full training fold; ``z3`` runs
one complete nested outer fold; ``stability`` compares full-fold templates, without
choosing parameters or producing final test scores. These are development runs, not C5.
Spectrograms are read-only .npy memory maps so the OS can reclaim their pages.
"""
from __future__ import annotations

import argparse
from dataclasses import replace
import json
from pathlib import Path
import signal
import sys
import time
import warnings

try:
    import resource
except ImportError:  # Windows has no standard-library RSS counter.
    resource = None

import numpy as np

from experiments import cv, parallel_cv, template_stability
from gitara import data, nmf, provenance, templates


class ResumableNMF(cv.NMFMethod):
    """The same C3 initialization and updates, saving a state every five iterations."""

    def __init__(self, objective, config, cache, data_key):
        super().__init__(objective, config)
        self.cache, self.data_key = Path(cache), data_key

    def fit(self, recordings):
        c = self.config
        if c.template_method != "masked" or not c.background:
            return super().fit(recordings)
        checked, _, K = templates._check_blocks([(r.A, r.R) for r in recordings])
        identity = {"version": 1, "data_key": self.data_key,
                    "settings": self.learning_settings(), "tracks": [r.rec_id for r in recordings],
                    "numpy": np.__version__}
        path = self.cache / "checkpoints" / f"{cv._fingerprint(identity)}.npz"
        elapsed = 0.0
        if path.is_file():
            with np.load(path) as state:
                meta = json.loads(str(state["meta"]))
                if meta["identity"] != identity:
                    raise ValueError("checkpoint identity mismatch")
                W = state["W"]
                Hs = [state[f"H{i}"] for i in range(len(checked))]
                history = list(state["history"])
                elapsed = meta["seconds"]
                stop = meta["stop_reason"]
        else:
            W, Hs = templates._masked_initialization(checked, seed=c.seed, background=True)
            history, stop = [], "max_iter"
        n_iter = max(0, len(history) - 1)
        while n_iter < c.max_iter and stop == "max_iter":
            tick = time.perf_counter()
            result = nmf.fit([a for a, _ in checked], W, Hs, objective=self.name,
                             max_iter=min(5, c.max_iter-n_iter), tol=c.tol)
            elapsed += time.perf_counter() - tick
            if history:
                if history[-1] != result.objective[0]:
                    raise ValueError("checkpoint objective changed on restart")
                history.extend(result.objective[1:])
            else:
                history = list(result.objective)
            W, Hs, stop = result.W, result.Hs, result.stop_reason
            n_iter = len(history) - 1
            meta = {"identity": identity, "seconds": elapsed, "stop_reason": stop}
            cv._atomic_write(path, lambda file: np.savez_compressed(file, W=W,
                history=np.asarray(history), meta=np.asarray(json.dumps(meta)),
                **{f"H{i}": h for i, h in enumerate(Hs)}))
            print(f"checkpoint {self.name} seed={c.seed} tracks={len(checked)} iterations={n_iter}", flush=True)
        self.last_diagnostics = {"n_iter": n_iter, "stop_reason": stop,
            "objective_history": [float(x) for x in history],
            "inactive": [int(k) for k in range(K) if not W[:, k].any()],
            "optimizer_seconds_across_attempts": elapsed,
            "checkpoint": str(path)}
        return W


def load_mapped_recordings(root: Path, cache: Path, normalize: str | None = "mean"):
    """Use exactly C4 preprocessing and content keys, with file-backed float64 A blocks."""
    params = cv.preprocessing_params(normalize=normalize)
    tracks = [t for t in data.list_tracks(root) if t.track_id not in data.SHIFTED_TRACKS]
    recordings, selected = [], []
    mapped = cache / f"mapped-{cv._fingerprint(params)}"
    for track in tracks:
        rec, track_key = cv.load_track(track, params, cache)
        path = mapped / f"{track.track_id}-{track_key}.npy"
        if not path.is_file():
            cv._atomic_write(path, lambda file: np.save(file, rec.A, allow_pickle=False))
        A = np.load(path, mmap_mode="r", allow_pickle=False)
        if A.shape != rec.A.shape or A.dtype != np.float64:
            raise ValueError(f"{track.track_id}: invalid mapped spectrogram")
        recordings.append(replace(rec, A=A))
        selected.append((track.track_id, track.player, track.mode, track_key))
    return recordings, np.asarray(params["pitches"], dtype=np.float64), cv._fingerprint(params, selected)


def cached_templates(recordings, config: cv.CVConfig, cache: Path, key: str,
                     objective: str, fold: int, *, require_cache: bool = False):
    method = ResumableNMF(objective, config, cache, key)
    fingerprint = cv._fingerprint(key, method.learning_settings())
    store = cv.Cache(cache / fingerprint)
    path = store.root / f"W-excl-{fold}.npz"
    if require_cache and not path.is_file():
        raise FileNotFoundError(f"missing C5 templates for {objective}, fold {fold}, seed {config.seed}: {path}")
    W = store.array(f"W-excl-{fold}",
                    lambda: method.fit([r for r in recordings if r.player != fold]),
                    lambda: method.last_diagnostics)
    expected = (recordings[0].A.shape[0], recordings[0].R.shape[0] + int(config.background))
    if W.shape != expected or not np.isfinite(W).all() or (W < 0).any():
        raise ValueError(f"invalid cached templates: {path}")
    with np.load(path) as arrays:
        details = json.loads(str(arrays["diagnostics"])) if "diagnostics" in arrays else None
    return W, {"fold": fold, "seed": config.seed, "objective": objective,
               "cache_file": str(path), "diagnostics": details,
               "cached": not bool(store.computed)}


def summarize_stability(models: dict, folds: list[int], seeds: list[int]) -> dict:
    """Pitch order is fixed by the mask; missing columns are reported as None."""
    if len(folds) < 2 or len(seeds) < 2:
        raise ValueError("stability requires at least two folds and seeds")
    result = {}
    for objective, matrices in models.items():
        across_seeds = {f: template_stability.pairwise_similarity([matrices[f, s] for s in seeds])
                        for f in folds}
        across_folds = {s: template_stability.pairwise_similarity([matrices[f, s] for f in folds])
                        for s in seeds}
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            median = np.nanmedian([v[0] for v in across_seeds.values()], axis=0)
        encode = template_stability._json_values
        result[objective] = {
            "across_seeds": {str(f): {"mean": encode(m), "min": encode(n)}
                             for f, (m, n) in across_seeds.items()},
            "across_folds": {str(s): {"mean": encode(m), "min": encode(n)}
                             for s, (m, n) in across_folds.items()},
            "summary": {"across_seeds_median": encode(median),
                        "across_folds_first_seed": encode(across_folds[seeds[0]][0])}}
    return result


def collect_diagnostics(cache: Path) -> list[dict]:
    """Read available stopping evidence; old arrays explicitly retain unknown diagnostics."""
    rows = []
    for path in sorted(cache.glob("*/*.npz")):
        if not path.name.startswith(("W-excl-", "H-excl-")):
            continue
        with np.load(path) as arrays:
            details = json.loads(str(arrays["diagnostics"])) if "diagnostics" in arrays else None
        rows.append({"artifact": path.relative_to(cache).as_posix(), "diagnostics": details})
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("phase", choices=("budget", "z3", "stability"))
    parser.add_argument("--root", type=Path, default=data.DEFAULT_ROOT)
    parser.add_argument("--cache", type=Path, default=Path("results/runs/_full_validation_cache"))
    parser.add_argument("--folds", type=int, nargs="+")
    parser.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    parser.add_argument("--normalize", choices=("mean", "none"), default="mean")
    parser.add_argument("--learn-missing", action="store_true",
                        help="explicitly learn missing full-fold B6 templates; otherwise read C5 cache only")
    parser.add_argument("--seed", type=int, default=0, help="z3: seed of the template learning (ADR-0007: 0, then 1 and 2)")
    parser.add_argument("--methods", nargs="+", choices=("kl", "frobenius", "peaks"),
                        default=["kl", "frobenius", "peaks"], help="z3: methods to run")
    parser.add_argument("--jobs", type=int, default=1,
                        help="z3: fill the cache with this many processes first (experiments/parallel_cv.py)")
    args = parser.parse_args(argv)
    folds = args.folds if args.folds is not None else ([5] if args.phase != "stability" else list(range(6)))
    if not folds or len(set(folds)) != len(folds) or not set(folds) <= set(range(6)):
        raise ValueError("folds must be distinct GuitarSet players 0..5")
    if args.phase == "stability" and (len(folds) < 2 or len(args.seeds) < 2
                                      or len(set(args.seeds)) != len(args.seeds)):
        raise ValueError("stability requires at least two folds and distinct seeds")
    normalize = None if args.normalize == "none" else args.normalize
    config = cv.CVConfig(methods=tuple(args.methods), max_iter=200, tol=1e-4,
                         transcribe_max_iter=500, transcribe_tol=1e-5, seed=args.seed)
    record = provenance.start_run("full-" + args.phase,
        {"scope": "development validation; not final C5 or a human walkthrough",
         "data": "GuitarSet 1.1.0, Zenodo 3371780, CC BY 4.0, data/README.md",
         "cv": config.to_dict(), "folds": folds, "seeds": args.seeds if args.phase == "stability" else [args.seed],
         "preprocessing": cv.preprocessing_params(normalize=normalize),
         "memory": "read-only float64 .npy maps, same preprocessing as C4",
         "cache": str(args.cache), "jobs": args.jobs}, seeds=args.seeds if args.phase == "stability" else [args.seed],
        manifest=data.DEFAULT_MANIFEST)
    directory = Path(record["dir"])
    print(f"RUN {directory}", flush=True)
    previous_sigterm = signal.getsignal(signal.SIGTERM)

    def interrupted(signum, frame):
        raise InterruptedError(f"received signal {signum}; completed cache entries are retained")

    signal.signal(signal.SIGTERM, interrupted)
    rows = []
    started = time.perf_counter()
    try:
        recordings, pitches, key = load_mapped_recordings(args.root, args.cache, normalize)
        loaded = time.perf_counter()
        print(f"Loaded {len(recordings)} mapped recordings in {loaded-started:.1f}s; key={key}", flush=True)
        cv._save_json(directory / "selection.json", {"data_key": key,
                      "recordings": [{"id": r.rec_id, "player": r.player, "mode": r.mode,
                                      "shape": list(r.A.shape)} for r in recordings]})
        if args.phase == "z3":
            def factory(name, settings, peaks_salience):
                return (cv.PeaksMethod(peaks_salience) if name == "peaks" else
                        ResumableNMF(name, settings, args.cache, key))
            if args.jobs > 1:
                timings = parallel_cv.prefill(recordings, pitches, config, cache_root=args.cache,
                    data_key=key, jobs=args.jobs, folds=folds, method_factory=factory,
                    log=lambda m: print(m, flush=True))
                cv._save_json(directory / "parallel_jobs.json", timings)
            output = cv.run_cv(recordings, pitches, config, cache_root=args.cache, data_key=key,
                               folds=folds, log=lambda m: print(m, flush=True), method_factory=factory)
            cv._save_json(directory / "cv_results.json", output)
        else:
            models = {objective: {} for objective in ("kl", "frobenius")}
            seeds = args.seeds if args.phase == "stability" else [args.seed]
            for seed in seeds:
                for objective in models:
                    for fold in folds:
                        W, row = cached_templates(recordings, replace(config, seed=seed), args.cache,
                                                   key, objective, fold,
                            require_cache=(args.phase == "stability" and not args.learn_missing))
                        rows.append(row)
                        models[objective][fold, seed] = W
                        cv._save_json(directory / "learnings.json", rows)
                        diag = row["diagnostics"]
                        print(f"{objective} fold={fold} seed={seed}: "
                              f"{None if diag is None else diag['n_iter']} iterations; "
                              f"cached={row['cached']}", flush=True)
                        if args.phase == "budget":
                            rec = next(r for r in recordings if r.player != fold)
                            method = cv.make_method(objective, config)
                            tick = time.perf_counter()
                            method.activations(W, rec)
                            rows.append({"transcription_id": rec.rec_id, "objective": objective,
                                         "seconds": time.perf_counter()-tick,
                                         "diagnostics": method.last_diagnostics})
                            cv._save_json(directory / "learnings.json", rows)
                            print(f"{objective} transcription {rec.rec_id}: "
                                  f"{method.last_diagnostics['n_iter']} iterations", flush=True)
            if args.phase == "stability":
                output = summarize_stability(models, folds, seeds)
                cv._save_json(directory / "stability.json", output)
                np.savez_compressed(directory / "templates.npz",
                    **{f"{o}_fold{f}_seed{s}": W for o, group in models.items() for (f, s), W in group.items()})
                template_stability.plot({o: b["summary"] for o, b in output.items()},
                    f"Cijeli foldovi: {len(recordings)} snimki, {len(seeds)} sjemena", directory / "stability.png")
        cv._save_json(directory / "diagnostics.json", collect_diagnostics(args.cache))
        summary = {"load_seconds": loaded-started, "total_seconds": time.perf_counter()-started,
                   "peak_rss_bytes": None if resource is None else
                       resource.getrusage(resource.RUSAGE_SELF).ru_maxrss *
                       (1 if sys.platform == "darwin" else 1024),
                   "rss_includes_mapped_file_pages": True,
                   "n_recordings": len(recordings), "data_key": key, "learnings": rows}
        provenance.finish_run(record, "ok", summary)
        print(f"PASS {record['id']}: {summary['total_seconds']:.1f}s", flush=True)
    except BaseException as error:
        cv._save_json(directory / "partial_learnings.json", rows)
        provenance.finish_run(record, "failed", errors=[repr(error)])
        raise
    finally:
        signal.signal(signal.SIGTERM, previous_sigterm)


if __name__ == "__main__":
    main()
