"""Read-only prescribed whole-rotation forcing and uncoupled thermal bands."""
import math
from functools import lru_cache
from src.solar_thermal_candidate import DAY, daily_mean, thermal_step, real


def band_means(bands, subdivisions, delta, flux):
    if type(bands) is not int or not 1 <= bands <= 2048 or type(subdivisions) is not int or not 1 <= subdivisions <= 256:
        raise ValueError('grid')
    delta = real(delta, -90, 90, 'declination')
    flux = real(flux, 0, 2000, 'flux')
    return tuple(math.fsum(daily_mean(math.degrees(math.asin(-1+2*(i+(j+.5)/subdivisions)/bands)), delta, flux)
                           for j in range(subdivisions))/subdivisions for i in range(bands))


def trajectory(windows, temperatures, capacities, subdivisions=64, cached=False):
    """Return complete per-window receipts. Albedo may change; C fixed per band.
    Each window is (start_s,end_s,declination,normal_flux,albedo_tuple).
    No inferred forcing between windows or partial-rotation approximation.
    """
    t=tuple(temperatures); c=tuple(capacities); n=len(t)
    if not n or len(c)!=n or not windows or type(cached) is not bool:
        raise ValueError('shape')
    geom=lru_cache(maxsize=4)(band_means) if cached else band_means
    rows=[]; previous=None
    for start,end,delta,flux,albedos in windows:
        if (type(start) is not int or type(end) is not int or start<0 or start%DAY or end-start!=DAY
                or (previous is not None and start!=previous) or len(albedos)!=n):
            raise ValueError('window')
        delta=real(delta,-90,90,'declination'); flux=real(flux,0,2000,'flux')
        a=tuple(real(v,0,1,'albedo') for v in albedos)
        q=geom(n,subdivisions,delta,flux)
        cells=[thermal_step(v,q[i]*(1-a[i]),c[i],DAY) for i,v in enumerate(t)]
        t=tuple(r['end_k'] for r in cells)
        rows.append({'start_s':start,'end_s':end,'declination_deg':delta,'normal_flux_w_m2':flux,
                     'area_weight':1/n,'albedo':a,'toa_w_m2':q,'cells':cells})
        previous=end
    return rows, geom.cache_info()._asdict() if cached else None
