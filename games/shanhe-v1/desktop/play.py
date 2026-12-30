"""Offline desktop build and loopback server. Python 3.9+."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import argparse
import hashlib
import json
import re
import struct
import tempfile
import webbrowser
from inputs import bundle, family, HERE, ROOT, safe
from compose import integrate

EDITION = 'DEE_山河與人/'
ROUTES = {
    'asia':'asia/', 'sea':'sea/', 'steppe':'steppe/', 'iran':'iran/',
    'west':'west/?r=weu', 'naf':'naf/?land=naf', 'meso':'asia/lands/meso/', 'ee':'asia/ee/'
}


def subset(files, prefix):
    return {k[len(prefix):]:v for k,v in files.items() if k.startswith(prefix)}


def write(target, items):
    for name, data in items.items():
        path = target / safe(name)
        path.parent.mkdir(exist_ok=True,parents=True)
        with path.open('xb') as f:
            f.write(data)


def models(dest, packs):
    sea = {m['id']:m for m in json.loads(packs[1]['DEE_SEA_GLB/catalog.json'])}
    naf = dict(re.findall(r'\| `(\w+\.glb)` \| ([^|]+) \|', packs[10]['目錄.md'].decode()))
    entries = []
    for area,index,expected in [('sea',1,86),('iran',6,145),('naf',10,173),('ee',13,66)]:
        group = subset(packs[index],EDITION+'regions/ee/assets/glb/') if index==13 else packs[index]
        for path,data in sorted(group.items()):
            if not path.endswith('.glb'):
                continue
            magic,version,length,size,kind = struct.unpack_from('<4sIII4s',data)
            if (magic,version,length,kind) != (b'glTF',2,len(data),b'JSON'):
                raise ValueError(path)
            doc = json.loads(data[20:20+size])
            if not doc.get('meshes') or any('uri' in i for t in ['buffers','images'] for i in doc.get(t,[])):
                raise ValueError('External or empty model: '+path)
            model = Path(path)
            label = model.stem.replace('_',' ')
            detail = ''
            if area == 'sea':
                meta = sea[model.stem]
                label,detail = meta['name'],meta['like']+' · '+meta['when']
            if area == 'naf':
                label = naf.get(model.name,label)
            if area == 'iran':
                detail = model.parent.name
            name = 'models/'+area+'/'+path.split('/',1)[-1]
            write(dest,{name:data})
            entries.append(dict(area=area,file=name,name=label,note=detail,bytes=len(data),
                                sha256=hashlib.sha256(data).hexdigest()))
        if sum(e['area']==area for e in entries)!=expected:
            raise ValueError(area)
    write(dest,{'models.json':json.dumps(entries,ensure_ascii=False).encode()})


def build(dest, raw):
    packs = dict(bundle(raw))
    base = family(packs[5]['DEE_world.patch'])
    common = subset(base,'page/')
    if any(v != packs[8].get(k) for k,v in packs[9].items() if not k.endswith('清單.txt')):
        raise ValueError('Western Europe differs from v1.3')
    layers = {
        'asia':common,
        'west':subset(packs[8],EDITION+'page/'),
        'sea':common | subset(packs[2],'DEE_SEA_patch/page/'),
        'steppe':common | subset(packs[4],'page/'),
        'iran':common | subset(packs[7],'伊朗補丁/files/page/'),
        'naf':common | subset(packs[11],EDITION+'page/'),
        'meso':subset(packs[12],'page/lands/meso/'),
        'ee':subset(packs[13],EDITION+'page/ee/')
    }
    for key,variant in layers.items():
        page = variant.copy()
        prefix = ROUTES[key].split('?')[0]
        integrate(page,common,key,'../'*prefix.count('/'))
        write(dest/prefix,page)
    models(dest,packs)
    write(dest,packs[3])
    write(dest,{'regions.json':json.dumps(ROUTES).encode(),
                'asia/regions.json':json.dumps([{'id':'ee','name':'東歐','path':'ee/'}],ensure_ascii=False).encode()})
    for name in ['river.html','villages.html','villages-data.js']:
        write(dest/'asia',{name:(HERE/'shared'/name).read_bytes()})
    for name in ['index.html','museum.html','atlas.js','gallery.js','desk.css']:
        write(dest,{name:(HERE/'site'/name).read_bytes()})
    write(dest,{'THREE-LICENSE.txt':(HERE/'THREE-LICENSE.txt').read_bytes()})
    for i,pack in list(packs.items())+[(0,base)]:
        notices = {k:v for k,v in pack.items() if k.lower().endswith(('.txt','.md'))
                   and any(s in k.lower() for s in ['license','ofl','credits','readme','讀我','目錄','glyph-sources'])}
        write(dest/'credits'/str(i),notices)
    lines = [hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.relative_to(dest).as_posix()
             for f in sorted(dest.rglob('*')) if f.is_file()]
    write(dest,{'SHA256SUMS.txt': ('\n'.join(lines)+'\n').encode()})
    print('Checked 13 inputs, 8 maps, 470 models.',len(lines),'output files.',flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--raw',type=Path,default=ROOT)
    export = p.add_mutually_exclusive_group()
    export.add_argument('--family-source',type=Path,help='Extract the 509 original files for parity tests')
    export.add_argument('--build',type=Path,help='Export a static game to a new directory')
    p.add_argument('--port',type=int,default=8765)
    p.add_argument('--no-browser',action='store_true')
    args = p.parse_args()
    if args.build or args.family_source:
        target = (args.build or args.family_source).resolve()
        if target.exists():
            p.error('Use a new destination. Existing files are never replaced.')
        target.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as td:
            staging = Path(td)/'game'
            if args.family_source:
                delta = next(bundle(args.raw,{5}))[1]
                write(staging,family(delta['DEE_world.patch']))
            else:
                build(staging,args.raw)
            staging.rename(target)
        return
    with tempfile.TemporaryDirectory() as td:
        build(Path(td),args.raw)
        with ThreadingHTTPServer(('127.0.0.1',args.port),partial(SimpleHTTPRequestHandler,directory=td)) as server:
            url = 'http://127.0.0.1:%s/' % server.server_port
            print(url, flush=True)
            if not args.no_browser:
                webbrowser.open(url)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass

if __name__=='__main__':
    main()
