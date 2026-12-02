"""Leave-one-player-out cross-validation with nested hyperparameter selection (task C4).

Run from the repository root::

    python -m experiments.cv --dry-run            # counts only
    python -m experiments.cv --folds 0            # one outer fold, start to end (for Z3)
    python -m experiments.cv                      # all six outer folds

Protocol (docs/plan/podjela/c-mislav.md, C4):

* Outer fold ``g``: templates ``W_{\\g}`` are learned on the other players and the notes of
  player ``g`` are scored with the hyperparameters chosen by the inner loop.
* Inner loop of fold ``g``: for every other player ``j`` the templates ``W_{\\{g,j}}`` are
  learned on the remaining players and used to transcribe the recordings of ``j``. The
  hyperparameters ``(theta, delta, d_min)`` with the largest mean per-recording F1 over all
  inner recordings are selected. Player ``g`` takes no part in this choice.
* ``W_{\\{g,j}}`` equals ``W_{\\{j,g}}``, so it is learned once (cache key = sorted pair):
  with six players that is 6 outer + 15 pair learnings = 21 per method.
* If a selected value lies at the edge of its grid and the axis can still be extended, the
  grid grows by one value on that side and the inner selection is repeated (at most
  ``max_grid_rounds`` times). Edges that stay unresolved are reported, not hidden.

Everything expensive (templates, activations, per-fold results, preprocessed recordings) is
cached with atomic writes, so a restarted run skips finished work. The data and every cache
entry are tied to ``data_key`` and the fingerprint of the settings that produced them:
templates to the learning settings, activations additionally to the transcription settings
(``transcribe_max_iter``, ``transcribe_tol``), and the data key to the preprocessing,
including the optional per-recording level normalization (``--normalize mean``).
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import os
import sys
import time
import warnings
from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from experiments.convergence import SHIFTED_TRACKS  # shared list; moves to gitara.data with A4
from gitara import evaluate, provenance, templates, transcribe

DEFAULT_CACHE = Path("results", "runs", "_cache")
DEFAULT_MANIFEST = Path("data", "manifest.csv")
HYPERPARAMETERS = ("theta", "delta", "dmin")


# --------------------------------------------------------------------------- configuration


def default_axes() -> dict:
    """Placeholder grid; the real grid and the extension rule are fixed in Z2.

    ``delta`` may be ``None`` (no retrigger splitting), which is never an edge. ``step`` is
    added (or, if ``multiplicative``, multiplied) when an axis is extended.
    """
    return {
        # multiplicative: an additive step could never extend below 0.1 (theta must stay > 0)
        "theta": {"values": [0.025, 0.05, 0.1, 0.2, 0.4], "step": 2.0, "multiplicative": True,
                  "lower": 0.0, "lower_open": True, "upper": 1.0, "include_none": False},
        "delta": {"values": [0.1, 0.2, 0.4], "step": 2.0, "multiplicative": True,
                  "lower": 0.0, "lower_open": True, "upper": None, "include_none": True},
        "dmin": {"values": [0.0, 0.03, 0.06, 0.1], "step": 0.03, "multiplicative": False,
                 "lower": 0.0, "lower_open": False, "upper": None, "include_none": False},
    }


@dataclass(frozen=True)
class CVConfig:
    methods: tuple[str, ...] = ("kl", "frobenius")
    template_method: str = "masked"  # "masked" (learn_templates) or "average"
    background: bool = True
    max_iter: int = 200  # template learning
    tol: float = 1e-4  # template learning
    transcribe_max_iter: int = 200  # activations with W fixed; proposal Z2: 500
    transcribe_tol: float = 1e-4  # activations with W fixed; proposal Z2: 1e-5
    seed: int = 0
    max_grid_rounds: int = 3
    axes: dict = field(default_factory=default_axes)

    def to_dict(self) -> dict:
        return json.loads(json.dumps(asdict(self)))

    @classmethod
    def from_dict(cls, data: dict) -> CVConfig:
        known = {key: data[key] for key in data if key in cls.__dataclass_fields__}
        unknown = sorted(set(data) - set(known))
        if unknown:
            raise ValueError(f"unknown config keys: {unknown}")
        if "methods" in known:
            known["methods"] = tuple(known["methods"])
        return cls(**known)

    def validate(self) -> None:
        if self.template_method not in ("masked", "average"):
            raise ValueError(f"template_method must be 'masked' or 'average', got {self.template_method!r}")
        if not self.methods or len(set(self.methods)) != len(self.methods):
            raise ValueError("methods must be a non-empty list without duplicates")
        for method in self.methods:
            if method not in ("kl", "frobenius", "peaks"):
                raise ValueError(f"unknown method {method!r}")
        if set(self.axes) != set(HYPERPARAMETERS):
            raise ValueError(f"axes must define exactly {HYPERPARAMETERS}")
        for name, axis in self.axes.items():
            values = axis["values"]
            if not values and not axis["include_none"]:
                raise ValueError(f"axis {name} has no values")
            if list(values) != sorted(set(values)):
                raise ValueError(f"axis {name}: values must be strictly increasing")
            if axis["step"] <= 0 or (axis["multiplicative"] and axis["step"] <= 1):
                raise ValueError(f"axis {name}: invalid step {axis['step']!r}")
        if not all(0 < v <= 1 for v in self.axes["theta"]["values"]):
            raise ValueError("theta values must lie in (0, 1]")
        if any(v < 0 for v in self.axes["dmin"]["values"]):
            raise ValueError("dmin values must be nonnegative")
        if any(v <= 0 for v in self.axes["delta"]["values"]):
            raise ValueError("delta values must be positive")
        if self.max_iter < 1 or self.transcribe_max_iter < 1 or self.max_grid_rounds < 0:
            raise ValueError("max_iter and transcribe_max_iter must be >= 1 and max_grid_rounds >= 0")
        for name in ("tol", "transcribe_tol"):
            value = getattr(self, name)
            if not (math.isfinite(value) and value >= 0):
                raise ValueError(f"{name} must be finite and nonnegative, got {value!r}")


# --------------------------------------------------------------------------- data model


@dataclass(frozen=True)
class Recording:
    """One preprocessed recording: spectrogram, piano roll and reference notes."""

    rec_id: str
    player: int
    mode: str
    A: np.ndarray  # (m, n)
    freqs: np.ndarray  # (m,) Hz
    times: np.ndarray  # (n,) s
    frame_step: float  # hop / sr
    R: np.ndarray  # (K, n) bool
    intervals: np.ndarray  # (N, 2)
    pitches: np.ndarray  # (N,)


def _check_recordings(recordings: Sequence[Recording], pitches: np.ndarray) -> None:
    if len({r.rec_id for r in recordings}) != len(recordings):
        raise ValueError("recording ids must be unique")
    players = sorted({r.player for r in recordings})
    if len(players) < 3:
        raise ValueError(f"need at least 3 players for the nested protocol, got {players}")
    for r in recordings:
        n = r.A.shape[1]
        if r.R.shape != (len(pitches), n) or r.times.shape != (n,):
            raise ValueError(f"{r.rec_id}: inconsistent shapes of A, R, times and pitches")
        if r.mode not in ("comp", "solo"):
            raise ValueError(f"{r.rec_id}: mode must be 'comp' or 'solo'")


# --------------------------------------------------------------------------- atomic cache


def _atomic_write(path: Path, write: Callable) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    try:
        with temporary.open("wb") as file:
            write(file)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _save_arrays(path: Path, **arrays: np.ndarray) -> None:
    _atomic_write(path, lambda file: np.savez(file, **arrays))


def _save_json(path: Path, value: object) -> None:
    _atomic_write(path, lambda file: file.write(json.dumps(value, indent=1).encode()))


def _fingerprint(*parts: object) -> str:
    text = json.dumps(parts, sort_keys=True, default=str)
    return hashlib.sha256(text.encode()).hexdigest()[:12]


class Cache:
    """Directory of atomically written arrays and JSON files; counts what it computed."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.computed: list[str] = []

    def array(self, name: str, compute: Callable[[], np.ndarray],
              details: Callable[[], dict] | None = None) -> np.ndarray:
        path = self.root / f"{name}.npz"
        if path.is_file():
            with np.load(path) as stored:
                return stored["x"]
        started = time.perf_counter()
        value = np.asarray(compute())
        self.computed.append(name)
        diagnostics = details() if details is not None else None
        if diagnostics is not None:
            diagnostics = {**diagnostics, "seconds": time.perf_counter() - started}
        _save_arrays(path, x=value, diagnostics=np.asarray(json.dumps(diagnostics)))
        return value

    def json(self, name: str) -> dict | None:
        path = self.root / f"{name}.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    def save_json(self, name: str, value: object) -> None:
        _save_json(self.root / f"{name}.json", value)


# --------------------------------------------------------------------------- methods


class NMFMethod:
    """Learn templates W on training recordings, then solve for H with W fixed."""

    uses_templates = True

    def __init__(self, objective: str, config: CVConfig) -> None:
        self.name, self.config = objective, config
        self.last_diagnostics: dict = {}

    def learning_settings(self) -> dict:
        c = self.config
        return {"method": self.name, "template_method": c.template_method,
                "background": c.background, "max_iter": c.max_iter, "tol": c.tol, "seed": c.seed}

    def activation_settings(self) -> dict:
        c = self.config
        return {"max_iter": c.transcribe_max_iter, "tol": c.transcribe_tol}

    def fit(self, recordings: Sequence[Recording]) -> np.ndarray:
        blocks = [(r.A, r.R) for r in recordings]
        c = self.config
        if c.template_method == "average":
            self.last_diagnostics = {"algorithm": "average", "n_iter": None, "stop_reason": None}
            return templates.average_templates(blocks).W
        learned = templates.learn_templates(
            blocks, objective=self.name, max_iter=c.max_iter, tol=c.tol, seed=c.seed,
            background=c.background,
        )
        self.last_diagnostics = {"n_iter": learned.n_iter, "stop_reason": learned.stop_reason,
            "objective_history": learned.objective.tolist(), "inactive": list(learned.inactive)}
        return learned.W

    def activations(self, model: np.ndarray, recording: Recording) -> np.ndarray:
        c = self.config
        result = transcribe.activation_result(recording.A, model, self.name,
                                              c.transcribe_max_iter, c.transcribe_tol)
        self.last_diagnostics = {"n_iter": result.n_iter, "stop_reason": result.stop_reason,
            "objective_history": list(result.objective), "inactive": list(result.inactive)}
        return np.array(result.Hs[0], dtype=np.float64)


class PeaksMethod:
    """Spectral-peak baseline: no learning; the salience function comes from thread A.

    ``salience(A, freqs, pitches) -> H`` must return a nonnegative array with K rows; the
    default is ``gitara.peaks.pitch_salience`` (task A6).
    """

    name = "peaks"
    uses_templates = False
    # Part of the cache key: change it whenever the default salience function changes.
    SALIENCE_VERSION = "max-within-half-semitone-v1"

    def __init__(self, salience: Callable | None = None) -> None:
        self.salience_name = "injected"
        if salience is None:
            try:
                from gitara import peaks
            except ImportError as error:
                raise RuntimeError("method 'peaks' needs gitara.peaks, which could not be imported") from error
            salience = peaks.pitch_salience
            self.salience_name = self.SALIENCE_VERSION
        self.salience = salience
        self.pitches: np.ndarray | None = None

    def learning_settings(self) -> dict:
        return {"method": self.name, "salience": self.salience_name}

    def activation_settings(self) -> dict:
        return {}

    def fit(self, recordings: Sequence[Recording]) -> np.ndarray:
        return np.zeros((0, 0))

    def activations(self, model: np.ndarray, recording: Recording) -> np.ndarray:
        return np.asarray(self.salience(recording.A, recording.freqs, self.pitches), dtype=np.float64)


def make_method(name: str, config: CVConfig, peaks_salience: Callable | None = None):
    return PeaksMethod(peaks_salience) if name == "peaks" else NMFMethod(name, config)


# --------------------------------------------------------------------------- hyperparameters


def axis_combinations(values: dict[str, list]) -> list[dict]:
    """All combinations in a fixed order (``None`` first, then ascending values)."""
    ordered = [
        [(name, v) for v in sorted(values[name], key=lambda x: (x is not None, x))]
        for name in HYPERPARAMETERS
    ]
    return [dict(combo) for combo in itertools.product(*ordered)]


def _extension(axis: dict, edge: float, direction: int) -> float | None:
    """Value one step beyond ``edge`` in ``direction`` (-1 or +1), or None if there is no room."""
    if axis["multiplicative"]:
        candidate = edge * axis["step"] if direction > 0 else edge / axis["step"]
    else:
        candidate = edge + direction * axis["step"]
    candidate = round(candidate, 10)
    bound = axis["upper"] if direction > 0 else axis["lower"]
    if bound is None:
        return candidate
    open_bound = direction < 0 and axis["lower_open"]
    beyond = candidate > bound if direction > 0 else candidate < bound
    if open_bound and candidate <= bound:
        return None
    if beyond:
        if edge == bound:
            return None
        return float(bound)
    return candidate


def _best_combination(combos: list[dict], scores: list[float], values: dict[str, list]) -> dict:
    """Largest score; among ties the combination with fewest edge coordinates, then grid order.

    Preferring interior points keeps ties from walking the grid to an edge and being extended
    for no reason.
    """
    top = max(scores)
    edges = {}
    for name in HYPERPARAMETERS:
        numeric = [v for v in values[name] if v is not None]
        edges[name] = {min(numeric), max(numeric)} if len(numeric) >= 2 else set()
    tied = [c for c, score in zip(combos, scores) if score >= top - 1e-12]
    return min(tied, key=lambda c: sum(c[name] in edges[name] for name in HYPERPARAMETERS))


def select_hyperparameters(
    inner: Sequence[tuple[Recording, np.ndarray]],
    pitches: np.ndarray,
    config: CVConfig,
) -> dict:
    """Choose ``(theta, delta, dmin)`` maximizing the mean per-recording F1 on ``inner``.

    Ties are broken by ``_best_combination``. ``unresolved_edges`` lists edges where the grid
    could still grow but ``max_grid_rounds`` was reached; ``at_bound`` lists edges that sit on
    a hard bound (theta = 1, dmin = 0) and so cannot be extended.

    ``inner`` holds ``(recording, H)`` pairs of recordings that are NOT in the test fold.
    """
    if not inner:
        raise ValueError("no inner recordings to select hyperparameters on")
    axes = json.loads(json.dumps(config.axes))
    values = {name: list(axes[name]["values"]) + ([None] if axes[name]["include_none"] else [])
              for name in HYPERPARAMETERS}
    mean_f1: dict[tuple, float] = {}
    rounds = 0
    while True:
        combos = axis_combinations(values)
        for combo in combos:
            key = tuple(combo[name] for name in HYPERPARAMETERS)
            if key not in mean_f1:
                mean_f1[key] = float(np.mean([score_notes(r, H, pitches, combo).f1 for r, H in inner]))
        scores = [mean_f1[tuple(c[n] for n in HYPERPARAMETERS)] for c in combos]
        best = _best_combination(combos, scores, values)

        additions: dict[str, list[tuple[str, float]]] = defaultdict(list)
        at_bound: list[str] = []
        for name in HYPERPARAMETERS:
            numeric = [v for v in values[name] if v is not None]
            if len(numeric) < 2 or best[name] is None:
                continue
            for side, direction, edge in (("lower", -1, min(numeric)), ("upper", 1, max(numeric))):
                if best[name] != edge:
                    continue
                new = _extension(axes[name], edge, direction)
                if new is None or new in numeric:
                    at_bound.append(f"{name}:{side}")
                else:
                    additions[name].append((side, new))
        if additions and rounds < config.max_grid_rounds:
            for name, new_values in additions.items():
                values[name] = sorted(
                    set(values[name]) | {v for _, v in new_values}, key=lambda x: (x is not None, x)
                )
            rounds += 1
            continue
        unresolved = [f"{name}:{side}" for name, entries in additions.items() for side, _ in entries]
        break

    return {
        "selected": best,
        "inner_mean_f1": mean_f1[tuple(best[n] for n in HYPERPARAMETERS)],
        "grid_rounds": rounds,
        "final_grid": {n: values[n] for n in HYPERPARAMETERS},
        "at_bound": at_bound,  # selected value on an edge that cannot be extended (hard bound)
        "unresolved_edges": unresolved,  # on an edge that could be extended, but the round limit was hit
        "inner_scores": [
            {**dict(zip(HYPERPARAMETERS, key)), "mean_f1": score} for key, score in mean_f1.items()
        ],
    }


def score_notes(recording: Recording, H: np.ndarray, pitches: np.ndarray, combo: dict):
    est_intervals, est_pitches = transcribe.extract_notes(
        H, recording.times, pitches, recording.frame_step,
        threshold=combo["theta"], min_duration=combo["dmin"], retrigger=combo["delta"],
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)  # undefined P or R is reported as null
        return evaluate.note_scores(recording.intervals, recording.pitches, est_intervals, est_pitches)


# --------------------------------------------------------------------------- the protocol


def plan_counts_total(n_players: int, n_recordings: int) -> dict[str, int]:
    """Work per template-learning method for ``n_recordings`` recordings in all.

    Every recording is transcribed once per outer fold (its own fold or an inner fold of
    another one), so the number of activation solves is ``n_players * n_recordings``.
    """
    return {
        "template_learnings": n_players + n_players * (n_players - 1) // 2,
        "activation_solves": n_players * n_recordings,
    }


def plan_counts(n_players: int, recordings_per_player: int) -> dict[str, int]:
    """Work per template-learning method when every player has the same number of recordings."""
    return plan_counts_total(n_players, n_players * recordings_per_player)


def _num(x: float) -> float | None:
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else float(x)


def _pooled(rows: Sequence[dict]) -> dict:
    tp = sum(r["tp"] for r in rows)
    n_ref, n_est = sum(r["n_ref"] for r in rows), sum(r["n_est"] for r in rows)
    precision = tp / n_est if n_est else None
    recall = tp / n_ref if n_ref else None
    f1 = 2 * tp / (n_ref + n_est) if (n_ref + n_est) else 0.0
    return {"precision": precision, "recall": recall, "f1": f1, "tp": tp,
            "n_ref": n_ref, "n_est": n_est, "n_tracks": len(rows)}


def method_stores(
    name: str, config: CVConfig, by_player: dict[int, list[Recording]], pitches: np.ndarray, *,
    cache_root: str | Path, data_key: str, peaks_salience: Callable | None = None,
    method_factory: Callable | None = None,
):
    """Method ``name`` with its cached W, H and fold-result stores, as used by ``run_cv``.

    Returns ``(method, model_for, activations_for, folds_dir)``. ``experiments.parallel_cv``
    uses the same function, so a parallel fill writes exactly the entries ``run_cv`` reads.
    """
    method = (method_factory or make_method)(name, config, peaks_salience)
    if isinstance(method, PeaksMethod):
        method.pitches = pitches
    root = Path(cache_root)
    learn_fp = _fingerprint(data_key, method.learning_settings())
    activation_fp = _fingerprint(learn_fp, method.activation_settings())
    full_fp = _fingerprint(activation_fp, config.axes, config.max_grid_rounds)
    models = Cache(root / learn_fp)  # W depends only on the data and the learning settings
    solved = Cache(root / activation_fp)  # H also on the transcription settings
    folds_dir = Cache(root / full_fp)
    details = (lambda: method.last_diagnostics) if method.uses_templates else None

    def model_for(excluded: tuple[int, ...]) -> np.ndarray:
        if not method.uses_templates:
            return np.zeros((0, 0))
        train = [r for p in sorted(by_player) if p not in excluded for r in by_player[p]]
        return models.array(f"W-excl-{'-'.join(map(str, excluded))}",
                            lambda: method.fit(train), details)

    def activations_for(model: np.ndarray, excluded: tuple[int, ...], rec: Recording):
        tag = "-".join(map(str, excluded)) if method.uses_templates else "none"
        return solved.array(f"H-excl-{tag}-{rec.rec_id}",
                            lambda: method.activations(model, rec), details)

    return method, model_for, activations_for, folds_dir


def run_cv(
    recordings: Sequence[Recording],
    pitches: np.ndarray,
    config: CVConfig,
    *,
    cache_root: str | Path,
    data_key: str,
    folds: Sequence[int] | None = None,
    peaks_salience: Callable | None = None,
    log: Callable[[str], None] = lambda message: None,
    method_factory: Callable | None = None,
) -> dict:
    """Run the nested protocol for every method in ``config.methods``; return the results.

    ``method_factory`` optionally supplies the development runner's resumable execution;
    the default remains ``make_method`` and the numerical settings define the cache keys.
    """
    config.validate()
    pitches = np.asarray(pitches, dtype=np.float64)
    _check_recordings(recordings, pitches)
    players = sorted({r.player for r in recordings})
    by_player = {p: [r for r in recordings if r.player == p] for p in players}
    folds = players if folds is None else list(folds)
    if not set(folds) <= set(players):
        raise ValueError(f"folds {folds} are not all players {players}")

    results = {"config": config.to_dict(), "data_key": data_key, "players": players,
               "folds_run": list(folds), "methods": {}}
    for name in config.methods:
        _, model_for, activations_for, folds_dir = method_stores(
            name, config, by_player, pitches, cache_root=cache_root, data_key=data_key,
            peaks_salience=peaks_salience, method_factory=method_factory)
        method_result = {"folds": {}}
        for g in folds:
            stored = folds_dir.json(f"result-{name}-fold{g}")
            if stored is not None:
                log(f"{name} fold {g}: loaded finished result")
                method_result["folds"][str(g)] = stored
                continue
            log(f"{name} fold {g}: inner selection")
            inner = []
            for j in (p for p in players if p != g):
                log(f"{name} fold {g}: inner player {j}")
                excluded = tuple(sorted((g, j)))
                model = model_for(excluded)
                inner += [(rec, activations_for(model, excluded, rec)) for rec in by_player[j]]
            selection = select_hyperparameters(inner, pitches, config)
            log(f"{name} fold {g}: selected {selection['selected']}; testing")
            model = model_for((g,))
            rows = []
            for rec in by_player[g]:
                H = activations_for(model, (g,), rec)
                scores = score_notes(rec, H, pitches, selection["selected"])
                rows.append({"id": rec.rec_id, "player": rec.player, "mode": rec.mode,
                             "precision": _num(scores.precision), "recall": _num(scores.recall),
                             "f1": float(scores.f1), "tp": scores.tp, "n_ref": scores.n_ref,
                             "n_est": scores.n_est})
            fold_result = {**selection, "test_player": g, "recordings": rows,
                           "pooled": _pooled(rows),
                           "pooled_by_mode": {m: _pooled([r for r in rows if r["mode"] == m])
                                              for m in ("comp", "solo")
                                              if any(r["mode"] == m for r in rows)}}
            folds_dir.save_json(f"result-{name}-fold{g}", fold_result)
            method_result["folds"][str(g)] = fold_result
        pooled_f1 = [f["pooled"]["f1"] for f in method_result["folds"].values()]
        method_result["pooled_f1_mean"] = float(np.mean(pooled_f1))
        method_result["pooled_f1_std"] = float(np.std(pooled_f1, ddof=1)) if len(pooled_f1) > 1 else None
        results["methods"][name] = method_result
    return results


def run_with_provenance(
    recordings: Sequence[Recording], pitches: np.ndarray, config: CVConfig, *,
    cache_root: str | Path, data_key: str, root: str | Path = ".",
    manifest: str | Path | None = None, folds: Sequence[int] | None = None,
    peaks_salience: Callable | None = None, log: Callable[[str], None] = lambda m: None,
    preprocessing: dict | None = None,
) -> dict:
    """Run ``run_cv`` inside a provenance record (``results/runs/<id>/``).

    ``preprocessing`` (from ``preprocessing_params``) is written to the record, so the
    normalization and STFT settings behind ``data_key`` are readable without the cache.
    """
    record = provenance.start_run(
        "cv", {"cv": config.to_dict(), "data_key": data_key, "preprocessing": preprocessing,
               "folds": None if folds is None else list(folds)},
        seeds=[config.seed], manifest=manifest, root=root,
    )
    try:
        results = run_cv(recordings, pitches, config, cache_root=cache_root, data_key=data_key,
                         folds=folds, peaks_salience=peaks_salience, log=log)
        _save_json(Path(record["dir"]) / "cv_results.json", results)
    except Exception as error:
        provenance.finish_run(record, "failed", errors=[repr(error)])
        raise
    summary = {n: {"pooled_f1_mean": m["pooled_f1_mean"], "pooled_f1_std": m["pooled_f1_std"]}
               for n, m in results["methods"].items()}
    provenance.finish_run(record, "ok", {"results_file": "cv_results.json", "summary": summary})
    return results


# --------------------------------------------------------------------------- real data


def load_recordings(
    root: str | Path, cache_dir: str | Path, *, players: Sequence[int] | None = None,
    limit_per_group: int | None = None, n_win: int | None = None, hop: int | None = None,
    normalize: str | None = None,
) -> tuple[list[Recording], np.ndarray, str]:
    """Preprocess GuitarSet recordings (cached per track) and return them with a data key.

    The two recordings with shifted annotations (``SHIFTED_TRACKS``, data/README.md) are
    left out of learning and evaluation, as in B5 and B6. ``n_win`` and ``hop`` default to
    the constants of ``gitara.spectrogram``; other values (task A6) get their own cache.
    ``normalize="mean"`` divides each spectrogram by its own mean (proposal Z2); it is part
    of the spectrogram cache key and of the returned data key.
    """
    from gitara import data

    params = preprocessing_params(n_win, hop, normalize)
    tracks = [t for t in data.list_tracks(root) if t.track_id not in SHIFTED_TRACKS]
    if players is not None:
        tracks = [t for t in tracks if t.player in players]
    if limit_per_group is not None:
        kept, seen = [], defaultdict(int)
        for t in tracks:
            if seen[t.player, t.mode] < limit_per_group:
                kept.append(t)
                seen[t.player, t.mode] += 1
        tracks = kept

    from gitara import spectrogram

    recordings = []
    selected = []
    for track in tracks:
        recording, track_key = load_track(track, params, cache_dir)
        recordings.append(recording)
        selected.append((track.track_id, track.player, track.mode, track_key))
    data_key = _fingerprint(params, selected)
    return recordings, np.asarray(spectrogram.PITCHES, dtype=np.float64), data_key


NORMALIZATIONS = (None, "mean")


def preprocessing_params(n_win: int | None = None, hop: int | None = None,
                         normalize: str | None = None) -> dict:
    """Settings of the cached spectrograms; ``None`` takes the ``gitara.spectrogram`` default.

    Without normalization the dictionary is the same as before normalization existed, so
    the keys of existing caches stay valid.
    """
    from gitara import spectrogram

    if normalize not in NORMALIZATIONS:
        raise ValueError(f"normalize must be one of {NORMALIZATIONS}, got {normalize!r}")
    params = {"sr": spectrogram.SAMPLE_RATE, "n_win": n_win or spectrogram.N_WIN,
              "hop": hop or spectrogram.HOP,
              "f_max": spectrogram.F_MAX, "pitches": [int(p) for p in spectrogram.PITCHES]}
    if normalize is not None:
        params["normalize"] = normalize
    return params


def load_track(track, params: dict, cache_dir: str | Path) -> tuple[Recording, str]:
    """Preprocess one track with ``params`` (cached) and return it with its content key."""
    from gitara import data, spectrogram

    spec_dir = Path(cache_dir) / f"spec-{_fingerprint(params)}"
    track_key = _fingerprint(data.md5_file(track.audio_path), data.md5_file(track.annotation_path))
    path = spec_dir / f"{track.track_id}-{track_key}.npz"
    if not path.is_file():
        y = data.load_audio(track, params["sr"])
        A, freqs, times = spectrogram.stft_magnitude(
            y, params["sr"], params["n_win"], params["hop"], params["f_max"])
        if params.get("normalize") == "mean":
            try:
                A, _ = spectrogram.normalize_mean(A)
            except ValueError as error:
                raise ValueError(f"{track.track_id}: {error}") from error
        intervals, note_pitches, _ = data.load_notes(track)
        R = spectrogram.piano_roll(intervals, note_pitches, times, np.asarray(params["pitches"]))
        _save_arrays(path, A=A, freqs=freqs, times=times, R=R, intervals=intervals,
                     pitches=note_pitches)
    with np.load(path) as stored:
        recording = Recording(
            track.track_id, track.player, track.mode, stored["A"], stored["freqs"],
            stored["times"], params["hop"] / params["sr"], stored["R"], stored["intervals"],
            stored["pitches"])
    return recording, track_key


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m experiments.cv", description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path("data", "raw"))
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    parser.add_argument("--config", type=Path, help="JSON file with CVConfig fields to override")
    parser.add_argument("--methods", nargs="+")
    parser.add_argument("--folds", nargs="+", type=int)
    parser.add_argument("--normalize", choices=("none", "mean"), default="none",
                        help="per-recording level normalization of the spectrograms (proposal Z2)")
    parser.add_argument("--dry-run", action="store_true", help="print the amount of work and stop")
    args = parser.parse_args(argv)

    overrides = json.loads(args.config.read_text(encoding="utf-8")) if args.config else {}
    if args.methods:
        overrides["methods"] = args.methods
    config = CVConfig.from_dict(overrides)
    config.validate()

    from gitara import data

    tracks = [t for t in data.list_tracks(args.root) if t.track_id not in SHIFTED_TRACKS]
    n_players = len({t.player for t in tracks})
    counts = plan_counts_total(n_players, len(tracks))
    n_nmf = sum(m != "peaks" for m in config.methods)
    print(f"{n_players} players, {len(tracks)} tracks, methods {list(config.methods)}")
    print(f"per template-learning method: {counts['template_learnings']} template learnings, "
          f"{counts['activation_solves']} activation solves (x{n_nmf} methods)")
    print("time is not estimated here: time one learning on a large fold and record it in Z2 first")
    if args.dry_run:
        return

    normalize = None if args.normalize == "none" else args.normalize
    recordings, pitches, data_key = load_recordings(args.root, args.cache, normalize=normalize)
    manifest = DEFAULT_MANIFEST if DEFAULT_MANIFEST.is_file() else None
    results = run_with_provenance(
        recordings, pitches, config, cache_root=args.cache, data_key=data_key,
        manifest=manifest, folds=args.folds, log=lambda m: print(m, file=sys.stderr),
        preprocessing=preprocessing_params(normalize=normalize),
    )
    for name, method in results["methods"].items():
        print(f"{name}: mean pooled F1 over folds = {method['pooled_f1_mean']:.3f}")


if __name__ == "__main__":
    main()
