# M0R177 selected regression recovery and gate audit
Parent M176 `825a90ac599a2c644603478e73f0a4176807bd1a`; M34/M176 outer SHA and 1178+1756 inner hashes verified in separate directories; only SHA256SUMS.txt overlaps; original v0.11 SHA verified. Read original 05/README/73/78/79 and OPT01–10 in 03/47; preserve historical evidence. No physics source changed.

Original M164 initial log contains 43 distinct test identities; final historical combined log stops in M160 science without success footer. Exact original shell command not recorded in that review; reconstruct the seven module scope from names in initial log, with final M164 source from M176 overlay. All seven separate invocations succeed (7+6+6+6+6+6+6=43), 20.151s summed unittest times; M160 science completes. Historical initial and interrupted logs remain unchanged. 43/43 exact qualified-name identity comparison, no duplicates; new audit tool 4/4 tests, total 47 unique selected tests. Two audit outputs byte-identical. Not a full suite or original uninterrupted run; old timeout remains historical, selected coverage now recovered on M176. No other historical timeout waived.

Four v0.11 CSV registers byte-identical to original ZIP, 331 unified E,31 overlapping new families,88 tracked subcases,13 PLAY; each row remains NOT_RUN. These counts overlap, not a sum of unique tests. E299 release BLOCKED distinct from formal execution NOT_RUN. Readback of prior gate evidence, not new physical runs; M34 latest_verified unchanged. No runtime, formal gate promotion, main, forced push or paid compute.

Optimization: bounded module execution limits individual command duration, automatic strict test identity/count/footer/duplicate checks and independent sorted comparison; no measured same-workload timing improvement, no new solver optimization or formal OPT claim. No reason to benchmark tiny membership code in isolation as an engine optimization. Retain failures/timeouts and both comparison methods. No new physical hypothesis established; rotate M178 as planned.

| Gate | Status | Evidence and scope |
|---|---|---|
| M1 original refinement | FAIL | `docs/m1e_alpha4_gate_review.md` — 15.72% > 10% original criterion; later finer pair cannot supersede |
| M2 admission | NOT_ADMITTED | `docs/m0r34_gate_review.md` — M0/M1 incomplete; no promotion |
| E299 playtest release | BLOCKED | `docs/m0r34_gate_review.md` — Original E299 execution NOT_RUN; 13 PLAY NOT_RUN |
| M81 independent Thacker time convergence | FAIL | `docs/m0r81_w04_review.md` — Three reference resolutions fail frozen monotonic gate |
| T04 axial discharge | PARTIAL_FAIL | `docs/m0r90_t04_review.md` — 5/6 series; axial nonmonotone both original and common-core |
| Hydrology W04 | OPEN | `docs/m0r86_w04_review.md` — No authoritative schema19 replacement; accepted cap / wet-dry gaps retained |
| T06 terrain feedback | BLOCKED | `docs/m0r97_t06_review.md` — Flat solver lake-at-rest negative controls fail; no well-balanced mixed terrain |
| E140 | NOT_RUN | `validation/v0.11/64_Unified_Validation_Register.csv` — Formal source register unchanged |
| DEM | BLOCKED_NETWORK | `docs/m0r49_dem_review.md` — No actual DEM raster intake; synthetic supports not data |
| M170 complete second cycle | BLOCKED | `docs/m0r170_reentry_review.md` — LAND N/P and event deficit; 7000ng vs 10000ng spacing |
| M165/M171 time refinement | UNRESOLVED | `docs/m0r171_rain_remainder_review.md` — Original 1ng stall and 1000000/750000 ng discrepancy; candidate rain-only carry not integrated |
| M169 cap provenance | UNRESOLVED | `docs/m0r169_nutrient_review.md` — No persistent cap authority or phase mapping |
| M173 hydraulic support | BOUNDED_ONLY | `docs/m0r173_head_review.md` — One explicitly declared wetted contact only |
| M174 constituent transport | BOUNDED_ONLY | `docs/m0r174_constituent_review.md` — Mouth-only declared ideal basis; no nonzero upstream or true thermodynamics |
| M175 durability | BOUNDED_ONLY | `docs/m0r175_history_review.md` — Trusted local opt-in full replay, no concurrent writers / real power failure |
| M176 raster | BOUNDED_ONLY | `docs/m0r176_raster_review.md` — Declared local support only; no true DEM or graphical renderer |

Reproduction from restored merged root: `PYTHONPATH=.:tests PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_m0r<module>` separately for 164_biomass,163_aquifer_river,162_runoff,160_water,159_domain,156_biomass,142_soil_nutrient,177_regression_audit. Audit with `python tools/audit_m0r177_regression.py --logs evidence`; raw logs and replay archive-only. Next M178 actual common-candidate workload, cold/warm matched cost and allocation review; preserve all original thresholds and blockers, including M74 incomplete replay, T05 autonomous/reflux and W04/T06 gaps. No release.
