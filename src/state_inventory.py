"""Offline schema19 snapshot inventory; never a runtime writer/authorization gate.

Paths are tuples of structural segments, not flattened strings. '*' matches a
map key and '#' a list index, not arbitrary descendants. Domain constraints
(e.g. conservation, record identifiers and owner permissions) stay in runtime.
"""
from dataclasses import dataclass
import csv
from pathlib import Path

REGISTRY = Path(__file__).resolve().parents[1] / 'docs' / 'm0r19_nested_registry.csv'
TYPES = {'int': int, 'str': str, 'bool': bool, 'dict': dict, 'list': list, 'null': type(None)}
ARGS = {'build': {'project_id', 'plot', 'kind'},
        'offer': {'contract_id', 'buyer', 'grain_g', 'price', 'expiry'},
        'accept': {'contract_id'}, 'dispatch': {'contract_id'}}
DISABLED = {'civil', 'trade', 'land'}
EMPTY = {'stock', 'boundary', 'pending', 'permissions', 'delegations'}

class InventoryError(ValueError):
    pass

@dataclass(frozen=True)
class Rule:
    kinds: tuple
    required: bool
    owner: str
    unit: str
    writer: str

@dataclass
class Node:
    rule: Rule
    children: dict


def compile_registry(path=REGISTRY):
    nodes = {}
    with open(path, newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            parts = tuple(row['path'].split('/')) if row['path'] else ()
            kinds = tuple(row['types'].split('|'))
            if (parts in nodes or any(k not in TYPES for k in kinds)
                    or row['required'] not in ('yes', 'no')
                    or not all(row[k] for k in ('authority_candidate', 'unit_or_kind', 'writer_or_origin'))):
                raise InventoryError(f'invalid registry row: {parts!r}')
            nodes[parts] = Node(Rule(kinds, row['required'] == 'yes', row['authority_candidate'],
                                     row['unit_or_kind'], row['writer_or_origin']), {})
    if () not in nodes:
        raise InventoryError('missing root')
    for parts, node in nodes.items():
        if not parts:
            continue
        parent = nodes.get(parts[:-1])
        if parent is None:
            raise InventoryError(f'missing parent: {parts!r}')
        parent.children[parts[-1]] = node
    for parts, node in nodes.items():
        keys = set(node.children)
        if ('*' in keys or '#' in keys) and len(keys) != 1:
            raise InventoryError(f'ambiguous registry: {parts!r}')
        if '*' in keys and 'dict' not in node.rule.kinds or '#' in keys and 'list' not in node.rule.kinds:
            raise InventoryError(f'wildcard type: {parts!r}')
        if keys and not {'dict', 'list'}.intersection(node.rule.kinds):
            raise InventoryError(f'scalar has children: {parts!r}')
    return nodes[()]


def audit_snapshot(state, registry=None):
    """Return concrete node counts by registered pattern; raise at first shape gap.

    Registry may be compiled once per audit session; never caches mutable state.
    A changed CSV must be recompiled explicitly. No domain validity claim.
    """
    root = compile_registry() if registry is None else registry
    counts = {}
    def fail(path, message):
        raise InventoryError(f'{path!r}: {message}')
    def visit(value, node, path, pattern):
        if not any(type(value) is TYPES[k] for k in node.rule.kinds):
            fail(path, f'expected {node.rule.kinds}, got {type(value).__name__}')
        counts[pattern] = counts.get(pattern, 0) + 1
        if type(value) not in (dict, list):
            return
        children = node.children
        if type(value) is dict:
            if any(type(k) is not str for k in value):
                fail(path, 'non-string map key')
            items = value.items()
            wildcard = '*'
        else:
            items = ((str(i), v) for i, v in enumerate(value))
            wildcard = '#'
        if wildcard in children:
            for key, child in items:
                visit(child, children[wildcard], path + (key,), pattern + (wildcard,))
            return
        actual = dict(items)
        required = {k for k, child in children.items() if child.rule.required}
        if path and path[-1] == 'args' and pattern == ('delegations','*','actions','#','args'):
            plan, index = path[1], int(path[3])
            op = state['delegations'][plan]['actions'][index].get('op')
            if type(op) is not str or op not in ARGS:
                fail(path, 'unknown delegation operation')
            if set(actual) != ARGS[op]:
                fail(path, 'delegation args do not match operation')
        missing, unknown = required - actual.keys(), actual.keys() - children.keys()
        if missing or unknown:
            fail(path, f'missing={sorted(missing)!r}, unknown={sorted(unknown)!r}')
        for key, child in actual.items():
            visit(child, children[key], path + (key,), pattern + (key,))
    visit(state, root, (), ())
    profile = state['profile']
    if profile not in ('civil', 'natural'):
        fail(('profile',), 'unknown profile')
    for key in DISABLED:
        if (state[key] is None) != (profile == 'natural'):
            fail((key,), 'profile mismatch')
    if profile == 'natural':
        for key in EMPTY:
            if state[key]:
                fail((key,), 'disabled profile state')
    else:
        for key, expected in {'stock': {'water','grain'}, 'boundary': {'water','grain'},
                              'permissions': {'alice','bob'}}.items():
            if set(state[key]) != expected:
                fail((key,), 'civil fixture key set')
    return counts
