# M0-alpha1 fixture and preregistered scope
Baseline: v0.11, 82_M0_Implementation_Handoff.md, 67_Integrated_Runtime_Contracts.md, 79_Validation_and_Evidence_Rules.md. No formal family is marked PASS by this slice.
Prototype only: Python 3.13 stdlib + SQLite, single local trusted process/coordinator. No external data, packages or network. No random input; fixture seed 0 (unused). Not a final language, DB or license decision.

| Field | Owner | Encoding / units | Constraint |
|---|---|---|---|
| world, branch, schema, frame | CORE | fixed UTF-8 IDs | river-fixture, main, 1, local-static |
| tick | CORE | signed SQLite integer seconds from fixture epoch | 0..2^63-1, strictly forward per accepted command; not astronomical time |
| version | CORE | signed SQLite integer | 0..2^63-1, +1 per accepted transfer |
| stock | CORE synthetic ledger | integer grams of synthetic water | nonnegative, total 100000 g, exact zero tolerance |
| event / receipt / outbox | CORE | canonical JSON and SHA256, per actor+key | one per accepted intent, same transaction |

Initial A=70000 g, B=30000 g; trusted actor alice owns A, bob owns B. Intent has fixed world/branch/frame/schema, kind=water, unit=g, owner=CORE, source/destination, amount, expected_version, tick, key. Actor is passed separately from trusted local caller, not authentication. No GUI or remote security claim. Reject unknown field, schema, unit, owner, world, frame, unauthorized debit, bool/float, nonpositive amount, insufficient stock, stale version, non-forward clock. Repeated committed actor+key+same payload returns original receipt; different payload rejects. Rejections create no ledger/outbox/state change; rejected attempts are not durable receipts in this slice. SQLite atomic transaction persists state, journal, idempotency and outbox together; crash fixture exits process before or after commit. Reopen verifies snapshot against genesis replay and outbox parity; no custom checkpoint, delivery, leases, auth, multiwriter, scheduling, frame transforms or deep-time validation. Outbox is stored but not delivered. SQLite is trusted storage, not tamper-proof. Direct file access is outside trust boundary.

Acceptance: exact 100000g total, no negative, exact version/tick and receipt equality; process exit 71 before commit leaves genesis and zero events; exit 72 after commit leaves exactly one accepted event and same receipt upon retry. Fixed test command `python -m unittest discover -s tests -v`. Test cases are partial evidence for E009/010/041/046/047/061/088/290/291, not full family PASS. E283/284/295 remain NOT_RUN. M0e benchmarking not included.
