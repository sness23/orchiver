#!/usr/bin/env python3
"""Cut one audio clip per annotation from the original Orchive tape audio.

The timestamps in csv/annotations.csv are correct relative to the start of
each tape side. The clips in the old orchive-extract.tgz download are not:
the Marsyas script that cut them added roughly 200-250 ms of padding, mostly
before the call (reported by the FAU Erlangen group in 2018). This script
re-cuts the clips from the audio with sox, using exactly the database
timestamps.

Audio is not part of this repository. It must be obtained from OrcaLab.

Usage:
  python3 tools/extract_clips.py AUDIO_DIR OUT_DIR [TAPE_SIDE ...]

AUDIO_DIR holds the tape audio as YEAR/TAPESIDE.wav (e.g. 2005/449A.wav) or
YEAR_TAPESIDE.wav (e.g. 2005_449A.wav). Clips are written as
  OUT_DIR/<label>_<annotation_id>_<year>_<tapeside>_<start_ms>_<end_ms>.wav
which is the naming scheme of the old orchive-extract files, so old and new
clips can be matched by name.  Requires sox on the PATH.
"""
import csv
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def find_audio(audio_dir, name):
    year, side = name.split("_", 1)
    for p in (audio_dir / year / f"{side}.wav", audio_dir / f"{name}.wav"):
        if p.exists():
            return p
    return None


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    audio_dir, out_dir = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    only = set(sys.argv[3:])
    out_dir.mkdir(parents=True, exist_ok=True)
    recs = {r["id"]: r["name"] for r in csv.DictReader(open(ROOT / "csv/recordings.csv"))}
    done = missing = 0
    missing_tapes = set()
    for a in csv.DictReader(open(ROOT / "csv/annotations.csv")):
        name = recs.get(a["recording_id"])
        if not name or (only and name not in only):
            continue
        src = find_audio(audio_dir, name)
        if src is None:
            missing += 1
            missing_tapes.add(name)
            continue
        start, end = int(a["start_time_ms"]), int(a["end_time_ms"])
        if end <= start:
            continue
        label = re.sub(r"[^A-Za-z0-9]+", "-", a["label"].strip()).strip("-") or "unlabeled"
        out = out_dir / f"{label}_{a['id']}_{name}_{start}_{end}.wav"
        subprocess.run(["sox", str(src), str(out), "trim", f"{start / 1000:.3f}",
                        f"{(end - start) / 1000:.3f}"], check=True)
        done += 1
    print(f"wrote {done} clips to {out_dir}")
    if missing:
        print(f"skipped {missing} annotations on {len(missing_tapes)} tape sides with no audio in {audio_dir}")


if __name__ == "__main__":
    main()
