"""Shards together run every test file exactly once (scripts/test_shards.py)."""
import json
from pathlib import Path

import pytest
import yaml

from scripts import test_shards as ts

ROOT = Path(__file__).resolve().parents[1]


def test_every_file_lands_in_exactly_one_shard_and_load_is_balanced():
    weights = {f"tests/test_{i}.py": float(i % 17 + 1) for i in range(200)}
    files = list(weights) + ["tests/test_new_file.py"]  # unweighted files still run
    plan = ts.assign(files, 6, weights)
    assert set(plan) == set(files) and set(plan.values()) == {1, 2, 3, 4, 5, 6}
    load = [sum(weights.get(f, 9) for f, s in plan.items() if s == shard) for shard in range(1, 7)]
    assert max(load) - min(load) <= 17


def test_assignment_is_deterministic_regardless_of_input_order():
    files = [f"tests/test_{i}.py" for i in range(50)]
    weights = {f: 1.0 for f in files}
    assert ts.assign(files, 4, weights) == ts.assign(list(reversed(files)), 4, weights)


def test_pinned_ai_evaluation_files_stay_in_shard_one():
    files = [f"tests/test_{i}.py" for i in range(30)]
    plan = ts.assign(files, 6, {f: 5.0 for f in files}, pinned=files[:3])
    assert {plan[f] for f in files[:3]} == {1}


@pytest.mark.parametrize("value", ["0/6", "7/6", "1", "a/b", "-1/6"])
def test_invalid_shards_are_rejected(value):
    with pytest.raises(ValueError):
        ts.parse(value)


def test_weights_cover_known_test_files_and_ci_runs_every_shard():
    weights = json.loads(ts.WEIGHTS.read_text())
    assert weights and all(name.startswith("tests/test_") and value >= 0 for name, value in weights.items())
    job = yaml.safe_load((ROOT / ".github/workflows/release-checks.yml").read_text())["jobs"]["tests"]
    matrix = job["strategy"]["matrix"]
    # Pull requests and deploys: normal order, six shards. Nightly: one shuffled process.
    assert matrix["shard"] == "${{ fromJSON(inputs.full_shuffle && '[1]' || '[1, 2, 3, 4, 5, 6]') }}"
    assert matrix["order"] == "${{ fromJSON(inputs.full_shuffle && '[\"shuffled\"]' || '[\"normal\"]') }}"
    assert job["strategy"]["fail-fast"] is False
    run = next(step["run"] for step in job["steps"] if step.get("name") == "Run complete suite")
    assert '--shard="$SHARD/$SHARD_TOTAL"' in run and '--shuffle-seed="$SHUFFLE_SEED"' in run
    nightly = yaml.safe_load((ROOT / ".github/workflows/nightly-shuffled.yml").read_text())
    assert nightly["jobs"]["verification"]["with"]["full_shuffle"] is True
    assert nightly[True]["schedule"] and nightly["permissions"] == {"contents": "read"}
