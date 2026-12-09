"""Bounded normalized DEM intake, not a GeoTIFF decoder or trusted source registry."""
from dataclasses import dataclass
from datetime import date
from fractions import Fraction
from hashlib import sha256
from src.frame_mapping import EarthLocal


def integer(v, lo, hi):
    if type(v) is not int or not lo <= v <= hi:
        raise ValueError('integer domain')


def digest(v):
    if type(v) is not str or len(v) != 64 or any(c not in '0123456789abcdef' for c in v):
        raise ValueError('SHA256 format')


@dataclass(frozen=True)
class Manifest:
    dataset: str
    version: str
    url: str
    license: str
    acquired: str
    processing: str
    uncertainty: str
    original_sha256: str
    normalized_sha256: str
    datum: str
    west_arcsec: int
    north_arcsec: int
    dx_arcsec: int
    dy_arcsec: int
    rows: int
    cols: int
    nodata: int
    synthetic: bool
    def __post_init__(self):
        for v in (self.dataset,self.version,self.url,self.license,self.processing,self.uncertainty):
            if type(v) is not str or not v.strip() or len(v)>1024:
                raise ValueError('metadata')
        if not self.url.startswith('https://') or date.fromisoformat(self.acquired).isoformat()!=self.acquired:
            raise ValueError('source/date')
        digest(self.original_sha256); digest(self.normalized_sha256)
        if self.datum not in ('EGM2008','WGS84_ELLIPSOID') or type(self.synthetic) is not bool:
            raise ValueError('datum/source kind')
        integer(self.rows,1,64); integer(self.cols,1,64)
        integer(self.dx_arcsec,1,3600); integer(self.dy_arcsec,1,3600)
        integer(self.west_arcsec,-648000,648000); integer(self.north_arcsec,-324000,324000)
        if self.west_arcsec+self.cols*self.dx_arcsec>648000 or self.north_arcsec-self.rows*self.dy_arcsec < -324000:
            raise ValueError('grid bounds')
        integer(self.nodata,-2147483648,2147483647)
        if -12000000<=self.nodata<=100000000:
            raise ValueError('ambiguous NoData')

    def center(self,r,c):
        integer(r,0,self.rows-1); integer(c,0,self.cols-1)
        return (Fraction(2*self.north_arcsec-(2*r+1)*self.dy_arcsec,7200),
                Fraction(2*self.west_arcsec+(2*c+1)*self.dx_arcsec,7200))


@dataclass(frozen=True)
class Tile:
    manifest: Manifest
    values: tuple
    def summary(self):
        valid=[v for row in self.values for v in row if v is not None]
        return dict(valid=len(valid), missing=self.manifest.rows*self.manifest.cols-len(valid),
                    min_mm=min(valid,default=None), max_mm=max(valid,default=None),
                    mean_mm=str(Fraction(sum(valid),len(valid))) if valid else None)

    def ecef(self,r,c,stamp):
        lat,lon=self.manifest.center(r,c)
        h=self.values[r][c]
        if h is None or self.manifest.datum!='WGS84_ELLIPSOID':
            raise ValueError('missing height or explicit geoid conversion required')
        return EarthLocal(stamp,float(lat),float(lon),h/1000).origin


def intake(m, raw):
    if type(m) is not Manifest or type(raw) is not bytes or len(raw)>131072:
        raise ValueError('bounded input')
    if sha256(raw).hexdigest()!=m.normalized_sha256:
        raise ValueError('normalized hash mismatch')
    lines=raw.decode('ascii').splitlines()
    if len(lines)!=m.rows:
        raise ValueError('row count')
    out=[]
    for line in lines:
        fields=line.split(',')
        if len(fields)!=m.cols:
            raise ValueError('column count')
        row=[]
        for f in fields:
            v=int(f)
            if str(v)!=f:
                raise ValueError('canonical integer millimeters')
            if v==m.nodata:
                row.append(None)
            else:
                integer(v,-12000000,100000000); row.append(v)
        out.append(tuple(row))
    return Tile(m,tuple(out))
