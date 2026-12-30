"""Restore the 13 unmodified desktop game inputs. Python 3.9+, no network."""
from pathlib import Path
import hashlib, json, sys, zipfile

ROOT = Path(__file__).resolve().parent
INDEX = json.loads((ROOT / 'manifest.json').read_text('utf-8'))

def checked(data, size, digest, name):
    if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f'Checksum or size mismatch: {name}')
    return data

def original(entry):
    pieces = []
    for part in entry['parts']:
        name = part['file']
        if Path(name).name != name:
            raise ValueError(name)
        pieces.append(checked((ROOT / name).read_bytes(), part['bytes'], part['sha256'], name))
    return checked(b''.join(pieces), entry['size'], entry['sha256'], entry['name'])

def restore(dest):
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    for entry in INDEX:
        name = entry['name']
        if Path(name).name != name:
            raise ValueError(name)
        path = dest / name
        data = original(entry)
        if path.exists():
            checked(path.read_bytes(), entry['size'], entry['sha256'], name)
        else:
            with path.open('xb') as f:
                f.write(data)
        if path.suffix == '.zip':
            with zipfile.ZipFile(path) as archive:
                bad = archive.testzip()
                if bad is not None:
                    raise ValueError(f'CRC failed: {bad}')
        print('OK', len(data), name)

if __name__ == '__main__':
    restore(sys.argv[1] if len(sys.argv) > 1 else ROOT / 'restored')
