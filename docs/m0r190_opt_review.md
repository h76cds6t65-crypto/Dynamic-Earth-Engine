# M190 extra optimization before M191
From cf99738dbfe0937f072764ff943cf0e5e04e92fc under handoff 5e5c3e2f80759409da4201f65a32b4face32c04f. M34 plus M190 restored in separate roots, 3137 entries checked, original guidance ZIP and its inner manifest checked, both public trees reconciled including seven public-only files. The independent rerun of M190 enthalpy was byte-identical. No replacement of M190 physics.

The initial profile pointed to all-pixel per-domain checks. New src/sparse_support_raster.py uses integer intersection runs (at most left, full, right), retains zero-support layers, off-footprint point anchors and clipped edges. Only pixel geometry can be reused within a prepared layout per call. All mutable arrays are detached before return. Per-request observation revalidates committed tick and sequence. Full capture still runs the native prefix. No persistent cache. M186 Fraction/stock oracle 64 views, 1940 pixels, 10 rejects, 4000 separate span checks, 4 DBs unchanged. 54 full-size outputs/221184 pixels checked against separable M186 and M185 captures. Both science outputs identical; 13 tests passed including 5 new.

CPython 3.12.16 on Linux x86_64. The recorded profile excludes capture. Each timed pair uses independent interpreter processes with fixtures prepared before measurement. First-call timings are not a cold OS cache. Warm averages over three batches, five alternating pairs, one batch is 18 queries of 64 by 64, four synthetic M172 domains at three ticks. Reference includes adopted M188 streaming and separable methods. Median of candidate/reference paired times (not ratio of medians), separate peak measurements. All first and warm cells won 5/5.

| Workload | First | Warm | Python peak | Process high water |
|---|---:|---:|---:|---:|
| Timeline, fresh | .488 | .491 | .727 | .934 |
| Unique, fresh | .542 | .508 | .690 | .918 |
| Dense, fresh | .520 | .570 | .658 | .915 |
| Timeline, captured | .265 | .212 | .725 | .941 |
| Unique, captured | .288 | .265 | .688 | .916 |
| Dense, captured | .322 | .286 | .656 | .915 |

Retain as explicit opt-in for tested four-domain raster workloads. Single-domain differential tested, no single-domain speed claim here. No physical evolution, GPU, real map or world-year speed measurement. Reproduce with PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.:tests and python -S -m tools.experiment_m0r190_opt [science|profile|cost], python -S -m unittest -v test_m0r190_opt test_m0r188_integrated test_m0r186_multiraster test_m0r176_raster.
