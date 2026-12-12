"""M205 local optional terrain environment evidence; not a portable lockfile."""
import hashlib
import importlib.metadata as md
import platform
import sys
from pathlib import Path
from tools.regression_batches import ENV, digest, dump


def hash_file(path, fast=False):
    with path.open('rb') as f:
        if fast:
            return hashlib.file_digest(f, 'sha256').hexdigest()
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
        return h.hexdigest()


def source_pin(root, fast=False):
    """Same full content scope as M197, with optional file_digest implementation."""
    files = []
    for p in sorted(root.rglob('*')):
        name = p.relative_to(root)
        if '.git' in name.parts or '__pycache__' in name.parts:
            continue
        if p.is_symlink():
            raise ValueError('use a regular-file snapshot')
        if p.is_file():
            files.append((name.as_posix(), hash_file(p, fast)))
    packages = sorted((d.metadata.get('Name',''),d.version) for d in md.distributions())
    return digest(dump([files,sys.version,platform.system(),platform.machine(),ENV,packages]))


def environment(fast=False):
    import numpy
    import rasterio
    versions = dict(python=sys.version, platform=platform.platform(), numpy=numpy.__version__,
                    rasterio=rasterio.__version__, gdal=rasterio.__gdal_version__, proj=rasterio.__proj_version__)
    artifacts = []
    for package in ('numpy','rasterio'):
        d = md.distribution(package)
        for p in sorted(d.files or (),key=str):
            if p.suffix in ('.pyc',) or '__pycache__' in p.parts:
                continue
            f = Path(d.locate_file(p))
            if not f.is_file():
                raise ValueError('missing declared file: '+str(p))
            artifacts.append((package,str(p),hash_file(f,fast)))
    return dict(versions=versions,package_file_count=len(artifacts),package_files_sha256=digest(dump(artifacts)),
                scope='installed NumPy/Rasterio declared files only; no origin or complete OS attestation')


if __name__ == '__main__':
    print(dump(environment()).decode(),end='')
