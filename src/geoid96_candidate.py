"""Isolated pinned EGM96 GTX interpolation; no terrain/runtime admission."""
from hashlib import sha256
from math import floor, isfinite
from struct import unpack_from

PIN = 'c02a6eb70a7a78efebe5adf3ade626eb75390e170bb8b3f36136a2c28f5326a0'
EGM, ELL = 'EGM96', 'WGS84_ELLIPSOID'

class Geoid96:
    __slots__ = ('_raw',)
    def __init__(self, raw: bytes, expected_sha256: str):
        if type(raw) is not bytes or len(raw) != 4153000 or expected_sha256 != PIN or sha256(raw).hexdigest() != PIN:
            raise ValueError('unrecognized EGM96 grid')
        if unpack_from('>4d2i', raw) != (-90., -180., .25, .25, 721, 1440):
            raise ValueError('grid geometry')
        self._raw = raw

    @staticmethod
    def _coordinate(lat, lon):
        if type(lat) not in (int, float) or type(lon) not in (int, float) or not -90 <= lat <= 90 or not -180 <= lon <= 180:
            raise ValueError('coordinate domain')
        return float(lat), -180. if lon == 180 else float(lon)

    def _node(self, row, col):
        return unpack_from('>f', self._raw, 40+4*(row*1440+col))[0]

    def undulation(self, lat, lon):
        lat, lon = self._coordinate(lat, lon)
        y, x = (lat+90)*4, (lon+180)*4
        i, j = min(floor(y),719), floor(x)%1440
        a, b = y-i, x-floor(x)
        k=(j+1)%1440
        p=self._node(i,j)*(1-b)+self._node(i,k)*b
        q=self._node(i+1,j)*(1-b)+self._node(i+1,k)*b
        return p*(1-a)+q*a

    @staticmethod
    def _sign(source, target):
        if (source,target)==(EGM,ELL): return 1
        if (source,target)==(ELL,EGM): return -1
        raise ValueError('explicit compatible datum required')

    @staticmethod
    def _height(h):
        if h is not None and (type(h) not in (int,float) or not -12000<=h<=100000):
            raise ValueError('height domain')

    def convert(self, lat, lon, h, source, target):
        sign=self._sign(source,target)
        self._height(h)
        n=self.undulation(lat,lon)
        return None if h is None else h+sign*n

    def batch(self, observations, source, target, *, reuse=False):
        sign=self._sign(source,target)
        if not reuse:
            return [self.convert(lat,lon,h,source,target) for lat,lon,h in observations]
        cache={}; out=[]
        for lat,lon,h in observations:
            self._height(h)
            key=self._coordinate(lat,lon)
            if key not in cache:
                n=self.undulation(*key)
                if len(cache)<256: cache[key]=n
            else: n=cache[key]
            out.append(None if h is None else h+sign*n)
        return out
