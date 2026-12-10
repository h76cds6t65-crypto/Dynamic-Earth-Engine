"""Bounded read-only real cartography experiment; deterministic derived outputs."""
import argparse, hashlib, json, math, pathlib
import numpy as np
import pyogrio, shapely
from PIL import Image, ImageDraw
from src import globe_land_candidate as g
from mpl_toolkits.basemap import _readlsmask

MASK_SHA='b4905990479daaa9ba10f69b101ebb6ccb9580ab470a7ca836a49acac7727d93'
NE_HASHES={'cpg':'09fc313075748ce8ead962229ed89c919d5a9ff71974ee725a0b48bb87d975a2','dbf':'d2ae1c99adcf8e4586a5b12c639672035fa2f3f469e7255947de00401c3ed7e1','prj':'98aaf3d1c0ecadf1a424a4536de261c3daf4e373697cb86c40c43b989daf52eb','shp':'08e341606e8391e458c3f08deb312de664b56bfae376064c5aa0aee6681a5f55','shx':'8b0be2ad97dd484aee5c2ebc98697d5372e832b8ae58a35a661aeef6b985668d'}
PROBES=[('Sahara',23,15,1),('Amazon interior',-5,-60,1),('Australia interior',-25,134,1),('North American interior',45,-100,1),('Eurasian interior',50,90,1),('Antarctica interior',-85,0,1),('central Pacific',0,-140,0),('South Atlantic',-30,-20,0),('Indian Ocean',-25,80,0),('North Atlantic',45,-40,0)]

def dump(p,x):p.write_text(json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n',encoding='utf-8')

def render(f,step,path):
    # Orthographic inverse projection of actual coarse-cell fractions, not rasterizing OBJ.
    size=460; x,y=np.meshgrid(np.linspace(-1.05,1.05,size),np.linspace(1.05,-1.05,size)); d=x*x+y*y; valid=d<=1; z=np.sqrt(np.maximum(0,1-d));
    colors=np.array([[36,89,130],[113,155,99],[66,137,172]])
    out=Image.new('RGB',(size*3, size+40),(235,241,245)); draw=ImageDraw.Draw(out)
    for i,(label,lat0,lon0) in enumerate([('Atlantic / Africa',15,-15),('Asia / Pacific',20,125),('Americas',10,-95)]):
        p,l=np.deg2rad([lat0,lon0]); lat=np.arcsin(np.clip(y*math.cos(p)+z*math.sin(p),-1,1)); lon=l+np.arctan2(x,z*math.cos(p)-y*math.sin(p));
        rr=np.clip(((np.rad2deg(lat)+90)/step).astype(int),0,180//step-1); cc=np.floor(((np.rad2deg(lon)+180)%360)/step).astype(int); rgb=f[rr,cc]@colors
        shade=(.82+.18*z)[...,None]; rgb=np.clip(rgb*shade,0,255).astype(np.uint8);rgb[~valid]=[235,241,245];out.paste(Image.fromarray(rgb),(i*size,0));draw.text((i*size+14,size+8),label,fill=(30,48,60))
    out.save(path,compress_level=9)

def audit_obj(path, v, faces, owners, fractions):
    # Separate reader and scalar color math, not a roundtrip through writer.
    points=[]; inds=[]; groups=[]; owner=None; mats={}; seen={}; current=None
    for line in path.with_suffix('.mtl').read_text().splitlines():
        fields=line.split()
        if fields and fields[0]=='newmtl': current=fields[1]
        if fields and fields[0]=='Kd': mats[current]=tuple(round(float(x)*255) for x in fields[1:])
    for line in path.read_text().splitlines():
        fields=line.split()
        if not fields:continue
        if fields[0]=='v':points.append([float(x) for x in fields[1:]])
        elif fields[0]=='g':owner=int(fields[1].split('_')[1])
        elif fields[0]=='usemtl':seen[owner]=fields[1]
        elif fields[0]=='f':inds.append([int(x)-1 for x in fields[1:]]);groups.append(owner)
    assert np.array_equal(inds,faces) and np.array_equal(groups,owners) and np.max(np.abs(np.array(points)-v))<=1e-8
    flat=fractions.reshape(-1,3); assert len(seen)==len(flat)
    for i,(a,b,c) in enumerate(flat):
        expected=tuple(round(a*x+b*y+c*z) for x,y,z in zip((36,89,130),(113,155,99),(66,137,172)))
        assert mats[seen[i]]==expected
    return dict(materials=len(mats),owner_groups=len(seen),face_mapping_exact=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=pathlib.Path,default=pathlib.Path('evidence/m0r77_raw/sources'));p.add_argument('--out',type=pathlib.Path,default=pathlib.Path('evidence/m0r77_raw/output')); args=p.parse_args();src,out=args.source,args.out;out.mkdir(parents=True,exist_ok=True)
    a=g.decode((src/'lsmask_10min_c.bin').read_bytes(),MASK_SHA)
    ll,lt,ref=_readlsmask(lakes=False,resolution='c',grid=10);assert np.array_equal(a,ref);assert np.allclose(ll[0],-180+1/12) and np.allclose(lt[0],-90+1/12)
    for ext,h in NE_HASHES.items():assert hashlib.sha256((src/f'naturalearth_lowres.{ext}').read_bytes()).hexdigest()==h
    ne=pyogrio.read_dataframe(src/'naturalearth_lowres.shp',columns=[]);assert str(ne.crs)=='EPSG:4326' and len(ne)==177
    # Explicitly retain geometry only, repair invalid input only if present and report count.
    invalid=int((~ne.geometry.is_valid).sum());union=shapely.union_all(shapely.make_valid(ne.geometry.to_numpy()));
    w=g.weights();native=np.array([((a==k)*w[:,None]).sum() for k in range(3)]);total=4*math.pi*g.RADIUS_M**2
    probes=[dict(name=name,lat=lat,lon=lon,expected=exp,actual=g.sample(a,lat,lon)) for name,lat,lon,exp in PROBES]; assert all(p['actual']==p['expected'] for p in probes)
    summary=dict(status='PASS_BOUNDED_CARTOGRAPHY_NOT_ACTIVATED',mask_sha256=MASK_SHA,native_shape=list(a.shape),native_counts=np.bincount(a.ravel(),minlength=3).tolist(),native_area_m2=native.tolist(),native_fractions=(native/total).tolist(),sphere_area_m2=total,package_reader_exact=True,probes=probes,ne_source_hashes=NE_HASHES,ne_invalid_input_geometries=invalid,ne_features=len(ne),reference_scope='cross-cartography center agreement, not independent observational accuracy',views=[])
    for step in (5,2):
        area,f=g.aggregate(a,step);v,tri,owner=g.mesh(step);audit=g.audit(v,tri,owner,step)
        sums=(area[:,:,None]*f).sum(axis=(0,1)); err=float(np.max(np.abs(sums-native))/total);ar=float(abs(area.sum()/total-1));fr=float(np.max(np.abs(f.sum(axis=-1)-1)))
        assert err<=1e-12 and ar<=1e-12 and fr<=1e-12 and np.all(f>=0) and np.all(f<=1+1e-12)
        lon,lat=np.meshgrid(np.arange(-180+step/2,180,step),np.arange(-90+step/2,90,step));ne_land=shapely.contains_xy(union,lon,lat);land=f[:,:,1]; pure=(land>=.99)|(f[:,:,0]>=.99); agrees=ne_land==(land>=.5);ratio=float(agrees[pure].mean());assert ratio>=.90
        view=dict(step_deg=step,cells=int(area.size),geometry=audit,area_relative_residual=ar,category_area_relative_residual=err,fraction_sum_max_error=fr,area_m2=sums.tolist(),mixed_cells=int(np.sum((land>1e-12)&(land<1-1e-12))),reference_pure_cells=int(pure.sum()),reference_pure_agree=int((agrees&pure).sum()),reference_pure_agreement=ratio,reference_all_agreement=float(agrees.mean()),reference_pure_disagreements=np.column_stack((lat[pure&~agrees],lon[pure&~agrees])).tolist())
        g.write_obj(out/f'globe_{step}deg.obj',v,tri,owner,f);view['obj_readback']=audit_obj(out/f'globe_{step}deg.obj',v,tri,owner,f);summary['views'].append(view)
        dump(out/f'cells_{step}deg.json',dict(step_deg=step,order='south to north, west to east, row-major',categories=['sea','land','lake'],area_m2=area.tolist(),fractions=f.tolist(),elevation=None,plate_id=None))
        render(f,step,out/f'globe_{step}deg.png')
    dump(out/'summary.json',summary);print(json.dumps({k:v for k,v in summary.items() if k not in ('probes','ne_source_hashes')},indent=2))
if __name__=='__main__':main()
