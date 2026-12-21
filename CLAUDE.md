# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A dataset, not an application: human annotations of OrcaLab killer whale recordings, dumped from the Orchive Rails production database in April 2019. The audio is not included. `README.md` is the dataset documentation and quotes many row counts and statistics; keep it in step with any data change.

## Commands

There is no build, lint or test suite. Both scripts use only the Python standard library.

```bash
python3 tools/to_csv.py                                      # regenerate csv/ from db/
git diff --stat csv/                                         # should be empty if db/ and the converter are unchanged
python3 tools/extract_clips.py AUDIO_DIR OUT_DIR 2005_449A   # cut clips; needs sox and tape audio; omit tape sides for all
```

## Data flow

`db/*.yml` (original dumps, source of truth) → `tools/to_csv.py` → `csv/*.csv` (generated, committed) → `tools/extract_clips.py` and users.

- Don't hand-edit `csv/`; the next regeneration overwrites it.
- The YAML is Ruby-tagged (`!ruby/object:Annotation`), so `yaml.safe_load` rejects it. `to_csv.py` is a line-based parser that relies on the dumps' exact indentation, not a general YAML parser.
- Its field regex (`[a-z_]+`) doesn't match digits, so `mp3_audio_file_path` in `db/recordings.yml` is silently missing from `csv/recordings.csv`.
- CSV columns are `id` first, then alphabetical. Access them by name; the README lists the annotation columns in a different order.
- Empty tables (`classifiers`, `jobs`, `maps`, …) exist in `db/` but produce no CSV.

## Working with the annotations

- Join `annotations.recording_id` to `recordings.id`. About 1,000 annotations have no matching recording, and `extract_clips.py` skips these without reporting them. It also silently skips the 5 rows where `end_time_ms <= start_time_ms`.
- `recordings.name` (e.g. `2005_449A`, year + tape + side) is the tape-side key used in the README, clip filenames and audio lookup.
- Labels are raw free text. Normalize them (whitespace, case, zero-padding such as `n04` → `n4`) in analysis code, not in the data files. The README's "582 distinct raw strings" is the count after lowercasing; the exact count is 639.
- Unlabelled stretches of tape don't mean no calls occurred; no tape is marked as exhaustively annotated.
- For wall-clock times use `recording_start_times`; `recordings.start_time` and `end_time` are mostly empty.
- Timestamps here are correct. The ~200–250 ms padding bug applies only to the old `orchive-extract.tgz` clips, so don't "correct" offsets for it. Keep the clip naming in `extract_clips.py` (`<label>_<annotation_id>_<year>_<tapeside>_<start_ms>_<end_ms>.wav`), which lets new clips be matched to old ones.

## Constraints

- `users` holds only ids and role flags; names and credentials were deliberately removed. Don't reintroduce them.
- Don't add OrcaLab audio or the ORCA-SPOT labels and tape indices; the README explains who to ask for each.
- GPLv3 covers the data and scripts, but not the dissertation PDF (© Steven R. Ness).
