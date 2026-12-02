"""C6: do the learned templates W have a harmonic structure, and are the lowest notes weak at f0?

Run from the repository root after ``experiments.export_templates`` (C5 -> B6/C6)::

    python -m experiments.c6_templates --templates results/c5/templates/seed0/templates.npz --out results/c6

For every matrix ``<objective>_fold<g>_seed<s>`` and every labelled pitch ``p`` (column ``p - 40``,
columns without any weight are skipped; they belong to pitches that never occur in the training
players) the weight near each harmonic ``h f0`` is read, ``f0 = 440 * 2**((p - 69) / 12)``, for
``h = 1, ..., 8`` while ``h f0 <= F_MAX``. The weight of harmonic ``h`` is the largest entry of the
column within one frequency bin (``sr / n_win`` = 10.77 Hz) of the bin nearest to ``h f0``.
Reported per register: the share of columns whose strongest harmonic is ``h = 1``, and the
median of ``peak(1) / max_h peak(h)``. The resolution is coarse for low notes (E2 = 82.4 Hz,
F2 = 87.3 Hz are 4.9 Hz apart, less than one bin), which limits what the templates can separate.
No step re-learns anything: the matrices are the C5 matrices.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from gitara import provenance, spectrogram

PITCHES = spectrogram.PITCHES
BINS = ((40, 47), (48, 55), (56, 63), (64, 71), (72, 88))
N_HARMONICS = 8


def frequencies() -> np.ndarray:
    freqs = np.fft.rfftfreq(spectrogram.N_WIN, d=1 / spectrogram.SAMPLE_RATE)
    return freqs[freqs <= spectrogram.F_MAX]


def harmonic_peaks(column: np.ndarray, f0: float, freqs: np.ndarray, n_harmonics: int = N_HARMONICS) -> np.ndarray:
    """Weight near h * f0 for h = 1, 2, ... (only harmonics below the highest frequency)."""
    out = []
    for h in range(1, n_harmonics + 1):
        if h * f0 > freqs[-1]:
            break
        k = int(np.argmin(np.abs(freqs - h * f0)))
        out.append(column[max(k - 1, 0): k + 2].max())
    return np.asarray(out)


def analyse(W: np.ndarray) -> list[dict]:
    freqs = frequencies()
    if W.shape != (len(freqs), len(PITCHES) + 1):
        raise ValueError(f"unexpected template shape {W.shape}")
    rows = []
    for j, pitch in enumerate(PITCHES):
        if not W[:, j].any():
            continue
        f0 = 440.0 * 2 ** ((pitch - 69) / 12)
        peaks = harmonic_peaks(W[:, j], f0, freqs)
        rows.append({"pitch": int(pitch), "f0": f0, "strongest": int(np.argmax(peaks)) + 1,
                     "fundamental_ratio": float(peaks[0] / peaks.max())})
    return rows


def summarize(rows: list[dict]) -> dict:
    out = {}
    for low, high in BINS:
        part = [r for r in rows if low <= r["pitch"] <= high]
        if part:
            out[f"{low}-{high}"] = {
                "columns": len(part),
                "strongest_is_fundamental": float(np.mean([r["strongest"] == 1 for r in part])),
                "median_fundamental_ratio": float(np.median([r["fundamental_ratio"] for r in part]))}
    return out


def figure(templates: dict, path: Path, objective: str = "kl", seed: int = 0) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    freqs = frequencies()
    stack = np.stack([templates[f"{objective}_fold{g}_seed{seed}"] for g in range(6)])
    mean = stack.mean(axis=0)
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(11, 4.2), dpi=200, gridspec_kw={"width_ratios": [1.1, 1]})
    top = 2000.0
    keep = freqs <= top
    im = ax.imshow(np.sqrt(mean[keep, :-1]), origin="lower", aspect="auto", cmap="magma",
                   extent=(PITCHES[0] - .5, PITCHES[-1] + .5, freqs[0], top))
    p = np.linspace(PITCHES[0], PITCHES[-1], 200)
    for h in (1, 2, 3, 4):
        ax.plot(p, h * 440 * 2 ** ((p - 69) / 12), color="white", lw=0.7, ls="--" if h > 1 else "-", alpha=0.8)
    ax.set_ylim(0, top); ax.set_xlabel("MIDI ton"); ax.set_ylabel("frekvencija (Hz)")
    ax.set_title("sredina W preko šest foldova (korijen težine); crte: $h f_0$, $h=1..4$", fontsize=9, loc="left")
    fig.colorbar(im, ax=ax, label="$\\sqrt{W}$")
    colors = ("#0072B2", "#D55E00", "#009E73", "#CC79A7")
    for color, pitch in zip(colors, (40, 52, 64, 76)):
        column = mean[:, pitch - 40]
        bx.plot(freqs, column / column.max(), color=color, lw=0.9, label=f"MIDI {pitch}")
        f0 = 440 * 2 ** ((pitch - 69) / 12)
        for h in range(1, 9):
            if h * f0 < 3000:
                bx.axvline(h * f0, color=color, lw=0.4, alpha=0.5)
    bx.set_xlim(0, 3000); bx.set_xlabel("frekvencija (Hz)"); bx.set_ylabel("W / max W (stupac)")
    bx.set_title("stupci predložaka; okomite crte: $h f_0$", fontsize=9, loc="left")
    bx.legend(frameon=False, fontsize=8)
    for a in (ax, bx):
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m experiments.c6_templates", description=__doc__.splitlines()[0])
    parser.add_argument("--templates", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)
    record = provenance.start_run("c6_templates", {"templates": str(args.templates), "seed": args.seed}, seeds=[args.seed])
    try:
        with np.load(args.templates) as stored:
            templates = {k: np.asarray(stored[k], float) for k in stored.files}
        summary = {}
        for objective in ("kl", "frobenius"):
            rows = []
            for g in range(6):
                rows += analyse(templates[f"{objective}_fold{g}_seed{args.seed}"])
            summary[objective] = summarize(rows)
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "c6_templates.json").write_text(json.dumps({"run_id": record["id"], "seed": args.seed, "summary": summary}, indent=1), encoding="utf-8")
        figure(templates, args.out / "c6_templates.png", "kl", args.seed)
    except BaseException as error:
        provenance.finish_run(record, "failed", errors=[repr(error)])
        raise
    provenance.finish_run(record, "ok", {"files": ["c6_templates.json", "c6_templates.png"]})
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
