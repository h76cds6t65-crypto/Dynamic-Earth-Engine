"""Read-only evidence lookup; never a substitute for full archive verification."""
from dataclasses import dataclass
from types import MappingProxyType
import re

HEX = re.compile(r'[0-9a-f]{64}')
SHA = re.compile(r'[0-9a-f]{40}')

@dataclass(frozen=True)
class Record:
    version: str
    commit: str
    path: str
    digest: str
    status: str
    role: str

    def __post_init__(self):
        if not self.version or not SHA.fullmatch(self.commit) or not HEX.fullmatch(self.digest):
            raise ValueError('invalid identity/hash')
        if not self.path or any(p in ('', '.', '..') for p in self.path.split('/')) or '\\' in self.path:
            raise ValueError('invalid path')
        if not self.status or self.role not in ('source', 'test', 'failure', 'raw', 'metadata', 'log'):
            raise ValueError('invalid status/role')

    @property
    def key(self):
        return self.version, self.commit, self.path


def scan(rows, key):
    matches = [r for r in rows if r.key == key]
    if len(matches) > 1:
        raise ValueError('duplicate identity')
    return matches[0] if matches else None


class EvidenceIndex:
    def __init__(self, rows):
        result = {}
        for row in rows:
            if row.key in result:
                raise ValueError('duplicate identity')
            result[row.key] = row
        self._rows = MappingProxyType(result)

    def lookup(self, key):
        return self._rows.get(key)


def recovery_state(*, expected_commit, pointer_commit, archive_checked, public_checked, pointer_updated):
    """Classification only; no durable mutation or atomicity guarantee."""
    if not SHA.fullmatch(expected_commit) or not SHA.fullmatch(pointer_commit):
        raise ValueError('invalid commit')
    if pointer_updated:
        return ('READBACK_RECORDED' if archive_checked and public_checked and
                pointer_commit == expected_commit else 'INCONSISTENT_POINTER')
    if pointer_commit == expected_commit:
        return 'INCONSISTENT_POINTER'
    if not archive_checked:
        return 'RESTORE_AND_VERIFY_ARCHIVE'
    if not public_checked:
        return 'VERIFY_PUBLICATION'
    return 'POINTER_UPDATE_PENDING'
