"""C6: where and why the transcription fails (error analysis of the C5 notes).

Run from the repository root after the C5 notes were exported (``experiments/c5_notes.py``)::

    python -m experiments.c6_errors --notes results/c5/notes/seed0.json.gz --out results/c6

Every estimated note is scored against the GuitarSet reference with exactly the matching of
``gitara.evaluate.note_scores`` (onset tolerance 50 ms, pitch tolerance 50 cents, offset ignored,
maximum bipartite matching). The matching is recomputed and checked against the notes file
(``n_est``, ``f1``); nothing is re-learned and no hyperparameter is tuned here.

False positives (estimated notes without a match) get exactly one class, checked in this order:

1. ``repeat``      a reference note of the same pitch (within 50 cents) is already sounding: the
                   estimate starts more than the onset tolerance after that note began, before it
                   ends (a new onset inside a sustained note);
2. ``same_pitch``  a reference note of the same pitch overlaps the estimate in time, but the
                   estimate is not a repeat (onset too early, or a second estimate of a note that
                   was already matched);
3. ``octave``      an overlapping reference note is 12 or 24 semitones away (within 50 cents);
4. ``semitone``    an overlapping reference note is 1 semitone away (within 50 cents);
5. ``other``       some other reference note overlaps the estimate widened by the onset tolerance;
6. ``isolated``    no reference note overlaps the estimate even when it is widened by the tolerance.

"Overlap" means the open intervals share time (classes 1 to 4 use the estimate as it is). The classes describe a relationship to the
reference, not the cause of the error: an ``octave`` false positive is an estimate that sounds
together with a reference note an octave away, not necessarily a template confused by the octave.

False negatives (reference notes without a match) are described by the number of reference notes
sounding at their onset (``polyphony``, counting the note itself), the string, and the pitch.
Recall is reported for every category, so a category is compared with what it contains.
"""
from __future__ import annotations

import argparse
import gzip
import json
from collections import Counter
from pathlib import Path

import numpy as np

from gitara import data, evaluate, provenance

FP_CLASSES = ("repeat", "same_pitch", "octave", "semitone", "other", "isolated")
POLYPHONY_BINS = ("1", "2", "3", "4+")
PITCH_BINS = ((40, 47), (48, 55), (56, 63), (64, 71), (72, 88))
CENTS_DECIMALS = evaluate.DISTANCE_DECIMALS


def _cents(a: np.ndarray, b: float) -> np.ndarray:
    return np.round(100 * np.abs(np.asarray(a, float) - b), CENTS_DECIMALS)


def _within(semitones: np.ndarray, target: float) -> np.ndarray:
    """True where ``|semitones - target|`` is at most the pitch tolerance (in cents)."""
    return _cents(semitones, target) <= evaluate.PITCH_TOL_CENTS


def classify_false_positive(ref_intervals, ref_pitches, est_interval, est_pitch,
                            onset_tol: float = evaluate.ONSET_TOL) -> str:
    """Return the class of one unmatched estimated note (see the module docstring)."""
    ref_intervals = np.asarray(ref_intervals, float).reshape(-1, 2)
    ref_pitches = np.asarray(ref_pitches, float)
    on, off = float(est_interval[0]), float(est_interval[1])
    overlap = (ref_intervals[:, 0] < off) & (ref_intervals[:, 1] > on)
    near = (ref_intervals[:, 0] < off + onset_tol) & (ref_intervals[:, 1] > on - onset_tol)
    same = _within(ref_pitches, est_pitch) & overlap
    if np.any(same & (ref_intervals[:, 0] + onset_tol < on) & (ref_intervals[:, 1] > on)):
        return "repeat"
    if np.any(same):
        return "same_pitch"
    distance = np.abs(ref_pitches - est_pitch)
    if np.any(overlap & (_within(distance, 12.0) | _within(distance, 24.0))):
        return "octave"
    if np.any(overlap & _within(distance, 1.0)):
        return "semitone"
    if np.any(near):
        return "other"
    return "isolated"


def polyphony_at_onsets(ref_intervals) -> np.ndarray:
    """Number of reference notes sounding at each reference onset, including the note itself."""
    ref_intervals = np.asarray(ref_intervals, float).reshape(-1, 2)
    on = ref_intervals[:, 0]
    return ((ref_intervals[None, :, 0] <= on[:, None]) & (on[:, None] < ref_intervals[None, :, 1])).sum(axis=1)


def polyphony_label(count: int) -> str:
    return "4+" if count >= 4 else str(int(count))


def pitch_label(pitch: float) -> str:
    rounded = int(np.rint(pitch))
    for low, high in PITCH_BINS:
        if low <= rounded <= high:
            return f"{low}-{high}"
    raise ValueError(f"pitch {pitch} outside {PITCH_BINS[0][0]}-{PITCH_BINS[-1][1]}")


def analyse_recording(ref_intervals, ref_pitches, ref_strings, est_intervals, est_pitches) -> dict:
    """Count false positives by class and reference notes by category for one recording."""
    ref_intervals = np.asarray(ref_intervals, float).reshape(-1, 2)
    est_intervals = np.asarray(est_intervals, float).reshape(-1, 2)
    scores = evaluate.note_scores(ref_intervals, ref_pitches, est_intervals, est_pitches)
    matched_ref = np.zeros(len(ref_pitches), bool)
    matched_est = np.zeros(len(est_pitches), bool)
    if len(scores.matches):
        matched_ref[scores.matches[:, 0]] = True
        matched_est[scores.matches[:, 1]] = True
    fp = Counter(classify_false_positive(ref_intervals, ref_pitches, est_intervals[j], est_pitches[j])
                 for j in np.flatnonzero(~matched_est))
    poly = polyphony_at_onsets(ref_intervals)
    ref_counts = {"polyphony": Counter(), "string": Counter(), "pitch": Counter()}
    fn_counts = {"polyphony": Counter(), "string": Counter(), "pitch": Counter()}
    for i in range(len(ref_pitches)):
        keys = {"polyphony": polyphony_label(poly[i]), "string": str(int(ref_strings[i])),
                "pitch": pitch_label(ref_pitches[i])}
        for name, key in keys.items():
            ref_counts[name][key] += 1
            if not matched_ref[i]:
                fn_counts[name][key] += 1
    return {"tp": scores.tp, "n_ref": scores.n_ref, "n_est": scores.n_est, "f1": scores.f1,
            "fp": dict(fp), "ref": {k: dict(v) for k, v in ref_counts.items()},
            "fn": {k: dict(v) for k, v in fn_counts.items()}}


def _add(total: dict, part: dict) -> None:
    for key, value in part.items():
        if isinstance(value, dict):
            _add(total.setdefault(key, {}), value)
        elif isinstance(value, (int, float)) and key != "f1":
            total[key] = total.get(key, 0) + value


def analyse(notes: dict, tracks: dict, methods: list[str] | None = None) -> dict:
    """Aggregate the error analysis of one notes file; ``tracks`` maps track id to ``Track``."""
    out: dict = {"seed": notes["seed"], "run": notes["run"], "data_key": notes["data_key"], "methods": {}}
    for method, rows in notes["methods"].items():
        if methods and method not in methods:
            continue
        per_mode: dict = {"comp": {}, "solo": {}}
        for rid, row in rows.items():
            intervals, pitches, strings = data.load_notes(tracks[rid])
            est_iv = np.column_stack((row["onset"], row["offset"])) if row["onset"] else np.zeros((0, 2))
            result = analyse_recording(intervals, pitches, strings, est_iv, np.asarray(row["pitch"], float))
            if result["n_est"] != len(row["pitch"]) or abs(result["f1"] - row["f1"]) > 1e-9:
                raise ValueError(f"{method} {rid}: recomputed matching differs from the notes file "
                                 f"(f1 {result['f1']} vs {row['f1']})")
            _add(per_mode[row["mode"]], {k: v for k, v in result.items() if k != "f1"})
            per_mode[row["mode"]]["n_recordings"] = per_mode[row["mode"]].get("n_recordings", 0) + 1
        out["methods"][method] = per_mode
    return out


def repertoire(tracks: dict) -> dict:
    """Which excerpts (the part of the track id after the player) every player recorded."""
    excerpts: dict[int, set[str]] = {}
    for track in tracks.values():
        excerpts.setdefault(track.player, set()).add(track.track_id.split("_", 1)[1] + "_" + track.mode)
    common = set.intersection(*excerpts.values())
    return {"players": sorted(excerpts), "per_player": {p: len(s) for p, s in sorted(excerpts.items())},
            "common": len(common), "union": len(set.union(*excerpts.values()))}


def _pct(part: int, whole: int) -> str:
    return "—" if whole == 0 else f"{100 * part / whole:.1f}".replace(".", ",") + " %"


def markdown(result: dict) -> str:
    lines = [f"## Sjeme {result['seed']} — bilješke iz pokretanja `{result['run']}`", ""]
    names = {"repeat": "ponovljeni ton (novi početak u noti koja traje)",
             "same_pitch": "isti ton, vremenski pomak ili udvostručenje", "octave": "oktava",
             "semitone": "susjedni poluton", "other": "drugi ton uz preklapanje",
             "isolated": "izolirana (bez reference u blizini)"}
    for method, per_mode in result["methods"].items():
        lines += [f"### {method}: lažno pozitivne note", "",
                  "| razred | comp | solo |", "|---|---|---|"]
        fp = {m: sum(per_mode[m].get("fp", {}).values()) for m in per_mode}
        for cls in FP_CLASSES:
            lines.append(f"| {names[cls]} | " + " | ".join(
                f"{per_mode[m].get('fp', {}).get(cls, 0)} ({_pct(per_mode[m].get('fp', {}).get(cls, 0), fp[m])})"
                for m in ("comp", "solo")) + " |")
        lines.append("| ukupno | " + " | ".join(f"{fp[m]}" for m in ("comp", "solo")) + " |")
        lines.append("")
        for name, title, keys in (("polyphony", "broju istodobnih nota", POLYPHONY_BINS),
                                  ("string", "žici (0 = niska E, 5 = visoka E)", tuple("012345")),
                                  ("pitch", "visini tona (MIDI)", tuple(f"{a}-{b}" for a, b in PITCH_BINS))):
            lines += [f"### {method}: lažno negativne note po {title}", "",
                      "| kategorija | comp: propušteno / ukupno | comp: odziv | solo: propušteno / ukupno | solo: odziv |",
                      "|---|---|---|---|---|"]
            for key in keys:
                cells = []
                for m in ("comp", "solo"):
                    ref = per_mode[m].get("ref", {}).get(name, {}).get(key, 0)
                    fn = per_mode[m].get("fn", {}).get(name, {}).get(key, 0)
                    cells += [f"{fn} / {ref}", _pct(ref - fn, ref)]
                lines.append(f"| {key} | " + " | ".join(cells) + " |")
            lines.append("")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m experiments.c6_errors", description=__doc__.splitlines()[0])
    parser.add_argument("--notes", type=Path, nargs="+", required=True, help="notes files from c5_notes.py")
    parser.add_argument("--root", type=Path, default=data.DEFAULT_ROOT)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--methods", nargs="+", default=None)
    args = parser.parse_args(argv)
    tracks = {t.track_id: t for t in data.list_tracks(args.root)}
    record = provenance.start_run(
        "c6_errors", {"notes": [str(p) for p in args.notes], "methods": args.methods,
                      "classes": list(FP_CLASSES)}, seeds=[])
    try:
        results = []
        for path in args.notes:
            with gzip.open(path, "rt", encoding="utf-8") as file:
                notes = json.load(file)
            results.append(analyse(notes, tracks, args.methods))
        rep = repertoire({k: t for k, t in tracks.items() if k not in data.SHIFTED_TRACKS})
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "c6_errors.json").write_text(
            json.dumps({"run_id": record["id"], "results": results, "repertoire": rep}, indent=1), encoding="utf-8")
        text = ("# C6: analiza pogrešaka\n\nIzvor: `experiments/c6_errors.py` nad bilješkama C5 "
                f"(zapis pokretanja `{record['id']}`). Definicije razreda su u docstringu skripte.\n\n"
                + "\n".join(markdown(r) for r in results))
        (args.out / "README.md").write_text(text, encoding="utf-8")
    except BaseException as error:
        provenance.finish_run(record, "failed", errors=[repr(error)])
        raise
    provenance.finish_run(record, "ok", {"files": ["c6_errors.json", "README.md"]})
    print(f"Written to {args.out}")


if __name__ == "__main__":
    main()
