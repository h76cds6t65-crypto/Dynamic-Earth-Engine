# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Isolated desktop study. Only synthetic fixtures enter this observer projection.

Run from games/shanhe-v1 with python3 -m src.river_trial [--check].
No command, save migration, private map, I73 clock conversion or online player.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from src import valley_candidate as V

OUT = Path(__file__).resolve().parents[1]/'page'/'villages-data.js'
VERSION = 'shanhe.two-villages/1'
GATES = (40, 30)
# Distance from the bank, width across floodplain, length along the river (m).
PLOTS = {'A': (30, 40, 100), 'B': (10, 40, 110)}
# Ten successive days in one shared reach. Floodplain reach (m), not water depth.
CREST = {16: (0, 0, 0, 0, 5, 10, 15, 20, 25, 30),
         17: (30, 35, 40, 45, 50, 55, 60, 65, 70, 70),
         18: (70, 70, 65, 65, 60, 60, 55, 55, 50, 50),
         19: (50, 45, 40, 35, 30, 25, 20, 15, 10, 5)}
DRY = (0,)*10


def exposure(plot, days):
    edge,width,length = plot
    V.need(len(days)==10 and all(type(x) is int and x>=0 for x in days), 'DAYS')
    V.need(all(type(x) is int for x in plot) and edge>=0 and min(width,length)>0,'PLOT')
    wet = [min(width,max(0,x-edge))*length for x in days]
    return dict(peak=max(wet),area_days=sum(wet),wet_days=sum(x>0 for x in wet))


def grain(s, account):
    return s['acc'][account]['grain']


def settle(s, flow, days, gate):
    """Transactional slice of fields + eat. No second call to V.flood or V.step."""
    V.need(type(flow) is int and flow>=0 and type(gate) is int and gate in GATES,'INPUT')
    x = deepcopy(s)
    t = x['t']
    V.need(t<V.END and 'me' not in x['people'] and 'mate' not in x['people'],'FIXTURE')
    x['flow'] = flow
    x['gateA'] = gate if t<12 else GATES[0]
    before = {a:grain(x,a) for a in ('A','B','shen')}
    summary = dict(turn=t+1,flow=flow,reach=max(days))
    V.fields(x)
    V.need(sum(x['vill'][k]['take'] for k in PLOTS)<=flow,'WATER')
    for v,plot in PLOTS.items():
        effect = exposure(plot,days)
        # Uniform harvest over the plot. Only new grain can be impaired.
        for a in ((v,'shen') if v=='A' else (v,)):
            gross = grain(x,a)-before[a]
            V.need(gross>=0,'HARVEST')
            damaged = gross*effect['area_days']//(plot[1]*plot[2]*10)
            V.need(V.move(x,a,'#flood_loss','grain',damaged)==damaged,'LOSS')
            V.need(grain(x,a)==before[a]+gross-damaged,'OLD_STOCK')
            summary[a] = dict(gross=gross,loss=damaged,net=gross-damaged)
        x['vill'][v]['hist'][-1] = summary[v]['net']
        summary[v].update(effect,take=x['vill'][v]['take'])
    need = V.L.shen_n(x)
    home = grain(x,'shen')
    V.eat(x)
    for v in PLOTS:
        summary[v].update(store=grain(x,v),short=x['vill'][v]['short'])
    summary['shen'].update(store=grain(x,'shen'),ate=home-grain(x,'shen'),need=need)
    V.need(summary['shen']['ate']==min(need,home),'HOUSEHOLD')
    x['t'] += 1
    x['v'] += 1
    V.check(x)
    return x,summary


class Trial:
    """Save only a replay receipt. Require the expected scenario on restore."""
    def __init__(self, flood, gate):
        V.need(type(flood) is bool and type(gate) is int and gate in GATES,'SCENARIO')
        self.flood,self.gate = flood,gate
        self.state = V.genesis('river-valley-1','observer')
        self.world = V.digest([VERSION,V.digest(self.state),V.W['flow'],PLOTS,
                               CREST if flood else {},gate])
        self.rows = []

    def event(self, turn):
        V.need(type(turn) is int and 1<=turn<=V.END,'TURN')
        days = CREST.get(turn-1,DRY) if self.flood else DRY
        return dict(world=self.world,turn=turn,flow=V.W['flow'][turn-1],days=list(days))

    def send(self, event):
        turn = event['turn']
        V.need(V.canonical(event)==V.canonical(self.event(turn)),'FOREIGN_OR_CHANGED')
        if turn<=len(self.rows):
            return deepcopy(self.rows[turn-1])
        V.need(turn==len(self.rows)+1==self.state['t']+1,'ORDER')
        x,row = settle(self.state,event['flow'],event['days'],self.gate)
        self.rows.append(row)
        self.state = x
        return deepcopy(row)

    def save(self):
        return dict(schema=VERSION,world=self.world,turn=len(self.rows),
                    digest=V.digest([self.state,self.rows]))

    @classmethod
    def restore(cls, flood, gate, receipt):
        trial = cls(flood,gate)
        n = receipt['turn']
        V.need(type(n) is int and 0<=n<=V.END and receipt['world']==trial.world,'HISTORY')
        for i in range(1,n+1):
            trial.send(trial.event(i))
        V.need(V.canonical(trial.save())==V.canonical(receipt),'REPLAY')
        return trial


def projections():
    runs = {}
    for flood in (False,True):
        for gate in GATES:
            trial = Trial(flood,gate)
            for i in range(1,V.END+1):
                trial.send(trial.event(i))
            runs[f'{int(flood)}-{gate}'] = trial.rows
    return dict(schema=VERSION,plots=PLOTS,runs=runs)


def render():
    # Public, operator-only comparisons. Field order is given in the same file.
    data = projections()
    first = data['runs']['0-40'][0]
    keys = [(v,k) for v in ('A','B','shen') for k in first[v]]
    data['columns'] = ['turn','flow','reach']+[v+'_'+k for v,k in keys]
    for key,rows in data['runs'].items():
        data['runs'][key] = [[x['turn'],x['flow'],x['reach']]+[x[v][k] for v,k in keys] for x in rows]
    return ('// Generated by src.river_trial. Synthetic observer data only.\n'
            'const villagesData = '+json.dumps(data,separators=(',',':'))+';\n')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    raw = render().encode()
    if args.check:
        V.need(OUT.read_bytes()==raw,'STALE_DESKTOP_DATA')
    else:
        OUT.write_bytes(raw)
