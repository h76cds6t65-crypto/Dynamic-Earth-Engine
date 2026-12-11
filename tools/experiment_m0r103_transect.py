"""Compare exact section masses and peak time support on the pinned M30 run."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path

from src import interval_flux_map, micro_world_map
from src.m0 import digest
from src.transect_observation import observe, peak_water, rebin, vertical_faces


SOURCE_SHA = "62eba41e3472ff398ba85a327c039f04c5c7034fd9b34f0614d1e6f7c35682c0"
WEST_COLUMN = 5
SECOND = 1_000_000_000


def cut_oracle(moves, west):
    gross = [0, 0]
    for move in moves:
        before = move["source"] in west
        after = move["destination"] in west
        if before != after:
            gross[int(before)] += move["amount_ng"]
    return tuple(gross)


def per_face_reference(step, rows):
    """Reference scan counted at the transfer-record level, before any indexing."""
    totals = [0, 0, 0, 0]
    visits = 0
    for row in range(rows):
        west, east = f"r{row}c{WEST_COLUMN}", f"r{row}c{WEST_COLUMN + 1}"
        for offset, group in ((0, "transfers"), (2, "sediment_transfers")):
            for move in step[group]:
                visits += 1
                directed = (move["source"], move["destination"])
                if directed == (east, west):
                    totals[offset] += move["amount_ng"]
                elif directed == (west, east):
                    totals[offset+1] += move["amount_ng"]
    return tuple(totals), visits


def existing_water(view, west):
    gross = [0, 0]
    for face in view["faces"]:
        a, b = face["a"] in west, face["b"] in west
        if a != b:
            gross[int(a)] += int(face["ab_ng"])
            gross[int(b)] += int(face["ba_ng"])
    return tuple(gross)


def rational(number):
    return [number.numerator, number.denominator]


def describe(windows, density):
    peak, bounds = peak_water(windows)
    return dict(samples=[asdict(w) for w in windows], peak_windows_ns=bounds,
                peak_interval_mean_water_kg_s=rational(peak),
                peak_interval_mean_discharge_m3_s=rational(peak / density))


def run(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError("unexpected M30 source digest")
    source = json.loads(raw)
    before = source["base"]
    identity = source["views"][0]["identity"]
    config = before["natural"]["config"]
    density = config["water_density_kg_m3"]
    faces = vertical_faces(config["rows"], config["cols"], WEST_COLUMN)
    reverse = {face: 1 - index for face, index in faces.items()}
    west = {f"r{r}c{c}" for r in range(config["rows"]) for c in range(WEST_COLUMN + 1)}
    windows, events, command_windows = [], [], []
    records = dict(water=0, sediment=0)
    coast = dict(water_in_ng=0, water_out_ng=0, sediment_out_ng=0)
    checks = 0
    reference_visits = 0

    def check_stocks(snapshot):
        projection = micro_world_map.project(snapshot, identity, digest(snapshot))
        if any(int(projection["ledger"][k]) for k in ("water_residual_ng", "solid_residual_ng")):
            raise ValueError("world inventory residual")

    check_stocks(before)
    for entry in source["raw"]:
        after, receipt = entry["snapshot"], entry["receipt"]
        if digest(after) != receipt["state_hash"]:
            raise ValueError("snapshot binding")
        check_stocks(after)
        if entry["command"]["op"] == "sea_level":
            effect = receipt["effects"][0]
            if before["tick"] != after["tick"]:
                raise ValueError("expected an instantaneous sea-level change")
            events.append(dict(tick_ns=after["tick"], level_mm=effect["level_mm"],
                               water_in_ng=effect["sea_in_ng"], water_out_ng=effect["sea_out_ng"],
                               sediment_out_ng=effect["sediment_out_ng"]))
        else:
            view = interval_flux_map.project(before, after, receipt, identity,
                                             before_hash=digest(before), after_hash=digest(after),
                                             receipt_hash=digest(receipt))
            if source["views"][checks] != view:
                raise ValueError("historical M30 projection differs")
            start = len(windows)
            for block in receipt["effects"][0]["accepted"]:
                for step in block["substeps"]:
                    observed = observe(step, faces)
                    reversed_window = observe(step, reverse)
                    if (observed.water_ng != cut_oracle(step["transfers"], west)
                            or observed.sediment_ng != cut_oracle(step["sediment_transfers"], west)):
                        raise ValueError("cut-set mismatch")
                    if (reversed_window.water_ng != observed.water_ng[::-1]
                            or reversed_window.sediment_ng != observed.sediment_ng[::-1]):
                        raise ValueError("orientation mismatch")
                    expected, visits = per_face_reference(step, config["rows"])
                    reference_visits += visits
                    if expected != (*observed.water_ng, *observed.sediment_ng):
                        raise ValueError("per-face reference mismatch")
                    windows.append(observed)
                    records["water"] += len(step["transfers"])
                    records["sediment"] += len(step["sediment_transfers"])
                    reconciliation = step["coast_reconciliation"]
                    for key, field in (("water_in_ng","sea_in_ng"), ("water_out_ng","sea_out_ng"),
                                       ("sediment_out_ng","sediment_out_ng")):
                        coast[key] += reconciliation[field]
            interval, = rebin(windows[start:], [before["tick"], after["tick"]])
            if interval.water_ng != existing_water(view, west):
                raise ValueError("M30 gross water mismatch")
            command_windows.append(interval)
            checks += 1
        before = after

    end = windows[-1].end_ns
    quarter = rebin(windows, list(range(0, end+1, SECOND//4)))
    seconds = rebin(windows, list(range(0, end+1, SECOND)))
    total, = rebin(windows, [0, end])
    if quarter != command_windows or checks != len(source["views"]):
        raise ValueError("command windows differ")
    for coarse in (quarter, seconds):
        if rebin(coarse, [0, end]) != [total] or peak_water(coarse)[0] > peak_water(windows)[0]:
            raise ValueError("aggregation invariant failed")
    return dict(source_sha256=SOURCE_SHA, scope="synthetic internal transect, signed interval mean",
                positive="column 6 to column 5 (zero-based)", faces=len(faces)//2,
                gross_order=["positive", "reverse"], net_water_ng=total.water_ng[0]-total.water_ng[1],
                net_sediment_ng=total.sediment_ng[0]-total.sediment_ng[1],
                projection_record_visits=dict(single_pass=sum(records.values()), per_face=reference_visits),
                water_density_kg_m3=density, shore_commands=events, substep_coast_totals=coast,
                source_transfer_records=records, checked_stocks=1+len(source["raw"]),
                native=describe(windows,density), quarter_second=describe(quarter,density),
                one_second=describe(seconds,density), total=asdict(total),
                checks=dict(cut_set_windows=len(windows), reversed_windows=len(windows),
                            m30_water_intervals=checks, water_and_solid_world_residual_ng=0))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", nargs="?", type=Path, default=Path("evidence/M0R30-source.json"))
    print(json.dumps(run(parser.parse_args().source), sort_keys=True, indent=2))
