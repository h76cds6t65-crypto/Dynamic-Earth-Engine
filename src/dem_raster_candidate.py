"""Optional bounded GeoTIFF adapter for trusted offline inputs, not scientific admission."""
from dataclasses import replace
from hashlib import sha256
import math
from src.dem_intake_candidate import Manifest, digest, integer, intake


def arcsec(x):
    a = x*3600
    if not math.isfinite(a) or abs(a-round(a)) > 1e-7:
        raise ValueError('noninteger arcsecond grid')
    return round(a)


def decode(raw, expected, meta, row, col, rows, cols):
    import rasterio
    from rasterio.io import MemoryFile
    from rasterio.windows import Window
    digest(expected)
    if type(raw) is not bytes or not 0 < len(raw) <= 32*1024*1024 or sha256(raw).hexdigest()!=expected:
        raise ValueError('raw size/hash')
    if type(meta) is not Manifest or meta.original_sha256 != expected:
        raise ValueError('manifest original hash')
    integer(row,0,3599); integer(col,0,3599)
    integer(rows,1,64); integer(cols,1,64)
    with MemoryFile(raw) as mem, mem.open() as ds:
        if ds.driver!='GTiff' or ds.count!=1 or not (1<=ds.width<=3600 and 1<=ds.height<=3600):
            raise ValueError('raster shape/driver')
        if row+rows>ds.height or col+cols>ds.width:
            raise ValueError('window bounds')
        tags=ds.tags(); a=ds.transform
        if ds.crs is None or ds.crs.to_epsg()!=4326 or tags.get('AREA_OR_POINT')!='Area' or a.b!=0 or a.d!=0 or a.a<=0 or a.e>=0:
            raise ValueError('CRS/registration/orientation')
        if tags.get('TIFFTAG_IMAGEDESCRIPTION') != 'Topography; '+('EGM2008 height' if meta.datum=='EGM2008' else 'WGS84 ellipsoid height'):
            raise ValueError('vertical datum declaration')
        if ds.units!=('m',) or ds.scales!=(1.0,) or ds.offsets!=(0.0,) or ds.nodata is None or not math.isfinite(ds.nodata) or -12000<=ds.nodata<=100000:
            raise ValueError('units/scale/NoData')
        west,north,dx,dy=arcsec(a.c),arcsec(a.f),arcsec(a.a),arcsec(-a.e)
        if not (1<=dx<=3600 and 1<=dy<=3600 and -648000<=west<west+ds.width*dx<=648000 and -324000<=north-ds.height*dy<north<=324000):
            raise ValueError('source bounds')
        arr=ds.read(1,window=Window(col,row,cols,rows),masked=True)
        if arr.dtype.kind not in 'iuf':
            raise ValueError('elevation dtype')
        plain=arr.data
        out=[]
        for r in range(rows):
            line=[]
            for c in range(cols):
                v=float(plain[r,c]); missing=v==ds.nodata
                if bool(arr.mask[r,c] if getattr(arr.mask,'ndim',0) else arr.mask)!=missing:
                    raise ValueError('unexpected mask')
                if missing:
                    mm=meta.nodata
                else:
                    if not math.isfinite(v) or not -12000<=v<=100000:
                        raise ValueError('elevation domain')
                    mm=round(v*1000)
                line.append(str(mm))
            out.append(','.join(line))
        normalized=('\n'.join(out)+'\n').encode('ascii')
        m=replace(meta,west_arcsec=west+col*dx,north_arcsec=north-row*dy,dx_arcsec=dx,dy_arcsec=dy,rows=rows,cols=cols,normalized_sha256=sha256(normalized).hexdigest())
        return intake(m,normalized),normalized
