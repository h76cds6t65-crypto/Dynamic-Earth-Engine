"""Measure the actual M101 ledger, retaining a separate uninstrumented control."""
import argparse
import gzip
import json
import platform
import resource
import sys
import zlib
from pathlib import Path
from time import perf_counter_ns
from unittest.mock import patch

from src.mixed_ledger_candidate import Ledger, line
from tools import experiment_m0r101_incidence as parent
from tools.experiment_m0r98_cost import validate


class ProfileLedger(Ledger):
    """Streaming baseline with clocks around its three byte-processing operations."""

    def __init__(self, streaming):
        if not streaming:
            raise ValueError("M102 profiles the streaming ledger")
        start = perf_counter_ns()
        super().__init__(streaming)
        self.times = dict(setup=perf_counter_ns() - start, encode=0, sha256=0,
                          gzip_write=0, gzip_close=0, buffer_read=0)

    def append(self, value):
        if self.closed:
            raise ValueError("closed")
        start = perf_counter_ns()
        raw = line(value)
        encoded = perf_counter_ns()
        self.hash.update(raw)
        hashed = perf_counter_ns()
        self.writer.write(raw)
        written = perf_counter_ns()
        self.times["encode"] += encoded - start
        self.times["sha256"] += hashed - encoded
        self.times["gzip_write"] += written - hashed
        self.max_pending = max(self.max_pending, len(raw))
        self.size += len(raw)
        return len(raw)

    def finish(self):
        if self.closed:
            raise ValueError("closed")
        start = perf_counter_ns()
        self.writer.close()
        closed = perf_counter_ns()
        self.closed = True
        payload = self.buffer.getvalue()
        read = perf_counter_ns()
        digest = self.hash.hexdigest()
        self.times["gzip_close"] += closed - start
        self.times["buffer_read"] += read - closed
        self.times["sha256"] += perf_counter_ns() - read
        return payload, digest, self.size


def measure(n, writer):
    # Patch only the isolated, single-threaded diagnostic call. The historical
    # implementation and its other diagnostic encodes stay intact in all arms.
    with patch.object(parent, "Ledger", writer):
        start = perf_counter_ns()
        science, phases, data = parent.workload(n, "checker", True, False)
        elapsed = perf_counter_ns() - start
    return dict(elapsed_ns=elapsed, phase_ns=phases,
                peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss), science, data


def compare_actual(reference, science, data):
    _, reference_science, reference_data = reference
    equality = dict(science=science == reference_science, gzip=data == reference_data,
                    raw=gzip.decompress(data) == gzip.decompress(reference_data))
    if not all(equality.values()) or not validate(data, science):
        raise ValueError(f"ledger readback failed: {equality}")
    return equality


def environment():
    return dict(python=sys.version, system=platform.platform(), machine=platform.machine(),
                zlib=zlib.ZLIB_RUNTIME_VERSION)


def profile(archive):
    baselines = {row["0"]["science"]["n"]: row["0"]["science"] for row in archive}
    cases = []
    for n in (8, 12, 16):
        reference = measure(n, Ledger)
        if not validate(reference[2], reference[1]):
            raise ValueError("invalid control")
        instances = []

        def make_profile(streaming):
            writer = ProfileLedger(streaming)
            instances.append(writer)
            return writer

        timed, science, data = measure(n, make_profile)
        equality = compare_actual(reference, science, data)
        archived = baselines[n]
        differences = sorted(k for k in science.keys() | archived.keys()
                             if science.get(k) != archived.get(k))
        if set(differences) - {"gzip_sha256", "gzip_bytes"}:
            raise ValueError(f"archived science differs at n={n}: {differences}")
        cases.append(dict(n=n, reference=reference[0], instrumented=timed,
                          stage_ns=instances[0].times, science=science, equality=equality,
                          archived_differences=differences, independent_decode=True))
    return dict(environment=environment(), cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    print(json.dumps(profile(json.loads(args.archive.read_text())), indent=2, sort_keys=True))
