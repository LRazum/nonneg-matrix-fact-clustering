"""Spectral-peak baseline: pitch salience read directly from the spectrogram (task A6).

The salience of pitch ``k`` in frame ``t`` is the largest magnitude among the frequency bins
that lie within half a semitone of the fundamental ``f0(k)``::

    S[k, t] = max_{i in B(k)} A[i, t],   B(k) = {i : freqs[i] > 0, |12 log2(freqs[i] / f0(k))| <= 1/2}.

If ``B(k)`` is empty, the single bin nearest to ``f0(k)`` in Hz is used. Nothing is learned,
so the method needs no training data. ``S`` has shape ``(K, n)`` and goes through the same
note extraction (``gitara.transcribe.extract_notes``) and the same hyperparameter selection
(``experiments.cv``) as the NMF activations.

Known limitation (documented, not a bug): a semitone at ``f`` Hz is ``f (2^{1/12} - 1)``
wide, about ``0.058 f``. Below roughly ``f = 17 sr / N`` (about 185 Hz for ``N = 2048``,
``sr = 22 050``) the half-semitone window is narrower than the bin spacing ``sr / N``, so
neighbouring pitches can fall back to the same nearest bin and get identical salience rows.
``shared_bins`` lists such pitches. Only the fundamental is used; a note whose fundamental is
weak (common for low guitar notes) has low salience even when its harmonics are strong.
"""

from __future__ import annotations

import numpy as np

from gitara.spectrogram import midi_to_hz

HALF_SEMITONE = 0.5  # half-width of the window around f0, in semitones


def pitch_bins(freqs: np.ndarray, pitches: np.ndarray) -> list[np.ndarray]:
    """Return, for every pitch, the indices of the bins whose maximum is its salience.

    ``freqs`` (shape ``(m,)``, Hz) must be finite, nonnegative and strictly increasing.
    A pitch whose fundamental lies outside ``(freqs[0], freqs[-1]]`` raises ``ValueError``
    rather than silently borrowing an edge bin.
    """
    freqs = np.asarray(freqs, dtype=np.float64)
    pitches = np.asarray(pitches, dtype=np.float64)
    if freqs.ndim != 1 or freqs.size == 0:
        raise ValueError(f"freqs must be a non-empty 1-D array, got shape {freqs.shape}")
    if not np.all(np.isfinite(freqs)) or np.any(freqs < 0) or np.any(np.diff(freqs) <= 0):
        raise ValueError("freqs must be finite, nonnegative and strictly increasing")
    if pitches.ndim != 1 or pitches.size == 0 or not np.all(np.isfinite(pitches)):
        raise ValueError("pitches must be a non-empty 1-D array of finite MIDI numbers")

    f0 = midi_to_hz(pitches)
    outside = (f0 <= freqs[0]) | (f0 > freqs[-1])
    if np.any(outside):
        raise ValueError(
            f"fundamentals of pitches {pitches[outside].tolist()} lie outside the bin range "
            f"({freqs[0]}, {freqs[-1]}] Hz"
        )

    positive = freqs > 0
    semitones = np.full(freqs.shape, np.inf)
    bins = []
    for f in f0:
        semitones[positive] = np.abs(12.0 * np.log2(freqs[positive] / f))
        window = np.flatnonzero(semitones <= HALF_SEMITONE)
        if window.size == 0:
            window = np.array([int(np.argmin(np.abs(freqs - f)))])
        bins.append(window)
    return bins


def shared_bins(freqs: np.ndarray, pitches: np.ndarray) -> list[tuple[float, ...]]:
    """Groups of pitches (ascending) that are read from exactly the same set of bins."""
    groups: dict[tuple[int, ...], list[float]] = {}
    for pitch, window in zip(np.asarray(pitches, dtype=np.float64), pitch_bins(freqs, pitches)):
        groups.setdefault(tuple(window.tolist()), []).append(float(pitch))
    return [tuple(group) for group in groups.values() if len(group) > 1]


def pitch_salience(A: np.ndarray, freqs: np.ndarray, pitches: np.ndarray) -> np.ndarray:
    """Return the salience matrix ``S`` of shape ``(len(pitches), n)`` for ``A`` of shape ``(m, n)``.

    ``A`` must be a finite, nonnegative magnitude spectrogram whose rows match ``freqs``.
    """
    A = np.asarray(A, dtype=np.float64)
    freqs = np.asarray(freqs, dtype=np.float64)
    if A.ndim != 2 or freqs.shape != (A.shape[0],):
        raise ValueError(f"A must have shape (m, n) with m = len(freqs); got A {A.shape}, freqs {freqs.shape}")
    if not np.all(np.isfinite(A)):
        raise ValueError("A contains NaN or infinite values")
    if np.any(A < 0):
        raise ValueError("A must be nonnegative")
    bins = pitch_bins(freqs, pitches)
    S = np.empty((len(bins), A.shape[1]), dtype=np.float64)
    for k, window in enumerate(bins):
        S[k] = A[window].max(axis=0)
    return S
