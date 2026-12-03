"""Clipping audit for one building: every kind of defect the user has sent
screenshots of, found by geometry instead of by eye.

    blender --background --python tool/blender/clipcheck.py -- <id>

Prints four lists (empty list = clean):

  ROOF IN SOLID   a roof slab whose polygons cut through stone / plaster that
                  is NOT part of a chimney (a roof poking out of a wall or a
                  parapet, "das Dach klippt in die Mauer")
  FLUSH / HALF-LOST  a small part built directly in the building file (arrow
                  slit, door leaf, knob) that sits partly in a wall and whose
                  front stands less than 1.2 voxels proud: the voxeliser gives
                  such a part half the wall's material ("clipping mit dem
                  Fenster")
  FLOATING        a part that touches nothing (a beam hanging past the edge
                  of the moat) and does not stand on the ground
  ROOF ABOVE WALK  nothing here: a stub for 'low roofs next to walls' is the
                  first list

Exit text ends with the number of findings, so a script can gate on it. Each
hit is a place to LOOK at; coordinates are in tile units from the plot's
middle, z above the ground (G).
"""
import importlib
import os
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fw_kit  # noqa: E402
import pro_kit as K  # noqa: E402
import render_building as rb  # noqa: E402

ROOF = ('roof', 'roof2', 'roofcone', 'roof_v', 'roof2_v', 'roofcone_c')
SOLID = ('stone', 'stone_dk', 'plaster', 'plaster_v')
SLITS = ('pane', 'pane_glow', 'planks', 'iron', 'gold')
WRAP = {'chimney', 'window', 'door', 'wall_frame', 'gable_wall', 'gable_roof',
        'lantern', 'barrel', 'sack', 'crate', 'bush', 'bench', 'woodpile',
        'flower_patch', 'cobble_path', 'fence_line', 'hay_scatter', 'cyl_plain'}

_stack = []
_count = {}


def wrap(mod, name):
    fn = getattr(mod, name, None)
    if fn is None or getattr(fn, '_audited', False):
        return

    def w(*a, **k):
        if _stack:
            return fn(*a, **k)
        _count[name] = _count.get(name, 0) + 1
        label = f'{name}#{_count[name]}'
        _stack.append(label)
        before = set(bpy.data.objects)
        try:
            return fn(*a, **k)
        finally:
            _stack.pop()
            for o in bpy.data.objects:
                if o not in before:
                    o['part'] = label
    w._audited = True
    setattr(mod, name, w)


def mat(o):
    return o.data.materials[0].name if o.data.materials else ''


def world_polys(objs):
    verts, polys, owner = [], [], []
    for i, o in enumerate(objs):
        mw = o.matrix_world
        base = len(verts)
        verts.extend(mw @ v.co for v in o.data.vertices)
        for p in o.data.polygons:
            vs = [base + k for k in p.vertices]
            for k in range(1, len(vs) - 1):       # a fan keeps the winding
                polys.append((vs[0], vs[k], vs[k + 1]))
                owner.append(i)
    return verts, polys, owner


def tree_of(objs):
    verts, polys, owner = world_polys(objs)
    if not polys:
        return None, owner
    return BVHTree.FromPolygons(verts, polys, all_triangles=True), owner


def fmt(p):
    return f'({p.x:+.2f}, {p.y:+.2f}, {p.z - K.G:+.2f})'


def main():
    bid = sys.argv[sys.argv.index('--') + 1:][0]
    mod = importlib.import_module('buildings.' + bid)
    for name in WRAP:
        wrap(fw_kit, name)
        wrap(mod, name)
    rb.clear()
    K._mats.clear()
    fw_kit.reset_anims()
    mod.build()
    bpy.context.view_layer.update()
    V = fw_kit.VOX
    objs = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.vertices]
    n = 0

    # ── 1. roof through stone / plaster ─────────────────────────────────
    roofs = [o for o in objs if mat(o) in ROOF]
    solids = [o for o in objs if mat(o) in SOLID
              and not str(o.get('part', '')).startswith('chimney')
              and not str(o.get('part', '')).startswith('gable_wall')]
    rt, rown = tree_of(roofs)
    st, sown = tree_of(solids)
    print('== ROOF IN SOLID')
    if rt and st:
        hits = {}
        for ri, si in rt.overlap(st):
            a, b = roofs[rown[ri]], solids[sown[si]]
            hits.setdefault((a.name, b.name), (a, b, 0))
            x = hits[(a.name, b.name)]
            hits[(a.name, b.name)] = (x[0], x[1], x[2] + 1)
        seen = set()
        for a, b, cnt in sorted(hits.values(), key=lambda t: -t[2]):
            if cnt < 15 or (mat(a) in ('roofcone_c', 'roofcone') and cnt < 120):
                continue                  # a roof's own seat on its wall / a cone on its drum
            c = sum((b.matrix_world @ v.co for v in b.data.vertices), Vector()) \
                / len(b.data.vertices)
            key = (round(c.x, 1), round(c.y, 1), round(c.z, 1))
            if key in seen:
                continue
            seen.add(key)
            print(f'  {mat(a)} slab {a.name} cuts {mat(b)} {b.name} at {fmt(c)}'
                  f' ({cnt} faces)')
            n += 1

    # ── 2. small parts half in a wall ───────────────────────────────────
    print('== FLUSH / HALF-LOST (proud < 1.2 voxel, partly embedded)')
    wt, wown = tree_of(solids)
    for o in objs:
        if 'part' in o.keys() or mat(o) not in SLITS or not wt:
            continue
        mw = o.matrix_world
        inside, proud = 0, 0.0
        for v in o.data.vertices:
            p = mw @ v.co
            loc, nor, idx, dist = wt.find_nearest(p)
            if loc is None or dist > 0.2:
                proud = max(proud, 1.0)
                continue
            if (p - loc).dot(nor) < 0:
                inside += 1
            else:
                proud = max(proud, dist)
        total = len(o.data.vertices)
        if 0 < inside < total and proud < 1.2 * V:
            c = sum((mw @ v.co for v in o.data.vertices), Vector()) / total
            print(f'  {mat(o)} {o.name} at {fmt(c)}: {inside}/{total} corners in'
                  f' the wall, front only {proud / V:.1f} voxels proud')
            n += 1

    # ── 3. floating parts ───────────────────────────────────────────────
    print('== FLOATING (touches nothing, not on the ground)')
    allt, aown = tree_of(objs)
    for i, o in enumerate(objs):
        if mat(o).startswith('sea') or 'anim' in o.keys() and mat(o) in ('banner', 'banner2'):
            continue
        mw = o.matrix_world
        zmin = min((mw @ v.co).z for v in o.data.vertices)
        if zmin - K.G < 0.02:
            continue                          # stands on the ground / in it
        if str(o.get('part', '')).startswith(('bush', 'flower_patch', 'hay')):
            continue
        # sample the corners, the centre and the middle of the underside: a
        # sword crossing on a shield boss, a cap on its post, a cone on its
        # drum all touch somewhere other than at a corner
        pts = [mw @ v.co for v in o.data.vertices]
        c = sum(pts, Vector()) / len(pts)
        pts += [c, Vector((c.x, c.y, zmin))]
        touches = False
        for p in pts:
            for loc, nor, idx, dist in allt.find_nearest_range(p, 0.02):
                if aown[idx] != i:
                    touches = True
                    break
            if touches:
                break
        if not touches:
            c = sum((mw @ v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
            print(f'  {mat(o)} {o.name} {o.get("part", "")} at {fmt(c)}')
            n += 1

    print(f'== {n} finding(s)')


main()
