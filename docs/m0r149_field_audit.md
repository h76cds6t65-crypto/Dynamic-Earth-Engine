# Actual interface audit — unbound, not an executable world registry
All rows lack an independently established common physical world/frame/support/clock. Proposed ownership follows original 67; no runtime registration. Source hashes in summary. No actual candidate fields are silently aliased.
|Source|Field|Kind and unit|Required adapter or blocker|
|---|---|---|---|
|M139 radiation_candidate.py|solve surface/down/up|interval total J/m2|normal beam support and interval missing; distinguish surface and atmospheric absorption|
|M110 solar_thermal_candidate.py|absorbed_w_m2|rate W/m2|explicit same area and duration; not another stored energy|
|M110|stored_change_j_m2|interval change J/m2|not absolute thermal stock; capacity and reference required|
|M112 moisture_condensation_candidate.py|vapor_after_ng/cloud_after_ng|phase stocks ng|actual air parcel identity, effective capacity and pressure|
|M112|latent_release_j|event energy J|not a second stock; same condensation event only once|
|M113 regional_moisture_candidate.py|parcels/land|phase stocks ng and sensible J|explicit T0 reference and matched parcel/land support|
|M115 water_cycle_candidate.py|stocks soil|stock ng|whole model soil water, not M118 cumulative event mass|
|M115|energy.supplied_nj|interval budget nJ|external input, not atmospheric stock|
|M118 infiltration_candidate.py|stocks soil|cumulative infiltration diagnostic ng|event-specific incremental pore capacity, cannot alias M115 soil|
|M117 aquifer_candidate.py|stocks A/B|effective saturated stocks ng|datum/storage and support, not total groundwater by label|
|M130 ocean_layers_candidate.py|stocks river/upper/lower heat_nj|ideal heat tracer stock nJ|reference not established for M113 sensible energy; no automatic merge|
|M140 ocean_dissolved_candidate.py|dic_pmol_c / alkalinity_peq|distinct stocks pmol C / peq|not species mass or interchangeable units|
|M142 soil_nutrient_candidate.py|elements N/P plant|element stocks pmol atoms|not independent duplicate biomass ledger|
|M126 ecology_resource_candidate.py|live_packets / totals|packet stock / derived ng totals|fixed composition lacks explicit P, totals not extra inventory|
|M143 element_cycle_candidate.py|after_pmol_atom|element projection|not complete molecular mass/energy; no duplicate stores|
