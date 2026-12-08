# M0-alpha2 — local reference prototype checkpoint

2026-12-09 (UTC+8). Incremental implementation against v0.11; not v0.12 or full M0 acceptance.

- Python 3.13.5 + SQLite 3.46.1, original synthetic fixture. Alpha1 preserved.
- Run01: 32/32 local tests (16 original + 16 new), 6.832 s. Run02: 36/36 including 4 new offline recovery tests, 4.915 s.
- Deep-time integer nanoseconds persisted at a 13.8-billion-Julian-year baseline with 1 ms separation; restricted exact-rational snapshot frames with 10 mm local displacement; lease-generation fencing; journal/checkpoint verification; local receiver dedup after process exit before sender ack; explicit checkpoint+tail offline recovery to a new file.
- Benchmark01: 5 fresh-process and 5 same-process/fresh-DB runs, 100 synthetic transfers per run, all conserved. Median 1.581 s subprocess wall time, 0.286 s same-process time. No OS cache flush, equivalent A/B, performance improvement claim or hardware guarantee.
- Local alpha2 archive SHA-256: `05535323322bf3256bf0f67dea8b473a6739ace0bb7da495fb578f509472556a` (23 files, 34935 bytes).
- All 331 formal E and 13 PLAY families remain NOT_RUN; M0 gate pending. No M1 natural solver yet. Remaining work: general scheduler and field/authority contract, frame integration, fault review, clean-environment reproducibility and CI, formal acceptance. No production authentication, astronomical time conversions, general time-dependent frames, distributed delivery or recovery-publication crash test.
- Source and raw evidence retained in local ZIP; publication pending license/release review. This note is not itself executable evidence. Main and alpha1 branch unchanged.
