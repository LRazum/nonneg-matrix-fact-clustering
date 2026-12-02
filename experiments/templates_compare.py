"""C3, step 5: masked NMF versus averaged spectra on inner folds, and the harmonic structure of
the learned templates.

Run from the repository root, after ``uv run python -m gitara.data download``::

    uv run python -m experiments.templates_compare --dry-run
    uv run python -m experiments.templates_compare

For each inner fold ``(g, j)``, templates are learned on the four players other than ``g`` and
``j`` and used to transcribe the recordings of player ``j``. Player ``g`` takes no part in
fitting or scoring that fold. The dataset is loaded once for all folds, so recordings of
``g`` can be training recordings of another fold. This is an exploratory comparison, not
an estimate of outer-test performance. Two ways to learn templates are compared:

* ``masked``: ``gitara.templates.learn_templates`` (supervised by the piano roll), once per seed;
* ``average``: ``gitara.templates.average_templates`` (deterministic).

Two scores per recording are reported:

* *selected*: the best ``(theta, delta, dmin)`` of the inner grid, chosen on the recordings of
  ``j`` themselves with ``experiments.cv.select_hyperparameters``. This is optimistic, equally
  for both methods, so it is only meaningful as a comparison;
* *fixed*: one setting declared before the run (``--theta/--delta/--dmin``), not tuned.

The difference masked minus average is paired by recording. It describes these folds and says
nothing about the other players or about the outer test folds; the choice between the two
methods is made in Z2, not here.

The harmonic structure is checked on the masked KL templates of the first fold and seed. For
a template of pitch ``f0`` the *enrichment* is the share of its amplitude mass that lies in half-semitone
windows around ``h * f0`` divided by the share of bins in those windows (1 for a spectrum
without harmonic structure). The same measure is computed for a comb shifted by six semitones
as a null. Outputs go to ``results/runs/<id>/``: ``run.json``, ``comparison.json``,
``templates.npz`` and ``templates_harmonics_<id>.pdf``. ``--publish results/runs/<id>`` copies
the figure, comparison.json and the record of a finished run of committed code, without
local absolute paths, to ``--out`` (default ``results/templates_compare/``).
"""
from __future__ import annotations

import argparse
import json
import time
from collections.abc import Sequence
from pathlib import Path

import numpy as np

from experiments import cv
from experiments.convergence import publish
from gitara import provenance, spectrogram
from gitara.data import DEFAULT_ROOT

PUBLISHED = Path("results", "templates_compare")
DEFAULT_PAIRS = ((0, 1), (2, 3))
NULL_SHIFT_SEMITONES = 6.0
FIGURE_PITCHES = (40, 52, 64, 76)  # E2, E3, E4, E5: octaves of one pitch class
NOTE_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


def note_name(midi: int) -> str:
    return f"{NOTE_NAMES[midi % 12]}{midi // 12 - 1}"


# --------------------------------------------------------------------------- measures


def harmonic_enrichment(
    w: np.ndarray, freqs: np.ndarray, f0: float, *, shift_semitones: float = 0.0,
    half_width_semitones: float = 0.5, max_harmonics: int = 20,
) -> float:
    """Share of template mass inside harmonic windows over the share of bins inside them.

    Windows are ``h * f0 * 2**(shift/12)`` plus or minus ``half_width_semitones`` for
    ``h = 1, 2, ...`` up to ``max_harmonics`` or the largest frequency, and at least half a
    bin wide. Returns ``nan`` for an all-zero ``w`` or a pitch with no window inside the
    frequency range.
    """
    w = np.asarray(w, dtype=np.float64)
    freqs = np.asarray(freqs, dtype=np.float64)
    if w.shape != freqs.shape or w.ndim != 1:
        raise ValueError("w and freqs must be 1-D arrays of the same length")
    if (w < 0).any() or not np.isfinite(w).all():
        raise ValueError("w must be finite and nonnegative")
    total = w.sum()
    if total <= 0:
        return float("nan")
    base = f0 * 2.0 ** (shift_semitones / 12.0)
    half_bin = 0.5 * float(np.min(np.diff(freqs)))
    inside = np.zeros(freqs.shape, dtype=bool)
    for h in range(1, max_harmonics + 1):
        centre = h * base
        if centre > freqs[-1]:
            break
        half = max(centre * (2.0 ** (half_width_semitones / 12.0) - 1.0), half_bin)
        inside |= np.abs(freqs - centre) <= half
    if not inside.any():
        return float("nan")
    return float((w[inside].sum() / total) / inside.mean())


def paired_difference(first: Sequence[float], second: Sequence[float]) -> dict:
    """Mean of ``first - second`` and the fraction of recordings where ``first`` is larger."""
    a, b = np.asarray(first, dtype=np.float64), np.asarray(second, dtype=np.float64)
    if a.shape != b.shape or a.ndim != 1 or a.size == 0:
        raise ValueError("need two non-empty vectors of the same length")
    diff = a - b
    return {"n": int(a.size), "mean": float(diff.mean()), "std": float(diff.std(ddof=1)) if a.size > 1 else None,
            "first_larger": float((diff > 0).mean()), "equal": float((diff == 0).mean())}


def pitch_frequency(midi: int) -> float:
    return 440.0 * 2.0 ** ((midi - 69) / 12.0)


# --------------------------------------------------------------------------- the comparison


def compare_fold(recordings, pitches, g: int, j: int, config: dict, log=lambda m: None) -> dict:
    train = [r for r in recordings if r.player not in (g, j)]
    inner = [r for r in recordings if r.player == j]
    if not train or not inner:
        raise ValueError(f"fold ({g}, {j}) has no training or inner recordings")
    fixed = {"theta": config["theta"], "delta": config["delta"], "dmin": config["dmin"]}
    out: dict = {"g": g, "j": j, "n_train": len(train), "n_inner": len(inner),
                 "fixed": fixed, "objectives": {}, "templates": {}}
    for objective in config["objectives"]:
        runs = [("average", None)] + [("masked", seed) for seed in config["seeds"]]
        rows: dict[str, dict] = {}
        for template_method, seed in runs:
            cfg = cv.CVConfig(methods=(objective,), template_method=template_method,
                              max_iter=config["max_iter"], tol=config["tol"],
                              transcribe_max_iter=config["max_iter"], transcribe_tol=config["tol"],
                              seed=0 if seed is None else seed)
            method = cv.make_method(objective, cfg)
            started = time.perf_counter()
            W = method.fit(train)
            learn_seconds = time.perf_counter() - started
            pairs = [(r, method.activations(W, r)) for r in inner]
            selection = cv.select_hyperparameters(pairs, pitches, cfg)
            selected = [cv.score_notes(r, H, pitches, selection["selected"]).f1 for r, H in pairs]
            fixed_f1 = [cv.score_notes(r, H, pitches, fixed).f1 for r, H in pairs]
            name = template_method if seed is None else f"masked-seed{seed}"
            rows[name] = {
                "template_method": template_method, "seed": seed, "learn_seconds": round(learn_seconds, 1),
                "selected": selection["selected"], "at_bound": selection["at_bound"],
                "unresolved_edges": selection["unresolved_edges"],
                "f1_selected": selected, "f1_fixed": fixed_f1,
                "mean_f1_selected": float(np.mean(selected)), "mean_f1_fixed": float(np.mean(fixed_f1)),
            }
            out["templates"][f"{objective}-{name}"] = W
            log(f"fold ({g},{j}) {objective} {name}: selected {rows[name]['mean_f1_selected']:.3f} "
                f"fixed {rows[name]['mean_f1_fixed']:.3f} ({learn_seconds:.0f} s)")
        differences = {}
        for name, row in rows.items():
            if row["template_method"] == "masked":
                differences[name] = {
                    "selected": paired_difference(row["f1_selected"], rows["average"]["f1_selected"]),
                    "fixed": paired_difference(row["f1_fixed"], rows["average"]["f1_fixed"]),
                }
        out["objectives"][objective] = {"runs": rows, "masked_minus_average": differences}
    return out


def harmonic_summary(W: np.ndarray, freqs: np.ndarray, pitch_values: np.ndarray) -> dict:
    """Enrichment of every active template at its own f0 and at the shifted null comb."""
    K = len(pitch_values)
    rows = []
    for k in range(K):
        if not np.any(W[:, k] > 0):
            continue
        f0 = pitch_frequency(int(pitch_values[k]))
        rows.append({
            "pitch": int(pitch_values[k]), "f0": f0,
            "enrichment": harmonic_enrichment(W[:, k], freqs, f0),
            "null": harmonic_enrichment(W[:, k], freqs, f0, shift_semitones=NULL_SHIFT_SEMITONES),
        })
    true = np.array([r["enrichment"] for r in rows])
    null = np.array([r["null"] for r in rows])
    valid = np.isfinite(true) & np.isfinite(null)
    return {
        "n_active": len(rows), "n_valid": int(valid.sum()),
        "median_enrichment": float(np.median(true[valid])), "median_null": float(np.median(null[valid])),
        "share_above_null": float((true[valid] > null[valid]).mean()),
        "null_shift_semitones": NULL_SHIFT_SEMITONES, "per_pitch": rows,
    }


def plot_harmonics(W: np.ndarray, freqs: np.ndarray, pitch_values: np.ndarray, path: Path) -> list[int]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    shown = [p for p in FIGURE_PITCHES if np.any(W[:, int(np.where(pitch_values == p)[0][0])] > 0)]
    if not shown:
        raise ValueError("none of the figure pitches has a learned template")
    fig, axes = plt.subplots(len(shown), 1, sharex=True, figsize=(7.0, 1.7 * len(shown) + 0.6))
    axes = np.atleast_1d(axes)
    limit = 2500.0
    for ax, pitch in zip(axes, shown):
        k = int(np.where(pitch_values == pitch)[0][0])
        w = W[:, k] / W[:, k].max()
        f0 = pitch_frequency(pitch)
        ax.plot(freqs, w, color="C0", linewidth=1.0)
        for h in range(1, int(limit // f0) + 1):
            ax.axvline(h * f0, color="C3", linestyle="--", linewidth=0.7, alpha=0.7)
        ax.set_xlim(0, limit)
        ax.set_ylim(0, 1.05)
        ax.set_ylabel(f"{note_name(pitch)} (p={pitch})\n$w_k/\\max$", fontsize=8)
    axes[-1].set_xlabel("frekvencija (Hz); crtkane crte su harmonici $h f_0$")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return shown


def publish_comparison(run_dir: Path, out_dir: Path) -> None:
    """Publish the per-recording evidence together with the figure and run record."""
    record = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    if record["status"] != "ok" or record["git"]["dirty"]:
        raise ValueError(f"run {record['id']} must have finished ok on a clean work tree")
    files = ["comparison.json", record["results"]["figure"]]
    for name in files:
        if Path(name).name != name or not (run_dir / name).is_file():
            raise ValueError(f"missing or invalid comparison artifact: {name!r}")
    publish(run_dir, out_dir, figures=files)
    summary_path = out_dir / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    command = summary["command"]
    for i, value in enumerate(command[:-1]):
        if value in ("--root", "--cache"):
            command[i + 1] = "<GuitarSet>" if value == "--root" else "<cache>"
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- command line


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="GuitarSet folder")
    parser.add_argument("--cache", type=Path, default=cv.DEFAULT_CACHE, help="preprocessed recordings")
    parser.add_argument("--pairs", type=str, nargs="+", default=[f"{g}:{j}" for g, j in DEFAULT_PAIRS],
                        help="inner folds as g:j (g never loaded, j is transcribed)")
    parser.add_argument("--objectives", nargs="+", default=["kl", "frobenius"], choices=("kl", "frobenius"))
    parser.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2], help="masked initializations")
    parser.add_argument("--max-iter", type=int, default=200)
    parser.add_argument("--tol", type=float, default=1e-4)
    parser.add_argument("--theta", type=float, default=0.1, help="fixed setting, declared before the run")
    parser.add_argument("--delta", type=float, default=0.2, help="fixed setting, declared before the run")
    parser.add_argument("--dmin", type=float, default=0.03, help="fixed setting, declared before the run")
    parser.add_argument("--dry-run", action="store_true", help="print the plan and stop")
    parser.add_argument("--publish", type=Path, metavar="RUN_DIR",
                        help="copy the figure and record of a finished run to --out")
    parser.add_argument("--out", type=Path, default=PUBLISHED)
    return parser


def _parse_pairs(items: Sequence[str]) -> list[tuple[int, int]]:
    pairs = []
    for item in items:
        g, j = (int(x) for x in item.split(":"))
        if g == j or not (0 <= g <= 5 and 0 <= j <= 5):
            raise ValueError(f"invalid inner fold {item!r}")
        pairs.append((g, j))
    return pairs


def main(argv: Sequence[str] | None = None) -> None:
    args = _parser().parse_args(argv)
    if args.publish is not None:
        publish_comparison(args.publish, args.out)
        print(f"published {args.publish} to {args.out}")
        return
    pairs = _parse_pairs(args.pairs)
    config = {"pairs": [list(p) for p in pairs], "objectives": list(args.objectives), "seeds": list(args.seeds),
              "max_iter": args.max_iter, "tol": args.tol, "theta": args.theta, "delta": args.delta,
              "dmin": args.dmin, "null_shift_semitones": NULL_SHIFT_SEMITONES,
              "figure_pitches": list(FIGURE_PITCHES)}
    learnings = len(pairs) * len(args.objectives) * (1 + len(args.seeds))
    print(f"inner folds {pairs}: {learnings} template fits and {learnings} activation solves of 60 recordings")
    if args.dry_run:
        return

    recordings, pitches, data_key = cv.load_recordings(args.root, args.cache)
    record = provenance.start_run(
        "templates_compare", {**config, "data_key": data_key}, seeds=list(args.seeds),
        manifest=cv.DEFAULT_MANIFEST,
    )
    run_dir = Path(record["dir"])
    try:
        folds = [compare_fold(recordings, pitches, g, j, config, log=print) for g, j in pairs]
        first = folds[0]
        freqs = recordings[0].freqs
        key = f"{config['objectives'][0]}-masked-seed{config['seeds'][0]}"
        structure = harmonic_summary(first["templates"][key], freqs, spectrogram.PITCHES)
        structure["templates"] = key
        structure["fold"] = [first["g"], first["j"]]
        figure = f"templates_harmonics_{record['id']}.pdf"
        shown = plot_harmonics(first["templates"][key], freqs, spectrogram.PITCHES, run_dir / figure)
        np.savez_compressed(run_dir / "templates.npz", freqs=freqs,
                            **{f"g{f['g']}_j{f['j']}_{name}": W for f in folds for name, W in f["templates"].items()})
        for fold in folds:
            del fold["templates"]
        (run_dir / "comparison.json").write_text(
            json.dumps({"folds": folds, "harmonic_structure": structure, "figure_pitches": shown},
                       indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except Exception as error:
        provenance.finish_run(record, "failed", errors=[repr(error)])
        raise
    summary = {"harmonic_structure": {k: v for k, v in structure.items() if k != "per_pitch"},
               "masked_minus_average": {
                   f"({f['g']},{f['j']}) {obj}": {
                       name: {s: d[s]["mean"] for s in ("selected", "fixed")}
                       for name, d in body["masked_minus_average"].items()}
                   for f in folds for obj, body in f["objectives"].items()}}
    provenance.finish_run(record, "ok", {"results_file": "comparison.json", "figure": figure, "summary": summary})
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
