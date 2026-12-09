# M0R-04 bounded field/writer audit (candidate)
2026-12-09 Asia/Taipei; schema19 only. These are code-inspection findings, not a complete registry or capability security. Owners below are candidate semantic assignments, not new formal decisions.

| Field/path | Storage | Unit | Candidate owner / actual write path | Remaining risk |
|---|---|---|---|---|
| natural.water_ng/*, irrigation_out_ng | persisted | ng | HYD; road_natural and hyd_irrigation | solver/coordinator still share mutable state |
| natural.suspended_ng/* | persisted | ng | HYD; road_natural.fixed_step | GEO/HYD transport boundary not independently enforced |
| natural.bed_solid_ng/*, elevation_mm/* | persisted | ng, mm | GEO; road_natural.fixed_step | coupled solver writes directly; elevation derived but persisted |
| natural.sea | persisted derived mask | cell IDs | MAP; spatial.reconcile | HYD/GEO/CLM composite update, registry calls it sea_mask |
| natural.sea_level_mm | persisted | mm | CLM; road_natural.change / spatial.reconcile | imposed boundary, not calibrated |
| civil.villages/*/grain_g | persisted | g | CIV; road_villages.cycle and new civ_grain.adjust | caller trusted; reservations remain trade checks |
| trade.contracts/* | persisted | mixed | trade; road_logistics.action/settle_due | status transition and terms share one dictionary |
| trade.tokens/* | persisted | token | trade; road_logistics.settle_due | explicit owner envelope absent |
| cargo, reserved grain/tokens, net grain | derived only | g/token | road_logistics.totals | must not create second persistent reservoir |
| civil.villages/*/population, dependents, health, demography | persisted | persons, ordinal level, person-cycles | CIV; demography.action and road_villages.cycle | distinct cohort authority, owner isolation incomplete |
| land.parcels/*, land.projects/* | persisted | mixed | MAP/CIV candidate; road_land.action/progress | construction ownership unresolved; no new decision |
| land.summary, paved, world_projection | derived only | g, slots, mm2, cells | road_land/world_projection | no independent stock or physical write |
| stock, boundary, pending | persisted | abstract g, event metadata | existing coupling/owner_contract and coordinator | separate from physical water/grain; full mandatory adapter absent |
| delegations, generation, tick, version | persisted | plans, integer, ns | coordinator/delegation | ordering and partition equivalence pending |

Candidate conflict order (existing behavior, not a new policy): natural step -> logistics settlement -> civil deadline (including construction and harvest) -> explicit proposals -> due scheduled transfers -> delegated action. A held cargo does not credit CIV, and a successful delivery credits CIV before the same-cycle food calculation. Retain this order pending E281 adjudication. Do not conflate named labor with elapsed work or derived cargo with persisted grain. Next: inspect owner boundaries for MAP construction progress and population changes; then partition/precedence and deep-time/frame requirements. No E/PLAY status changes.
