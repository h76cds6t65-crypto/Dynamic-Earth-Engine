"""Read-only alignment of pinned M30/M103/M104 observation products."""
from fractions import Fraction
from src.m0 import digest
from src.transect_observation import Window, rebin, peak_water, observe, vertical_faces
from src.wet_footprint import THRESHOLDS

SOURCE = '62eba41e3472ff398ba85a327c039f04c5c7034fd9b34f0614d1e6f7c35682c0'

def require(condition, message):
    if not condition:
        raise ValueError(message)

def rational(value):
    return [value.numerator, value.denominator]

def as_window(row):
    return Window(row['start_ns'],row['end_ns'],tuple(row['water_ng']),tuple(row['sediment_ng']))

def describe(w,density):
    return dict(start_ns=w.start_ns,end_ns=w.end_ns,water_ng=list(w.water_ng),sediment_ng=list(w.sediment_ng),
                signed_water_kg_s=rational(w.mean_water_kg_s), signed_discharge_m3_s=rational(w.mean_water_kg_s/density),
                signed_sediment_kg_s=rational(Fraction(w.sediment_ng[0]-w.sediment_ng[1],1000*(w.end_ns-w.start_ns))))

def integrate(source, transect, wet, *, indexed=False):
    require(transect['source_sha256']==wet['source_sha256']==SOURCE,'source mismatch')
    base=source['base']; config=base['natural']['config']; area=config['area_mm2']; density=config['water_density_kg_m3']
    ids=set(base['natural']['water_ng']); land=ids-set(base['natural']['sea']); states=[base]+[e['snapshot'] for e in source['raw']]
    require(transect['water_density_kg_m3']==density and transect['positive']=='column 6 to column 5 (zero-based)' and transect['gross_order']==['positive','reverse'],'transect contract')
    require(wet['thresholds_mm']==list(THRESHOLDS) and wet['zero']=='strict positive; others inclusive' and wet['baseline_land_area_mm2']==len(land)*area and wet['baseline_sea_area_mm2']==(len(ids)-len(land))*area and wet['grid_area_mm2']==len(ids)*area,'footprint contract')
    records=wet['records']; require(len(records)==len(states) and [r['version'] for r in records]==[s['version'] for s in states],'snapshot order or coverage')
    native=[as_window(r) for r in transect['native']['samples']]; quarter=[as_window(r) for r in transect['quarter_second']['samples']]; seconds=[as_window(r) for r in transect['one_second']['samples']]
    total=as_window(transect['total']); require(rebin(native,[total.start_ns,total.end_ns])==[total],'native totals')
    for name,ws in [('native',native),('quarter_second',quarter),('one_second',seconds)]:
        require(rebin(native,[ws[0].start_ns]+[w.end_ns for w in ws])==ws and rebin(ws,[total.start_ns,total.end_ns])==[total],'series aggregation')
        peak,ties=peak_water(ws); report=transect[name]
        require(report['peak_interval_mean_water_kg_s']==rational(peak) and report['peak_interval_mean_discharge_m3_s']==rational(peak/density) and report['peak_windows_ns']==[list(t) for t in ties],'peak mismatch')
    require(transect['net_water_ng']==total.water_ng[0]-total.water_ng[1] and transect['net_sediment_ng']==total.sediment_ng[0]-total.sediment_ng[1],'net mismatch')
    faces=vertical_faces(config['rows'],config['cols'],5)
    if indexed:
        byversion={r['version']:r for r in records}; bystart={w.start_ns:w for w in native}; bybounds={(w.start_ns,w.end_ns):w for w in quarter}
    def row_for(s):
        r=byversion[s['version']] if indexed else next(r for r in records if r['version']==s['version'])
        require(r['tick_ns']==s['tick'] and r['source_hash']==digest(s),'snapshot binding')
        require(s['natural']['config_hash']==base['natural']['config_hash'],'config changed')
        stocks=s['natural']['water_ng']; sea=set(s['natural']['sea']); require(set(stocks)==ids and all(type(x) is int and x>=0 for x in stocks.values()) and sea<=ids,'state stock or mask')
        require(len(r['thresholds'])==len(THRESHOLDS),'threshold coverage')
        groups=[]; denom=area*density*1000
        for k,g in zip(THRESHOLDS,r['thresholds']):
            cut=max(1,k*denom); active={x for x in ids if stocks[x]>=cut}; initial={x for x in land if base['natural']['water_ng'][x]>=cut}
            expected=dict(baseline_land_wet=active&land, baseline_wet_still=active&initial,newly_wet=(active&land)-initial,current_nonsea_wet=active-sea,current_sea=sea,baseline_land_now_sea=land&sea,wet_sea=active&sea,all_wet=active)
            require(set(g)==set(expected),'footprint categories')
            for label,cells in expected.items():
                v=g[label]; require(len(v['cells'])==len(cells) and set(v['cells'])==cells and v['area_mm2']==len(cells)*area,'footprint cell or area mismatch')
            new=expected['newly_wet']; groups.append(dict(threshold_mm=k,areas_mm2={label:v['area_mm2'] for label,v in g.items()},cells={label:sorted(v['cells']) for label,v in g.items()},newly_wet_current_sea_cells=sorted(new&sea),newly_wet_current_nonsea_cells=sorted(new-sea),newly_wet_current_sea_mm2=len(new&sea)*area,newly_wet_current_nonsea_mm2=len(new-sea)*area))
        return dict(version=s['version'],tick_ns=s['tick'],state_sha256=r['source_hash'],thresholds=groups)
    snapshots=[row_for(s) for s in states]; transitions=[]; all_native=[]; command_windows=[]; events=[]; wet_events=[]; coast_totals=dict(water_in_ng=0,water_out_ng=0,sediment_out_ng=0)
    for before,entry in zip(states,source['raw']):
        after=entry['snapshot']; receipt=entry['receipt']; cmd=entry['command']; start,end=before['tick'],after['tick']
        require(after['version']==before['version']+1 and cmd['expected_version']==before['version'] and receipt['version']==after['version'] and receipt['tick']==end and receipt['state_hash']==digest(after),'receipt/version mismatch')
        t=dict(before_version=before['version'],after_version=after['version'],start_ns=start,end_ns=end,receipt_sha256=digest(receipt),command=cmd['op'])
        if cmd['op']=='sea_level':
            require(start==end,'sea event duration'); effect=receipt['effects'][0]
            e=dict(tick_ns=end,level_mm=effect['level_mm'],water_in_ng=effect['sea_in_ng'],water_out_ng=effect['sea_out_ng'],sediment_out_ng=effect['sediment_out_ng'])
            events.append(e); wet_events.append(dict(before_version=before['version'],after_version=after['version'],tick_ns=end,level_mm=after['natural']['sea_level_mm']))
            t.update(interval=None,native=[],external_reconciliation=e)
        else:
            require(cmd['op']=='step' and end>start,'unsupported command')
            expected=[]
            for block in receipt['effects'][0]['accepted']:
                for step in block['substeps']:
                    w=observe(step,faces); expected.append(w)
                    for key,field in [('water_in_ng','sea_in_ng'),('water_out_ng','sea_out_ng'),('sediment_out_ng','sediment_out_ng')]: coast_totals[key]+=step['coast_reconciliation'][field]
            if indexed:
                got=[]; cursor=start
                while cursor<end:
                    require(cursor in bystart,'missing native start'); w=bystart[cursor]; got.append(w); cursor=w.end_ns
                require((start,end) in bybounds,'missing command interval'); q=bybounds[start,end]
            else:
                got=[w for w in native if start<=w.start_ns and w.end_ns<=end]; matches=[w for w in quarter if (w.start_ns,w.end_ns)==(start,end)]; require(len(matches)==1,'missing command interval'); q=matches[0]
            require(got==expected and rebin(got,[start,end])==[q],'accepted support or crossing mismatch')
            all_native.extend(got); command_windows.append(q); t.update(interval=describe(q,density),native=[describe(w,density) for w in got],external_reconciliation=None)
        transitions.append(t)
    require(all_native==native and command_windows==quarter and events==transect['shore_commands'] and wet_events==wet['sea_level_events'] and coast_totals==transect['substep_coast_totals'],'coverage or event reconciliation mismatch')
    # Both parent peak summaries independently checked against actual state cell sets.
    area_peaks=[]
    for i,k in enumerate(THRESHOLDS):
        series=[r['thresholds'][i] for r in records]; vals=[g['newly_wet']['area_mm2'] for g in series]; peak=max(vals); union=set().union(*(set(g['newly_wet']['cells']) for g in series)); ties=[[r['version'],r['tick_ns']] for r,v in zip(records,vals) if v==peak]
        old=wet['summary'][i]['newly_wet']; require(old['peak_area_mm2']==peak and old['peak_versions_ticks']==ties and old['union_area_mm2']==len(union)*area and set(old['union_cells'])==union,'wet summary mismatch')
        nonsea=max(r['thresholds'][i]['newly_wet_current_nonsea_mm2'] for r in snapshots)
        area_peaks.append(dict(threshold_mm=k,peak_sampled_area_mm2=peak,peak_versions_ticks=ties,union_sampled_area_mm2=len(union)*area,peak_newly_wet_current_nonsea_mm2=nonsea))
    return dict(source_sha256=SOURCE,scope='synthetic archived internal transect and sampled cell footprints; NOT a damage or rainfall model',support='interval means and committed state samples are distinct; no instantaneous peak, causality, or unsampled area inferred',baseline_land_area_mm2=len(land)*area,water_density_kg_m3=density,thresholds_mm=list(THRESHOLDS),snapshots=snapshots,transitions=transitions,area_peaks=area_peaks,flow_peak=dict(water_kg_s=transect['native']['peak_interval_mean_water_kg_s'],discharge_m3_s=transect['native']['peak_interval_mean_discharge_m3_s'],windows_ns=transect['native']['peak_windows_ns']),total=describe(total,density),substep_coast_totals=coast_totals)
