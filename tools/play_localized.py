"""Offline bilingual display wrapper. ASCII commands remain canonical. Trusted host only."""
import argparse,json,sys
from pathlib import Path
from src.localization import Display,MAX_BYTES
from src.m0 import Rejected
from src.m0_v19 import World
from src.local_play import LocalHost,deny
from src.scenario_pack import Tutorial,load,MAX_BYTES as PACK_BYTES
from tools.play_local import Console,MAX_LINE,HELP

DEFAULT=Path(__file__).resolve().parents[1]/'locales'/'zh-Hant.json'
def emit(out,data):print(json.dumps(data,ensure_ascii=False,sort_keys=True),file=out,flush=True)
def activate(d,locale,path):
    if locale=='en':d.activate('en');return
    if locale!='zh-Hant':raise Rejected('unknown locale')
    with path.open('rb') as f:d.activate(locale,f.read(MAX_BYTES+1))
def switch(d,line,path,out):
    parts=line.split()
    if not parts or parts[0]!='locale':return False
    try:
        if len(parts)!=2:raise Rejected('unknown locale')
        activate(d,parts[1],path);emit(out,{'message':d.message('ui.locale')})
    except (Rejected,OSError):emit(out,{'message':d.message('ui.locale_invalid')})
    return True

def read(d,source,out,path,limit):
    while True:
        raw=source.readline(limit+1)
        if len(raw)>limit:return None
        if not raw:return ""
        line=raw.strip()
        if not line and limit==MAX_LINE:continue
        if not switch(d,line,path,out):return line

def local(world,source,out,d,path=DEFAULT):
    c=Console(LocalHost(world));emit(out,{'message':d.message('ui.welcome')})
    while True:
        line=read(d,source,out,path,MAX_LINE)
        if line is None:emit(out,d.present(deny()));break
        if not line or line=='quit':break
        r=c.command(line)
        if r==HELP:emit(out,{'message':d.message('ui.help'),'data':r})
        elif r is not None:
            result=d.present(r)
            if line=='map' and type(r) is str:result['map_legend']=d.message('ui.map_legend')
            emit(out,result)

def tutorial(pack,source,out,d,path=DEFAULT):
    meta=pack.data();sid=meta['id'];checksum=pack.checksum
    emit(out,{'message':d.content(sid,checksum,meta['title'])})
    with Tutorial(pack) as t:
        while (s:=t.current()) is not None:
            emit(out,{'message':d.content(sid,checksum,s['text'],t.index+1),'step':d.message('ui.step',step=t.index+1,count=len(meta['steps'])),'hint':d.message('ui.preview_hint' if s['kind']=='action' else 'ui.next_hint'),'data':s})
            line=read(d,source,out,path,64)
            if line=='quit' or not line:return 'EXITED'
            if s['kind']=='action':
                if line!='preview':return 'STOPPED'
                r=t.preview();emit(out,d.present(r))
                if r['status']!='READY' or read(d,source,out,path,64)!='confirm':return 'STOPPED'
                r=t.confirm()
            else:
                if line!='next':return 'STOPPED'
                r=t.next()
            emit(out,d.present(r))
            if r.get('status') in ('UNAVAILABLE','BLOCKED','PARTIAL','GOAL_UNMET'):return 'STOPPED'
        t.world.verify();return 'COMPLETE'

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('local','tutorial'));p.add_argument('path',type=Path);p.add_argument('--locale',choices=('en','zh-Hant'),default='en');p.add_argument('--locale-pack',type=Path,default=DEFAULT);p.add_argument('--profile',choices=('civil','natural'),default='civil');a=p.parse_args();d=Display()
    try:activate(d,a.locale,a.locale_pack)
    except (Rejected,OSError):emit(sys.stdout,{'message':d.message('ui.locale_invalid')});return 2
    if a.mode=='tutorial':
        with a.path.open('rb') as f:pack=load(f.read(PACK_BYTES+1))
        result=tutorial(pack,sys.stdin,sys.stdout,d,a.locale_pack);emit(sys.stdout,d.present({'status':result}));return 0 if result in ('COMPLETE','EXITED') else 1
    w=World(a.path,profile=a.profile)
    try:local(w,sys.stdin,sys.stdout,d,a.locale_pack)
    finally:w.close()
    return 0
if __name__=='__main__':raise SystemExit(main())
