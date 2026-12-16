"""Independent, opt-in fully-wet 1D Clawpack reference adapter.
Never loaded by the authoritative model. No dry or transverse support.
Pinned PyPI source release: use original f-wave code, not a rewrite.
"""
from pathlib import Path
import hashlib, importlib.util, tarfile, urllib.request
VERSION='5.14.0'
SHA='b9f3208fe9e1d834122ae86e2af536a3010435d0d65e6629f360416ea9cffe89'
URL='https://files.pythonhosted.org/packages/6f/58/69deae7b519e581937d7431af0ae72cc6ab9432caf838601147fdb4cacb0/clawpack-5.14.0.tar.gz'

def digest(b):
    return hashlib.sha256(b).hexdigest()

def load(root,*,archive=None,download=False):
    root=Path(root)
    if archive is None:
        if not download:raise ValueError('explicit external acquisition required')
        archive=root/'clawpack.tar.gz'
        with urllib.request.urlopen(URL,timeout=45) as response:
            data=response.read(20_000_001)
        if len(data)>20_000_000:raise ValueError('archive size')
        archive.write_bytes(data)
    archive=Path(archive)
    if digest(archive.read_bytes())!=SHA:raise ValueError('external archive pin')
    # Extract exactly one regular solver file and the applicable licenses.
    # Do not run setup or extract arbitrary archive paths.
    with tarfile.open(archive,'r:gz') as t:
        members=t.getmembers()
        hits=[m for m in members if m.isfile() and m.name.endswith('/riemann/shallow_1D_py.py')]
        if len(hits)!=1:raise ValueError('external solver identity')
        entry=hits[0];code=t.extractfile(entry).read()
        base=entry.name.split('/')[0]
        licenses=[m for m in members if m.isfile() and m.name.split('/')[0]==base and
                  len(m.name.split('/'))<=3 and m.name.split('/')[-1].lower().startswith(('license','copying')) and
                  (len(m.name.split('/'))==2 or m.name.split('/')[1]=='riemann')]
        notices=[]
        for i,m in enumerate(licenses):
            data=t.extractfile(m).read()
            if b'Redistribution and use in source and binary forms' in data and b'Neither the name' in data:
                (root/f'LICENSE-{i}.txt').write_bytes(data);notices.append((m.name,digest(data)))
        if not notices:raise ValueError('BSD notice not confirmed')
        # Prefer source-specific notice when present; package notice otherwise.
        source=root/'shallow_1D_py.py';source.write_bytes(code)
    spec=importlib.util.spec_from_file_location('pinned_clawpack_shallow_1d',source)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    if not callable(getattr(module,'shallow_fwave_1d',None)):raise ValueError('external callable absent')
    return module,dict(version=VERSION,archive_sha256=SHA,solver=entry.name,solver_sha256=digest(code),licenses=notices)

def fluctuations(module,q,z,g):
    import numpy as np
    if q.ndim!=2 or q.shape[0]!=2 or z.shape!=(q.shape[1],) or not np.isfinite(q).all() or not np.isfinite(z).all() or np.min(q[0])<=1e-8:
        raise ValueError('fully wet finite 1D reference only')
    # Reflecting ghosts, with same bed at outer face.
    left=np.column_stack((q[:,0]*[1,-1],q));right=np.column_stack((q,q[:,-1]*[1,-1]))
    zl=np.r_[z[0],z][None,:];zr=np.r_[z,z[-1]][None,:]
    wave,s,am,ap=module.shallow_fwave_1d(left,right,zl,zr,dict(grav=g,dry_tolerance=1e-8,sea_level=0.))
    if not all(np.isfinite(x).all() for x in (wave,s,am,ap)):raise ArithmeticError('external nonfinite')
    # Sided flux reconstruction from fluctuations; shared mass must agree.
    fl=np.vstack((left[1],left[1]**2/left[0]+.5*g*left[0]**2))+am
    fr=np.vstack((right[1],right[1]**2/right[0]+.5*g*right[0]**2))-ap
    if np.max(abs(fl[0]-fr[0]))>1e-11 or max(abs(fl[0,0]),abs(fr[0,-1]))>1e-11:raise ArithmeticError('external mass interface mismatch')
    return am,ap,s,fl,fr
