"""Equal-output comparisons of a ledger encoder on the unchanged M101 workload."""
import argparse
from contextlib import nullcontext
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from unittest.mock import patch

from src import mixed_ledger_candidate as codec
from src.mixed_ledger_encoder_candidate import canonical_line
from tools.experiment_m0r102_ledger import compare_actual, environment, measure
from tools.experiment_m0r98_cost import validate


BASELINE = "baseline"
CANDIDATE = "candidate"
ARCHIVE = Path("evidence/M0R101-exact-cost.json")


def run(n, arm):
    # Process-local, single-threaded benchmark. Ledger.append resolves codec.line,
    # whereas the unchanged historical water diagnostics hold their original import.
    selection = patch.object(codec, "line", canonical_line) if arm == CANDIDATE else nullcontext()
    with selection:
        return measure(n, codec.Ledger)


def verify():
    archive = {arm["0"]["science"]["n"]: arm["0"]["science"] for arm in json.loads(ARCHIVE.read_bytes())}
    cases = []
    for n in (8, 12, 16):
        baseline = run(n, BASELINE)
        candidate = run(n, CANDIDATE)
        if not validate(baseline[2], baseline[1]):
            raise ValueError("invalid baseline")
        equality = compare_actual(baseline, candidate[1], candidate[2])
        differences = sorted(k for k in archive[n].keys() | baseline[1].keys()
                             if archive[n].get(k) != baseline[1].get(k))
        if set(differences) - {"gzip_sha256", "gzip_bytes"}:
            raise ValueError(f"archived science differs: {differences}")
        cases.append(dict(n=n, archived_differences=differences, equality=equality,
                          independent_decode_both=True, science=candidate[1]))
    return dict(environment=environment(), cases=cases)


def timing(n, arm):
    record, science, _ = run(n, arm)
    return dict(**record, raw_sha256=science["ledger_sha256"],
                gzip_sha256=science["gzip_sha256"], solid_residual_kg=science["solid_residual_kg"])


def child(*args):
    command = [sys.executable, "-m", __spec__.name, *map(str, args)]
    return json.loads(subprocess.check_output(command))


def pairs(n, repetitions, warm):
    if warm:
        for arm in (BASELINE, CANDIDATE):
            timing(n, arm)
    for i in range(repetitions):
        order = (BASELINE, CANDIDATE) if i % 2 == 0 else (CANDIDATE, BASELINE)
        samples = {}
        for arm in order:
            samples[arm] = timing(n, arm) if warm else child("worker", n, arm)
        for key in ("raw_sha256", "gzip_sha256", "solid_residual_kg"):
            if samples[BASELINE][key] != samples[CANDIDATE][key]:
                raise ValueError(f"{key} differs in timed pair")
        yield dict(n=n, group="warm" if warm else "fresh", pair=i+1, order=order, samples=samples)


def benchmark():
    for sample in pairs(12, 6, False):
        print(json.dumps(sample, sort_keys=True), flush=True)
    for sample in child("warm-worker", 12):
        print(json.dumps(sample, sort_keys=True), flush=True)
    for sample in pairs(16, 2, False):
        print(json.dumps(sample, sort_keys=True), flush=True)


def summarize(records):
    groups = []
    for n, group, count in ((12, "fresh", 6), (12, "warm", 6), (16, "fresh", 2)):
        rows = [r for r in records if (r["n"], r["group"]) == (n, group)]
        if [r["pair"] for r in rows] != list(range(1, count + 1)):
            raise ValueError("missing or duplicated paired measurement")
        elapsed = {a: [r["samples"][a]["elapsed_ns"] for r in rows] for a in (BASELINE, CANDIDATE)}
        base, test = elapsed[BASELINE], elapsed[CANDIDATE]
        saved = 1 - median(test) / median(base)
        wins = sum(y < x for x, y in zip(base, test))
        groups.append(dict(n=n, group=group, pairs=count, faster=wins, median_reduction=saved,
                           median_ns={a: median(v) for a, v in elapsed.items()},
                           range_ns={a: [min(v), max(v)] for a, v in elapsed.items()},
                           median_rss_kib={a: median(r["samples"][a]["peak_rss_kib"] for r in rows)
                                           for a in (BASELINE, CANDIDATE)}))
    passes = all(g["median_reduction"] >= .05 and g["faster"] >= 5 for g in groups[:2])
    passes = passes and groups[2]["median_reduction"] >= 0
    return dict(environment=environment(), groups=groups, local_timing_criterion=passes)


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("verify")
    commands.add_parser("bench")
    summary = commands.add_parser("summary")
    summary.add_argument("pairs", type=Path)
    single = commands.add_parser("worker")
    single.add_argument("n", type=int)
    single.add_argument("arm", choices=(BASELINE, CANDIDATE))
    warm = commands.add_parser("warm-worker")
    warm.add_argument("n", type=int)
    args = parser.parse_args()
    if args.action == "bench":
        benchmark()
        return
    if args.action == "verify":
        result = verify()
    elif args.action == "summary":
        result = summarize([json.loads(row) for row in args.pairs.read_text().splitlines()])
    elif args.action == "worker":
        result = timing(args.n, args.arm)
    else:
        result = list(pairs(args.n, 6, True))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
