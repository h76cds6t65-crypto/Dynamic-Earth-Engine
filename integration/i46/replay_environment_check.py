"""I45 replay diagnostic only; version match is not independent physics PASS."""
import argparse,hashlib,json,platform,shutil,sqlite3,subprocess,sys
from pathlib import Path


def audit():
    node=shutil.which('node')
    version=subprocess.check_output([node,'--version'],text=True).strip() if node else None
    def sha(p):
        if p:
            with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
    match=platform.python_version()=='3.13.5' and version=='v22.16.0' and platform.machine()=='x86_64'
    return dict(python=platform.python_version(),node=version,arch=platform.machine(),platform=platform.platform(),libc=platform.libc_ver(),sqlite=sqlite3.sqlite_version,python_binary_sha256=sha(sys.executable),node_binary_sha256=sha(node),i45_version_match=match,scope='diagnostic only; exact full receipt/state/chain comparison still mandatory')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--require-i45-versions',action='store_true');a=parser.parse_args();r=audit();print(json.dumps(r,sort_keys=True));sys.exit(0 if not a.require_i45_versions or r['i45_version_match'] else 2)
