# M194 mixed-bed spatial inconsistency at startup
M193 f6758764096b51f8cfc5a691d404d1fd62d81eb9. Recovered M34 and M193 with 1178 + 2004 verified entries and M193 public manifest. No M128/M184 solver or threshold changes. Initial diagnostic integer centroid mistake and independent correction recorded in protocol and initial.log. Exact SI Fraction oracle, scaled integer and scoped identical-edge cache agree. Three matching outputs after correction, 23 selected tests including 5 new.

For two slopes and three resolutions on each of three meshes, the first-step momentum divided by dt matches the independent edge formula to 2.616e-15 across 10080 core checks. The two binary timesteps agree exactly. All 36 one-step ledgers have zero recorded global residual, max CFL .10568, minimum depth .199948 m, no core wall neighbors. This isolates the initial spatial operator under the fully wet fixed-bed conditions. It does not establish convergence of a time trajectory.

| Mesh | Leading linear error, axial / oblique | Native first-step error at n=32, axial / oblique |
|---|---:|---:|
| Square | 0 / 0 | 1.250% / 1.147% |
| All triangles | 33.333% / 33.333% | 33.194% / 33.212% |
| Checker mixed | 50.000% / 53.697% | 50.000% / 53.516% |

The leading linear spatial moment is invariant across n=8,16,32 for these tilings. Half the centroid difference does not normally reach the edge midpoint on mixed shapes. Using the actual edge midpoint in the linear moment matches the exact affine gradient. That control alone cannot replace a shared flux or prove lake-at-rest balance. Preserve M184's separate finite-time 28.708% / 32.683% mixed failures against 25%. A future reconstruction needs equilibrium, flux and nonnegative depth controls before time evolution.

The first integer implementation won time but failed the peak test (168848 vs 156224 bytes). The second reuses identical immutable stencils within a single fixed H/g diagnostic. Ratio .01139 vs original Fraction, 5/5 faster, 16344 vs 156288 traced bytes on 160 repeating cells. Only this repeated diagnostic is eligible. No solver speedup. Next M195.
