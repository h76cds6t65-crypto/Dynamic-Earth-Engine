"""I32: isolated canonical positive-packet candidate; I30 remains immutable."""
import hashlib, shutil, sys
from pathlib import Path

def blob(p):
    raw=p.read_bytes();return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def patch(p,old,new):
    s=p.read_text();assert s.count(old)==1,(p,old);p.write_text(s.replace(old,new))
def prepare(base,dst):
    assert not dst.exists();shutil.copytree(base,dst,ignore=shutil.ignore_patterns('__pycache__'))
    c=dst/'src/m1_authority_coast.py';d=dst/'src/m1_coast_durable.py';t=dst/'tools/m1_coast_transport.py'
    assert blob(c)=='370690b0c91c1fb9d2677a543029ad53d1a7519a'
    assert blob(d)=='ffa034d2a5ffa8bffe5e4f6b69e0107cfb932d08'
    # Validate before discarding exactly zero entries; retain order and class of every positive entry.
    patch(c,'def geom(c,area):','''def positive_packets(packets):
    out=[]
    for p,m in packets:
        need(type(p) is int and 0<=p<3,'packet');b.integer(m)
        if m:out.append([p,m])
    return out


def geom(c,area):''')
    patch(c,"for p,m in c['active']+c['substrate']:need(type(p) is int and 0<=p<3,'packet');b.integer(m)","for p,m in c['active']+c['substrate']:need(type(p) is int and 0<=p<3,'packet');b.integer(m);need(m>0,'noncanonical zero packet')")
    patch(c,"for p,m in c['active']],B=[[p,[m/KG]] for p,m in c['substrate']]","for p,m in positive_packets(c['active'])],B=[[p,[m/KG]] for p,m in positive_packets(c['substrate'])]")
    patch(c,'errors=[]; tau=[]','errors=[]; tau=[]; zero_packets_removed=0')
    patch(c,"z=dict(c,water_ng=w,pore_ng=p,susp_ng=susp,active=pp[:split],substrate=pp[split:],q=o['q']);need", "a,sub=positive_packets(pp[:split]),positive_packets(pp[split:]);zero_packets_removed+=len(pp)-len(a)-len(sub)\n        z=dict(c,water_ng=w,pore_ng=p,susp_ng=susp,active=a,substrate=sub,q=o['q']);need")
    patch(c,'donor_rounding=changes,donor_cap=', 'zero_packets_removed=zero_packets_removed,donor_rounding=changes,donor_cap=')
    patch(t,"for p,m in v['active']],B=[[p,[m/c.KG]] for p,m in v['substrate']]","for p,m in c.positive_packets(v['active'])],B=[[p,[m/c.KG]] for p,m in c.positive_packets(v['substrate'])]")
    patch(d,"'370690b0c91c1fb9d2677a543029ad53d1a7519a'",repr(blob(c)))
    patch(d,'def check_sources():',f"PINS[str(Path(c.__file__).resolve().parents[1]/'tools/m1_coast_transport.py')]={blob(t)!r}\n\ndef check_sources():")
    patch(d,'m1-coast-durable-i30-exactcap-f','m1-coast-durable-i32-positive-f')
    print({k:blob(p) for k,p in [('coast',c),('durable',d),('transport',t)]})
if __name__=='__main__':prepare(*map(Path,sys.argv[1:]))
