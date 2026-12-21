"""CSV input: tone,lighting,truth,prediction. Binary labels, one row per evaluated example."""

import csv, sys, json
from collections import defaultdict


def evaluate(rows):
    groups = defaultdict(lambda: dict(tp=0, fp=0, fn=0, tn=0))
    for row in rows:
        k = {("1", "1"): "tp", ("1", "0"): "fn", ("0", "1"): "fp", ("0", "0"): "tn"}[
            row["truth"], row["prediction"]
        ]
        groups[row["tone"] + "/" + row["lighting"]][k] += 1
    for g in groups.values():
        t, p, n = g["tp"], g["fp"], g["fn"]
        g.update(
            precision=t / (t + p) if t + p else None,
            recall=t / (t + n) if t + n else None,
            f1=2 * t / (2 * t + p + n) if 2 * t + p + n else None,
        )
    return groups


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf8") as f:
        print(json.dumps(evaluate(csv.DictReader(f)), indent=2))
