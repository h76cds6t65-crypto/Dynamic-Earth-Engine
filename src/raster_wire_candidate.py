"""M193 canonical raster JSON with a bounded, per-call integer row cache."""
from src.m0 import canonical
from src.sparse_support_raster import single, rasters


def _nested(views):
    # Private. Grid rows are exact ints produced by our own validated raster code.
    # Reusing bytes never aliases caller state. All metadata uses native canonical.
    rows = {}
    def encode_row(row):
        key = tuple(row)
        value = rows.get(key)
        if value is None:
            value = canonical(row)
            if len(rows) < 512:
                rows[key] = value
        return value

    def field(key, value):
        if key in ('unknown_numerators', 'land_overlap_numerators'):
            return '[' + ','.join(map(encode_row, value)) + ']'
        if key == 'layers':
            return '[' + ','.join(map(record, value)) + ']'
        return canonical(value)

    def record(obj):
        if obj is None:
            return 'null'
        return '{' + ','.join(canonical(k)+':'+field(k, obj[k]) for k in sorted(obj)) + '}'

    return '[' + ','.join(map(record, views)) + ']'


def _encode(views, *, owned=False):
    """Append tokens once. Only the public wrappers own detached views."""
    chunks, rows = ['['], {}
    add = chunks.append

    def items(values, emit):
        add('[')
        for i, value in enumerate(values):
            if i:
                add(',')
            emit(value)
        add(']')

    def row(values):
        key = tuple(values)
        text = rows.get(key)
        if text is None:
            text = canonical(values)
            if len(rows) < 512:
                rows[key] = text
        add(text)

    def record(obj):
        if obj is None:
            add('null')
            return
        add('{')
        for i, k in enumerate(sorted(obj)):
            if i:
                add(',')
            add(canonical(k))
            add(':')
            if k in ('unknown_numerators', 'land_overlap_numerators'):
                items(obj[k], row)
            elif k == 'layers':
                items(obj[k], record)
            else:
                add(canonical(obj[k]))
        add('}')

    for i in range(len(views)):
        if i:
            add(',')
        record(views[i])
        if owned:
            views[i] = None
    add(']')
    rows.clear()
    return ''.join(chunks)


def _wire(views, intern):
    if intern == 'nested':
        return _nested(views)
    if intern:
        return _encode(views, owned=True)
    return canonical(views)


def single_json(d, c, identity, head, declaration_pin, capture_pin, requests, *, intern=False):
    views = single(d, c, identity, head, declaration_pin, capture_pin, requests)
    return _wire(views, intern)


def multi_json(layout, pin, sources, requests, *, intern=False):
    views = rasters(layout, pin, sources, requests)
    return _wire(views, intern)
