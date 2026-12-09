"""Bounded E281 archive-backed precedence; trusted local immutable snapshot.
No automatic semantic conflict discovery, authority inference or runtime override.
"""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
from types import MappingProxyType
from zipfile import ZipFile, BadZipFile
from src.natural import need
from src.m0 import Rejected
from src.spec_precedence import ARCHIVE, ROOT

AUTHORITY = '78_Integration_Findings_and_Implementation.md'
CURRENT = 'v0.11'
# Embedded archive pins from 62/72 of the pinned original guide.
BASELINES = MappingProxyType({
 'v0.01': ('Dynamic_Earth_Engine_v0.01.zip','26221f49acc6a9a7d6e992156908cc54a55de82a94565fcb86b8e9a463072b43',6),
 'v0.02': ('Dynamic_Earth_Engine_v0.02.zip','8983e1a5fa8730572465399aaf36c6bda40627e140f750a16279c430d2eb0d34',9),
 'v0.10': ('Dynamic_Earth_Engine_v0.10.zip','36cf0fa04cef28662de459760123c5c4693100147fdcd5bf21db774faebcd562',115),
 'r1': ('Dynamic_Earth_Engine_v0.11-draft.zip','054fc4ab98438dde43a8f1c8a8d34707a979c51286203abdacda42e9926cb9a1',5),
 'r2': ('Dynamic_Earth_Engine_v0.11-draft-r2.zip','948cb3e2c9785052c8d13e613e87c63af4198fd57cfffd7dfe1fa7484330d4eb',8),
 'r3': ('Dynamic_Earth_Engine_v0.11-draft-r3.zip','ef51e13f0aca73b2ca4ef7c81a9df27ff77997ea0f58553061e63c02183b94fa',14),
 'r4': ('Dynamic_Earth_Engine_v0.11-draft-r4.zip','3955d336f083784fbab49b11bccfe02bed2a93dc8c42465ac4bc7c16385ec96c',20),
 'r5': ('Dynamic_Earth_Engine_v0.11-draft-r5.zip','9630f06c5c91412248a15a9ffd73af322dcf357299fac23a78291d2b6adaa011',26),
 'r6': ('Dynamic_Earth_Engine_v0.11-draft-r6.zip','4615c1f4a93f6772cc5d817f8ca37479a185a66724da16d08eafb6422fb3c8de',31),
})
# Exact scoped pairs, not a claim that every source contains a contradiction.
PLAY = '73_Current_Gameplay_Integration.md'
RULES = frozenset([
 ('I11-01', 'v0.10', '69_Post_v0.10_Gameplay_Research.md', PLAY, 'reading_entry'),
 *[('I11-01',f'r{i}','README.md',PLAY,'reading_entry') for i in range(1,7)],
 ('I11-02','r6','05_Common_Gameplay_Capabilities.md',PLAY,'classification'),
 ('I11-03','r6','02_Person_and_Multiscale_Participation.md',PLAY,'population'),
 ('I11-04','r6','13_Interface_Time_Delegation_and_Accessibility.md',PLAY,'knowledge_authority'),
 ('I11-05','r6','06_God_Mode_and_World_Intervention.md',PLAY,'intervention'),
 ('I11-06','r6','13_Interface_Time_Delegation_and_Accessibility.md',PLAY,'clock'),
 ('I11-07','v0.10','07_Cloud_Development.md',PLAY,'deployment_boundary'),
 ('I11-07','r6','16_Architecture_Clarification.md',PLAY,'deployment_boundary'),
 ('I11-08','r6','21_Localization_and_One_Click_Packages.md',PLAY,'localization'),
 ('I11-09','r6','04_Reverse_Gameplay_Coverage_Audit.md',AUTHORITY,'coverage_scope'),
 ('I11-10','r6','08_Cross_Era_Evolution_and_Gameplay_Loops.md',AUTHORITY,'ledger_boundary'),
 ('I11-11','r6','19_R5_Integration_Readiness_and_Optimization.md',AUTHORITY,'prototype_scope'),
 ('I11-12','r6','24_Localization_and_Readiness_Validation.csv',AUTHORITY,'validation_scope'),
 ('I11-13','r6','10_R3_Research_Status_and_Optimization.md',AUTHORITY,'optimization_gate'),
 ('I11-14','r6','17_Second_Gameplay_Coverage_Audit.md',AUTHORITY,'registry_scope'),
])

def _hash(data): return sha256(data).hexdigest()

def _canonical(name):
    return (type(name) is str and bool(name) and '\\' not in name and '\x00' not in name
            and not name.startswith('/') and all(p not in ('','.','..') for p in name.split('/'))
            and not PurePosixPath(name).is_absolute())

def _members(raw, prefix, expected=None, manifest_required=True):
    """Read only after outer/archive pins verified; no filesystem extraction."""
    with ZipFile(BytesIO(raw)) as z:
        names=[x.filename for x in z.infolist() if not x.is_dir()]
        need(len(names)==len(set(names)),'duplicate member')
        need(all(n.startswith(prefix) and _canonical(n[len(prefix):]) for n in names),'member path')
        need(expected is None or len(names)==expected,'archive inventory count')
        files={n[len(prefix):]:z.read(n) for n in names}
    if manifest_required:
        need('SHA256SUMS.txt' in files,'manifest missing')
        manifest={}
        for line in files['SHA256SUMS.txt'].decode('utf-8').splitlines():
            h,sep,p=line.partition('  ')
            need(sep and len(h)==64 and all(c in '0123456789abcdef' for c in h) and _canonical(p) and p not in manifest,'manifest record')
            manifest[p]=h
        need(set(manifest)==set(files)-{'SHA256SUMS.txt'},'manifest coverage')
        need(all(_hash(files[p])==h for p,h in manifest.items()),'manifest hash')
    return MappingProxyType(files)

@dataclass(frozen=True)
class Original:
    version: str
    path: str
    archive_sha256: str
    sha256: str
    raw: bytes

@dataclass(frozen=True)
class Snapshot:
    """Trusted local value; use load() to obtain verified content, not caller-built snapshots."""
    _archives: MappingProxyType
    _pins: MappingProxyType
    _rows: MappingProxyType

    def inventory(self):
        return tuple((v,len(self._archives[v]),self._pins[v]) for v in sorted(self._archives))

    def original(self, version, path):
        need(type(version) is str and _canonical(path),'invalid source key')
        need(version in self._archives and path in self._archives[version],'source unavailable')
        raw=self._archives[version][path]
        return Original(version,path,self._pins[version],_hash(raw),raw)

    def resolve(self, finding, version, old, current, topic):
        key=(finding,version,old,current,topic)
        need(all(type(x) is str for x in key),'conflict key type')
        need(key in RULES,'unlisted conflict: stop and register')
        row, disposition=self._rows[finding]
        return {'finding':finding,'topic':topic,'old':self.original(version,old),
                'current':self.original(CURRENT,current),'authority':self.original(CURRENT,AUTHORITY),
                'authority_row':row,'disposition':disposition,
                'scope':'listed clarification only; no general scientific or runtime override'}

def load(path):
    try:
        raw=Path(path).read_bytes()
        need(_hash(raw)==ARCHIVE,'guidance archive mismatch')
        current=_members(raw,ROOT)
        archives={CURRENT:current}; pins={CURRENT:ARCHIVE}
        for version,(name,pin,count) in BASELINES.items():
            nested=current['historical_baselines/'+name]
            need(_hash(nested)==pin,'historical archive mismatch')
            prefix='Dynamic_Earth_Engine_'+version+'/' if version.startswith('v') else ''
            archives[version]=_members(nested,prefix,count,version not in ('v0.01','v0.02'))
            pins[version]=pin
        rows={}
        for line in current[AUTHORITY].decode('utf-8').splitlines():
            if line.startswith('| I11-'):
                cols=[s.strip() for s in line.strip('|').split('|')]
                finding=cols[0].split()[0]
                need(len(cols)==4 and finding not in rows,'authority row identity')
                rows[finding]=(line,cols[2])
        need(set(rows)=={f'I11-{i:02}' for i in range(1,15)},'authority inventory')
        need(all(old in archives[v] and new in current for _,v,old,new,_ in RULES),'rule source unavailable')
        return Snapshot(MappingProxyType(archives),MappingProxyType(pins),MappingProxyType(rows))
    except (OSError, BadZipFile, KeyError, UnicodeError, ValueError, TypeError) as exc:
        raise Rejected('historical guidance unavailable or malformed') from exc
