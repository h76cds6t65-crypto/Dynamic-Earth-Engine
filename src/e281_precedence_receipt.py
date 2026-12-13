"""Explicit F01 continuation-entry clarification; preserve original M11 API.
Trusted verified local snapshot only. Byte diffs are evidence, not semantic decisions.
"""
import csv
from dataclasses import dataclass
from difflib import SequenceMatcher
from io import StringIO
from types import MappingProxyType
from src import historical_precedence as h
from src.natural import need

CONT='05_Continuation.md'
POLICY='65_Current_Specification_and_Audit.md'
FINDINGS='65_Integration_Findings.csv'
F01_KEYS=frozenset(('F01',v,CONT,CONT,'reading_entry') for v in ('v0.01','v0.02'))
KEYS=tuple(sorted(h.RULES | F01_KEYS))
OLD_ANCHORS=MappingProxyType({'v0.01':'## 接續提示（可直接貼給下一次對話）','v0.02':'### 最新接續提示'})
NEW_ANCHOR='## v0.11 接續'

@dataclass(frozen=True)
class Receipt:
    key: tuple
    old: h.Original
    current: h.Original
    authority: h.Original
    authority_row: str
    disposition: str
    supporting: tuple
    edits: tuple
    scope: str

def _lines(raw):
    return tuple(raw.splitlines(keepends=True))

def _edits(old,new):
    return tuple(SequenceMatcher(None,_lines(old),_lines(new),autojunk=False).get_opcodes())

def resolve(snapshot,*key):
    need(len(key)==5 and all(type(x) is str for x in key),'conflict key type')
    need(key in KEYS,'unlisted conflict: stop and register')
    if key in F01_KEYS:
        _,v,old,current,_=key
        a=snapshot.original(v,old); b=snapshot.original(h.CURRENT,current)
        authority=snapshot.original(h.CURRENT,POLICY)
        findings=snapshot.original(h.CURRENT,FINDINGS)
        play=snapshot.original(h.CURRENT,h.PLAY)
        rows=[r for r in csv.DictReader(StringIO(findings.raw.decode('utf-8-sig'))) if r['id']=='F01']
        need(len(rows)==1 and rows[0]['acceptance']=='E281','F01 register')
        need(OLD_ANCHORS[v] in a.raw.decode() and NEW_ANCHOR in b.raw.decode(),'continuation anchors')
        row=next((line for line in authority.raw.decode().splitlines() if '65–69 為本次整合候選澄清' in line),'')
        need(bool(row) and '遇到未列明衝突須停止並登記' in row and '原65–68對權威、科學、交易、適用域仍有效' in play.raw.decode(),'priority anchors')
        disposition='For current continuation only, use the explicit v0.11 continuation entry and 73/78, retaining 65–68, professional contracts and permanent charters; earlier continuation remains historical. No scientific priority inferred.'
        supporting=(findings,play)
        scope='F01 reading entry only; engineering correspondence, not a blanket priority rule'
    else:
        r=snapshot.resolve(*key);a=r['old'];b=r['current'];authority=r['authority'];row=r['authority_row'];disposition=r['disposition'];supporting=();scope=r['scope']
    return Receipt(key,a,b,authority,row,disposition,supporting,_edits(a.raw,b.raw),scope)

def compiled(snapshot):
    """Eager, immutable receipt table; all source bytes pinned by verified snapshot."""
    return MappingProxyType({k:resolve(snapshot,*k) for k in KEYS})

def lookup(table,*key):
    need(len(key)==5 and all(type(x) is str for x in key),'conflict key type')
    need(key in KEYS and key in table,'unlisted conflict: stop and register')
    return table[key]
