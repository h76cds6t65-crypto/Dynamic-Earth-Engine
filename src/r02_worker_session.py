"""Opt-in, trusted local R02 workers. No database handles or persistent authority."""
from dataclasses import dataclass
from fractions import Fraction as F
import multiprocessing as mp
import os

from src.e018_subcycle import hydro
from src.m0 import digest
from src.r02_joint_checkpoint import wire
from src.r02_regional_workers import (apply, assemble_cells, assemble_faces,
                                      check_stock, evaluate, layout, route)
from src.r02_shared_face import audit_partitions


@dataclass(frozen=True)
class Region:
    owner: str
    identity: str
    epoch: int
    cells: tuple
    needed: tuple
    faces: tuple
    routes: tuple
    imports: tuple
    areas: tuple
    bed: tuple


def region(c, group):
    owner, cells, ids, routes = group
    faces = tuple((k, c.mesh.faces[k]) for k in ids)
    needed = tuple(sorted(set(cells) | {j for _, (_, j, _, _) in faces if j is not None}))
    owned = set(ids)
    return Region(owner, c.identity, c.epoch, cells, needed, faces, routes,
                  tuple(k for k in routes if k not in owned),
                  tuple((i, c.mesh.areas[i]) for i in needed),
                  tuple((i, float(c.bed[i])) for i in needed))


def check_head(head, identity, epoch):
    if (type(head) is not tuple or len(head) != 5 or head[:2] != (identity, epoch)
            or any(type(v) is not int or v < 0 for v in head[1:4])
            or type(head[4]) is not str or len(head[4]) != 64):
        raise ValueError('opening head')


def opening(region, head, x, start, end):
    stock = tuple((i, x[i]) for i in region.needed)
    return (head, start, end, digest(wire(stock))), stock


class Scratch:
    """Only one pending evaluation per owner. Discard it after the apply phase."""
    def __init__(self, config):
        self.config = config
        self.areas = dict(config.areas)
        self.bed = dict(config.bed)
        self.pending = None

    def request(self, header, payload):
        phase, owner, ticket = header
        r = self.config
        if owner != r.owner:
            raise ValueError('worker owner')
        head, start, end, pin = ticket
        check_head(head, r.identity, r.epoch)
        if (type(start) is not int or type(end) is not int
                or not head[3] <= start < end < 2**63):
            raise ValueError('worker clock')
        if phase == 'evaluate':
            if self.pending is not None:
                raise ValueError('unfinished phase')
            if tuple(i for i, _ in payload) != r.needed or digest(wire(payload)) != pin:
                raise ValueError('opening stock')
            stock = dict(payload)
            rows = evaluate(ticket, owner, r.faces, stock, self.areas,
                            self.bed, F(end-start, 10**9))[2]
            self.pending = (ticket, tuple((i, stock[i]) for i in r.cells),
                            {k: rec for k, rec, _ in rows})
            return rows
        if phase != 'apply' or self.pending is None or self.pending[0] != ticket:
            raise ValueError('wrong phase or opening')
        _, stock, receipts = self.pending
        self.pending = None
        if tuple(k for k, _ in payload) != r.imports:
            raise ValueError('seam route')
        receipts.update(payload)
        return apply(ticket, owner, stock, r.routes, route(receipts, r.routes))[2]


def _serve(conn, config):
    # A peer can die while this owner is still replying. No result survives
    # loss of the coordinator. Its end of the pipe still reports the failure.
    try:
        _loop(conn, config)
    except (EOFError, BrokenPipeError, ConnectionResetError):
        return


def _loop(conn, config):
    with conn:
        scratch = Scratch(config)
        conn.send((config.owner, config.identity, os.getpid()))
        while True:
            item = conn.recv()
            if item is None:
                return
            header, payload = item
            try:
                result = scratch.request(header, payload)
            except (ValueError, ArithmeticError) as exc:
                conn.send((header, os.getpid(), str(exc), None))
                return
            conn.send((header, os.getpid(), None, result))


def _read(conn):
    if not conn.poll(15):
        raise TimeoutError('regional response')
    return conn.recv()


def reply(message, header, pid):
    echoed, sender, error, rows = message
    if (type(sender) is not int or sender != pid or echoed != header
            or type(echoed[2][1]) is not int or type(echoed[2][2]) is not int):
        raise ValueError('worker identity, head, stock or phase')
    check_head(echoed[2][0], header[2][0][0], header[2][0][1])
    if error is not None:
        raise ValueError(error)
    return rows


class RegionalSession:
    """One coordinator, two dedicated spawned children, one synchronous request at a time."""
    def __init__(self, context):
        refined = tuple('/t' in k for k in context.mesh.keys)
        if not any(refined) or all(refined):
            raise ValueError('mixed mesh required for E018 replay')
        self.context = context
        self.groups = layout(context)
        self.regions = tuple(region(context, g) for g in self.groups)
        self.channels = {}

    def __enter__(self):
        if self.channels:
            raise ValueError('already running')
        ctx = mp.get_context('spawn')
        try:
            for r in self.regions:
                parent, child = ctx.Pipe()
                proc = ctx.Process(target=_serve, args=(child, r))
                try:
                    proc.start()
                except BaseException:
                    parent.close()
                    raise
                finally:
                    child.close()
                self.channels[r.owner] = (parent, proc)
            for r in self.regions:
                conn, proc = self.channels[r.owner]
                if _read(conn) != (r.owner, r.identity, proc.pid):
                    raise ValueError('worker startup')
            return self
        except BaseException:
            self.close()
            raise

    def close(self):
        for conn, _ in self.channels.values():
            conn.close()
        for _, proc in self.channels.values():
            proc.join(1)
            if proc.is_alive():
                proc.kill()
                proc.join()
            proc.close()
        self.channels.clear()

    def __exit__(self, *exc):
        self.close()

    def _exchange(self, phase, jobs):
        pending = []
        for r, (ticket, payload) in zip(self.regions, jobs, strict=True):
            conn, proc = self.channels[r.owner]
            header = (phase, r.owner, ticket)
            conn.send((header, payload))
            pending.append((conn, header, proc.pid))
        return tuple(reply(_read(conn), header, pid) for conn, header, pid in pending)

    def advance(self, head, x, dt_ns, steps):
        c = self.context
        if not self.channels:
            raise ValueError('session closed')
        check_head(head, c.identity, c.epoch)
        if (type(dt_ns) is not int or dt_ns <= 0 or type(steps) is not int
                or not 1 <= steps <= 128 or head[3]+dt_ns*steps >= 2**63):
            raise ValueError('worker window')
        check_stock(c.mesh, x)
        log = []
        dt = F(dt_ns, 10**9)
        try:
            for k in range(steps):
                t = head[3]+k*dt_ns
                jobs = tuple(opening(r, head, x, t, t+dt_ns) for r in self.regions)
                evaluated = self._exchange('evaluate', jobs)
                receipts, cfl = assemble_faces(c.mesh, self.groups, evaluated, dt)
                # The worker already has its own signed rows and opening stocks.
                imports = ((ticket, route(receipts, r.imports))
                           for r, (ticket, _) in zip(self.regions, jobs, strict=True))
                applied = self._exchange('apply', imports)
                new = assemble_cells(c.mesh, self.groups, applied)
                log.append((x, new, receipts, hydro(c.mesh, new), cfl))
                x = new
            log = tuple(log)
            audit_partitions(c.mesh, log, c.plan)
            return x, log
        except BaseException:
            # Never reuse a half-finished exchange or a dead process.
            self.close()
            raise
