# Literature-first research roadmap R01–R22 (2026-12-14)
User authorizes selective adoption and evidence-based numerical patches where existing methods are inadequate. Parent 1d40dad4d20b0dc77cd6c618865e1193306f7508. Research branches only; no formal gates changed. Keep original M1/Astra line intact. Before each item search papers, maintained software, validation and failures; audit existing source/tests/docs; reuse rather than duplicate; freeze protocol before compute; compare baseline and candidate with common inputs, conserved quantities, error/cost and held-out references; reject or defer unsuccessful approaches. No calibrated patch based solely on desired M1 export, no fictitious stocks, report scope and uncertainty. Numerical patches must identify source, conserved transfers, applicability, limiters, feedback, independent validation and refinement behavior. Physical closures may not vanish with refinement if representing unresolved physics; distinguish them from discretization correction.
## Queue (proposed, not blanket adoption)
R01: matched space/time interface register, AMReX reflux https://amrex-codes.github.io/amrex/docs_html/AmrCore.html ; exact coverage and ownership, integrated masses, reject holes/duplicates, then real mixed meshes. Existing E018 M267 fixed wet mixed subcycle partial; reuse, not duplicate.
R02: bounded flux correction ACSCS/Zalesak https://doi.org/10.1016/0021-9991(79)90051-2 ; v0 local passive tests PASS; integrate R01, coupled bed/suspension, water/morphology feedback, sign changes, grain classes, external validation. 
R03: Richardson/GCI https://www.grc.nasa.gov/WWW/wind/valid/tutorial/spatconv.html ; separate temporal/spatial errors (M61 already partial); same support/time, asymptotic applicability, report failure/nonmonotonic; diagnostic only.
R04: adjoint/sensitivity, Thetis https://doi.org/10.1007/s42452-020-2745-9 ; first finite-difference/perturbation checks, wet/dry discontinuities; no gradients assumed at switches.
R05: goal-oriented AMR same Thetis reference; compare equal cost, multiple QoIs and conserved stocks; no target-only optimization.
R06: non-equilibrium sediment relaxation; independently source adaptation length/time, held-out transient evidence; avoid double-counting existing suspension evolution.
R07: GeoClaw f-wave/augmented Riemann comparator https://www.clawpack.org/ ; identical dry/wet/rest cases, stability/accuracy and cost; license/interface audit before reuse.
R08: SWASHES https://www.idpoisson.fr/swashes/ ; inventory existing analytic cases, add missing cases only, record applicability.
R09: Soares-Frazao movable-bed dam-break experimental benchmark; obtain actual measurements, geometry, uncertainty and rights, separate calibration/validation; no claims from abstract alone.
R10: ReproBLAS https://bebop.cs.berkeley.edu/reproblas/ ; reproducible reductions, environment pinning, cross-runtime receipts, cost; not guarantee all arithmetic.
R11: IMEX; profile stiffness first; compare against finer reference, conservation/positivity and cost.
R12: asymptotic-preserving; identify limiting PDE and nondimensional regime; validate limit and transitions.
R13: multifidelity; error budget, domain detection, fallback and conservative transfer; compare accuracy/cost.
R14: Fastscape https://fastscape.org/ ; long-term fluvial landscape only, preserve water/sediment links, not short-term flood replacement.
R15: MORFAC; validate timescale separation and event sequencing; reject for present original1s gate.
R16: Revolve; benchmark checkpoint/storage/recomputation trade-off for adjoint; not a substitute for physical replay.
R17: Parareal deferred pending parallel resources and stable coarse propagator; convergence, causality, ledger, cost.
R18: ESMF conservative remap https://earthsystemmodeling.org/regrid/ ; extensive/intensive distinction, overlap, spherical seams, conservation.
R19: CSDMS BMI https://bmi.csdms.io/ ; units, ownership, time, schema, adapter/conformance, authority unchanged.
R20: CLM subgrid tiling; fractional area closure, flux totals, land transitions; no premature urban/population coupling.
R21: PISM asynchronous coupling https://www.pism.io/ ; multirate coupling convergence, conservative exchange, common clocks.
R22: GPlates https://www.gplates.org/ ; geological reconstructions as external data, frame/uncertainty/provenance, not future prediction.
## Immediate sequence
R01 first (ACSCS-02), R02 coupled refinement next, R03/R08 diagnostics and R09 measured reference in support. R04/R05 after validated baseline and observable definition. Others conditional; reassess after each, stop when no useful evidence. No automatic adoption. Original M1 1s/10%/strict shrink and independent full replay remain. E017/E018 formal unresolved; keep original M34/LATEST/main/runtime/root/CSV untouched. 
