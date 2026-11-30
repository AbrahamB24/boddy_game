"""Shell turtle line (3 stages) from the user's voxel sheet (2026-11-24): a cute green sea turtle with a plated brown shell (Stufe 1),
the same body with a mossy, sprouting shell and longer flippers (Stufe 2), a big olive tortoise with scaly legs, a moss-grown dome shell,
ferns and a piece of bark on its back (Stufe 3).

    blender --background --python tool/blender/turtle.py -- --out docs/renders/monsters/turtle_vN [--stages 0,1,2] [--views front,q,side,back] --samples 12 --size 360
    --views none  voxelises and saves <out>/vox_sN.blend;  --cached  renders from that file (1 s/view)

Axes: x = forward, y = sideways, z = up, ground z = 0. Scale: 1 unit = 64 voxels (depth 8); the sheet's voxel counts match when the shell is
.72 / .82 / 1.05 long. Groups: body (shell + belly), head, eye_p/n, fl_p/n (front flippers / legs), rl_p/n (rear), tail.
The shell is ONE procedural mesh (shell()): a super-elliptic dome whose faces are assigned to scutes (Voronoi cells in plan view), grooves,
marginals, rim and moss patches, so the plate pattern is real voxel colour, not geometry.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import griffin as gr  # noqa: E402
import owl as ow  # noqa: E402
import phoenix as ph  # noqa: E402
import pro_kit as K  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402

V = Vector
SE = gr.SE
FAST = False
DEPTH = int(os.environ.get('TU_DEPTH', '8'))

# compare cameras: (azimuth deg from +x towards +y, elevation deg). side/q look from -y so the head is on the right of the image.
CAMS = dict(front=(0, 20), side=(-90, 20), back=(180, 22), q=(-40, 28))
CAM_EL = {0: dict(front=24, side=18, back=22, q=30), 1: dict(front=26, side=20, back=24, q=30), 2: dict(front=14, side=12, back=14, q=16)}


import json
try:
    CAM_FIT = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'turtle_cams.json')))
except Exception:
    CAM_FIT = {}


# ---------------------------------------------------------------------------------------------------------------- noise
def _h(i, j, k, seed):
    n = math.sin(i * 127.1 + j * 311.7 + k * 74.7 + seed * 19.19) * 43758.5453
    return n - math.floor(n)


def vnoise(x, y, z, seed=0):
    i, j, k = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = x - i, y - j, z - k
    fx, fy, fz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)

    def L(a, b, t):
        return a + (b - a) * t
    c = [[[_h(i + di, j + dj, k + dk, seed) for dk in (0, 1)] for dj in (0, 1)] for di in (0, 1)]
    return L(L(L(c[0][0][0], c[0][0][1], fz), L(c[0][1][0], c[0][1][1], fz), fy), L(L(c[1][0][0], c[1][0][1], fz), L(c[1][1][0], c[1][1][1], fz), fy), fx)


def fbm(x, y, z, seed=0):
    return vnoise(x, y, z, seed) * .58 + vnoise(x * 2.1, y * 2.1, z * 2.1, seed + 7) * .29 + vnoise(x * 4.3, y * 4.3, z * 4.3, seed + 13) * .13


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------------------------------------------- shell
def voro(u, v, seeds, ku=1.0, kv=1.0):
    best, second, bi = 1e9, 1e9, 0
    for i, (su, sv) in enumerate(seeds):
        d = math.hypot((u - su) * ku, (v - sv) * kv)
        if d < best:
            second, best, bi = best, d, i
        elif d < second:
            second = d
    return bi, second - best


def hex_seeds(cols, pitch, nrow, start):
    """Hex-staggered scute centres: cols = list of |v| columns (0 = centre column, mirrored), rows staggered by half a pitch per column."""
    out = []
    for ci, v in enumerate(cols):
        off = (ci % 2) * pitch * .5
        for r in range(nrow - (ci % 2)):
            u = start - off - pitch * r
            out.append((u, v))
            if v:
                out.append((u, -v))
    return out


def densify(prof, n):
    """Polyline (rho, z, tag) resampled to about n points (tags kept per segment)."""
    seg = []
    tot = 0
    for p, q in zip(prof, prof[1:]):
        ln = math.hypot((q[0] - p[0]) * .35, q[1] - p[1]) + 1e-6
        seg.append(ln)
        tot += ln
    out = []
    for (p, q), ln in zip(zip(prof, prof[1:]), seg):
        k = max(1, int(round(n * ln / tot)))
        for i in range(k):
            t = i / k
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, p[2]))
    out.append((prof[-1][0], prof[-1][1], prof[-1][2]))
    return out


def shell(b, cfg):
    """Procedural carapace. cfg: a, b (half length/width), cx, zc (displacement centre z), n (super-ellipse exponent), prof [(rho, z, tag)],
    seeds, gw (groove width), marg (sectors per full turn), moss (thr, sc, seed, h, bonus_groove, bonus_marg) or None, mats, na, ku/kv."""
    a, bw, cx, zc = cfg['a'], cfg['b'], cfg.get('cx', 0.0), cfg['zc']
    nn, NA = cfg.get('n', 2.4), cfg.get('na', 88)
    zf, fl = cfg.get('zflat', .27), cfg.get('flat', 1.0)
    prof = [(r_, (zf + (z_ - zf) * fl) if z_ > zf else z_, t_) for r_, z_, t_ in cfg['prof']]
    prof = densify(prof, cfg.get('np', 70))
    seeds, gw = cfg['seeds'], cfg.get('gw', .06)
    NM = cfg.get('marg', 24)
    moss = cfg.get('moss')
    shades = cfg.get('shades', ('sc1', 'sc2', 'sc3'))
    mg_shades = cfg.get('mg_shades', ('mg1', 'mg2'))
    mnames = []

    def mid(name):
        if name not in mnames:
            mnames.append(name)
        return mnames.index(name)

    def sup(c):
        return math.copysign(abs(c) ** (2.0 / nn), c)

    def plan(rho, al):
        return V((cx + a * rho * sup(math.cos(al)), bw * rho * sup(math.sin(al)), 0))

    def groove_at(u, v, rho, tag, al):
        if tag == 'dome':
            i, dd = voro(u, v, seeds, cfg.get('ku', 1.0), cfg.get('kv', 1.0))
            return dd < gw, i
        sec = (al / (2 * math.pi)) * NM
        fr = sec - math.floor(sec)
        return (fr < .10 or fr > .90), int(sec)

    ledge = {}
    for _i, (p_, q_) in enumerate(zip(prof, prof[1:])):
        ledge[_i] = abs(q_[1] - p_[1]) < .35 * abs(q_[0] - p_[0]) * a and q_[2] == 'dome' and p_[2] == 'dome'

    def mfield(P, u, v, rho, tag, al, pi=-1):
        if not moss:
            return 0.0
        thr, sc, seed, h, bg, bm_ = moss
        f = fbm(P.x * sc, P.y * sc, P.z * sc, seed)
        gv, _ = groove_at(u, v, rho, tag, al)
        if tag == 'dome':
            _, dd = voro(u, v, seeds, cfg.get('ku', 1.0), cfg.get('kv', 1.0))
            f += bg * (1 - smooth(0, gw * 3.5, dd))
            if cfg.get('wave'):
                w_ = cfg['wave']
                f += .22 * smooth(.80, .90, rho) * (.6 + .4 * math.sin(7 * al + 1.1))
        elif tag == 'marg':
            f += bm_
            if cfg.get('wave'):                                           # wavy moss collar: two sines along the marginal band (thicker / thinner, irregular)
                w_ = cfg['wave']
                rc_ = w_[0] + w_[1] * math.sin(5 * al + .7) + w_[2] * math.sin(11 * al + 2.1) + w_[3] * math.sin(17 * al + 4.0)
                f += 1.3 * smooth(-.012, .012, rc_ - rho) - .35
            if cfg.get('collar') and rho < cfg['collar'][0]:
                f += cfg['collar'][1]
        if cfg.get('moss_scute') and tag == 'dome':
            i_, dd_ = voro(u, v, seeds, cfg.get('ku', 1.0), cfg.get('kv', 1.0))
            if _h(i_, 3, 7, moss[2]) < cfg['moss_scute']:
                f += cfg.get('moss_scute_k', .35) * smooth(gw * 1.2, gw * 3.5, dd_)
        f += cfg.get('moss_top', 0.0) * smooth(.2, 1.0, P.z / max(1e-6, cfg['top']))
        if cfg.get('ledge') and tag == 'dome' and pi >= 0:
            f += cfg['ledge'][0] if (ledge.get(pi) or ledge.get(pi - 1)) else cfg['ledge'][1]
        return smooth(thr, thr + .10, f)

    bm = bmesh.new()
    rings, base, mval, lvls = [], [], [], []
    for pi, (rho, z, tag) in enumerate(prof):
        ring, bring, mr_, lvl_ = [], [], [], []
        if rho < 1e-6:
            P0 = V((cx, 0, z))
            vv = bm.verts.new(P0)
            for j in range(NA):
                ring.append(vv)
                bring.append(P0)
                mr_.append(0.0)
        else:
            for j in range(NA):
                al = 2 * math.pi * j / NA
                P = plan(rho, al)
                P.z = z
                u, v = (P.x - cx) / a, P.y / bw
                m = mfield(P, u, v, rho, tag, al, pi)
                d = V((P.x - cx, P.y, (z - zc) * .8))
                d.normalize()
                rel = 0.0
                if cfg.get('relief') and tag == 'dome':                       # embossed plates: interiors stand ~1 voxel above the grooves
                    _, dd0 = voro(u, v, seeds, cfg.get('ku', 1.0), cfg.get('kv', 1.0))
                    rel = cfg['relief'] * smooth(gw * .6, gw * 2.4, dd0)
                dep = 0.0
                lv = 0
                ar = cfg.get('arch')
                if ar and P.x > cx + .05 * a:                                    # head arch: stepped pocket in the front lower edge of the shell
                    zz = max(P.z, ar['zb'])
                    e_ = (P.y / ar['yw']) ** 2 + ((zz - ar['zb']) / max(1e-6, ar['zt'] - ar['zb'])) ** 2
                    if e_ < 1.0 and P.z < ar['zt'] + .02:
                        lv = 1 if e_ > .62 else (2 if e_ > .30 else 3)
                        dep = (0.0, .025, .050, .075)[lv]
                Q = P + d * ((moss[3] * m if moss else 0.0) + rel - dep)
                ring.append(bm.verts.new(Q))
                lvl_.append(lv)
                bring.append(P)
                mr_.append(m)
        rings.append(ring)
        base.append(bring)
        mval.append(mr_)
        lvls.append(lvl_ if lvl_ else [0] * NA)
    # bottom cap pole
    zb = prof[-1][1]
    pole = bm.verts.new(V((cx, 0, zb)))
    rings.append([pole] * NA)
    base.append([V((cx, 0, zb))] * NA)
    mval.append([0.0] * NA)
    lvls.append([0] * NA)
    prof2 = prof + [(prof[-1][0], zb, 'cap')]
    for i in range(len(rings) - 1):
        tag = prof2[i][2]
        for j in range(NA):
            j2 = (j + 1) % NA
            vs = [rings[i][j], rings[i][j2], rings[i + 1][j2], rings[i + 1][j]]
            uniq = []
            for q in vs:
                if q not in uniq:
                    uniq.append(q)
            if len(uniq) < 3:
                continue
            # centroid of the undisplaced plan position
            cs = [base[i][j], base[i][j2], base[i + 1][j2], base[i + 1][j]]
            C = sum(cs, V()) / 4
            rho = (prof2[i][0] + prof2[min(i + 1, len(prof2) - 1)][0]) / 2
            al = (2 * math.pi * (j + .5) / NA)
            u, v = (C.x - cx) / a, C.y / bw
            mm = (mval[i][j] + mval[i][j2] + mval[i + 1][j2] + mval[i + 1][j]) / 4
            alv = max(lvls[i][j], lvls[i][j2], lvls[i + 1][j2], lvls[i + 1][j])
            if tag == 'cap':
                name = 'tan'
            elif tag == 'under':
                name = cfg.get('under_mat', 'tan')
            else:
                gv, idx = groove_at(u, v, rho, tag, al)
                if tag == 'dome':
                    name = 'groove' if gv else shades[(idx * 7 + (idx // 3)) % len(shades)]
                    if cfg.get('centre_light') and not gv and abs(seeds[idx][1]) < .05:
                        name = cfg['centre_light']
                elif tag == 'marg':
                    name = 'groove' if gv else mg_shades[idx % len(mg_shades)]
                else:
                    name = 'rim_g' if gv else 'rim'
                if moss and mm > .5 and not (tag == 'dome' and gv):
                    n2 = fbm(C.x * 9 + 3, C.y * 9, C.z * 9 + 5, moss[2] + 3)
                    name = 'moss3' if n2 > .60 else ('moss1' if n2 < .38 else 'moss2')
            if alv and tag != 'cap':
                name = ('rim', 'sc3', 'mg2')[alv - 1]
            try:
                f = bm.faces.new(uniq if len(uniq) == 4 else uniq)
            except ValueError:
                continue
            f.material_index = mid(name)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = K._mesh('shell', bm)
    for nm in mnames:
        ob.data.materials.append(b.M[nm])
    bpy.context.scene.collection.objects.link(ob)
    ob['grp'] = 'body'
    b.objs.append(ob)
    if cfg.get('band'):
        rim_band(b, cfg, plan)
    return ob


def rim_band(b, cfg, plan):
    """Continuous rolled rim (marginal band) around the whole shell, slightly overhanging, split into marginal plates (alternating shades, dark seams,
    lighter top edge); interrupted only in front where the head comes through the arch. cfg['band'] = (rho, z, w_rho, h)."""
    rho_c, z_c, wr, hr = cfg['band']
    wr = wr / cfg['a']
    NA, NS = 160, 12
    NP = cfg.get('band_plates', 30)
    a, bw, cx = cfg['a'], cfg['b'], cfg.get('cx', 0.0)
    yw = cfg['arch']['yw'] * 1.05 if cfg.get('arch') else 0.0
    bm = bmesh.new()
    mn = []

    def mid(n):
        if n not in mn:
            mn.append(n)
        return mn.index(n)
    rings = []
    for j in range(NA):
        al = 2 * math.pi * j / NA
        ring = []
        for k in range(NS):
            th = 2 * math.pi * k / NS
            P = plan(rho_c + wr * math.cos(th), al)
            P.z = z_c + hr * math.sin(th) * (1.0 if math.sin(th) > 0 else .85)
            ring.append(bm.verts.new(P))
        rings.append(ring)
    for j in range(NA):
        j2 = (j + 1) % NA
        al = 2 * math.pi * (j + .5) / NA
        C = (rings[j][0].co + rings[j2][0].co) / 2
        if yw and C.x > cx + .05 * a and abs(C.y) < yw:
            continue
        sec = al / (2 * math.pi) * NP
        fr = sec - math.floor(sec)
        for k in range(NS):
            k2 = (k + 1) % NS
            th = 2 * math.pi * (k + .5) / NS
            try:
                f = bm.faces.new((rings[j][k], rings[j2][k], rings[j2][k2], rings[j][k2]))
            except ValueError:
                continue
            if fr < .09 or fr > .91:
                nm = 'rimS'
            elif math.sin(th) > .55:
                nm = 'rimT'
            else:
                nm = 'rimA' if int(sec) % 2 == 0 else 'rimB'
            f.material_index = mid(nm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = K._mesh('rimband', bm)
    for nm in mn:
        ob.data.materials.append(b.M[nm])
    bpy.context.scene.collection.objects.link(ob)
    ob['grp'] = 'body'
    b.objs.append(ob)


# ---------------------------------------------------------------------------------------------------------------- parts
def paddle(b, grp, sg, root, tip, wd, thick=.05, m='skin', m2='skin2', n=12, up=.35, wmin=.34, wdir=(-.6, -.1, .75), bend=.03, nr=22, th_k=.5):
    """Flipper as ONE lofted mesh: rounded-rectangle sections along root -> tip, width axis wdir (must be perpendicular to the flipper in the
    side view or it renders as a stick), widest at ~60 %, round tip, slight upward bend. Replaces the old scalloped plate stack."""
    root = V((root[0], sg * root[1], root[2]))
    tip = V((tip[0], sg * tip[1], tip[2]))
    d = tip - root
    ln = d.length
    d = d.normalized()
    wv = V((wdir[0], -sg * wdir[1] if wdir[1] else 0, wdir[2]))
    wv = (wv - d * wv.dot(d)).normalized()
    nv = d.cross(wv).normalized()
    if nv.z < 0:
        nv = -nv
    M = 14
    bm = bmesh.new()
    rings = []
    for i in range(nr + 1):
        t = i / nr
        w = wd * max(wmin, math.sin(math.pi * (.14 + .80 * t)) ** .55)
        if t > .80:
            w *= math.sqrt(max(0.0, 1 - ((t - .80) / .20) ** 2)) * .98 + .02
        th = thick * (1 - th_k * t) * (.35 + .65 * min(1.0, w / (wd * .6)))
        c = root + d * ln * t + nv * bend * math.sin(math.pi * t)
        ring = []
        for k in range(M):
            a = 2 * math.pi * k / M
            ca, sa = math.cos(a), math.sin(a)
            x = math.copysign(abs(ca) ** (2 / 3.2), ca) * w
            y = math.copysign(abs(sa) ** (2 / 3.2), sa) * th
            ring.append(bm.verts.new(c + wv * x + nv * y))
        rings.append(ring)
    for i in range(nr):
        for k in range(M):
            k2 = (k + 1) % M
            bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
    for ring, rev in ((rings[0], True), (rings[-1], False)):
        cv = bm.verts.new(sum((v.co for v in ring), V()) / M)
        for k in range(M):
            f = (ring[k], ring[(k + 1) % M], cv)
            bm.faces.new(f[::-1] if rev else f)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = K._mesh('flip', bm)
    ob = K._put(ob, b.M[m], 0, True)
    ob['grp'] = grp + ('_p' if sg > 0 else '_n')
    b.objs.append(ob)


def se_y(c, r, x, z, p=2.5):
    """Half width (+y) of the head super-ellipsoid at world (x, z)."""
    u, w = (x - c[0]) / r[0], (z - c[2]) / r[2]
    return r[1] * max(0.0, 1 - abs(u) ** p - abs(w) ** p) ** (1 / p)


def eye_new(b, c, r, k, th=46, zf=-.04, p=2.56, proud=.010, wid=.040, hgt=.050, brow=False):
    """Turtle eye built from scratch (2026-11-24): a small DARK oval sitting on the front-lateral corner of the head, flattened along the surface
    normal and only `proud` outside the head, a slightly darker skin rim around it, exactly ONE white highlight voxel at its upper front, and
    optionally a brow bump. Readable from front, 3/4 and side; nothing stands off."""
    t = math.radians(th)
    ez = c[2] + r[2] * zf
    cw = math.sqrt(max(0.0, 1 - abs(zf) ** p)) if abs(zf) < 1 else 0.0            # head section at height zf (super-ellipsoid, e = 2/p)
    ex_ = (math.cos(t) ** (2 / p)) * cw
    ey_ = (math.sin(t) ** (2 / p)) * cw
    for sg in (-1, 1):
        b.grp = 'eye_' + ('p' if sg > 0 else 'n')
        P = V((c[0] + r[0] * ex_, sg * r[1] * ey_, ez))
        n = V((abs(ex_) ** (p - 1) / r[0], sg * abs(ey_) ** (p - 1) / r[1], 0)).normalized()
        up = V((0, 0, 1))
        eul = ph.mr.basis_euler(n, up)
        side = up.cross(n).normalized()                  # along the surface, horizontal (towards the front for the +y eye)
        ctr = P - n * (.030 * k - proud)
        b.E(ctr.x, ctr.y, ctr.z, .020 * k, wid * k * 1.22, hgt * k * 1.16, 'eyerim', eul)            # darker skin rim, flush
        ctr2 = P - n * (.030 * k - proud) + n * .002
        b.E(ctr2.x, ctr2.y, ctr2.z, .030 * k, wid * k, hgt * k, 'dark', eul)
        hl = ctr2 + n * (.030 * k - .001) + up * (hgt * k * .42) + side * (-sg * wid * k * .35 if side.y * sg > 0 else wid * k * .35)
        hl = ctr2 + n * (.030 * k * .80) + V((.22 * wid * k, 0, 0)) + up * (hgt * k * .40)
        b.E(hl.x, hl.y, hl.z, .0125, .0125, .0125, 'white')
        b.grp = 'head'
        if brow:
            bp = P + up * (hgt * k * 1.5) - n * .004
            b.E(bp.x, bp.y, bp.z, .05 * k, .05 * k, .02 * k, 'brow', eul)


def eye_place(c, r, k, zf=-.04):
    """Where the unchanged phoenix eye (owl.eyes) sits flush in the head side: the outer patch ends ~.008 proud of the surface and the dark eye
    pokes ~.01-.02 out FORWARD (front-lateral corner of the head), so nothing stands off sideways (user 2026-11-24). Returns (x, y, z) of the +y eye."""
    best = None
    ez = c[2] + r[2] * zf
    for i in range(16):
        uf = .38 + .016 * i
        ex = c[0] + r[0] * uf
        px = ex - .005 * k
        ys = se_y(c, r, px, ez)
        ey = ys - .134 * k + .008
        u = (ex + .055 * k - c[0]) / r[0]
        w = (ez - c[2]) / r[2]
        v = ey / r[1]
        xs = c[0] + r[0] * max(0.0, 1 - abs(v) ** 2.5 - abs(w) ** 2.5) ** .4
        prot = ex + .055 * k - xs
        sc = min(prot, .02) - .4 * max(0.0, .008 - prot)
        if ey > 0 and (best is None or sc > best[0]):
            best = (sc, ex, ey)
    return (best[1], best[2], ez)


def eyes_t(b, c, r, k, uf=.58, zf=-.04, brow=True):
    """Phoenix eye recipe (dark eye + ONE highlight voxel + small outer patch + brow, same geometry as owl.eyes) scaled by k and sunk so that
    the dark eye is only ~half a voxel proud of the head side: nothing sticks out sideways (user 2026-11-24). Brow = short skin bump above."""
    ex, ez = c[0] + r[0] * uf, c[2] + r[2] * zf
    ys = se_y(c, r, ex, ez)
    ey = ys - .072 * k + .013
    for sg in (-1, 1):
        b.grp = 'eye_' + ('p' if sg > 0 else 'n')
        b.E(ex, sg * ey, ez, .055 * k, .072 * k, .080 * k, 'dark')
        b.E(ex + .045 * k, sg * (ey - .018 * k), ez + .05 * k, .016, .016, .016, 'white')
        b.E(ex - .005 * k, sg * (ey + .015 * k), ez + .005 * k, .040 * k, .062 * k, .070 * k, 'eyewhite')
        b.grp = 'head'
        if brow:
            b.E(ex - .02 * k, sg * (ey - .01 * k), ez + .095 * k, .06 * k, .06 * k, .022 * k, 'brow', (sg * .0, 0, 0))


def head_turtle(b, c, r, ek, nose=0.0, bands=os.environ.get("TU_BANDS", "1") == "1"):
    """Cube-ish rounded green head with stripe terraces on top, tall navy eyes (phoenix recipe) at the front corners of the sides, two nostril dots."""
    b.grp = 'head'
    SE(b, *c, *r, 'skin', e=.78, ez=.80, ex=.80)
    if bands:
        for k, m in enumerate(('skin3', 'skin', 'skin3')):                      # lighter terraces on the crown, like the sheet's stripes
            z = c[2] + r[2] * (.46 + .16 * k)
            SE(b, c[0] - r[0] * .05, 0, z, r[0] * (.84 - .10 * k), r[1] * (.80 - .08 * k), r[2] * .14, m, e=.78)
    if nose:
        SE(b, c[0] + r[0] * .94, 0, c[2] - r[2] * .22, r[0] * .30 * nose, r[1] * .56, r[2] * .34, 'skin', e=.8)
    ek_ = r[1] / .25 * 1.0
    ow.eyes(b, (c[0] + r[0] * .78, r[1] * .44, c[2] - r[2] * .02), ek_, wy=.24 * ek_, pk=.85)                    # phoenix eye recipe 1:1, placed like face() in phoenix3.py
    b.grp = 'head'
    fx = c[0] + r[0] * (.96 + (.34 * nose if nose else 0))
    for sg in (-1, 1):
        b.E(fx, sg * r[1] * .26, c[2] - r[2] * .12, .014, .014, .014, 'dark')


# ---------------------------------------------------------------------------------------------------------------- stages
def hexgrid(pitch=.40, cols=(0.0, .36, .72)):
    return hex_seeds(cols, pitch, 4, .62)


def arch(b, cfg, prof, z_base, head_top, head_w, k=1.0):
    """Head arch (user 2026-11-24, sheet stage 3 front): the front lower edge of the shell does not run straight - three stepped rim rings follow an
    arch that rises over the head (middle higher than the sides), a dark cave under it; the dome above stays one big round shell."""
    zf, fl = cfg.get('zflat', .27), cfg.get('flat', 1.0)
    pts = [(r_, (zf + (z_ - zf) * fl) if z_ > zf else z_) for r_, z_, t_ in prof if t_ != 'under']

    def rho_at(z):
        for (r0, z0), (r1, z1) in zip(pts, pts[1:]):
            if z0 != z1 and min(z0, z1) - 1e-9 <= z <= max(z0, z1) + 1e-9:
                return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
        return pts[-1][0]
    a_, b_, cx = cfg['a'], cfg['b'], cfg.get('cx', 0.0)
    h = head_top + .11 - z_base
    b.grp = 'body'
    for ring in range(3):
        wa = head_w * (1.85 - .22 * ring)
        ha = h * (1.0 - .13 * ring)
        mat = ('rim', 'mg1', 'rim_g')[ring]
        rad = (.044, .036, .030)[ring] * k
        prev = None
        for i in range(25):
            t = math.pi * i / 24
            y = wa * math.cos(t)
            z = z_base - .05 + (ha + .05) * math.sin(t) ** .75
            rho = rho_at(z)
            xs = rho ** 2.5 - abs(y / b_) ** 2.5
            x = cx + a_ * max(xs, 0.0) ** .4 - .024 * ring
            q = V((x, y, z))
            if prev is not None:
                b.L(tuple(prev), tuple(q), rad, rad, mat, seg=6)
            prev = q
    xc = cx + a_ * rho_at(z_base + h * .5) ** 1.0 * .97 - .05
    SE(b, xc, 0, z_base - .02 + h * .5, .03, head_w * 1.0, h * .55, 'rim_g', e=.8)                      # dark cave behind the head


def vine(b, root, L, curl):
    """Small sprout: thin green stalk rising from the shell, bending over at the tip with a leaf pair (sheet stage 2)."""
    b.grp = 'body'
    p = V(root)
    d = V((0, 0, 1))
    n = 6
    for i in range(n):
        t = i / n
        q = p + V((1.1 * curl * t * t, .5 * curl * t, 1.0 - .6 * t * t)).normalized() * (L / n) * 1.0
        b.L(tuple(p), tuple(q), .026, .020, 'fern1', seg=5)
        p = q
    for sgn in (-1, 1):
        b.E(p.x + .02 * curl, p.y + sgn * .028, p.z - .004, .042, .022, .012, 'fern3', (0, 0, sgn * .6))


PARAMS = {
    0: dict(a=.36, b=.325, flat=.78, dz=0.0, hx=.50, hz=.225, hrx=.165, hry=.125, hrz=.125, fx=-.03, fy=.50, fz=.0, fw=.14, rx=-.46, ry=.33, rz=.0, rw=.115, ch=.21, tl=.03),
    1: dict(a=.41, b=.385, flat=.80, dz=0.0, hx=.60, hz=.275, hrx=.20, hry=.15, hrz=.15, fx=-.05, fy=.64, fz=.0, fw=.15, rx=-.54, ry=.38, rz=.0, rw=.125, ch=.25, tl=.03),
}
try:
    for _k, _v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'turtle_params.json'))).items():
        PARAMS[int(_k)].update(_v)
except Exception:
    pass


def tail_wedge(b, root, tip, w0, h0, m, n=7):
    """Tail as a wedge (user 2026-11-25, sheet back/side): wide and tall where it leaves the shell/body, tapering to a point towards the back and down."""
    root, tip = V(root), V(tip)
    seg = (tip - root).length / n
    for i in range(n):
        t = i / (n - 1)
        c = root + (tip - root) * t
        k = 1 - .86 * t
        SE(b, c.x, 0, c.z, seg * .85, max(.012, w0 * k), max(.012, h0 * k), m, e=.55)


def seaturtle(b, st):
    """Stufe 1 / 2: sea turtle. st 0: low plated dome; st 1: same shape, snout, longer flippers, moss + sprouts. PARAMS drive the proportions
    (turtle_opt.py fits them to the sheet silhouettes)."""
    P = PARAMS[st]
    k = P['a'] / (.36 if st == 0 else .41)
    top = .47 if st == 0 else .647
    prof = ([(0, .435, 'dome'), (.3, .432, 'dome'), (.55, .42, 'dome'), (.75, .395, 'dome'), (.87, .358, 'dome'), (.92, .33, 'marg'),
             (.97, .29, 'marg'), (1.02, .275, 'rim'), (1.075, .255, 'rim'), (1.085, .22, 'rim'), (1.0, .192, 'under'), (.9, .190, 'under')] if st == 0 else
            [(0, .59, 'dome'), (.3, .582, 'dome'), (.55, .56, 'dome'), (.75, .52, 'dome'), (.87, .465, 'dome'), (.92, .425, 'marg'),
             (.97, .37, 'marg'), (1.02, .335, 'rim'), (1.075, .31, 'rim'), (1.085, .265, 'rim'), (1.0, .225, 'under'), (.9, .223, 'under')])
    dz = P['dz']
    prof = [(r_, z_ + dz, t_) for r_, z_, t_ in prof]
    cfg = dict(a=P['a'], b=P['b'], cx=.0, zc=.05, n=2.5, zflat=(.30 if st else .27) + dz, flat=P['flat'], top=top + dz, gw=.07, marg=24,
               na=92 if st else 84, np=70 if st else 64, prof=prof, under_mat='rim_g', seeds=hexgrid(.46, (0.0, .42, .84)), centre_light='sc3')
    if st:
        cfg['moss'] = (.64, 6.5, 5, .016, .10, -.25)
        cfg['moss_top'] = .18
        cfg['moss_scute'] = .25
        cfg['moss_scute_k'] = 1.2
        cfg['relief'] = .020
    else:
        cfg['relief'] = .018
    cfg['arch'] = dict(yw=P['hry'] * 1.7, zb=(.27 if st == 0 else .33) + dz, zt=P['hz'] + P['hrz'] + .11)
    cfg['band'] = (1.045, (.262 if st == 0 else .30) + dz, .036 + .006 * st, .034 + .004 * st)
    cfg['under_mat'] = 'tan2'
    shell(b, cfg)
    if st:
        def zs(x, y):
            rho = (abs((x - cfg['cx']) / P['a']) ** 2.5 + abs(y / P['b']) ** 2.5) ** .4
            zf_, fl_ = cfg['zflat'], P['flat']
            pts = [(r_, (zf_ + (z_ - zf_) * fl_) if z_ - dz > .30 else z_) for r_, z_, t_ in prof]
            for (r0_, z0_), (r1_, z1_) in zip(pts, pts[1:]):
                if r0_ <= rho <= r1_:
                    return z0_ + (z1_ - z0_) * (rho - r0_) / max(1e-6, r1_ - r0_)
            return pts[-1][1]
        for (vx, vy, vl, vc) in ((.12, .25, .11, 1), (.12, -.25, .10, -1), (-.16, .27, .09, 1), (-.30, -.10, .10, -1), (-.02, .0, .08, 1), (-.22, .02, .07, -1)):
            vine(b, (vx, vy, zs(vx, vy) - .01), vl, vc)
    b.grp = 'body'
    zb = (.17 if st else .15) + dz
    SE(b, -.01 * st, 0, zb, P['a'] * .98, P['b'] * .93, .085, 'tan', e=.8)
    SE(b, .12 + .02 * st, 0, P['ch'], .22 + .02 * st, .16 + .01 * st, .12, 'skin', e=.9)
    head_turtle(b, (P['hx'], 0, P['hz']), (P['hrx'], P['hry'], P['hrz']), .58 if st == 0 else .78, nose=1.0 if st else 0.0, bands=False)
    for sg in (-1, 1):
        paddle(b, 'fl', sg, (.25 + .02 * st, .20 + .03 * st, .19 + .02 * st), (P['fx'], P['fy'], P['fz']), P['fw'], thick=.040 + .004 * st)
        paddle(b, 'rl', sg, (-.22 - .03 * st, .13 + .01 * st, .15 + .02 * st), (P['rx'], P['ry'], P['rz']), P['rw'] * 1.18, thick=.040 + .002 * st, wdir=(-.3, 0, .95))
    b.grp = 'tail'
    tail_wedge(b, (-P['a'] * .96 + cfg['cx'], 0, .17 + .02 * st + dz), (-P['a'] * 1.02 + cfg['cx'] - .10 - .03 * st, 0, P['tl'] + .01), .060 + .012 * st, .085 + .012 * st, 'skin2')


def stage0(b):
    seaturtle(b, 0)


def stage1(b):
    seaturtle(b, 1)


def frond(b, root, yaw, pitch, L, droop, nl, lw, seed=0):
    """Fern frond: arching rachis with paired thin leaflets (longest at the lower third, tapering to the tip), two-three greens."""
    b.grp = 'body'
    ya, pa = math.radians(yaw), math.radians(pitch)
    d0 = V((math.cos(pa) * math.cos(ya), math.cos(pa) * math.sin(ya), math.sin(pa)))
    root = V(root)

    def P(t):
        return root + d0 * L * t + V((0, 0, -droop * L * t * t))
    N = 7
    for i in range(N):
        b.L(tuple(P(i / N)), tuple(P((i + 1) / N)), .018, .011, 'fern0', seg=5)
    up = V((0, 0, 1))
    mats = ('fern1', 'fern2', 'fern3')
    for k in range(nl):
        t = .10 + .88 * (k + .5) / nl
        p = P(t)
        tg = (P(min(1, t + .03)) - P(max(0, t - .03))).normalized()
        sd = tg.cross(up)
        if sd.length < 1e-3:
            sd = V((0, 1, 0))
        sd.normalize()
        ll = lw * (math.sin(math.pi * (.10 + .75 * (1 - t) ** .8 )) ** .8) + .02
        for sg in (-1, 1):
            dr = (sd * sg * .85 + tg * .55 - up * .12).normalized()
            c = p + dr * ll * .5
            eul = ph.mr.basis_euler(dr, up)
            b.E(c.x, c.y, c.z, ll * .5, .036, .017, mats[(k + (sg > 0) + seed) % 3], eul)


def bark(b, c, d, width, ln, thick=.034):
    """Slab of bark: a fan of overlapping plates, ragged at the far end, two browns with a darker ridge line."""
    b.grp = 'body'
    d = V(d).normalized()
    c = V(c)
    side = V((0, 1, 0))
    nrm = d.cross(side).normalized()
    eul = ph.mr.basis_euler(d, nrm)
    for i in range(-2, 3):                                # 5 broad columns = one wide tilted slab with a ragged top edge
        L = ln * (1.0 - .07 * abs(i) + (.08 if i % 2 else -.03))
        p = c + side * i * width / 5 + d * (L / 2 - ln / 2)
        b.E(p.x, p.y, p.z, L / 2, width / 10 * 1.45, thick * (1 - .06 * abs(i)), 'bark' if (i + 2) % 3 else 'bark2', eul)
    p0 = c + d * (-ln * .1)
    b.E(p0.x, p0.y, p0.z - .01, ln * .28, width * .5, thick * .8, 'bark2', eul)


def leg_t(b, grp, top, foot, r0, r1, nsc, sg, claws=3, claw_dir=(1, 0, 0), fs=(.12, .095, .045), sh=True):
    """Scaly tortoise leg: tapering limb from top to foot, flat foot, rows of lighter scale plates on the outer face, cream claws."""
    top = V((top[0], sg * top[1], top[2]))
    foot = V((foot[0], sg * foot[1], foot[2]))
    b.grp = grp + ('_p' if sg > 0 else '_n')
    b.L(tuple(top), tuple(foot), r0, r1, 'olive2', seg=10)
    if sh:
        SE(b, top.x, top.y, top.z, r0 * 1.1, r0 * 1.05, r0 * 1.05, 'olive', e=.9)
        SE(b, top.x, top.y, top.z + r0 * .55, r0 * 1.0, r0 * 1.0, r0 * .42, 'olive2', e=.9)        # shadow band under the shell rim (skin fold)
    SE(b, foot.x + fs[0] * .35, foot.y, foot.z - .01 + fs[2] * .2, fs[0], fs[1], fs[2], 'olive2', e=.7)
    d = (foot - top)
    ln = d.length
    d.normalize()
    out = V((0, sg, 0))
    rows = max(3, nsc // 2)
    for i in range(rows):
        t = .12 + .80 * i / max(1, rows - 1)
        r = r0 + (r1 - r0) * t
        c = top + d * ln * t
        for j in range(5):
            a = math.radians(-72 + 36 * j + (18 if i % 2 else 0))
            dirv = (out * math.cos(a) + V((1, 0, 0)) * math.sin(a)).normalized()
            q = c + dirv * (r * .92)
            eul = ph.mr.basis_euler(d, dirv)
            b.E(q.x, q.y, q.z, ln / rows * .70, r * .50, .040, 'olive3' if (i + j) % 2 else 'olive', eul)
    for k in range(claws):
        cy = foot.y + sg * (k - (claws - 1) / 2) * fs[1] * .75
        b.E(foot.x + fs[0] * 1.05, cy, foot.z + .014, .034, .026, .022, 'claw')


def leg_blocks(b, grp, top, foot, r0, r1, nsc, sg, claws=3, claw_dir=(1, 0, 0), fs=(.12, .095, .045), n=4):
    """Stage-3 leg as real block steps (sheet front: diagonal stair legs): n stacked boxes from the shoulder out and down, each with a lighter top
    edge, rows of big scale plates on the outer face, a flat foot box and cream claws."""
    top = V((top[0], sg * top[1], top[2]))
    foot = V((foot[0], sg * foot[1], foot[2]))
    b.grp = grp + ('_p' if sg > 0 else '_n')
    d = foot - top
    b.L(tuple(top), tuple(foot), r0 * .85, r1 * .85, 'olive2', seg=10)                                        # solid core: no gaps between the steps
    for i in range(n):
        t = (i + .5) / n
        c = top + d * t
        r = r0 + (r1 - r0) * t
        dz = abs(d.z) / n
        dy = abs(d.y) / n
        rz = max(r * .50, dz * .80)
        ry = dy * .85 + r * .62
        rx = r * (1.05 - .18 * t)
        SE(b, c.x, c.y, c.z, rx, ry, rz, 'olive2' if i % 2 == 0 else 'olive', e=.32)
        SE(b, c.x, c.y, c.z + rz * .60, rx * .82, ry * .80, rz * .50, 'olive3', e=.45)                          # lighter upper plate row
        for j in range(3):                                                                                       # scale plates on the front face
            yy = c.y + sg * (ry * (.30 - .30 * j))
            SE(b, c.x + rx * .96, yy, c.z + rz * .05, .035, ry * .30, rz * .66, 'olive3' if (i + j) % 2 else 'olive', e=.45)
    fx = foot.x + fs[0] * .06
    SE(b, fx, foot.y, foot.z + fs[2] * .5, fs[0] * .85, fs[1] * 1.05, fs[2] * .9, 'olive2', e=.35)
    SE(b, fx - .02, foot.y - sg * .02, foot.z + .11, fs[0] * .78, fs[1] * .95, .11, 'olive', e=.35)                    # pillar: no tunnel under the last step
    for k in range(claws):
        cy = foot.y + sg * (k - (claws - 1) / 2) * fs[1] * .72
        b.E(foot.x + fs[0] * 1.30, cy, foot.z + fs[2] * .6, .038, .028, .026, 'claw')
PARAMS[2] = dict(a=.53, b=.48, flat=1.0, dz=0.0, hx=.67, hz=.40, hrx=.19, hry=.145, hrz=.15, sx=.40, sy=.30, sz=.38, fx=.14, fy=.62, lr=.16,
                 hsx=-.38, hsy=.28, hfx=-.42, hfy=.36, hr=.14, fern=1.0)
try:
    PARAMS[2].update(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'turtle_params.json'))).get('2', {}))
except Exception:
    pass


def stage2(b):
    """Stufe 3: big olive tortoise, moss-grown dome shell on an overhanging rim with a green moss collar, ferns and a piece of bark on top."""
    P = PARAMS[2]
    dz = P['dz']
    prof = [(0, .80, 'dome'), (.2, .795, 'dome'), (.4, .775, 'dome'), (.6, .735, 'dome'), (.75, .685, 'dome'), (.84, .625, 'dome'),
            (.88, .565, 'dome'), (.91, .50, 'marg'),
            (.93, .44, 'marg'), (1.02, .40, 'marg'), (1.08, .355, 'rim'), (1.125, .30, 'rim'), (1.12, .245, 'rim'), (1.05, .205, 'under'), (.98, .20, 'under'), (.9, .20, 'under')]
    prof = [(r_, z_ + dz, t_) for r_, z_, t_ in prof]
    cfg = dict(a=P['a'], b=P['b'], cx=.03, zc=.10, n=2.5, flat=P['flat'], top=.80 + dz, gw=.105, marg=26, na=108, np=150, prof=prof, under_mat='rimB', seeds=hexgrid(.46, (0.0, .42, .84)),
               moss=(.74, 6.5, 11, .022, .0, -.12), moss_top=.10, moss_scute=.22, moss_scute_k=.50, relief=.030, wave=(.97, .05, .025, .015), shades=('sc1', 'sc2', 'sc3'))
    cfg['arch'] = dict(yw=P['hry'] * 1.7, zb=.34 + dz, zt=P['hz'] + P['hrz'] + .11)
    cfg['band'] = (1.10, .295 + dz, .050, .048)
    shell(b, cfg)
    T = .27 + (.80 - .27) * P['flat'] + dz
    b.grp = 'body'
    SE(b, .03, 0, .17 + dz, P['a'] * .98, P['b'] * .92, .09, 'tan', e=.8)
    SE(b, P['hx'] - .17, 0, P['hz'] - .06, .20, .16, .15, 'olive', e=.9)
    b.grp = 'head'
    c, r = (P['hx'], 0, P['hz']), (P['hrx'], P['hry'], P['hrz'])
    SE(b, *c, *r, 'olive', e=.52, ez=.55, ex=.58)
    for i in range(4):                                   # neck folds: stacked wrinkle rings behind the head (sheet stage 3)
        SE(b, c[0] - r[0] * (.62 + .30 * i), 0, c[2] - r[2] * (.05 + .03 * i), r[0] * .20, r[1] * (.92 - .05 * i), r[2] * (.92 - .04 * i), 'olive2' if i % 2 == 0 else 'olive', e=.62)
    for sg in (-1, 1):                                   # cheek folds / jowl lines
        for i in range(2):
            SE(b, c[0] + r[0] * (.10 - .26 * i), sg * r[1] * .84, c[2] - r[2] * (.42 - .12 * i), r[0] * .20, r[1] * .12, r[2] * .10, 'olive2', e=.7)
    SE(b, c[0] - r[0] * .1, 0, c[2] + r[2] * .62, r[0] * .85, r[1] * .9, r[2] * .22, 'olive3', e=.8)
    SE(b, c[0] + r[0] * .92, 0, c[2] - r[2] * .30, r[0] * .30, r[1] * .62, r[2] * .40, 'olive', e=.7)                 # blunt muzzle
    SE(b, c[0] + r[0] * .50, 0, c[2] + r[2] * .36, r[0] * .46, r[1] * .99, r[2] * .17, 'olive', e=.6)                # brow visor
    b.E(c[0] + r[0] * 1.16, 0, c[2] - r[2] * .58, .018, r[1] * .52, .014, 'olive_d')                                   # mouth line
    for sg in (-1, 1):
        SE(b, c[0] + r[0] * .28, sg * r[1] * .93, c[2] - r[2] * .30, r[0] * .50, r[1] * .20, r[2] * .34, 'olive3', e=.7)   # cheek plate
        b.E(c[0] + r[0] * .62, sg * r[1] * .50, c[2] + r[2] * .56, r[0] * .20, r[1] * .16, .014, 'olive2')             # forehead crease
        b.E(c[0] + r[0] * .50, sg * r[1] * .98, c[2] + r[2] * .20, r[0] * .30, .012, r[2] * .07, 'olive2')             # brow shadow line
    for i in range(3):                                   # head scales: rows of flat plates over the crown and cheeks
        for j in range(-2, 3):
            x = c[0] + r[0] * (.62 - .5 * i)
            y = r[1] * .34 * j
            b.E(x, y, c[2] + r[2] * (.80 - .08 * i - .02 * abs(j)) + .004, r[0] * .20, r[1] * .13, .012, 'olive3' if (i + j) % 2 else 'olive')
    for sg in (-1, 1):
        SE(b, c[0] + r[0] * .45, sg * r[1] * .72, c[2] + r[2] * .30, r[0] * .45, r[1] * .30, r[2] * .18, 'olive2', e=.8)    # brow ridge
    ek_ = r[1] / .25 * .82
    ow.eyes(b, (c[0] + r[0] * .88, r[1] * .62, c[2] - r[2] * .02), ek_, wy=.24 * ek_, pk=.85)                    # phoenix eye recipe 1:1 (a bit smaller on the big head)
    b.grp = 'head'
    for sg in (-1, 1):
        b.E(c[0] + r[0] * 1.21, sg * r[1] * .20, c[2] - r[2] * .22, .014, .014, .014, 'dark')
        leg_t(b, 'fl', (P['sx'], P['sy'], P['sz'] - .02), (P['fx'], P['fy'], .06), P['lr'] * .78, P['lr'] * .62, 12, sg, fs=(.19, .15, .06), sh=False)
        leg_t(b, 'rl', (P['hsx'], P['hsy'], P['sz'] - .03), (P['hfx'], P['hfy'], .05), P['hr'] * .92, P['hr'] * .72, 9, sg, fs=(.17, .14, .055), sh=False)
        if os.environ.get('TU_BLOCKS', '0') == '1': leg_blocks(b, 'rl', (P['hsx'], P['hsy'], P['sz'] - .01), (P['hfx'], P['hfy'], .05), P['hr'], P['hr'] * .86, 6, sg, fs=(.15, .12, .05))
    b.grp = 'tail'
    tail_wedge(b, (-P['a'] * 1.0 + .03, 0, .27 + dz), (-P['a'] * 1.0 - .17, 0, .10), .13, .11, 'olive2')
    frond_set = []
    for sgn in (1, -1):                                   # two fans (left/right), 4 fronds each, spreading outwards and up
        for yw, pt, L_, x_ in ((78, 70, .50, .02), (92, 58, .54, -.03), (108, 48, .52, -.07), (130, 40, .46, -.11)):
            frond_set.append(((x_, sgn * .10, .0), sgn * yw, pt, L_, .24, 8, .10))
    for i, (rt, yw, pt, L, dr, nl, lw) in enumerate(frond_set):
        frond(b, (rt[0], rt[1], T - .04 + rt[2]), yw, pt, L * 1.9 * P['fern'], dr, nl, lw * 1.6 * P['fern'], i)
    bark(b, (.20, 0, T + .02), (-.40, 0, .92), .42, .40, thick=.05)


STAGES = {0: stage0, 1: stage1, 2: stage2}
BASE = dict(skin='#68955b', skin2='#5a8a4d', skin3='#7aa56a', tan='#a08a62',
            sc1='#7a5a40', sc2='#6e5238', sc3='#8a6a4c', groove='#3c2418', rim='#53382a', rim_g='#38211a', mg1='#624634', mg2='#573d2d', tan2='#8f7b55',
            moss1='#3a5e28', moss2='#4d7534', moss3='#639040', rimA='#563b2a', rimB='#4a3223', rimT='#7a5a3e', rimS='#3b291d',
            olive='#5c7049', olive_d='#3f5033', olive2='#506240', olive3='#7d9163', claw='#dccfa6', fern0='#1d4a1a', fern1='#1a5222', fern2='#26692b', fern3='#37823a', bark='#7a5238', bark2='#5d3e2a',
            dark='#0e1420', white='#ffffff', eyewhite='#f4ece0', eyerim='#4f7a43', brow='#4a7a3f')
PAL1 = dict(sc1='#9a6e4a', sc2='#8c6342', sc3='#a97c55', groove='#5a3a26', mg1='#7a5238', mg2='#6b4630', rim='#5f4030', rim_g='#4a3022', moss1='#4a7a2c', moss2='#62963a', moss3='#7cb04a')
PAL2 = dict(rimS='#2c1e14', rimA='#4c3626', rimB='#3f2c1f', rimT='#664b33', eyewhite='#f4ece0', eyerim='#4f7a43', sc1='#7a5c40', sc2='#6a4f36', sc3='#8c6a48', groove='#32231a', rim='#4a3626', rim_g='#251912', mg1='#54402e', mg2='#493827', tan='#a08a62', moss1='#427028', moss2='#5a8c30', moss3='#74a83e', brow='#46623a', bark='#b0805a', bark2='#8f6444')


# ---------------------------------------------------------------------------------------------------------------- render
def tight(co, corners):
    bpy.context.view_layer.update()
    inv = co.matrix_world.inverted()
    pts = [inv @ p for p in corners]
    w = max(p.x for p in pts) - min(p.x for p in pts)
    h = max(p.y for p in pts) - min(p.y for p in pts)
    return max(w, h) * 1.08


def cam_pos(view, st):
    az, _ = CAMS[view]
    el = CAM_EL[st][view]
    fit = CAM_FIT.get('%d_%s' % (st, view))
    if fit:
        az, el = fit[0], fit[1]
    d = 6.0
    return V((d * math.cos(math.radians(el)) * math.cos(math.radians(az)), d * math.cos(math.radians(el)) * math.sin(math.radians(az)), d * math.sin(math.radians(el))))


def render_all(st, out, views, samples, size, cached=False):
    import time
    t0 = time.time()
    blend = os.path.abspath(os.path.join(out, 'vox_s%d.blend' % st))
    if cached:
        bpy.ops.wm.open_mainfile(filepath=blend)
        ob = bpy.data.objects['voxels']
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        tw.SMOOTH_MATS = not FAST
        tw.DEPTH = DEPTH
        pal = dict(BASE)
        if st == 1:
            pal.update(PAL1)
        if st == 2:
            pal.update(PAL2)
        b = ph.P(pal, 1.0)
        STAGES[st](b)
        print('TIME build %.1f' % (time.time() - t0))
        ob = tw.voxelise(b.objs)
        print('TIME voxelise %.1f' % (time.time() - t0))
        K.lighting(sky=1.5, sun=3.8)
        K.rim_light(V((-0.6, 0.5, 0.7)))
        for rot in ((math.radians(8), math.radians(-90), 0), (math.radians(8), math.radians(90), 0)):     # horizontal fills: light the faces under the shell rim (back/front of the legs)
            bpy.ops.object.light_add(type='SUN')
            fl = bpy.context.object
            fl.data.energy = 1.1
            fl.data.angle = math.radians(14)
            fl.rotation_euler = rot
        if views == ['none']:
            bpy.ops.wm.save_as_mainfile(filepath=blend)
            return
    sc = bpy.context.scene
    corners = [ob.matrix_world @ V(c) for c in ob.bound_box]
    c = sum(corners, V()) / 8
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = 0.0
    for v in views:
        cam = bpy.data.cameras.new('cam_' + v)
        cam.type = 'ORTHO'
        co = bpy.data.objects.new('cam_' + v, cam)
        sc.collection.objects.link(co)
        co.location = c + cam_pos(v, st)
        co.rotation_euler = (c - co.location).to_track_quat('-Z', 'Y').to_euler()
        cam.ortho_scale = tight(co, corners)
        sc.camera = co
        K.render(os.path.join(out, 'turtle_s%d_%s.png' % (st, v)))


def main():
    global FAST
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--stages', default='0,1,2')
    ap.add_argument('--views', default='front')
    ap.add_argument('--out', required=True)
    ap.add_argument('--samples', type=int, default=32)
    ap.add_argument('--size', type=int, default=560)
    ap.add_argument('--fast', action='store_true')
    ap.add_argument('--cached', action='store_true')
    a = ap.parse_args(argv)
    FAST = a.fast
    os.makedirs(a.out, exist_ok=True)
    import traceback
    for st in [int(s) for s in a.stages.split(',')]:
        try:
            render_all(st, a.out, a.views.split(','), a.samples, a.size, a.cached)
        except Exception:
            print('FAILED', st)
            traceback.print_exc()


if __name__ == '__main__':
    main()
