"""Fill the cross-validation cache in parallel; the usual sequential ``run_cv`` then reads it.

Parallelism changes only the order in which cache entries are computed. Every template
matrix W, activation matrix H and fold result is computed once, by the code of
``cv.method_stores`` and ``cv.run_cv`` and under the same cache key, so a run after
``prefill`` gives the same numbers as a purely sequential run.

Jobs and dependencies, per method and outer fold g in ``folds``:

* ``W``: templates without player g, and without each pair {g, j} (pairs shared by folds);
* ``H``: activations of the recordings of one player with one W (waits for that W);
* ``F``: inner selection and test scores of fold g (waits for all H of fold g).

Workers are forked, so the read-only memory-mapped spectrograms are shared, not copied.
Each worker must use one BLAS/OMP/MKL thread. Linux and macOS only (needs ``fork``).
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
import multiprocessing
import os
import queue
import time

import numpy as np

from experiments import cv

THREAD_VARIABLES = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")
_STATE: dict = {}  # set in the parent before forking, read by the workers


def plan_jobs(players: Sequence[int], folds: Sequence[int], methods: Sequence[str],
              uses_templates: dict[str, bool]) -> tuple[list[tuple], dict[tuple, set], dict[tuple, set]]:
    """All jobs, and for each job the jobs it waits for and the jobs waiting for it."""
    needs: dict[tuple, set] = {}
    for name in methods:
        for g in folds:
            uses = [((g,), g)] + [(tuple(sorted((g, j))), j) for j in players if j != g]
            h_jobs = set()
            for excluded, player in uses:
                if not uses_templates[name]:
                    excluded = ()  # peaks: one H per recording, shared by all folds
                h_job = ("H", name, excluded, player)
                h_jobs.add(h_job)
                needs[h_job] = {("W", name, excluded)} if uses_templates[name] else set()
                if uses_templates[name]:
                    needs.setdefault(("W", name, excluded), set())
            needs[("F", name, g)] = h_jobs
    unlocks: dict[tuple, set] = {job: set() for job in needs}
    for job, required in needs.items():
        for other in required:
            unlocks[other].add(job)
    return sorted(needs, key=priority), needs, unlocks


def priority(job: tuple) -> tuple:
    """Longest work first: template learnings (KL slowest, larger training sets first)."""
    kind, name = job[0], job[1]
    size = len(job[2]) if kind == "W" else 0  # one excluded player = the largest training set
    return ("WHF".index(kind), name != "kl", size, repr(job))


def _run(job: tuple) -> float:
    s = _STATE
    tick = time.perf_counter()
    kind, name = job[0], job[1]
    if kind == "F":
        cv.run_cv(s["recordings"], s["pitches"], replace(s["config"], methods=(name,)),
                  cache_root=s["cache_root"], data_key=s["data_key"], folds=[job[2]],
                  peaks_salience=s["peaks_salience"], method_factory=s["method_factory"])
    else:
        _, model_for, activations_for, _ = cv.method_stores(
            name, s["config"], s["by_player"], s["pitches"], cache_root=s["cache_root"],
            data_key=s["data_key"], peaks_salience=s["peaks_salience"],
            method_factory=s["method_factory"])
        model = model_for(job[2])
        if kind == "H":
            for rec in s["by_player"][job[3]]:
                activations_for(model, job[2], rec)
    return time.perf_counter() - tick


def prefill(
    recordings: Sequence[cv.Recording], pitches: np.ndarray, config: cv.CVConfig, *,
    cache_root, data_key: str, jobs: int, folds: Sequence[int] | None = None,
    peaks_salience: Callable | None = None, method_factory: Callable | None = None,
    log: Callable[[str], None] = lambda message: None,
) -> list[dict]:
    """Compute every cache entry ``run_cv`` needs with ``jobs`` processes; return job timings."""
    if jobs < 1:
        raise ValueError("jobs must be >= 1")
    unset = [v for v in THREAD_VARIABLES if os.environ.get(v) != "1"]
    if unset:
        raise RuntimeError(f"set {', '.join(unset)} to 1: forked workers must not share BLAS threads")
    config.validate()
    pitches = np.asarray(pitches, dtype=np.float64)
    cv._check_recordings(recordings, pitches)
    players = sorted({r.player for r in recordings})
    folds = players if folds is None else list(folds)
    if not set(folds) <= set(players):
        raise ValueError(f"folds {folds} are not all players {players}")
    factory = method_factory or cv.make_method
    uses = {n: factory(n, config, peaks_salience).uses_templates for n in config.methods}
    order, needs, unlocks = plan_jobs(players, folds, config.methods, uses)

    _STATE.update(recordings=recordings, pitches=pitches, config=config, cache_root=cache_root,
                  data_key=data_key, peaks_salience=peaks_salience, method_factory=method_factory,
                  by_player={p: [r for r in recordings if r.player == p] for p in players})
    waiting = {job: set(required) for job, required in needs.items()}
    ready = [job for job in order if not waiting[job]]
    done: queue.Queue = queue.Queue()
    timings, running = [], 0
    log(f"parallel fill: {len(order)} jobs on {jobs} processes")
    try:
        # The pool's context manager terminates the workers if anything below raises.
        with multiprocessing.get_context("fork").Pool(jobs) as pool:
            while ready or running:
                while ready and running < jobs:
                    job = ready.pop(0)
                    pool.apply_async(_run, (job,),
                                     callback=lambda seconds, job=job: done.put((job, seconds, None)),
                                     error_callback=lambda error, job=job: done.put((job, None, error)))
                    running += 1
                job, seconds, error = done.get()
                running -= 1
                if error is not None:
                    raise RuntimeError(f"parallel job {job} failed: {error!r}") from error
                timings.append({"job": list(job), "seconds": seconds})
                log(f"done {job} in {seconds:.1f}s ({len(timings)}/{len(order)})")
                for other in unlocks[job]:
                    waiting[other].discard(job)
                    if not waiting[other]:
                        ready.append(other)
                ready.sort(key=priority)
    finally:
        _STATE.clear()
    return timings
