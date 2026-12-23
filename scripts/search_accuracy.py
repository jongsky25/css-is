"""Compare the two search accuracy test outputs with reviewed destination ranks."""
import argparse
import csv
from pathlib import Path

CASES = Path(__file__).resolve().parents[1] / "evaluations/search/cases.csv"
SAMPLE = ("round12a", "round12b", "round12c")
EXTENDED = ("round10a", "round10b", "round11a", "round11b", *SAMPLE)
SUITES = {"development": CASES, "holdout": CASES.with_name("holdout.csv"),
          "pages": CASES.with_name("pages.csv"), "services": CASES.with_name("services.csv"),
          "fresh": CASES.with_name("fresh.csv"),
          **{f"round{n}": CASES.with_name(f"round{n}.csv") for n in range(2, 10)},
          **{name: CASES.with_name(f"{name}.csv") for name in EXTENDED}}
SURFACES = ("mobile", "full")


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def load_cases(suite="development"):
    cases = read_rows(SUITES[suite])
    # The original review target could not express the date. Keep the
    # first-run file intact and require the dated destination going forward.
    if suite == "round11a":
        for row in cases:
            if row["query"] == "what paperwork needs my review today?":
                row["target"] = "/documents/actions?deadline=today"
    minimum = {"pages": 24, "services": 33}.get(suite, 100)
    if len(cases) < minimum or len({r["query"].strip().casefold() for r in cases}) != len(cases):
        raise ValueError(f"Expected at least {minimum} unique queries")
    for row in cases:
        if (not row["area"] or not row["language"] or not row["query"].strip()
                or not row["target"].startswith("/") or row["target"].startswith("//")
                or any(int(row[s]) < 0 for s in SURFACES)):
            raise ValueError(f"Invalid search example {row}")
    return cases


def regressions(surface, cases, ranks):
    """Do not trade away one successful query for an improvement elsewhere."""
    if set(ranks) != {row["query"] for row in cases}:
        raise ValueError(f"Incomplete {surface} query set")
    losses = []
    for row in cases:
        before, after = int(row[surface]), ranks[row["query"]]
        if before and (not after or after > before):
            losses.append(f"{row['query']} ({before} → {after or 'missing'})")
    return losses


def summarize(ranks):
    return {"first": ranks.count(1), "top3": sum(0 < n <= 3 for n in ranks),
            "missing": ranks.count(0), "total": len(ranks)}


def report_name(surface, suite):
    # Preserve the original report paths for existing callers.
    return f"{surface}.csv" if suite == "development" else f"{suite}-{surface}.csv"


def combine(root, suite="development"):
    rows = load_cases(suite)
    losses = []
    for surface in SURFACES:
        # pytest also creates a symlink named *current. Only use real test directories.
        files = [p for p in root.glob(f"test_accuracy_{surface}*/{report_name(surface, suite)}")
                 if not p.parent.is_symlink()]
        if len(files) != 1:
            raise ValueError(f"Expected one {surface} report in {root}, found {len(files)}")
        observed = read_rows(files[0])
        if [r["query"] for r in observed] != [r["query"] for r in rows]:
            raise ValueError(f"Stale or incomplete {surface} report")
        ranks = {}
        for case, actual in zip(rows, observed):
            if case["target"] != actual["target"] or int(actual["rank"]) < 0:
                raise ValueError(f"Invalid or stale result for {case['query']}")
            ranks[case["query"]] = int(actual["rank"])
            case[surface + "_rank"] = int(actual["rank"])
            case[surface + "_first"] = actual["first"]
        losses += [f"{surface}: {loss}" for loss in regressions(surface, rows, ranks)]
    return rows, losses


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("basetemp", type=Path, help="The dedicated pytest --basetemp directory")
    parser.add_argument("--output", type=Path, required=True, help="New CSV file for the comparison")
    parser.add_argument("--suite", choices=SUITES, default="development")
    args = parser.parse_args()
    rows, losses = combine(args.basetemp, args.suite)
    if args.output.resolve() in {path.resolve() for path in SUITES.values()}:
        parser.error("Use a separate output file to preserve the reviewed baseline")
    with args.output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for field in (None, "area", "language"):
        for value in sorted({row[field] if field else "Overall" for row in rows}):
            group = [row for row in rows if not field or row[field] == value]
            for surface in SURFACES:
                stats = summarize([r[surface + "_rank"] for r in group])
                print(f"{value:14} {surface:6} {stats['first']:3}/{stats['total']} first, "
                      f"{stats['top3']:3} in top three, {stats['missing']:3} missing")
    if losses:
        raise SystemExit("Rank regressions\n" + "\n".join(losses))


if __name__ == "__main__":
    main()
