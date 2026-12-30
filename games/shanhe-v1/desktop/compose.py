"""Merge the family UI and the v2 receipt adapter into each geography."""
from inputs import HERE
import re

REFERENCE = (HERE/'shared/live.js').read_text('utf8')


def once(src, old, new):
    if src.count(old) != 1:
        raise ValueError(f'Expected one anchor {old!r}, found {src.count(old)}')
    return src.replace(old,new)


def section(src, left, right):
    start = src.index(left)
    return src[start:src.index(right,start+len(left))]


def storage(src, region):
    # Preserve the delivered local travel, appearance and data bridges.
    src = re.sub(r'    KEY = [^\n]+', "    KEY = () => 'dee.live.v2.' + historyId,", src,count=1)
    src = once(src, "sig = 'base',", "sig = 'base', historyId = null, previous = null, readOnly = true,")
    save = section(REFERENCE,'  function historyKey(', '  const seats =')
    save = once(save,'world: origin.world', "region: '" + region + "' + ':' + (window.Region?.id || window.LAND?.id || ''),\n      world: origin.world")
    save = once(save,'ae87b747f70784c3163d6d3c798a41d0ff1bc172','shanhe-20261230')
    src = once(src,section(src,'  const save =','seats = new Map()'),save+'  const ')
    src = once(src,'async function load(raw)','async function load(raw, origin = {})')
    for start,end in [('    const n = window.RuleStore?.now();','    paintAll();'),
                      ("} else if (m.op === 'receipt')","} else if (m.op === 'map')")]:
        src = once(src,section(src,start,end),section(REFERENCE,start,end))
    if 'slice(-240)' in src or 'book.r = before' not in src:
        raise ValueError('Incomplete receipt port')
    return src


def kin_people(s, ref):
    if 'function kin(' in s:
        return s
    names = section(s,'      nm = (q) => {','\n      };')
    names = names.replace('const s = Q ?', 'const s = q.alien ? out(q) : Q ?')
    if 'if (RW)' in names:
        names = '      RW = window.Region?.of(c)?.who,\n' + names
    additions = section(ref,'  function namer(', '  function person(')
    additions = once(additions,section(additions,'      nm = (q) => {','\n      },\n      sur ='),names)
    additions = once(additions,'N.nm({ g: id,','N.nm({ sex: n.sex, g: id,')
    s = once(s,'  function person(', additions+'  function person(')
    return once(s,'ROLE, TITLE, person, draw,','ROLE, TITLE, person, lineage, kin, draw,')


def integrate(page, family, region, root):
    def get(name):
        return page[name].decode()
    def ref(name):
        return family[name].decode()
    page['kin_core.js'] = (HERE/'kin/kin_core.js').read_bytes()
    clan = (HERE/'kin/clan.js').read_text('utf8')
    if region == 'west':
        clan = once(clan,"fetch('farewell.json')","fetch(Region.url('farewell.json'))")
    page['clan.js'] = clan.encode()
    page['people.js'] = kin_people(get('people.js'), ref('people.js')).encode()
    app = get('app.js')
    if 'const kinAt =' not in app:
        func = section(ref('app.js'),'  const kinAt =','  function me(q')
        if region == 'ee':
            func = once(func, 'fam: CU.F[c] > 0', 'fam: CU.F[c]')
        if region == 'meso':
            func = once(func,'sty: D.P[c].y,','sty: MESO_STY[D.P[c].y], sty0: D.P[c].y, yr: y,')
        app = once(app,'  function me(q',func+'  function me(q')
        app = once(app,'    personAt,','    personAt, kinAt, lookY: (c, y) => snap(qOf(y)).k[c],')
    page['app.js'] = app.encode()
    live = storage(get('live.js'),region)
    if 'function faceL(' not in live:
        live = once(live,"'e' : '', p.g, Math.round","'e' : '', p.kid || p.g, Math.round")
        live = once(live,'if (hud) A.hud();', 'if (hud) A.hud(); window.Clan?.face();')
        face = section(ref('live.js'),'  function faceL(', '  /** 人物視窗')
        live = once(live,'  let S3 = null;',face+'  let S3 = null;')
        live = once(live,'panel, face3, stage,','panel, face3, faceL, stage,')
        live = live.replace('traits: p.traits,','traits: p.traits || [],')
    page['live.js'] = live.encode()
    shell = get('shell.js')
    if '看整棵家族樹' not in shell:
        target = 'f.before(act([[`看${A.cn(c)}`'
        shell = once(shell,target,"f.before(act([['看整棵家族樹', () => Clan.open({ c, r, g: p.g, y }), 'hot'], [`看${A.cn(c)}`")
    page['shell.js'] = shell.encode()
    html = get('index.html').replace('<script src="../regions.js"></script>', '')
    if 'src="clan.js"' not in html:
        html = once(html,'<script src="app.js">','<script src="kin_core.js"></script><script src="clan.js"></script><script src="app.js">')
    styles = ref('shell.css').split('/* ---- 家族樹（clan.js） ---- */')[1].splitlines()[:7]
    if '家族樹（clan.js）' not in page.get('shell.css',b'').decode():
        html = once(html,'</head>', '<style>\n' + '\n'.join(styles) + '\n</style></head>')
    script = f'<script src="{root}atlas.js" data-map="{region}"></script>'
    marker = '<meta charset="utf-8">'
    html = html.replace('<meta charset="utf-8"/>',marker)
    page['index.html'] = once(html,marker,marker+script).encode()
    page['human.html'] = once(get('human.html'),marker,marker+script.replace('data-map=', 'data-person data-map=')).encode()
