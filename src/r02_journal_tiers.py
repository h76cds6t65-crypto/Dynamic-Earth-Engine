"""Non-authoritative hot/cold mirror. Full source evidence stays untouched."""
import json
import os
from src.m0 import canonical,digest
from src.m0_v2 import connect,tx
from src.r02_archive_codec import encode,decode,MAX_ROWS,MAX_BYTES


def chain(rows):
    prior=None;token=None
    for k,(seq,pin,raw) in enumerate(rows):
        b=json.loads(raw)
        if type(seq) is not int or seq!=k or canonical(b)!=raw or digest(b)!=pin or b['seq']!=k or b['prior']!=prior:
            raise ValueError('row chain')
        if type(b['context']) is not str or not b['context'] or type(b['epoch']) is not int or b['epoch']<0 or any(type(b[v]) is not int for v in ('seq','start','end','steps','dt_ns')):raise ValueError('row identity')
        if k==0:
            if (b['start'],b['end'],b['steps'],b['dt_ns'])!=(0,0,0,0):raise ValueError('genesis clock')
        elif (b['context'],b['epoch'],b['start'])!=(token[0],token[1],token[3]) or any(type(b[v]) is not int or b[v]<=0 for v in ('dt_ns','steps')) or b['end']!=b['start']+b['dt_ns']*b['steps']:
            raise ValueError('row clock/context')
        token=(b['context'],b['epoch'],k,b['end'],pin);prior=pin
    return token


class Mirror:
    def __init__(self,path):
        self.db=connect(path)
        try:
            with tx(self.db):
                tables={v[0] for v in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if tables and tables!={'cold','hot','anchor'}:raise ValueError('not a mirror database')
                self.db.execute('CREATE TABLE IF NOT EXISTS cold(lo INTEGER PRIMARY KEY,hi INTEGER NOT NULL,n INTEGER NOT NULL,pin TEXT NOT NULL,blob BLOB NOT NULL)')
                self.db.execute('CREATE TABLE IF NOT EXISTS hot(seq INTEGER PRIMARY KEY,pin TEXT NOT NULL,body TEXT NOT NULL)')
                self.db.execute('CREATE TABLE IF NOT EXISTS anchor(id INTEGER PRIMARY KEY CHECK(id=1),head TEXT NOT NULL)')
        except BaseException:
            self.db.close();raise

    def close(self):self.db.close()

    def head(self):
        r=self.db.execute('SELECT head FROM anchor WHERE id=1').fetchone()
        return tuple(json.loads(r[0])) if r else None

    def rows(self):
        for r in self.db.execute('SELECT lo,hi,n,pin,blob FROM cold ORDER BY lo'):yield from decode(r)
        yield from self.db.execute('SELECT seq,pin,body FROM hot ORDER BY seq')

    def verify(self,expected,physical):
        self.db.execute('BEGIN')
        try:
            hot=tuple(self.db.execute('SELECT seq,pin,body FROM hot ORDER BY seq'))
            if not 1<=len(hot)<=MAX_ROWS or len(canonical(hot).encode())>MAX_BYTES:raise ValueError('hot bound')
            rows=tuple(self.rows())
            if expected is None or self.head()!=expected or chain(rows)!=expected:raise ValueError('external anchor')
            if physical(rows)!=expected:raise ValueError('physical replay')
            return rows
        finally:self.db.rollback()

    def refresh(self,source,previous,target,physical,*,crash=None):
        """Mirror an externally verified source snapshot, never evolve or commit source."""
        if crash not in (None,'before','after'):raise ValueError('crash control')
        source=tuple(source)
        if target is None or chain(source)!=target or physical(source)!=target:raise ValueError('source verification')
        if previous is not None and target[2]<=previous[2]:raise ValueError('nonadvancing source')
        with tx(self.db):
            if self.head()!=previous:raise ValueError('stale mirror head')
            old=tuple(self.rows())
            if chain(old)!=previous or old!=source[:len(old)]:raise ValueError('mirror prefix mismatch')
            hot=list(self.db.execute('SELECT seq,pin,body FROM hot ORDER BY seq'))
            if len(hot)>MAX_ROWS or len(canonical(hot).encode())>MAX_BYTES:raise ValueError('hot bound')
            def roll():
                self.db.execute('INSERT INTO cold VALUES(?,?,?,?,?)',(hot[0][0],hot[-1][0],*encode(hot)))
                self.db.execute('DELETE FROM hot WHERE seq BETWEEN ? AND ?',(hot[0][0],hot[-1][0]))
                hot.clear()
            for row in source[len(old):]:
                if len(canonical([row]).encode())>MAX_BYTES:raise ValueError('oversize row')
                if hot and (len(hot)==MAX_ROWS or len(canonical(hot+[row]).encode())>MAX_BYTES):roll()
                self.db.execute('INSERT INTO hot VALUES(?,?,?)',row);hot.append(row)
            self.db.execute('INSERT INTO anchor VALUES(1,?) ON CONFLICT(id) DO UPDATE SET head=excluded.head',(canonical(target),))
            if crash=='before':os._exit(81)
        if crash=='after':os._exit(82)
        return target

    def lookup(self,seq):
        r=self.db.execute('SELECT seq,pin,body FROM hot WHERE seq=?',(seq,)).fetchone()
        if r is not None:return r
        r=self.db.execute('SELECT lo,hi,n,pin,blob FROM cold WHERE lo<=? ORDER BY lo DESC LIMIT 1',(seq,)).fetchone()
        if r is None or not r[0]<=seq<=r[1]:raise ValueError('sequence unavailable')
        return decode(r)[seq-r[0]]
