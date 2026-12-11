# M0R103 fixed transect on the archived M30 micro-world

M0R102 `f9fedbe1906f5617508d51d1ff9cf407ca41da5c` closed the bounded T07 encoder comparison. This independent micro-world task reuses the original M30 source from M34. The source SHA-256 is `62eba41e3472ff398ba85a327c039f04c5c7034fd9b34f0614d1e6f7c35682c0`. All 12 historical interval projections rebuilt exactly from the actual accepted receipts. Fifteen stored states passed the original invariant and had zero water and solid ledger residual in ng. Two instantaneous sea-level commands and their stock adjustments are listed separately.

## Fixed section and time support

Ten faces cross columns 6 to 5 (positive, zero-based) on the 5 × 5 m synthetic map. Over 3 s the two gross water totals were 668,014,661,285 and 7,810,548,205 ng. The signed net was 660,204,113,080 ng (0.660204113080 kg). Corresponding sediment totals were 201,845,106 and 3,485 ng, giving a signed net of 201,841,621 ng (0.201841621 g). All 40 accepted substeps matched the independent west-half cut and retained both gross directions when aggregated into 12 or three bins. Reversing the section exchanged the two gross totals at every step.

| Time support of series | Number of windows | Interval of maximum mean, s | Maximum signed mean, L/s |
|---|---:|---:|---:|
| Native accepted substeps | 40 | 2.875–3.000 | 1.326699862640 |
| 0.25 s | 12 | 2.750–3.000 | 1.190251164800 |
| 1 s | 3 | 2.000–3.000 | 0.626627665484 |

The source density is 1,000 kg/m³. All series used the same transfers and have identical totals. The maximum falls at the end of this short recorded window. Instantaneous peak, time of arrival beyond interval support and the subsequent course are unavailable. Future rain comparisons should retain native event records and compare both configurations at common aligned supports. This fixture measures an internal section under the archived sea-level forcing. The proposed ordinary-rain/storm basin outlet comparison remains NOT_RUN.

## Projection work and reproduction

The one-pass section lookup visited 6,017 water and 5,913 sediment transfer rows. A separately executed per-face rescan visited 119,300 rows and produced identical gross answers on every substep. These counts concern projection alone; the independent checks and original receipt validation are outside the counts. No end-to-end time or speedup was measured.

```sh
PYTHONDONTWRITEBYTECODE=1 python3.13 -m tools.experiment_m0r103_transect evidence/M0R30-source.json
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.:tests python3.13 -m unittest -v test_m0r_transect_observation test_m0r_interval_flux test_m0r_micro_world_map test_m0r_t07_ledger_encoder
```

The source is in the complete M34 archive. The historical M30 driver is also public. In a separate clean working copy it can regenerate the fixture. Verify its hash before use. The M103 result was run in two fresh processes, SHA-256 `6b4b4c9d2e303b0820b180cb708ae88631f9556eebcd8063fb7b66494adc4617` both times. 25/25 selected tests passed (six new, nineteen historical), including 100 deterministic interval compositions. Fixture selection followed inspection of the layout and one example crossing. No new river physics, runoff or field calibration was exercised.

Next M0R104 is an independent read-only wet-footprint comparison on the same stored states. Predeclare depth thresholds and a common cell mask, distinguish baseline wet land, newly wetted land and sea membership, and report peak simultaneous area separately from the union over snapshots. Validate total area and boundary cases including exact threshold and same-tick sea-level changes. Preserve W04 OPEN, T04 FAIL, terrain feedback BLOCKED and the other original gates.
