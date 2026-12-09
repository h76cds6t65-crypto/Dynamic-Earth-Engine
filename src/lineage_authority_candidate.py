"""Offline single-process trusted lineage adapter; not runtime or player authorization."""
from dataclasses import dataclass, asdict
import hashlib
import hmac
import json
from threading import Lock
from src.land_cover_candidate import World, convert
from src.land_refinement_candidate import check_namespace, split, merge
from src.ecological_recovery_candidate import Recovery, land_change, advance


@dataclass(frozen=True)
class Checkpoint:
    world_id: str
    state: World | Recovery
    records: tuple
    tag: str


def _payload(world_id, state, records):
    return json.dumps({'domain': 'DEE-M0R43-v1', 'world': world_id,
                       'kind': type(state).__name__, 'state': asdict(state),
                       'records': [asdict(r) for r in records]},
                      sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()


class Authority:
    """Trusted host owns key, unique session ID and head; no persistence or process sandbox."""
    def __init__(self, world_id, key, initial):
        if type(world_id) is not str or not world_id or type(key) is not bytes or len(key) < 32:
            raise ValueError('session/key')
        if type(initial) not in (World, Recovery):
            raise ValueError('state')
        land = initial if type(initial) is World else initial.land
        check_namespace(land)
        if any('/' in c.id for c in land.cells):
            raise ValueError('genesis requires root cells')
        self._key = key
        self._id = world_id
        self._lock = Lock()
        self._head = self._seal(initial, ())

    def _seal(self, state, records):
        tag = hmac.new(self._key, _payload(self._id, state, records), hashlib.sha256).hexdigest()
        return Checkpoint(self._id, state, records, tag)

    def head(self):
        with self._lock:
            return self._head

    def authenticate(self, cp):
        """Historical authenticity only, not freshness or authority to mutate."""
        if type(cp) is not Checkpoint or cp.world_id != self._id or type(cp.tag) is not str:
            return False
        try:
            expected = self._seal(cp.state, cp.records).tag
            return hmac.compare_digest(cp.tag, expected)
        except (TypeError, ValueError, AttributeError):
            return False

    def apply(self, expected, action, **args):
        with self._lock:
            if not self.authenticate(expected) or expected != self._head:
                raise ValueError('invalid or stale head')
            state, records = self._head.state, self._head.records
            if type(state) is World:
                if action == 'split':
                    new, record = split(state, **args)
                    records = tuple(sorted(records + (record,), key=lambda r: r.parent.id))
                    receipt = {'split': record.parent.id}
                elif action == 'merge':
                    parent_id = args.pop('parent_id')
                    record = next((r for r in records if r.parent.id == parent_id), None)
                    if record is None:
                        raise ValueError('unknown active split')
                    new, receipt = merge(state, record, **args)
                    records = tuple(r for r in records if r != record)
                elif action == 'convert':
                    new, receipt = convert(state, **args)
                else:
                    raise ValueError('unsupported land operation')
                before, after = state.version, new.version
            else:
                if action == 'convert':
                    new, receipt = land_change(state, **args)
                elif action == 'advance':
                    new, receipt = advance(state, **args)
                else:
                    raise ValueError('unsupported recovery operation; no cohort subdivision')
                before, after = state.land.version, new.land.version
            if after != before + 1:
                raise ArithmeticError('version step')
            self._head = self._seal(new, records)
            return self._head, receipt
