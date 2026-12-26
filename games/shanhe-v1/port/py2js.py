"""把產生歷史的 Python 程式翻成網頁能跑的 JavaScript。只支援這些程式用到的寫法，遇到不認得的就停下來。
執行時的行為由 pyrt.js 補齊（Python 的字典、集合、取整、亂數、numpy 的一小部分）。
用法：python py2js.py 輸出檔 模組檔...；結果是一個 MODS 物件，每個模組一個工廠函式。"""
import ast, os, re, sys
STD = {'json', 'os', 'sys', 'math', 're', 'hashlib', 'random', 'heapq', 'csv', 'time', 'unicodedata', 'numpy', 'collections', 'itertools'}
RES = set('abstract arguments await boolean break byte case catch char class const continue debugger default delete do double else enum eval export extends false final finally float for function goto if implements import in instanceof int interface let long native new null package private protected public return short static super switch synchronized this throw throws transient true try typeof var void volatile while with yield undefined NaN Infinity Math Map Set Array Object String Number Symbol Date RegExp Error JSON MODS'.split())
METH = set('append get items index join setdefault pop replace values sub add sum split match encode most_common random choice randrange update mean copy search strip sort keys group groups uniform randint startswith endswith count tolist min max argmax argmin astype write read hexdigest extend remove discard clear insert reverse rstrip lstrip translate partition find findall fullmatch popleft appendleft any all lower upper isdigit ravel end start shuffle sample permutation'.split())
NPK = {'array': ['x', 'dtype'], 'zeros': ['x', 'dtype'], 'full': ['x', 'v', 'dtype'], 'argsort': ['x', 'axis', 'kind'], 'diff': ['x', 'n', 'axis'], 'stack': ['x', 'axis'], 'median': ['x', 'axis'], 'percentile': ['x', 'q', 'axis'], 'sum': ['x', 'axis'], 'arange': ['x', 'b', 'dtype'], 'minimum': ['a', 'b'], 'maximum': ['a', 'b'], 'unique': ['x']}
MK = {'sort': ['key', 'reverse'], 'sum': ['axis'], 'sub': ['r', 's', 'count'], 'encode': ['e'], 'split': ['a', 'n'], 'mean': ['axis'], 'min': ['axis'], 'max': ['axis']}


class Scope:
    def __init__(s, kind, parent=None):
        s.kind, s.parent, s.names, s.mods, s.temps, s.glob, s.num, s.self = kind, parent, {}, {}, [], set(), set(), None


def bound(body, params=()):
    """這一層裡被指派過的名字（不進到裡面的函式和推導式）"""
    o, g, mods = [], set(), {}

    def tgt(t):
        if isinstance(t, ast.Name):
            o.append(t.id)
        elif isinstance(t, (ast.Tuple, ast.List)):
            [tgt(e) for e in t.elts]
        elif isinstance(t, ast.Starred):
            tgt(t.value)

    def go(n):
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            o.append(n.name)
            for d in (n.args.defaults if isinstance(n, ast.FunctionDef) else []):
                go(d)
            return
        if isinstance(n, (ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            for x in ast.walk(n):
                if isinstance(x, ast.NamedExpr):
                    tgt(x.target)
            return
        if isinstance(n, ast.Global):
            g.update(n.names)
        elif isinstance(n, ast.Assign):
            [tgt(t) for t in n.targets]
        elif isinstance(n, (ast.AugAssign, ast.For)):
            tgt(n.target)
        elif isinstance(n, ast.NamedExpr):
            tgt(n.target)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            o.append(n.name)
        elif isinstance(n, ast.Import):
            for a in n.names:
                k = a.asname or a.name.split('.')[0]
                o.append(k)
                mods[k] = a.name
        elif isinstance(n, ast.ImportFrom):
            for a in n.names:
                if a.name != '*':
                    o.append(a.asname or a.name)
        for c in ast.iter_child_nodes(n):
            go(c)
    for n in body:
        go(n)
    return [x for x in dict.fromkeys(o) if x not in g], g, mods


class T:
    def __init__(s, name, src, tops):
        s.mod, s.tree, s.tops, s.n = name, ast.parse(src), tops, 0
        s.sc = None

    def err(s, n, m):
        raise SyntaxError(f'{s.mod}:{getattr(n, "lineno", "?")} {m}: {ast.unparse(n)[:160]}')

    def tmp(s):
        s.n += 1
        return f'$t{s.n}'

    def js(s, k):
        return k + '$' if k in RES or k.startswith('$') else k

    # ---------- 名字 ----------
    def find(s, k):
        c = s.sc
        while c:
            if k in c.names:
                return c
            c = c.parent
        return None

    def modof(s, n):
        """n 是不是模組的別名。回傳模組名或 None"""
        if isinstance(n, ast.Name):
            c = s.find(n.id)
            if c and n.id in c.mods:
                return c.mods[n.id]
        return None

    def name(s, k):
        c = s.find(k)
        if c:
            return c.names[k]
        if k == '__name__':
            return f"($X.main==='{s.mod}'?'__main__':'{s.mod}')"
        if k == '__file__':
            return f"'/{s.mod}.py'"
        if k in ('int', 'float', 'str', 'len', 'list', 'set', 'dict', 'tuple', 'sum', 'max', 'min', 'abs', 'sorted', 'round', 'bool', 'chr', 'ord', 'Counter', 'defaultdict', 'frozenset', 'deque', 'range', 'any', 'all', 'enumerate', 'zip', 'reversed', 'map'):
            return '$.b_' + k
        raise NameError(f'{s.mod}: 不認得的名字 {k}')

    # ---------- 型別猜測：n 數字、b 真假、s 字串 ----------
    def kind(s, n):
        if isinstance(n, ast.Constant):
            v = n.value
            return 'b' if isinstance(v, bool) else 'n' if isinstance(v, (int, float)) else 's' if isinstance(v, str) else None
        if isinstance(n, ast.JoinedStr):
            return 's'
        if isinstance(n, ast.Name):
            c = s.sc
            while c:
                if n.id in c.names:
                    return 'n' if n.id in c.num else None
                c = c.parent
            return None
        if isinstance(n, ast.Compare):
            if all(isinstance(o, (ast.In, ast.NotIn, ast.Is, ast.IsNot)) for o in n.ops):
                return 'b'
            return 'b' if all(s.kind(x) for x in [n.left] + n.comparators) or any(isinstance(x, ast.Constant) and isinstance(x.value, str) for x in [n.left] + n.comparators) or len(n.ops) > 1 else None
        if isinstance(n, ast.UnaryOp):
            return 'b' if isinstance(n.op, ast.Not) else 'n' if s.kind(n.operand) in ('n', 'b') and not isinstance(n.op, ast.Invert) else None
        if isinstance(n, ast.BoolOp):
            z = {s.kind(v) for v in n.values}
            return z.pop() if len(z) == 1 else None
        if isinstance(n, ast.IfExp):
            a, b = s.kind(n.body), s.kind(n.orelse)
            return a if a == b else 'n' if {a, b} == {'n', 'b'} else None
        if isinstance(n, ast.BinOp):
            a, b = s.kind(n.left), s.kind(n.right)
            if a in ('n', 'b') and b in ('n', 'b'):
                return None if isinstance(n.op, (ast.BitAnd, ast.BitOr, ast.BitXor)) else 'n'
            return 's' if a == b == 's' and isinstance(n.op, ast.Add) else None
        if isinstance(n, ast.Call):
            f = n.func
            if isinstance(f, ast.Name) and not s.find(f.id):
                if f.id in ('len', 'int', 'ord', 'abs', 'round', 'float'):
                    return 'n' if f.id != 'abs' and f.id != 'round' or n.args and s.kind(n.args[0]) == 'n' or f.id == 'round' else None
                if f.id in ('any', 'all', 'isinstance', 'bool'):
                    return 'b'
                if f.id in ('str', 'chr'):
                    return 's'
            if isinstance(f, ast.Attribute):
                if s.modof(f.value) == 'math':
                    return 'n'
                if f.attr == 'join' and s.kind(f.value) == 's':
                    return 's'
        return None

    def infer(s, sc, body, params):
        """哪些區域變數一定是數字"""
        A = {}

        def add(t, v):
            if isinstance(t, ast.Name):
                A.setdefault(t.id, []).append(v)
            elif isinstance(t, (ast.Tuple, ast.List)):
                if isinstance(v, ast.Tuple) and len(v.elts) == len(t.elts) and not any(isinstance(e, ast.Starred) for e in t.elts + v.elts):
                    [add(a, b) for a, b in zip(t.elts, v.elts)]
                else:
                    [add(e, None) for e in t.elts]
            elif isinstance(t, ast.Starred):
                add(t.value, None)

        def go(n):
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                A.setdefault(n.name, []).append(None)
                if isinstance(n, ast.FunctionDef):
                    for x in ast.walk(n):
                        if isinstance(x, ast.Global):
                            for k in x.names:
                                A.setdefault(k, []).append(None)
                return
            if isinstance(n, (ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
                for x in ast.walk(n):
                    if isinstance(x, ast.NamedExpr):
                        add(x.target, None)
                return
            if isinstance(n, ast.Assign):
                [add(t, n.value) for t in n.targets]
            elif isinstance(n, ast.AugAssign):
                add(n.target, n.value if not isinstance(n.op, (ast.BitAnd, ast.BitOr, ast.BitXor)) else None)
            elif isinstance(n, ast.NamedExpr):
                add(n.target, None)
            elif isinstance(n, ast.For):
                i = n.iter
                if isinstance(i, ast.Call) and isinstance(i.func, ast.Name) and i.func.id == 'range':
                    add(n.target, ast.Constant(0))
                elif isinstance(i, ast.Call) and isinstance(i.func, ast.Name) and i.func.id == 'enumerate' and isinstance(n.target, ast.Tuple):
                    add(n.target.elts[0], ast.Constant(0))
                    add(n.target.elts[1], None)
                else:
                    add(n.target, None)
            elif isinstance(n, (ast.Import, ast.ImportFrom)):
                for a in n.names:
                    A.setdefault(a.asname or a.name, []).append(None)
            elif isinstance(n, ast.ExceptHandler) and n.name:
                A.setdefault(n.name, []).append(None)
            for c in ast.iter_child_nodes(n):
                go(c)
        for n in body:
            go(n)
        for p in params:
            A.setdefault(p, []).append(None)
        sc.num = {k for k, v in A.items() if k in sc.names and all(x is not None for x in v)}
        old = s.sc
        s.sc = sc
        while True:
            z = {k for k in sc.num if all(s.kind(x) == 'n' for x in A[k])}
            if z == sc.num:
                break
            sc.num = z
        s.sc = old

    # ---------- 式子 ----------
    def cond(s, n):
        k = s.kind(n)
        if isinstance(n, ast.BoolOp):
            return '(' + ('&&' if isinstance(n.op, ast.And) else '||').join(s.cond(v) for v in n.values) + ')'
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
            return '!' + s.cond(n.operand)
        if k == 'b':
            return s.e(n)
        if k == 'n':
            return '(' + s.e(n) + '!==0)'
        return '$.t(' + s.e(n) + ')'

    def e(s, n):
        return getattr(s, 'e_' + type(n).__name__, s.bad)(n)

    def bad(s, n):
        s.err(n, '不支援 ' + type(n).__name__)

    def e_Constant(s, n):
        v = n.value
        if v is None:
            return 'null'
        if v is True or v is False:
            return 'true' if v else 'false'
        if isinstance(v, str):
            return "'" + v.replace('\\', '\\\\').replace("'", "\\'").replace('\n', '\\n').replace('\r', '\\r').replace('\u2028', '\\u2028') + "'"
        return repr(v)

    def e_Name(s, n):
        return s.name(n.id)

    def e_NamedExpr(s, n):
        return f'({s.name(n.target.id)}={s.e(n.value)})'

    def seq(s, el):
        return '[' + ','.join('...$.it(' + s.e(x.value) + ')' if isinstance(x, ast.Starred) else s.e(x) for x in el) + ']'

    def e_List(s, n):
        return s.seq(n.elts)

    e_Tuple = e_List

    def e_Set(s, n):
        return '$.b_set(' + s.seq(n.elts) + ')'

    def e_Dict(s, n):
        if any(k is None for k in n.keys):
            return '$.dm(' + ','.join(s.e(v) if k is None else f'$.D([[{s.e(k)},{s.e(v)}]])' for k, v in zip(n.keys, n.values)) + ')'
        return '$.D([' + ','.join(f'[{s.e(k)},{s.e(v)}]' for k, v in zip(n.keys, n.values)) + '])'

    def e_JoinedStr(s, n):
        o = []
        for v in n.values:
            if isinstance(v, ast.Constant):
                o.append(s.e(v))
            else:
                sp = s.e(v.format_spec) if v.format_spec else "''"
                o.append(f'$.fmt({s.e(v.value)},{sp})')
        return '(' + '+'.join(["''"] + o) + ')'

    def e_UnaryOp(s, n):
        if isinstance(n.op, ast.Not):
            return '(!' + s.cond(n.operand) + ')'
        a = s.e(n.operand)
        if isinstance(n.op, ast.Invert):
            return f'$.inv({a})'
        return f'(-{a})' if s.kind(n.operand) == 'n' else f'$.neg({a})'

    def e_BoolOp(s, n):
        if s.kind(n) == 'b':
            return s.cond(n)
        a = s.e(n.values[-1])
        for v in reversed(n.values[:-1]):
            if s.kind(v) == 'b':
                c = s.cond(v)
                a = f'({c}?{a}:false)' if isinstance(n.op, ast.And) else f'({c}?true:{a})'
                continue
            t = s.tmp()
            s.sc_fn().temps.append(t)
            a = f'($.t({t}={s.e(v)})?{a}:{t})' if isinstance(n.op, ast.And) else f'($.t({t}={s.e(v)})?{t}:{a})'
        return a

    def sc_fn(s):
        c = s.sc
        while c.kind == 'comp0':
            c = c.parent
        return c

    def e_IfExp(s, n):
        return f'({s.cond(n.test)}?{s.e(n.body)}:{s.e(n.orelse)})'

    def e_Lambda(s, n):
        return s.func(n, None)

    BIN = {ast.Add: ('+', 'add'), ast.Sub: ('-', 'sub'), ast.Mult: ('*', 'mul'), ast.Div: ('/', 'div'), ast.Pow: ('**', 'pow'), ast.FloorDiv: (None, 'fd'), ast.Mod: (None, 'mod'), ast.BitAnd: (None, 'and'), ast.BitOr: (None, 'or'), ast.BitXor: (None, 'xor'), ast.LShift: (None, 'shl'), ast.RShift: (None, 'shr'), ast.MatMult: (None, 'mat')}

    def binop(s, op, a, b, ka, kb):
        o, f = s.BIN[type(op)]
        if ka in ('n', 'b') and kb in ('n', 'b'):
            if o:
                return f'({a}{o}{b})' if o != '**' else f'Math.pow({a},{b})'
            if f == 'fd':
                return f'Math.floor({a}/{b})'
        if o == '+' and ka == kb == 's':
            return f'({a}+{b})'
        return f'$.{f}({a},{b})'

    def e_BinOp(s, n):
        u = ast.unparse(n) if isinstance(n.op, ast.Mod) else ''
        g = re.match(r"int\(hashlib\.sha256\(repr\((.*)\)\.encode\(\)\)\.hexdigest\(\)\[:8\], 16\) % 1000$", u, re.S)
        if g:
            return '$.h1000(' + s.e(ast.parse(g[1], mode='eval').body) + ')'
        if isinstance(n.op, ast.Mod) and s.kind(n.left) == 's':
            return f'$.pct({s.e(n.left)},{s.e(n.right)})'
        return s.binop(n.op, s.e(n.left), s.e(n.right), s.kind(n.left), s.kind(n.right))

    def cmp(s, op, l, r, a, b):
        t = type(op)
        if t in (ast.Is, ast.IsNot):
            q = isinstance(r, ast.Constant) and r.value is None
            return f'({a}{"==" if t is ast.Is else "!="}{"=" if not q else ""}{b})'
        if t in (ast.In, ast.NotIn):
            return ('!' if t is ast.NotIn else '') + f'$.in({a},{b})'
        kl, kr = s.kind(l), s.kind(r)
        prim = kl == 'n' and kr == 'n'
        if t in (ast.Eq, ast.NotEq):
            if prim or (kl == 's' or kr == 's'):
                return f'({a}{"===" if t is ast.Eq else "!=="}{b})'
            return f'$.{"eq" if t is ast.Eq else "ne"}({a},{b})'
        o = {ast.Lt: ('<', 'lt'), ast.LtE: ('<=', 'le'), ast.Gt: ('>', 'gt'), ast.GtE: ('>=', 'ge')}[t]
        return f'({a}{o[0]}{b})' if prim else f'$.{o[1]}({a},{b})'

    def e_Compare(s, n):
        if len(n.ops) == 1:
            r = n.comparators[0]
            if isinstance(n.ops[0], (ast.In, ast.NotIn)) and isinstance(r, (ast.Tuple, ast.List, ast.Set)) and isinstance(n.left, ast.Name) and r.elts and all(isinstance(x, ast.Constant) and not isinstance(x.value, bool) for x in r.elts):
                a = s.e(n.left)
                z = '(' + '||'.join(f'{a}==={s.e(x)}' for x in r.elts) + ')'
                return z if isinstance(n.ops[0], ast.In) else '!' + z
            return s.cmp(n.ops[0], n.left, r, s.e(n.left), s.e(r))
        o, l, a = [], n.left, s.e(n.left)
        for i, (op, r) in enumerate(zip(n.ops, n.comparators)):
            b = s.e(r)
            if i < len(n.ops) - 1 and not isinstance(r, (ast.Name, ast.Constant)):
                t = s.tmp()
                s.sc_fn().temps.append(t)
                x = s.cmp(op, l, r, a, f'({t}={b})')
                b = t
            else:
                x = s.cmp(op, l, r, a, b)
            o.append(x if s.kind(ast.Compare(l, [op], [r])) == 'b' else f'$.t({x})')
            l, a = r, b
        return '(' + '&&'.join(o) + ')'

    def e_Attribute(s, n):
        m = s.modof(n.value)
        if m:
            if m == 'numpy':
                return '$.np.' + n.attr
            if m in STD:
                if m == 'math':
                    return {'pi': 'Math.PI', 'log2': '$.np.log2_', 'sqrt': 'Math.sqrt', 'inf': 'Infinity'}[n.attr]
                if m == 'os' and n.attr == 'environ':
                    return '$X.env'
                return f'$.{m}.{n.attr}'
            return f'{s.e(n.value)}.{s.js(n.attr)}'
        if n.attr in METH:
            return f"$.bm({s.e(n.value)},'{n.attr}')"
        if n.attr in ('T', 'shape', 'size'):
            return f'{s.e(n.value)}.{n.attr}'
        return f"$.at({s.e(n.value)},'{n.attr}')"

    def slice(s, x):
        return '$.S(' + ','.join(s.e(v) if v else 'null' for v in (x.lower, x.upper, x.step)) + ')'

    def e_Subscript(s, n):
        a, i = s.e(n.value), n.slice
        if a in ('$.np.c_', '$.np.r_'):
            return f'{a}({s.args(i.elts)})'
        if isinstance(i, ast.Slice):
            return '$.sl(' + a + ',' + ','.join(s.e(v) if v else 'null' for v in (i.lower, i.upper, i.step)) + ')'
        if isinstance(i, ast.Tuple) and any(isinstance(x, ast.Slice) or isinstance(x, ast.Constant) and x.value is None for x in i.elts):
            return f'$.nd({a},[' + ','.join(s.slice(x) if isinstance(x, ast.Slice) else s.e(x) for x in i.elts) + '])'
        if isinstance(i, ast.Constant) and isinstance(i.value, str):
            return f'$.gk({a},{s.e(i)})'
        return f'$.ix{"t" if isinstance(i, ast.Tuple) else ""}({a},{s.e(i)})'

    # ---------- 迴圈和推導式 ----------
    def bind(s, t, v, decl, out):
        """把 v（JS 式子）放進目標 t。decl：'const ' 或空（變數已經宣告在函式開頭）"""
        if isinstance(t, ast.Name):
            out.append(f'{decl}{s.name(t.id)}={v};')
        elif isinstance(t, (ast.Tuple, ast.List)):
            u = s.tmp()
            out.append(f'const {u}=$.u({v});')
            for i, x in enumerate(t.elts):
                if isinstance(x, ast.Starred):
                    r = len(t.elts) - i - 1
                    s.bind(x.value, f'{u}.slice({i}{",-" + str(r) if r else ""})', decl, out)
                else:
                    s.bind(x, f'{u}[{i}]' if not any(isinstance(y, ast.Starred) for y in t.elts[:i]) else f'{u}[{u}.length-{len(t.elts) - i}]', decl, out)
        else:
            s.store(t, v, out)

    def loop(s, tgt, it, decl, inner):
        """一層 for。inner() 回傳裡面的程式。it 已經在外層算好。"""
        o = []
        if isinstance(it, ast.Call) and isinstance(it.func, ast.Name) and not s.find(it.func.id) and it.func.id == 'range' and isinstance(tgt, ast.Name) and len(it.args) < 3 and not it.keywords:
            a = s.e(it.args[0]) if len(it.args) == 2 else '0'
            i, m = s.tmp(), s.tmp()
            h = f'for(let {i}={a},{m}={s.e(it.args[-1])};{i}<{m};{i}++){{'
            return h, lambda: (s.bind(tgt, i, decl, o), ''.join(o))[1]
        if isinstance(it, ast.Call) and isinstance(it.func, ast.Name) and not s.find(it.func.id) and it.func.id == 'enumerate' and isinstance(tgt, ast.Tuple) and len(it.args) == 1 and isinstance(tgt.elts[0], ast.Name):
            a, i = s.tmp(), s.tmp()
            h = f'for(let {a}=$.it({s.e(it.args[0])}),{i}=0;{i}<{a}.length;{i}++){{'
            return h, lambda: (s.bind(tgt.elts[0], i, decl, o), s.bind(tgt.elts[1], f'{a}[{i}]', decl, o), ''.join(o))[2]
        a, i = s.tmp(), s.tmp()
        h = f'for(let {a}=$.it({s.e(it)}),{i}=0;{i}<{a}.length;{i}++){{'
        return h, lambda: (s.bind(tgt, f'{a}[{i}]', decl, o), ''.join(o))[1]

    def comp(s, gens, body, pre='', post=''):
        """推導式：包在箭頭函式裡，body() 在最裡層產生程式"""
        old = s.sc
        o, z = '', 0
        for i, g in enumerate(gens):
            it = s.loop(g.target, g.iter, 'const ', None)
            if i and s.sc.temps:
                o += ''.join(f'let {v};' for v in s.sc.temps)
                s.sc.temps = []
            sc = Scope('comp', s.sc)
            ns, _, _ = bound([ast.For(g.target, ast.Constant(0), [], [])])
            sc.names = {k: s.js(k) for k in ns}
            if isinstance(g.iter, ast.Call) and isinstance(g.iter.func, ast.Name) and not old.kind == '?' and g.iter.func.id == 'range' and isinstance(g.target, ast.Name):
                sc.num = {g.target.id}
            if isinstance(g.iter, ast.Call) and isinstance(g.iter.func, ast.Name) and g.iter.func.id == 'enumerate' and isinstance(g.target, ast.Tuple) and isinstance(g.target.elts[0], ast.Name):
                sc.num = {g.target.elts[0].id}
            s.sc = sc
            x = it[0] + it[1]()
            z += 1
            for c in g.ifs:
                x += f'if({s.cond(c)}){{'
                z += 1
            t = ''.join(f'let {v};' for v in sc.temps)
            o += x if not sc.temps else x[:len(it[0])] + t + x[len(it[0]):]
            sc.temps = []
            last = sc
        x = body()
        o += ''.join(f'let {v};' for v in last.temps) + x + '}' * z
        s.sc = old
        return f'(()=>{{{pre}{o}{post}}})()'

    def e_ListComp(s, n):
        return s.comp(n.generators, lambda: f'$r.push({s.e(n.elt)});', 'const $r=[];', 'return $r;')

    e_GeneratorExp = e_ListComp

    def e_SetComp(s, n):
        return s.comp(n.generators, lambda: f'$r.add({s.e(n.elt)});', 'const $r=$.b_set();', 'return $r;')

    def e_DictComp(s, n):
        return s.comp(n.generators, lambda: f'$r.set({s.e(n.key)},{s.e(n.value)});', 'const $r=$.D();', 'return $r;')

    # ---------- 呼叫 ----------
    def args(s, a):
        return ','.join('...$.it(' + s.e(x.value) + ')' if isinstance(x, ast.Starred) else s.e(x) for x in a)

    def kwd(s, kw):
        """具名參數變成一個 Dict"""
        p = [k for k in kw if k.arg]
        st = [k for k in kw if not k.arg]
        d = '$.D([' + ','.join(f"['{k.arg}',{s.e(k.value)}]" for k in p) + '])'
        return f'$.dm({",".join(([d] if p else []) + [s.e(k.value) for k in st])})' if st else d

    def table(s, n, names, skip=0):
        """依表把具名參數排回位置"""
        if not n.keywords:
            return s.args(n.args)
        a = [s.e(x) for x in n.args]
        for k in n.keywords:
            if k.arg not in names:
                s.err(n, '不認得的參數 ' + str(k.arg))
            i = names.index(k.arg) - skip
            while len(a) <= i:
                a.append('undefined')
            a[i] = s.e(k.value)
        return ','.join(a)

    def e_Call(s, n):
        f = n.func
        if isinstance(f, ast.Name) and not s.find(f.id):
            return s.builtin(f.id, n)
        if isinstance(f, ast.Attribute):
            m = s.modof(f.value)
            if m == 'numpy':
                return f'$.np.{f.attr}({s.table(n, NPK.get(f.attr, []))})'
            if m == 'json':
                if f.attr == 'load':
                    return f'$X.jload({s.e(n.args[0])})'
                if f.attr == 'dump':
                    return f'$X.jdump({s.e(n.args[0])},{s.e(n.args[1])})'
                if f.attr == 'dumps':
                    return f'$.dumps({s.e(n.args[0])},{"true" if any(k.arg == "sort_keys" for k in n.keywords) else "false"})'
            if m == 'math':
                g = {'ceil': 'Math.ceil', 'log': '$.log', 'log2': 'Math.log2', 'sqrt': 'Math.sqrt', 'sin': 'Math.sin', 'cos': 'Math.cos', 'asin': 'Math.asin', 'exp': 'Math.exp', 'radians': '$.rad', 'floor': 'Math.floor', 'dist': '$.dist', 'isqrt': '$.isqrt', 'hypot': 'Math.hypot'}[f.attr]
                return f'{g}({s.args(n.args)})'
            if m == 're':
                return f'$.re.{f.attr}({s.table(n, ["p", "r", "s", "count"] if f.attr == "sub" else ["p", "s", "flags"])})'
            if m == 'csv':
                return f"$.csv.{f.attr}({s.e(n.args[0])},{s.e(n.keywords[0].value) if n.keywords else chr(39) + ',' + chr(39)})"
            if m == 'sys' and f.attr == 'exit':
                return '$.exit()'
            if m in STD:
                return f'$.{m}.{f.attr}({s.args(n.args)})'
            if m:
                return s.call(f'{s.e(f.value)}.{s.js(f.attr)}', n)
            u = ast.unparse(f)
            if u == 'os.environ.get':
                return f'$X.env.get({s.args(n.args)})'
            if u.startswith('os.path.'):
                return '0' if f.attr == 'getsize' else f'$X.{f.attr}({s.args(n.args)})'
            if u.startswith('dict.fromkeys'):
                return f'$.fromkeys({s.args(n.args)})'
            if u == 'str.maketrans':
                return f'$.maketrans({s.args(n.args)})'
            if u.startswith('np.random.'):
                return '$.b_noseed()'
            if f.attr in METH:
                if f.attr == 'update' and n.keywords:
                    return f'$.m_update({s.e(f.value)},{(s.e(n.args[0]) + ",") if n.args else ""}{s.kwd(n.keywords)})'
                a = s.table(n, MK.get(f.attr, [])) if n.keywords else s.args(n.args)
                return f'$.m_{f.attr}({s.e(f.value)}{"," + a if a else ""})'
            o = s.e(f.value)
            if n.keywords:
                return f"$.kwm({o},'{f.attr}',[{s.args(n.args)}],{s.kwd(n.keywords)})"
            return f'{o}.{f.attr}({s.args(n.args)})'
        return s.call(s.e(f), n)

    def call(s, f, n):
        if n.keywords:
            return f'$.kw({f},[{s.args(n.args)}],{s.kwd(n.keywords)})'
        return f'{f}({s.args(n.args)})'

    def builtin(s, k, n):
        a, kw = n.args, {x.arg: x.value for x in n.keywords}
        gen = a and isinstance(a[0], (ast.GeneratorExp, ast.ListComp))
        if k == 'print':
            return 'undefined'
        if k in ('any', 'all'):
            if gen:
                g = a[0]
                return s.comp(g.generators, lambda: f'if({"" if k == "any" else "!"}{s.cond(g.elt)})return {"true" if k == "any" else "false"};', '', f'return {"false" if k == "any" else "true"};')
            return f'$.b_{k}({s.e(a[0])})'
        if k == 'next':
            g = a[0]
            if not gen:
                s.err(n, 'next')
            d = s.e(a[1]) if len(a) > 1 else '$.stop()'
            return s.comp(g.generators, lambda: f'return {s.e(g.elt)};', '', f'return {d};')
        if k in ('max', 'min'):
            if 'key' in kw or 'default' in kw:
                if len(a) > 1:
                    s.err(n, 'max')
                return f'$.b_{k}k({s.e(a[0])},{s.e(kw["key"]) if "key" in kw and ast.unparse(kw["key"]) != "None" else "null"}{"," + s.e(kw["default"]) if "default" in kw else ""})'
            if len(a) == 1 and not isinstance(a[0], ast.Starred):
                return f'$.b_{k}({s.e(a[0])})'
            if len(a) == 1:
                return f'$.b_{k}({s.e(a[0].value)})'
            if all(s.kind(x) == 'n' for x in a):
                return f'Math.{k}({s.args(a)})'
            if len(a) == 2 and not any(isinstance(x, ast.Starred) for x in a):
                return f'$.{k}2({s.args(a)})'
            return f'$.b_{k}([{s.args(a)}])'
        if k == 'sorted':
            return f'$.b_sorted({s.e(a[0])},{s.e(kw["key"]) if "key" in kw else "null"},{s.e(kw["reverse"]) if "reverse" in kw else "false"})'
        if k == 'dict':
            if a or any(x.arg is None for x in n.keywords):
                return f'$.dm({",".join([s.e(x) for x in a] + ([s.kwd(n.keywords)] if n.keywords else []))})'
            return s.kwd(n.keywords)
        if k == 'isinstance':
            t = a[1]
            t = [ast.unparse(x) for x in t.elts] if isinstance(t, ast.Tuple) else [ast.unparse(t)]
            return f'$.isi({s.e(a[0])},{t!r})'
        if k == 'open':
            m = s.e(a[1]) if len(a) > 1 else "'r'"
            return f'$X.open({s.e(a[0])},{m})'
        if k == 'ord':
            return f'{s.e(a[0])}.charCodeAt(0)'
        if k == 'chr':
            return f'String.fromCharCode({s.e(a[0])})'
        if k == 'bool':
            return s.cond(a[0])
        if k == 'type':
            return f'$.type({s.e(a[0])})'
        if k in ('ValueError', 'KeyError'):
            return f'new Error({s.args(a)})'
        if k in ('len', 'int', 'float', 'str', 'abs', 'round', 'sum', 'set', 'frozenset', 'list', 'tuple', 'range', 'enumerate', 'zip', 'map', 'reversed', 'Counter', 'defaultdict', 'deque', 'repr', 'bin', 'sha256', 'divmod', 'iter', 'isqrt'):
            return f'$.b_{k}({s.args(a)})'
        s.err(n, '不認得的函式')

    # ---------- 函式 ----------
    def func(s, n, name, method=False, static=False):
        A = n.args
        ps = [a.arg for a in A.posonlyargs + A.args]
        lam = isinstance(n, ast.Lambda)
        body = [ast.Return(n.body)] if lam else n.body
        ast.fix_missing_locations(n)
        pre, D = [], [None] * (len(ps) - len(A.defaults)) + list(A.defaults)
        dv = []
        for d in D:
            if d is None:
                dv.append(None)
            elif isinstance(d, ast.Constant) or isinstance(d, ast.UnaryOp) and isinstance(d.operand, ast.Constant):
                dv.append(s.e(d))
            else:
                t = s.tmp()
                pre.append((t, s.e(d)))
                dv.append(t)
        self_ = ps.pop(0) if method and not static else None
        if self_:
            dv.pop(0)
        old = s.sc
        sc = s.sc = Scope('fn', old)
        ns, g, mods = bound(body)
        al = ps + ([A.vararg.arg] if A.vararg else []) + ([A.kwarg.arg] if A.kwarg else []) + ([self_] if self_ else [])
        loc = [k for k in ns if k not in al]
        sc.names = {k: s.js(k) for k in al + loc}
        sc.mods = mods
        s.infer(sc, body, al)
        if not lam and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
            body = body[1:]
        if lam and not A.kwarg:
            b = s.e(n.body)
            x = b if not sc.temps else f'{{let {",".join(sc.temps)};return {b}}}'
            if not sc.temps and b.startswith('{'):
                x = f'({b})'
        else:
            b = s.body(body)
            z = loc + []
            h = (f'let {",".join(sc.names[k] for k in z)};' if z else '') + (f'let {",".join(sc.temps)};' if sc.temps else '')
            if self_:
                h = f'const {sc.names[self_]}=this;' + h
            if A.kwarg:
                h = f'const {sc.names[A.kwarg.arg]}=$.tk();' + h
            x = '{' + h + b + '}'
        P = ','.join(sc.names[p] + (f'={d}' if d is not None else '') for p, d in zip(ps, dv)) + (((',' if ps else '') + '...' + sc.names[A.vararg.arg]) if A.vararg else '')
        s.sc = old
        meta = f'[{",".join(chr(39) + p + chr(39) for p in ps)}],{"true" if A.kwarg else "false"}'
        if method:
            return P, x, meta, pre
        if lam:
            r = f'({P})=>{x}'
            if A.kwarg or A.defaults:
                r = f'$.fn({r},{meta})'
            else:
                r = f'({r})'
        else:
            r = f'$.fn(function({P}){x},{meta})'
        if pre:
            r = f'(({",".join(t for t, _ in pre)})=>{r})({",".join(v for _, v in pre)})'
        return r

    # ---------- 敘述 ----------
    def body(s, B):
        return ''.join(s.st(x) for x in B)

    def st(s, n):
        return getattr(s, 's_' + type(n).__name__, s.bad)(n) + '\n'

    def store(s, t, v, out):
        if isinstance(t, ast.Name):
            out.append(f'{s.name(t.id)}={v};')
        elif isinstance(t, (ast.Tuple, ast.List)):
            s.bind(t, v, '', out)
        elif isinstance(t, ast.Attribute):
            out.append(f'{s.e(t.value)}.{s.js(t.attr) if s.modof(t.value) else t.attr}={v};')
        elif isinstance(t, ast.Subscript):
            i = t.slice
            a = s.e(t.value)
            if isinstance(i, ast.Slice):
                out.append(f'$.setsl({a},{",".join(s.e(x) if x else "null" for x in (i.lower, i.upper, i.step))},{v});')
            elif isinstance(i, ast.Tuple) and any(isinstance(x, ast.Slice) or isinstance(x, ast.Constant) and x.value is None for x in i.elts):
                out.append(f'$.setnd({a},[{",".join(s.slice(x) if isinstance(x, ast.Slice) else s.e(x) for x in i.elts)}],{v});')
            else:
                out.append(f'$.set{"t" if isinstance(i, ast.Tuple) else ""}({a},{s.e(i)},{v});')
        else:
            s.err(t, '指派')

    def s_Expr(s, n):
        if isinstance(n.value, ast.Constant):
            return ''
        return s.e(n.value) + ';'

    def s_Pass(s, n):
        return ''

    def s_Assert(s, n):
        return ''

    def s_Global(s, n):
        return ''

    def s_Continue(s, n):
        return 'continue;'

    def s_Break(s, n):
        return (f'{s.brk[-1]}=true;' if s.brk and s.brk[-1] else '') + 'break;'

    brk = []

    def s_Return(s, n):
        return 'return ' + (s.e(n.value) if n.value else 'null') + ';'

    def s_Raise(s, n):
        return 'throw ' + s.e(n.exc) + ';'

    def s_Assign(s, n):
        if ast.unparse(n.targets[0]).startswith('sys.path'):
            return ''
        o = []
        if len(n.targets) == 1:
            t = n.targets[0]
            if isinstance(t, ast.Tuple) and isinstance(n.value, ast.Tuple) and len(t.elts) == len(n.value.elts) and not any(isinstance(x, ast.Starred) for x in t.elts + n.value.elts):
                k = [s.tmp() for _ in t.elts]
                o.append('const ' + ','.join(f'{a}={s.e(v)}' for a, v in zip(k, n.value.elts)) + ';')
                for a, x in zip(k, t.elts):
                    s.store(x, a, o)
                return '{' + ''.join(o) + '}'
            s.store(t, s.e(n.value), o)
            return o[0] if len(o) == 1 else '{' + ''.join(o) + '}'
        k = s.tmp()
        o.append(f'const {k}={s.e(n.value)};')
        for t in n.targets:
            s.store(t, k, o)
        return '{' + ''.join(o) + '}'

    def s_AugAssign(s, n):
        t, kv = n.target, s.kind(n.value)
        f = {ast.Add: 'iadd', ast.Sub: 'isub', ast.Mult: 'imul', ast.BitOr: 'ior', ast.Div: 'idiv', ast.BitAnd: 'iand'}.get(type(n.op))
        v = s.e(n.value)

        def op(a, ka):
            if ka in ('n', 'b') and kv in ('n', 'b') or not f:
                return s.binop(n.op, a, v, ka, kv)
            return f'$.{f}({a},{v})'
        if isinstance(t, ast.Name):
            a = s.name(t.id)
            return f'{a}={op(a, s.kind(t))};'
        if isinstance(t, ast.Attribute):
            a = f'{s.e(t.value)}.{t.attr}'
            return f'{a}={op(a, None)};'
        i = t.slice
        a, b = s.tmp(), s.tmp()
        if isinstance(i, ast.Slice):
            s.err(n, '切片累加')
        if isinstance(i, ast.Tuple) and any(isinstance(x, ast.Slice) for x in i.elts):
            z = '[' + ','.join(s.slice(x) if isinstance(x, ast.Slice) else s.e(x) for x in i.elts) + ']'
            return f'{{const {a}={s.e(t.value)},{b}={z};$.setnd({a},{b},{op(f"$.nd({a},{b})", None)});}}'
        q = 't' if isinstance(i, ast.Tuple) else ''
        return f'{{const {a}={s.e(t.value)},{b}={s.e(i)};$.set{q}({a},{b},{op(f"$.ix{q}({a},{b})", None)});}}'

    def s_Delete(s, n):
        o = ''
        for t in n.targets:
            if not isinstance(t, ast.Subscript):
                s.err(n, 'del')
            o += f'$.del({s.e(t.value)},{s.e(t.slice)});'
        return o

    def s_If(s, n):
        r = f'if({s.cond(n.test)}){{{s.body(n.body)}}}'
        if n.orelse:
            r += 'else ' + (s.st(n.orelse[0]) if len(n.orelse) == 1 and isinstance(n.orelse[0], ast.If) else '{' + s.body(n.orelse) + '}')
        return r

    def s_While(s, n):
        if n.orelse:
            s.err(n, 'while else')
        s.brk = s.brk + [None]
        r = f'while({s.cond(n.test)}){{{s.body(n.body)}}}'
        s.brk = s.brk[:-1]
        return r

    def s_For(s, n):
        h, b = s.loop(n.target, n.iter, '', None)
        fl = s.tmp() if n.orelse else None
        s.brk = s.brk + [fl]
        r = h + b() + s.body(n.body) + '}'
        s.brk = s.brk[:-1]
        if fl:
            r = f'{{let {fl}=false;{r}if(!{fl}){{{s.body(n.orelse)}}}}}'
        return r

    def s_Try(s, n):
        return f'try{{{s.body(n.body)}}}catch($e){{{s.body(n.handlers[0].body)}}}'

    def s_FunctionDef(s, n):
        return f'{s.name(n.name)}={s.func(n, n.name)};'

    def s_ClassDef(s, n):
        o, post = '', ''
        for m in n.body:
            if isinstance(m, (ast.Pass, ast.Expr)):
                continue
            st = any(isinstance(d, ast.Name) and d.id == 'staticmethod' for d in m.decorator_list)
            P, x, meta, pre = s.func(m, m.name, True, st)
            if pre:
                s.err(m, '類別方法的預設值')
            nm = {'__init__': 'constructor'}.get(m.name, m.name)
            o += f'{nm}({P}){x}\n'
            if nm != 'constructor':
                post += f'$.fn({s.js(n.name)}$c.prototype.{nm},{meta});'
        k = s.js(n.name)
        return f'{{class {k}$c{{{o}}}{post}{k}=(...a)=>new {k}$c(...a);}}'

    def s_Import(s, n):
        return ''.join(f'{s.name(a.asname or a.name)}=$X.imp(\'{a.name}\');' for a in n.names if a.name.split('.')[0] not in STD)

    def s_ImportFrom(s, n):
        if n.module in STD:
            return ''
        if n.module.startswith(('scipy', 'rapidfuzz')):
            return ''.join(f'{s.name(a.asname or a.name)}=$.sp.{a.name};' for a in n.names)
        ns = [(a.name, a.asname or a.name) for a in n.names] if n.names[0].name != '*' else [(k, k) for k in s.star(n.module)]
        t = s.tmp()
        return f'{{const {t}=$X.imp(\'{n.module}\');' + ''.join(f'{s.name(b)}={t}.{s.js(a)};' for a, b in ns) + '}'

    def star(s, m):
        return [k for k in s.tops[m][0] if not k.startswith('_') and s.tops[m][1].get(k) not in STD]

    def run(s):
        B = s.tree.body
        ns, _, mods = bound(B)
        for x in ast.walk(s.tree):
            if isinstance(x, ast.ImportFrom) and x.names[0].name == '*':
                ns += s.star(x.module)
                mods.update({k: v for k, v in s.tops[x.module][1].items() if not k.startswith('_')})
        std = {k for k, v in mods.items() if v in STD}
        for x in B:
            if isinstance(x, ast.ImportFrom) and x.module in STD:
                std |= {a.asname or a.name for a in x.names}
        ns = [k for k in dict.fromkeys(ns) if k not in std or k in mods]
        sc = s.sc = Scope('mod')
        sc.names = {k: s.js(k) for k in ns}
        sc.mods = mods
        s.infer(sc, B, ())
        b = s.body(B)
        loc = [k for k in ns if mods.get(k) not in STD]
        ex = ','.join(f"{sc.names[k]}:[()=>{sc.names[k]},$v=>{{{sc.names[k]}=$v}}]" for k in loc)
        return f"MODS['{s.mod}']=($X,$)=>{{'use strict';let {','.join(sc.names[k] for k in loc)};{'let ' + ','.join(sc.temps) + ';' if sc.temps else ''}\n$X.exp('{s.mod}',{{{ex}}});\n{b}}};\n"


def main(out, files):
    S, tops = {}, {}
    for f in files:
        m = os.path.basename(f)[:-3]
        S[m] = open(f, encoding='utf-8').read()
        ns, _, mods = bound(ast.parse(S[m]).body)
        tops[m] = (ns, mods)
    for m in S:                                       # from words import * 也會帶進那邊匯入的東西
        for x in ast.parse(S[m]).body:
            if isinstance(x, ast.ImportFrom) and x.names[0].name == '*':
                tops[m] = (list(dict.fromkeys(tops[m][0] + [k for k in tops[x.module][0] if not k.startswith('_')])), {**{k: v for k, v in tops[x.module][1].items() if not k.startswith('_')}, **tops[m][1]})
    o = '// 由 py2js.py 從 Python 翻過來，不要直接改這個檔。改 Python 以後重跑一次。\nconst MODS={};\n'
    for m in S:
        o += T(m, S[m], tops).run()
    open(out, 'w', encoding='utf-8').write(o)
    print(out, len(o.encode()) // 1024, 'KB', len(S), '個模組')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
