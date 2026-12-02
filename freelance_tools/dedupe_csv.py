#!/usr/bin/env python3
"""Remove EXACT duplicate rows from a CSV (every field identical). Standard library only.

  python dedupe_csv.py input.csv output.csv [--keep first|last]

Rows that differ in any field are never touched. Row order is preserved.
A short report is printed so you can paste it to the client.
"""
import argparse, csv, sys


def dedupe(rows, keep="first"):
    seen, order, dups = {}, [], 0
    for i, row in enumerate(rows):
        key = tuple(row)
        if key in seen:
            dups += 1
            if keep == "last":
                order[seen[key]] = None
                seen[key] = len(order)
                order.append(row)
        else:
            seen[key] = len(order)
            order.append(row)
    return [r for r in order if r is not None], dups


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--keep", choices=["first", "last"], default="first")
    a = p.parse_args()
    with open(a.input, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    if not rows:
        sys.exit("empty file")
    header, body = rows[0], rows[1:]
    kept, dups = dedupe(body, a.keep)
    with open(a.output, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(kept)
    print(f"rows in: {len(body)}  duplicates removed: {dups}  rows out: {len(kept)}  (kept {a.keep})")


if __name__ == "__main__":
    main()
