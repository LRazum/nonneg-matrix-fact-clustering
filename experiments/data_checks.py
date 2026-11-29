"""A4: checks of the GuitarSet data before any model is fitted.

Run from the repository root, after ``uv run python -m gitara.data download``::

    uv run python -m experiments.data_checks

Every one of the 360 recordings is read once. The script measures, without changing the data:

1. Level: peak and RMS of the stored 16-bit microphone signal in dBFS, the number of clipped
   samples (stored at the 16-bit extremes) and the mean of the spectrogram ``A`` computed with
   the project parameters. These are the inputs to the decision on level normalization.
2. Alignment of the annotations (from the hexaphonic pickup) with the microphone. An onset
   detection function (spectral flux of a log-compressed short-window spectrogram) is compared
   with the annotated onsets. Per recording, the lag that maximizes the cross-correlation of the
   flux with the onset train is found within ``--max-lag`` seconds; per note, the flux peak is
   searched within ``--window`` seconds around the shifted onset. The bias of the detector
   itself is measured on a synthetic signal with known onsets and reported next to the offsets.
   A positive offset means the microphone onset comes after the annotated one.
3. ``comp`` and ``solo``: notes per second, polyphony (notes sounding together) and pitch range.
4. Pitch range and bends: lowest and highest pitch, deviation of each annotated pitch from the
   nearest semitone in cents, and notes per rounded pitch of ``PITCHES``.
5. Repertoire: whether all players play the same excerpts.

Outputs go to the provenance directory ``results/runs/<id>/``: ``run.json`` with the summary
and ``tracks.csv`` with one row per recording. ``--publish results/runs/<id>`` copies a finished
run of committed code, without local absolute paths, to ``results/data_checks/``.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray
from scipy.io import wavfile

from gitara.data import (
    DEFAULT_MANIFEST, DEFAULT_ROOT, INT16_SCALE, MODES, N_PLAYERS, SHIFTED_TRACKS,
    SOURCE_SAMPLE_RATE, Track, list_tracks, load_audio, load_notes,
)
from experiments.convergence import publish as publish_run
from gitara.provenance import finish_run, start_run
from gitara.spectrogram import F_MAX, HOP, N_WIN, PITCHES, SAMPLE_RATE, stft_magnitude

# Onset detection: a short window for time resolution, log compression so quiet notes count.
FLUX_N_WIN = 1024  # 46,4 ms at 22 050 Hz
FLUX_HOP = 128  # 5,8 ms
FLUX_GAMMA = 100.0
MAX_LAG = 0.5  # seconds searched for a constant shift of a whole recording
WINDOW = 0.05  # seconds searched around each onset for its flux peak
MERGE = 0.03  # annotated onsets closer than this (chords, unisons) count as one
INT16_MIN, INT16_MAX = -32768, 32767
BEND_CENTS = (25.0, 40.0)
PUBLISHED = Path("results", "data_checks")


def dbfs(value: float) -> float:
    """Level of an amplitude relative to full scale 1.0 in dB; zero gives -inf."""
    return float(20 * np.log10(value)) if value > 0 else float("-inf")


def level_stats(samples: NDArray[np.integer]) -> dict[str, float | int]:
    """Peak and RMS in dBFS and the number of clipped samples of a 16-bit recording."""
    samples = np.asarray(samples)
    if samples.dtype != np.int16 or samples.ndim != 1 or samples.size == 0:
        raise ValueError("expected a non-empty 1-D int16 signal")
    x = samples.astype(np.float64) / INT16_SCALE
    clipped = int(np.count_nonzero((samples == INT16_MIN) | (samples == INT16_MAX)))
    return {
        "peak_dbfs": dbfs(float(np.max(np.abs(x)))),
        "rms_dbfs": dbfs(float(np.sqrt(np.mean(x * x)))),
        "clipped": clipped,
    }


def read_source(track: Track) -> NDArray[np.int16]:
    """The stored 16-bit samples of the microphone recording, before resampling."""
    rate, samples = wavfile.read(track.audio_path)
    if rate != SOURCE_SAMPLE_RATE or samples.dtype != np.int16 or samples.ndim != 1:
        raise ValueError(f"{track.track_id}: expected mono 16-bit {SOURCE_SAMPLE_RATE} Hz audio")
    return samples


def onset_flux(
    y: NDArray, sr: int = SAMPLE_RATE, n_win: int = FLUX_N_WIN, hop: int = FLUX_HOP,
    gamma: float = FLUX_GAMMA,
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Spectral flux and its frame times.

    The flux of frame j is the sum over bins of the increase of ``log(1 + gamma |X|)`` from
    frame j-1 to j; decreases count as zero. The first frame has flux 0. Frames are centred as
    in ``stft_magnitude``, so frame j belongs to time ``j * hop / sr``.
    """
    A, _, times = stft_magnitude(y, sr, n_win, hop, sr / 2)
    log_a = np.log1p(gamma * A)
    increase = np.maximum(np.diff(log_a, axis=1), 0.0).sum(axis=0)
    return np.concatenate(([0.0], increase)), times


def merge_onsets(onsets: NDArray, merge: float = MERGE) -> NDArray[np.float64]:
    """Sorted onsets with every onset closer than ``merge`` to the previous kept one dropped."""
    onsets = np.sort(np.asarray(onsets, dtype=np.float64))
    kept: list[float] = []
    for onset in onsets:
        if not kept or onset - kept[-1] >= merge:
            kept.append(float(onset))
    return np.asarray(kept)


def track_lag(
    flux: NDArray, times: NDArray, onsets: NDArray, max_lag: float = MAX_LAG,
) -> float:
    """Shift in seconds that best aligns the onset train with the flux (flux minus onsets).

    The onsets are placed on the frame grid and the lag maximizing the cross-correlation with
    the mean-free flux is returned; its resolution is one frame.
    """
    step = times[1] - times[0]
    train = np.zeros(len(flux))
    index = np.round(np.asarray(onsets) / step).astype(np.int64)
    np.add.at(train, index[(index >= 0) & (index < len(flux))], 1.0)
    z = np.asarray(flux, dtype=np.float64) - np.mean(flux)
    max_shift = int(round(max_lag / step))
    best, best_value = 0, -np.inf
    for shift in range(-max_shift, max_shift + 1):
        if shift >= 0:
            value = float(np.dot(z[shift:], train[: len(train) - shift]))
        else:
            value = float(np.dot(z[:shift], train[-shift:]))
        if value > best_value:
            best, best_value = shift, value
    return best * step


def local_offsets(
    flux: NDArray, times: NDArray, onsets: NDArray, lag: float = 0.0, window: float = WINDOW,
) -> tuple[NDArray[np.float64], NDArray[np.bool_]]:
    """For each onset, time of the flux maximum within ``window`` of ``onset + lag``, minus onset.

    Also returns, per onset, whether the maximum lies on the first or last frame of the search
    window. Such a maximum is not a peak inside the window (e.g. a quiet note whose flux keeps
    rising or falling), so it is not a reliable detection. Onsets whose search window lies
    outside the signal are skipped.
    """
    offsets, at_edge = [], []
    for onset in np.asarray(onsets, dtype=np.float64):
        centre = onset + lag
        inside = np.flatnonzero(np.abs(times - centre) <= window)
        if inside.size:
            best = int(np.argmax(flux[inside]))
            offsets.append(times[inside[best]] - onset)
            at_edge.append(best in (0, inside.size - 1))
    return np.asarray(offsets, dtype=np.float64), np.asarray(at_edge, dtype=bool)


def synthetic_notes(
    onsets: Sequence[float], pitches: Sequence[float], duration: float, sr: int = SAMPLE_RATE,
) -> NDArray[np.float64]:
    """Plucked-string stand-in: decaying harmonic tones starting exactly at ``onsets``."""
    t = np.arange(int(duration * sr)) / sr
    y = np.zeros_like(t)
    for onset, pitch in zip(onsets, pitches, strict=True):
        f0 = 440.0 * 2 ** ((pitch - 69) / 12)
        tau = t - onset
        on = tau >= 0
        tone = sum(np.sin(2 * np.pi * h * f0 * tau[on]) / h for h in range(1, 8) if h * f0 < sr / 2)
        y[on] += 0.2 * np.exp(-3.0 * tau[on]) * tone
    return y


def detector_bias(sr: int = SAMPLE_RATE) -> dict[str, float]:
    """Median and spread of ``local_offsets`` on a synthetic signal with known onsets."""
    rng = np.random.default_rng(0)
    onsets = np.arange(0.5, 19.5, 0.37) + rng.uniform(0, 0.01, 52)
    pitches = rng.integers(40, 82, len(onsets))
    flux, times = onset_flux(synthetic_notes(onsets, pitches, 20.0, sr), sr)
    offsets, _ = local_offsets(flux, times, onsets)
    return {"median": float(np.median(offsets)), "iqr": _iqr(offsets), "notes": len(offsets)}


def polyphony(intervals: NDArray, times: NDArray) -> dict[str, float]:
    """Mean number of notes sounding together over frames with sound, and the silent share."""
    intervals = np.asarray(intervals, dtype=np.float64).reshape(-1, 2)
    counts = np.zeros(len(times))
    for onset, offset in intervals:
        counts[(times >= onset) & (times < offset)] += 1
    sounding = counts > 0
    return {
        "mean_sounding": float(counts[sounding].mean()) if sounding.any() else 0.0,
        "max": float(counts.max(initial=0.0)),
        "silent_share": float(1 - sounding.mean()) if len(times) else 0.0,
    }


def cents_from_semitone(pitches: NDArray) -> NDArray[np.float64]:
    """Deviation of each MIDI pitch from the nearest semitone in cents (halves round up)."""
    p = np.asarray(pitches, dtype=np.float64)
    return 100 * (p - np.floor(p + 0.5))


def excerpt(track_id: str) -> str:
    """The excerpt name of a track id, e.g. ``BN1-129-Eb`` for ``00_BN1-129-Eb_comp``."""
    return track_id.split("_", 1)[1].rsplit("_", 1)[0]


def repertoire(tracks: Sequence[Track]) -> dict[str, Any]:
    """Do all players record the same (excerpt, mode) pairs?"""
    played: dict[int, set[tuple[str, str]]] = {}
    for track in tracks:
        played.setdefault(track.player, set()).add((excerpt(track.track_id), track.mode))
    common = set.intersection(*played.values()) if played else set()
    every = set.union(*played.values()) if played else set()
    return {
        "same_for_all_players": all(pieces == common for pieces in played.values()),
        "common_pieces": len(common),
        "all_pieces": len(every),
        "excerpts": sorted({name for name, _ in every}),
    }


def _iqr(values: NDArray) -> float:
    if len(values) == 0:
        return float("nan")
    q1, q3 = np.percentile(values, [25, 75])
    return float(q3 - q1)


def _stats(values: Sequence[float]) -> dict[str, float]:
    v = np.asarray(values, dtype=np.float64)
    if v.size == 0:
        return {"median": float("nan"), "min": float("nan"), "max": float("nan")}
    return {"median": float(np.median(v)), "min": float(v.min()), "max": float(v.max())}


def check_track(track: Track) -> tuple[dict[str, Any], NDArray, NDArray, NDArray]:
    """Measurements of one recording, its note pitches, onset offsets and their edge flags."""
    row: dict[str, Any] = {"track_id": track.track_id, "player": track.player, "mode": track.mode}
    source = read_source(track)
    row.update(level_stats(source))
    y = load_audio(track)
    row["seconds"] = len(source) / SOURCE_SAMPLE_RATE
    A, _, times = stft_magnitude(y, SAMPLE_RATE, N_WIN, HOP, F_MAX)
    row["mean_A"] = float(A.mean())

    intervals, pitches, _ = load_notes(track)
    row["notes"] = len(pitches)
    row["notes_per_second"] = len(pitches) / row["seconds"]
    row.update({f"polyphony_{key}": value for key, value in polyphony(intervals, times).items()})
    row["pitch_min"], row["pitch_max"] = float(pitches.min()), float(pitches.max())

    flux, flux_times = onset_flux(y)
    onsets = merge_onsets(intervals[:, 0])
    row["lag"] = track_lag(flux, flux_times, onsets)
    offsets, at_edge = local_offsets(flux, flux_times, onsets, row["lag"])
    row["offset_median"] = float(np.median(offsets)) if len(offsets) else float("nan")
    row["offset_iqr"] = _iqr(offsets)
    row["offset_edge_share"] = float(at_edge.mean()) if len(at_edge) else float("nan")
    row["shifted_annotation"] = track.track_id in SHIFTED_TRACKS
    return row, pitches, offsets, at_edge


def summarize(rows: Sequence[dict[str, Any]], pitches: NDArray, offsets: NDArray,
              at_edge: NDArray, bias: dict[str, float], tracks: Sequence[Track]) -> dict[str, Any]:
    """Aggregate the per-recording rows into the numbers the decisions need."""
    by_player = {
        str(player): {
            key: _stats([row[key] for row in rows if row["player"] == player])
            for key in ("peak_dbfs", "rms_dbfs", "mean_A")
        }
        for player in range(N_PLAYERS)
    }
    level = {
        "by_player": by_player,
        "clipped_tracks": sorted(row["track_id"] for row in rows if row["clipped"] > 0),
        "clipped_samples": int(sum(row["clipped"] for row in rows)),
        "rms_dbfs": _stats([row["rms_dbfs"] for row in rows]),
        "peak_dbfs": _stats([row["peak_dbfs"] for row in rows]),
        "mean_A_ratio_max_min": max(r["mean_A"] for r in rows) / min(r["mean_A"] for r in rows),
        "rms_mean_A_correlation": float(np.corrcoef(
            [10 ** (r["rms_dbfs"] / 20) for r in rows], [r["mean_A"] for r in rows])[0, 1]),
    }
    regular = [row for row in rows if not row["shifted_annotation"]]
    lags = np.array([row["lag"] for row in regular])
    alignment = {
        "detector_bias": bias,
        "lag": {**_stats(lags), "mean": float(lags.mean()), "std": float(lags.std())},
        "lag_median_minus_bias": float(np.median(lags) - bias["median"]),
        "lag_above_window": sorted(
            (row["track_id"], row["lag"]) for row in regular if abs(row["lag"]) > WINDOW),
        "shifted_tracks": {row["track_id"]: row["lag"] for row in rows if row["shifted_annotation"]},
        "note_offset": {"median": float(np.median(offsets)), "iqr": _iqr(offsets),
                        "notes": int(len(offsets)), "edge_share": float(np.mean(at_edge))},
        "note_offset_minus_bias": float(np.median(offsets) - bias["median"]),
        "note_offset_inside": {"median": float(np.median(offsets[~at_edge])),
                               "iqr": _iqr(offsets[~at_edge]),
                               "notes": int(np.count_nonzero(~at_edge))},
    }
    modes = {
        mode: {
            key: _stats([row[key] for row in rows if row["mode"] == mode])
            for key in ("notes_per_second", "polyphony_mean_sounding", "polyphony_silent_share",
                        "pitch_min", "pitch_max")
        }
        for mode in MODES
    }
    cents = cents_from_semitone(pitches)
    rounded = np.floor(pitches + 0.5).astype(np.int64)
    counts = {int(p): int(np.count_nonzero(rounded == p)) for p in PITCHES}
    pitch = {
        "min": float(pitches.min()), "max": float(pitches.max()),
        "rounded_min": int(rounded.min()), "rounded_max": int(rounded.max()),
        "outside_pitches": int(np.count_nonzero((rounded < PITCHES[0]) | (rounded > PITCHES[-1]))),
        "unplayed_pitches": [p for p, c in counts.items() if c == 0],
        "notes_per_pitch": counts,
        "share_above_cents": {str(c): float(np.mean(np.abs(cents) > c)) for c in BEND_CENTS},
        "cents_abs_median": float(np.median(np.abs(cents))),
        "notes": int(len(pitches)),
    }
    return {"tracks": len(rows), "level": level, "alignment": alignment, "modes": modes,
            "pitch": pitch, "repertoire": repertoire(tracks)}


def write_csv(rows: Sequence[dict[str, Any]], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def publish(run_dir: Path, out_dir: Path = PUBLISHED) -> None:
    """Copy a finished run of committed code and its ``tracks.csv`` to ``out_dir``.

    Uses the shared ``experiments.convergence.publish``, which drops local absolute paths.
    """
    publish_run(run_dir, out_dir, ("tracks.csv",))


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="GuitarSet folder")
    parser.add_argument("--publish", type=Path, metavar="RUN_DIR",
                        help="copy a finished run to results/data_checks/ instead of running")
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    args = _parser().parse_args(argv)
    if args.publish:
        publish(args.publish)
        return
    tracks = list_tracks(args.root)
    config = {
        "data": "GuitarSet 1.1.0 (Zenodo 3371780, CC BY 4.0), audio_mono-mic and annotation",
        "root": str(args.root),
        "spectrogram": {"sample_rate": SAMPLE_RATE, "n_win": N_WIN, "hop": HOP, "f_max": F_MAX},
        "onset_flux": {"n_win": FLUX_N_WIN, "hop": FLUX_HOP, "gamma": FLUX_GAMMA,
                       "max_lag": MAX_LAG, "window": WINDOW, "merge": MERGE},
        "shifted_tracks": list(SHIFTED_TRACKS),
        "pitches": [int(PITCHES[0]), int(PITCHES[-1])],
    }
    record = start_run("data_checks", config, seeds=[0], manifest=DEFAULT_MANIFEST)
    run_dir = Path(record["dir"])
    try:
        bias = detector_bias()
        rows, all_pitches, all_offsets, all_edges = [], [], [], []
        for number, track in enumerate(tracks, 1):
            row, pitches, offsets, at_edge = check_track(track)
            rows.append(row)
            all_pitches.append(pitches)
            if not row["shifted_annotation"]:
                all_offsets.append(offsets)
                all_edges.append(at_edge)
            if number % 30 == 0:
                print(f"{number}/{len(tracks)} snimki", flush=True)
        write_csv(rows, run_dir / "tracks.csv")
        summary = summarize(rows, np.concatenate(all_pitches), np.concatenate(all_offsets),
                            np.concatenate(all_edges), bias, tracks)
    except Exception as error:
        finish_run(record, "failed", errors=[repr(error)])
        raise
    finish_run(record, "ok", summary)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print(f"Zapis: {run_dir}")


if __name__ == "__main__":
    main()
