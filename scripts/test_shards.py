"""Split the complete test suite into balanced, disjoint shards by test file.

Every file goes to exactly one shard, so the shards together run the whole suite.
Files holding AI evaluation cases stay together in shard 1, which writes the
complete A22 evaluation report. Weights come from tests/shard_weights.json
(seconds per file from a CI JUnit report); a file without a weight counts as the
median, so new files only affect balance, never coverage.

Refresh the weights from a complete CI report:
    python scripts/test_shards.py weights results.xml > tests/shard_weights.json
"""
from __future__ import annotations

import json
import statistics
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

WEIGHTS = Path(__file__).resolve().parents[1] / "tests" / "shard_weights.json"


def parse(value: str) -> tuple[int, int]:
    index, total = (int(part) for part in value.split("/"))
    if not 1 <= index <= total:
        raise ValueError(f"Invalid shard {value!r}; expected i/n with 1 <= i <= n")
    return index, total


def assign(files, total: int, weights: dict, pinned=()) -> dict:
    """Map each file to a 1-based shard. Deterministic for the same inputs."""
    files, pinned = sorted(set(files)), set(pinned)
    default = statistics.median(weights.values()) if weights else 1.0
    weight = {f: float(weights.get(f, default)) for f in files}
    load, result = [0.0] * total, {}
    for f in sorted(pinned & set(files)):
        result[f] = 1
        load[0] += weight[f]
    for f in sorted(set(files) - pinned, key=lambda f: (-weight[f], f)):
        shard = load.index(min(load))
        result[f] = shard + 1
        load[shard] += weight[f]
    return result


def junit_weights(path: Path) -> dict:
    seconds = Counter()
    for case in ET.parse(path).getroot().iter("testcase"):
        module = case.get("classname", "").split(".")
        if len(module) >= 2 and module[0] == "tests":
            seconds[f"tests/{module[1]}.py"] += float(case.get("time", 0))
    return {name: round(value, 1) for name, value in sorted(seconds.items())}


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "weights":
        raise SystemExit(__doc__)
    print(json.dumps(junit_weights(Path(sys.argv[2])), indent=0, sort_keys=True))
