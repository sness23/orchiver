#!/usr/bin/env python3
"""Convert the Orchive Rails YAML dumps (db/*.yml) to plain CSV (csv/*.csv).

The dumps are Ruby-tagged YAML (`!ruby/object:Annotation`), which PyYAML's
safe_load rejects. Their structure is flat and regular, so this script parses
them line by line with no dependencies.

Usage: python3 tools/to_csv.py            # reads db/, writes csv/
"""
import csv
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC, DST = ROOT / "db", ROOT / "csv"
FIELD = re.compile(r"^    ([a-z_]+):\s?(.*)$")


def unquote(v):
    v = v.rstrip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        v = v[1:-1]
        if v.startswith('"') or "\\" in v:
            v = v.encode().decode("unicode_escape", errors="ignore")
    return v


def records(path):
    rec, block_key, block = None, None, []
    for line in path.open(encoding="utf-8", errors="replace"):
        line = line.rstrip("\n")
        if block_key is not None:
            if line.startswith("      ") or line.strip() == "":
                block.append(line[6:])
                continue
            rec[block_key] = "\n".join(block).strip("\n")
            block_key, block = None, []
        if line.startswith("- !ruby/object:"):
            if rec is not None:
                yield rec
            rec = {}
            continue
        m = FIELD.match(line)
        if m and rec is not None:
            k, v = m.groups()
            if v.strip() in ("|", "|-", ">", ">-"):
                block_key = k
            else:
                rec[k] = unquote(v)
    if rec is not None:
        if block_key is not None:
            rec[block_key] = "\n".join(block).strip("\n")
        yield rec


def main():
    DST.mkdir(exist_ok=True)
    for path in sorted(SRC.glob("*.yml")):
        rows = list(records(path))
        if not rows:
            continue
        cols = ["id"] + sorted({k for r in rows for k in r} - {"id"})
        rows.sort(key=lambda r: int(r.get("id") or 0))
        with (DST / f"{path.stem}.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        print(f"{path.stem:28s} {len(rows):>7d} rows")


if __name__ == "__main__":
    main()
