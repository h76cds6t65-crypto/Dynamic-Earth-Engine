# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Offline recovery of Sea snapshots. Pre-authenticate all three restore scripts."""
import argparse
import json
import os
from pathlib import Path
import shutil
import tempfile
import zipfile

from restore_amr import check,unpack,sha,require
from restore_front import recover_world,restore_set


def unwrap(src,archive,out):
    """The transport envelope is a normal single-member ZIP on every device."""
    require(len(archive['parts'])==len(archive['envelopes'])>0,'part count')
    prefix = archive['name'].removesuffix('.zip')
    require(prefix==Path(prefix).name and archive['name']==prefix+'.zip','archive name')
    for n,(part,packet) in enumerate(zip(archive['parts'],archive['envelopes'],strict=True),1):
        key = part['name']
        require(part['order']==n and key==archive['name']+f'.part{n:03}' and
                0<part['size_bytes']<=19_000_000 and packet['name']==prefix+f'_{n:03}.zip'
                and packet['size_bytes']<20_000_000,'volume identity')
        p = src/packet['name']
        check(p,packet)
        with zipfile.ZipFile(p) as z:
            require(z.namelist()==[key] and z.getinfo(key).file_size==part['size_bytes']
                    and z.getinfo(key).compress_type==zipfile.ZIP_STORED,'envelope payload')
            with z.open(key) as feed,(out/key).open('xb') as f:
                shutil.copyfileobj(feed,f,2**20)
        check(out/key,part)


CODES = ('C1','C2','L1','L2','L4','A1')
RESIDUALS = {'water_with_pores_m3','solid_kg','carbon_ng',
             'momentum_x_with_impulses','momentum_y_with_impulses'}


def coverage(doc):
    """Accept only the two registered sets. No truncated run counts as a second."""
    require(doc['format'] in ('i73-sea-full-v1','i73-sea-recovery-v1') and
            set(doc['worlds'])==set(CODES),'transfer format or world set')
    partial = ['A1','L4'] if doc['format']=='i73-sea-recovery-v1' else []
    require(doc.get('incomplete',[])==partial,'incomplete set')
    for code,a in doc['worlds'].items():
        w,r = a['world'],a['proof']
        count = w['windows' if code=='A1' else 'steps']
        require(type(count) is int and w['head'][2]==count*10**6 and
                r['head']==w['head'] and r['integrity']=='PASS','head or clock')
        if code in partial:
            require(0<count<1000 and w['status']=='RECOVERED_PENDING_FULL_REPLAY' and
                    r['one_second'] is False and r['recovered_copy'] is True and
                    r['clock_and_stored_chain']=='PASS' and r['rows']==w['head'][0]+1
                    and r['physics_replay']=='PENDING' and 'full_chain' not in r and
                    r['admission']=='NOT_ADMITTED','checkpoint proof')
        else:
            require(count==1000 and r['one_second'] is True and r['full_chain']=='PASS'
                    and w.get('status')!='RECOVERED_PENDING_FULL_REPLAY','one second required')
    return frozenset(partial)


def world(src,code,archive,dest,*,checkpoint=False):
    w = archive['world']
    front = code.startswith('A')
    identity = {'A':'i73-local-free-front-v1','C':'i73-native-free-basin-v1',
                'L':'i73-local-free-basin-v1'}
    key = 'controller' if front else 'model'
    count = w['windows' if front else 'steps']
    require(code in CODES and
            archive['name']=='I73_Sea_'+code+'.zip' and w[key]==identity[code[0]] and
            w['factor']==int(code[1]) and w['head'][0]==count+w['head'][1] and
            w['head'][2]==count*10**6,'world identity or duration')
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        if archive['parts']:
            unwrap(src,archive,Path(tmp))
            src = Path(tmp)
        else:
            require(not archive['envelopes'],'unexpected envelope')
        recover_world(src,archive,dest,database='front.sqlite' if front else 'basin.sqlite')
    require(sha(dest/'proof/inventory.json')==archive['inventory_sha256'],'inventory')
    audit = json.loads((dest/'proof/inventory.json').read_bytes())
    residuals = audit['exact_residuals']
    require(audit['factor']==w['factor'] and audit[key]==w[key] and
            audit['windows' if front else 'steps']==count and
            residuals==archive['residuals'] and set(residuals)==RESIDUALS and
            all(type(x) is int and x==0 for x in residuals.values()),'stored inventory mismatch')
    if checkpoint:
        report = json.loads((dest/'proof/recovery.json').read_bytes())
        anchor = json.loads((dest/'proof'/f"anchor{w['factor']}.json").read_bytes())
        require(code in ('A1','L4') and 0<count<1000 and report==archive['proof']
                and anchor==report['head']==w['head'] and report['factor']==w['factor']
                and report['physics_replay']=='PENDING' and report['one_second'] is False
                and not (dest/'proof/replay.json').exists(),'checkpoint mismatch')
        return
    report = json.loads((dest/'proof/replay.json').read_bytes())
    require(count==1000 and report['one_second'] is True and report==archive['proof']
            and report['head']==w['head'] and report[key]==w[key] and
            report['factor']==w['factor'] and report['full_chain']==report['integrity']=='PASS',
            'stored replay mismatch')


def check_parts(src,doc):
    """Inspect all files, so one failed download does not hide the next."""
    bad = []
    names = set()
    for a in [doc['runtime'],*doc['worlds'].values()]:
        for record in (a['envelopes'] if a['parts'] else [a]):
            name = record['name']
            require(name==Path(name).name and name not in names and name.endswith('.zip')
                    and 0<record['size_bytes']<20_000_000,'transfer metadata')
            names.add(name)
            p = src/name
            try:
                check(p,record)
            except (ValueError,OSError):
                bad.append(name)
    return sorted(bad)


def run(src,trusted,dest=None,inputs=None):
    manifest = src/'I73_Sea_manifest.json'
    require(sha(manifest)==trusted,'external manifest pin')
    doc = json.loads(manifest.read_bytes())
    partial = coverage(doc)
    for name in ('restore_amr.py','restore_front.py','restore_sea.py'):
        check(Path(__file__).resolve().with_name(name),doc['tools'][name])
    bad = check_parts(src,doc)
    require(not bad,'Missing or changed: '+', '.join(bad))
    if dest is None:
        require(inputs is None,'unexpected inputs')
        print('All transfer ZIP hashes match. Restore and replay NOT_RUN.')
        return
    require(inputs is not None and not os.path.lexists(dest) and dest.parent.is_dir(),
            'fresh destination and input folder required')
    require(shutil.which('zstd') is not None,'install pinned zstd offline')
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp)/'stage'
        restore_set(src,doc['runtime'],stage)
        base = stage/'files'
        base.mkdir()
        for n in ('I33','I62','I65'):
            p = inputs/(n+'.zip')
            a = doc['dependencies'][n]
            check(p,a)
            shutil.copyfile(p,base/p.name)
            unpack(base/p.name,a,stage/'root'/n)
        for code,rec in sorted(doc['worlds'].items()):
            world(src,code,rec,stage/code,checkpoint=code in partial)
            print('Recovered',code,'checkpoint' if code in partial else '1 s',flush=True)
        require(not os.path.lexists(dest),'destination changed')
        os.rename(stage,dest)
    print('Verified bytes, stored evidence and SQLite metadata only. Replay each world separately.')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('parts',type=Path)
    p.add_argument('manifest_sha256')
    p.add_argument('new_destination',type=Path,nargs='?')
    p.add_argument('input_zips',type=Path,nargs='?')
    a = p.parse_args()
    run(a.parts,a.manifest_sha256,a.new_destination,a.input_zips)
