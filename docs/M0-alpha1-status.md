# M0-alpha1 — local prototype status

2026-12-09. First experimental local reference implementation against v0.11 (not a v0.12 release).

- Python 3.13 standard library + SQLite; no network or third-party project assets.
- Synthetic two-account water ledger; integer grams and monotonic fixture seconds; authorization, version checks, idempotency, atomic state/event/outbox writes, replay verification.
- Local run M0-alpha1-run01: 16/16 unittest cases passed, including forced process exit before and after commit. Test suite elapsed 1.873 s; not a benchmark.
- All 331 formal engineering families and 13 player-experience families retain NOT_RUN. No full M0 gate, natural solver, production authentication, distributed delivery, frame transforms, lease fencing, checkpoint or performance claim.
- Local archive SHA-256: `e109ca6851e4d752a8133a7d03b6c9b07c62680c9d1c7c75e73d62e6a25f2a57`.
- v0.11 baseline archive SHA-256: `2eedcb7ca4e48de954fa592df266d73ccd0ec7c59ae139e58d973345d44bef99`.

Source, tests and raw evidence are retained in the local archive; publication is pending final license and release review. This status note alone is not executable evidence. Main is unchanged.
