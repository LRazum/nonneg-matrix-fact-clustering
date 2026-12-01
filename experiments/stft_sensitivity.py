"""Sensitivity of the transcription to the STFT window and hop, on one inner fold (task A6).

Run from the repository root::

    python -m experiments.stft_sensitivity --dry-run   # cost estimate, nothing is recorded
    python -m experiments.stft_sensitivity             # all settings, with a provenance record
    python -m experiments.stft_sensitivity --publish results/runs/<id>   # copy a clean record

Protocol (docs/plan/podjela/a-sara.md, A6):

* The test player (default 5) is never loaded. The validation player (default 4) plays the
  role of one inner fold of the cross-validation in ``experiments.cv``: templates are
  learned on a sample of the remaining players and the validation recordings are transcribed.
* For every STFT setting ``(n_win, hop)`` and every method (KL with masked templates and the
  spectral-peak baseline) the note hyperparameters ``(theta, delta, dmin)`` are chosen on
  the validation recordings with ``experiments.cv.select_hyperparameters`` and the same grid
  as the cross-validation. The reported F1 is therefore the best F1 on the validation player
  for that setting; it is optimistic in the same way for every setting and is only used to
  compare settings, never as a test result.
* Template learning and activations use the ``CVConfig`` defaults (200 iterations,
  ``tol = 1e-4``, seed 0, background component), so the comparison matches the runner.
* Every setting and method is attempted; a failure is recorded with its error and the
  remaining work continues.

The training sample is drawn as in B5: ``tracks_per_group`` recordings per (player, mode)
with ``default_rng(selection_seed)``. Recordings with shifted annotations are left out.
"""

from __future__ import annotations

import argparse
import json
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
from scipy.io import wavfile

from experiments import cv
from experiments.convergence import training_sample
from gitara.data import DEFAULT_MANIFEST, DEFAULT_ROOT, SHIFTED_TRACKS, SOURCE_SAMPLE_RATE, Track, list_tracks
from gitara.provenance import finish_run, start_run
from gitara.spectrogram import F_MAX, PITCHES, SAMPLE_RATE

SETTINGS = ((2048, 512), (2048, 256), (4096, 512), (4096, 256))
METHODS = ("kl", "peaks")
TIMING_ITERATIONS = 3
PUBLISHED = Path("results", "stft_sensitivity")


def split_tracks(
    tracks: Sequence[Track], test_player: int, validation_player: int, per_group: int,
    selection_seed: int, validation_per_group: int | None,
) -> tuple[list[Track], list[Track]]:
    """Training sample (players other than test and validation) and validation tracks."""
    if test_player == validation_player:
        raise ValueError("the validation player must differ from the test player")
    usable = [t for t in tracks if t.track_id not in SHIFTED_TRACKS and t.player != test_player]
    train_pool = [t for t in usable if t.player != validation_player]
    train = training_sample(train_pool, None, per_group, np.random.default_rng(selection_seed))
    validation = [t for t in usable if t.player == validation_player]
    if validation_per_group is not None:
        validation = [t for mode in ("comp", "solo")
                      for t in [t for t in validation if t.mode == mode][:validation_per_group]]
    if not validation:
        raise ValueError(f"no recordings for validation player {validation_player}")
    return train, validation


def n_frames(track: Track, hop: int) -> int:
    """Number of STFT frames of ``track`` at ``SAMPLE_RATE``, read from the WAV header."""
    rate, samples = wavfile.read(track.audio_path, mmap=True)
    if rate != SOURCE_SAMPLE_RATE:
        raise ValueError(f"{track.track_id}: expected {SOURCE_SAMPLE_RATE} Hz, got {rate} Hz")
    length = -(-len(samples) * SAMPLE_RATE // SOURCE_SAMPLE_RATE)  # resample_poly output length
    return 1 + (length - 1) // hop


def n_bins(n_win: int) -> int:
    return int(np.count_nonzero(np.fft.rfftfreq(n_win, 1 / SAMPLE_RATE) <= F_MAX))


def estimate_cost(
    train: Sequence[Track], validation: Sequence[Track], root_cache: Path, config: cv.CVConfig,
) -> dict[str, Any]:
    """Time a few KL iterations at the default setting and scale them by m * n to every setting.

    The cost of one multiplicative iteration is proportional to ``m n r``; ``r`` is fixed.
    This is an estimate, not a measurement of the other settings.
    """
    base_n_win, base_hop = SETTINGS[0]
    params = cv.preprocessing_params(base_n_win, base_hop)
    train_recs = [cv.load_track(t, params, root_cache)[0] for t in train]
    method = cv.NMFMethod("kl", cv.CVConfig(**{**config.to_dict(), "max_iter": TIMING_ITERATIONS,
                                                "tol": 0.0, "transcribe_max_iter": TIMING_ITERATIONS,
                                                "transcribe_tol": 0.0, "methods": ("kl",)}))
    start = time.perf_counter()
    W = method.fit(train_recs)
    learn_per_iter = (time.perf_counter() - start) / TIMING_ITERATIONS
    base_train_cells = sum(r.A.size for r in train_recs)
    probe = cv.load_track(validation[0], params, root_cache)[0]
    start = time.perf_counter()
    method.activations(W, probe)
    act_per_iter_per_cell = (time.perf_counter() - start) / TIMING_ITERATIONS / probe.A.size
    del train_recs

    rows = []
    for n_win, hop in SETTINGS:
        m = n_bins(n_win)
        train_cells = m * sum(n_frames(t, hop) for t in train)
        val_cells = m * sum(n_frames(t, hop) for t in validation)
        learn = learn_per_iter * train_cells / base_train_cells * config.max_iter
        act = act_per_iter_per_cell * val_cells * config.transcribe_max_iter
        rows.append({
            "n_win": n_win, "hop": hop, "bins": m,
            "train_gib": 8 * train_cells / 2**30, "largest_validation_gib":
                8 * m * max(n_frames(t, hop) for t in validation) / 2**30,
            "learning_minutes": learn / 60, "activation_minutes": act / 60,
        })
    return {"timing_iterations": TIMING_ITERATIONS, "settings": rows,
            "total_minutes": sum(r["learning_minutes"] + r["activation_minutes"] for r in rows)}


def run_setting(
    n_win: int, hop: int, train: Sequence[Track], validation: Sequence[Track], cache_root: Path,
    config: cv.CVConfig, methods: Sequence[str],
) -> dict[str, Any]:
    """All methods for one STFT setting; failures are recorded per method."""
    params = cv.preprocessing_params(n_win, hop)
    pitches = np.asarray(PITCHES, dtype=np.float64)
    result: dict[str, Any] = {"n_win": n_win, "hop": hop, "params": params, "methods": {}}
    start = time.perf_counter()
    train_recs = [cv.load_track(t, params, cache_root)[0] for t in train]
    result["train_frames"] = int(sum(r.A.shape[1] for r in train_recs))
    result["bins"] = int(train_recs[0].A.shape[0])
    result["preprocessing_seconds_train"] = time.perf_counter() - start

    for name in methods:
        entry: dict[str, Any] = {"status": "ok"}
        try:
            method = cv.make_method(name, config)
            if isinstance(method, cv.PeaksMethod):
                method.pitches = pitches
            start = time.perf_counter()
            model = method.fit(train_recs)
            entry["learning_seconds"] = time.perf_counter() - start
            inner, entry["activation_seconds"] = [], 0.0
            for track in validation:
                rec = cv.load_track(track, params, cache_root)[0]
                start = time.perf_counter()
                H = method.activations(model, rec)
                entry["activation_seconds"] += time.perf_counter() - start
                inner.append((_drop_A(rec), H))  # keep only one spectrogram in memory
            selection = cv.select_hyperparameters(inner, pitches, config)
            rows = []
            for rec, H in inner:
                scores = cv.score_notes(rec, H, pitches, selection["selected"])
                rows.append({"id": rec.rec_id, "mode": rec.mode, "f1": float(scores.f1),
                             "tp": scores.tp, "n_ref": scores.n_ref, "n_est": scores.n_est})
            entry.update({
                "selected": selection["selected"],
                "validation_mean_f1": selection["inner_mean_f1"],
                "validation_pooled": cv._pooled(rows),
                "grid_rounds": selection["grid_rounds"],
                "at_bound": selection["at_bound"],
                "unresolved_edges": selection["unresolved_edges"],
                "recordings": rows,
            })
        except Exception as error:  # recorded, not hidden; the other methods still run
            entry = {"status": "failed", "error": repr(error)}
        result["methods"][name] = entry
    return result


def publish(run_dir: Path, out_dir: Path = PUBLISHED) -> None:
    """Copy the record of a finished clean run, without local paths, to ``out_dir``."""
    record = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    if record["status"] != "ok" or record["git"]["dirty"]:
        raise ValueError(f"run {record['id']} must have finished ok on a clean work tree")
    out_dir.mkdir(parents=True, exist_ok=True)
    del record["dir"]
    # The interpreter and absolute arguments (e.g. --root) are local paths, not part of the method.
    record["command"] = ["python", *("<local path>" if Path(arg).is_absolute() else arg
                                     for arg in record["command"][1:])]
    text = json.dumps(record, indent=2, ensure_ascii=False) + "\n"
    (out_dir / "summary.json").write_text(text, encoding="utf-8")


def _drop_A(rec: cv.Recording) -> cv.Recording:
    """The recording without its spectrogram (scoring needs only times and notes)."""
    return cv.Recording(rec.rec_id, rec.player, rec.mode, np.empty((0, rec.A.shape[1])),
                        rec.freqs, rec.times, rec.frame_step, rec.R, rec.intervals, rec.pitches)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m experiments.stft_sensitivity",
                                     description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="GuitarSet folder")
    parser.add_argument("--cache", type=Path, default=cv.DEFAULT_CACHE)
    parser.add_argument("--test-player", type=int, default=5, help="never loaded")
    parser.add_argument("--validation-player", type=int, default=4)
    parser.add_argument("--tracks-per-group", type=int, default=3, help="training sample")
    parser.add_argument("--validation-per-group", type=int, help="default: all validation tracks")
    parser.add_argument("--selection-seed", type=int, default=0)
    parser.add_argument("--methods", nargs="+", default=list(METHODS), choices=METHODS)
    parser.add_argument("--dry-run", action="store_true", help="estimate the cost and stop")
    parser.add_argument("--publish", type=Path, metavar="RUN_DIR",
                        help="copy the record of a finished clean run to results/stft_sensitivity/")
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    args = _parser().parse_args(argv)
    if args.publish:
        publish(args.publish)
        return
    config = cv.CVConfig()
    train, validation = split_tracks(
        list_tracks(args.root), args.test_player, args.validation_player, args.tracks_per_group,
        args.selection_seed, args.validation_per_group,
    )
    print(f"{len(train)} training and {len(validation)} validation recordings; "
          f"test player {args.test_player} is not loaded")
    if args.dry_run:
        print(json.dumps(estimate_cost(train, validation, args.cache, config), indent=1))
        return

    run_config = {
        "data": "GuitarSet 1.1.0, audio_mono-mic, data/README.md",
        "settings": [list(s) for s in SETTINGS],
        "sample_rate": SAMPLE_RATE, "f_max": F_MAX,
        "magnitude": "STFT magnitude, no level normalization",
        "test_player": args.test_player, "validation_player": args.validation_player,
        "tracks_per_group": args.tracks_per_group, "selection_seed": args.selection_seed,
        "validation_per_group": args.validation_per_group,
        "excluded": list(SHIFTED_TRACKS),
        "train_tracks": [t.track_id for t in train],
        "validation_tracks": [t.track_id for t in validation],
        "methods": list(args.methods),
        "cv": config.to_dict(),
        "selection": "best mean per-recording F1 on the validation player (optimistic, for comparison only)",
    }
    record = start_run("stft_sensitivity", run_config,
                       seeds=sorted({config.seed, args.selection_seed}), manifest=DEFAULT_MANIFEST)
    run_dir = Path(record["dir"])
    results, failures = [], []
    try:
        for n_win, hop in SETTINGS:
            print(f"N = {n_win}, hop = {hop}", flush=True)
            setting = run_setting(n_win, hop, train, validation, args.cache, config, args.methods)
            results.append(setting)
            (run_dir / "settings.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
            for name, entry in setting["methods"].items():
                if entry["status"] != "ok":
                    failures.append(f"N={n_win} hop={hop} {name}: {entry['error']}")
                else:
                    print(f"  {name}: validation mean F1 {entry['validation_mean_f1']:.3f}, "
                          f"selected {entry['selected']}", flush=True)
    except Exception as error:
        finish_run(record, "failed", {"settings": results}, errors=[*failures, repr(error)])
        raise
    finish_run(record, "ok", {"settings": results}, errors=failures)
    print(f"Zapis pokretanja: {run_dir}")


if __name__ == "__main__":
    main()
