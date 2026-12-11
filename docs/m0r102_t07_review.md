# M0R102 T07 exact ledger profiling and encoder decision

Three fixed flat checker cases reproduced the M101 science, original raw JSONL and gzip hashes on Python 3.13.5 and zlib 1.3.1. At n=8/12/16 there were 160/360/640 cells, four 0.005 s steps per case. Original, instrumented and candidate runs use the same M101 workload and unindexed advance. Raw and compressed byte arrays were compared directly for all three sizes. The M98 decoder checked each receiver, source term, height and total in both arms. The solid residual was exactly zero. The largest case produced 15,086,313 raw bytes and 5,722,819 compressed bytes; the archived M101 result matched on every science field. These are isolated fixed-topology research cases.

## Measured costs

At n=16 the instrumented workload took 1.567 s on this host. Canonical JSONL encoding took 123.657 ms, SHA-256 6.968 ms, gzip writes plus close 280.560 ms. Encoding was 7.89% of whole elapsed, above the predeclared 5% trigger for one encoder experiment. Setup, buffer read and other physical/diagnostic time are listed separately. This is an in-memory ledger. Timing samples measure actual wall time under this host's load.

The candidate exposes the declared fields of three known frozen record classes to the existing JSON encoder and falls back to the reference encoder for all other types. Precision, sort order, newline, streaming chunks and gzip settings are identical. Complete-workload timings used uninstrumented writers.

| Grid and process | Pairs faster | Median baseline | Median candidate | Change in elapsed |
|---|---:|---:|---:|---:|
| n=12 fresh | 3/6 | 872.753 ms | 878.057 ms | +0.61% |
| n=12 warm | 5/6 | 881.903 ms | 873.940 ms | −0.90% |
| n=16 fresh | 2/2 | 1658.238 ms | 1625.616 ms | −1.97% |

Peak RSS medians on fresh processes at n=12 were 42,100/44,752 KiB and at n=16 were 54,826/64,470 KiB (baseline/candidate). All individual samples, alternating order, ranges and per-phase timings are retained. The predeclared local adoption criterion failed. The candidate stays isolated as `NOT_ADOPTED`. The existing writer remains the reference. No formal OPT or global throughput estimate follows from these samples.

## Reproduction and continuation

Run from the merged M34 base and cumulative supplement. Use PYTHONDONTWRITEBYTECODE=1. Verification is outside the timed intervals. The complete payloads are reproducible from the archived driver and hashes.

```sh
python3.13 -m tools.experiment_m0r102_ledger evidence/M0R101-exact-cost.json
python3.13 -m tools.benchmark_m0r102_ledger verify
python3.13 -m tools.benchmark_m0r102_ledger bench > pairs.jsonl
python3.13 -m tools.benchmark_m0r102_ledger summary pairs.jsonl
PYTHONPATH=.:tests python3.13 -m unittest -v test_m0r_t01_mixed test_m0r_t02_flux test_m0r_t03_exchange test_m0r_t04_accuracy test_m0r_t05_policy test_m0r_t05_remap test_m0r_t05_sync test_m0r_t06_bed test_m0r_t06_morph test_m0r_t06_sediment test_m0r_t06_shear test_m0r_t07_cost test_m0r_variable_sediment test_m0r_w04_bridge test_m0r_w04_g1_dynamic test_m1d_sediment test_m0r_t07_quantum test_m0r_t07_feedback test_m0r_t07_incidence test_m0r_t07_ledger_encoder
```

130/130 selected tests passed: 125 historical plus five specific encoder tests. Verified base and M101 supplement independently (1,178 and 869 internal checks) and the original v0.11 archive hash. M0R103 rotates to independent micro-world observations on archived M0R30 receipts: a fixed oriented transect, signed water and sediment crossings and peak interval sensitivity to time aggregation. It introduces no new hydrodynamics. The proposed ordinary-rain/storm comparison awaits physical dependencies. The M0R34 verified pointer and all formal physical gates retain their earlier status.
