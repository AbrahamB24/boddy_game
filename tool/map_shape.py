"""The shape of the land: an island cut in two by a river ("Flusstal", map 5
of docs/mockups/karten, picked by the user 2026-12-18; redone on 6x6 plots
2026-12-21).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b \
        --python tool/map_shape.py

(Blender is only used because it ships a Python; nothing here imports bpy.)
Writes lib/features/settlement/data/water_cells.dart — the ONE list of water
cells that both the rule ("you cannot build on water") and the painter
(terrain_layer.dart) read — plus water_kinds.dart and a preview PNG.

── Plots tile the map EXACTLY ──
A Building Plot is B x B (6x6: most buildings are 5-7 cells a side) and snaps
to multiples of B (snapPlacement). So the map is drawn on a COLS/B x ROWS/B
lattice of plot-sized BLOCKS, and every block is either entirely land or
entirely water. There are no sliver plots, and — by user wish 2026-12-21 — the
coast is buildable right up to the water: a land block on the shore is a whole
plot like any other. The coast is therefore a staircase of blocks; the
painter softens the steps with shore tiles.

── What must stay true ──
 * The starting plot (kInitialPlotX/Y/Size) lies on the lattice and is DRY.
 * The river splits the island, so it has FORDS: land strips two blocks wide
   across it. A plot may only be placed next to land you already own; without a
   ford the far bank could never be claimed.
 * The outermost two blocks of the grid are sea.
"""
import math
import os
import re
import struct
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFS = os.path.join(ROOT, 'lib', 'features', 'settlement', 'data',
                    'building_definitions.dart')


def dart_const(name):
    with open(DEFS, encoding='utf-8') as fh:
        m = re.search(rf'^const {name} = (\d+);', fh.read(), re.M)
    return int(m.group(1))


COLS, ROWS = dart_const('kGridCols'), dart_const('kGridRows')
PX, PY, PS = (dart_const('kInitialPlotX'), dart_const('kInitialPlotY'),
              dart_const('kInitialPlotSize'))
B = dart_const('kPlotSize')             # a Building Plot is B x B
BW, BH = COLS // B, ROWS // B           # 60 x 36 blocks
assert COLS % B == 0 and ROWS % B == 0 and PX % B == 0 and PY % B == 0 and PS % B == 0

FORDS = (20, 42)                        # block columns that stay land (2 wide)
LAKES = [(12, 28, 2.6), (46, 9, 2.4), (30, 7, 2.2), (50, 28, 2.0)]
RIM = 2                                 # blocks of sea round the grid


def river_j(i):
    return 18.5 + 4.5 * math.sin(i * 0.14 + 0.55)


def hash2(x, y):
    h = math.sin(x * 127.1 + y * 311.7) * 43758.5453
    return h - math.floor(h)


def vnoise(x, y):
    xi, yi = math.floor(x), math.floor(y)
    xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    return (hash2(xi, yi) * (1 - u) * (1 - v) + hash2(xi + 1, yi) * u * (1 - v)
            + hash2(xi, yi + 1) * (1 - u) * v + hash2(xi + 1, yi + 1) * u * v)


def fbm(x, y):
    return (vnoise(x * .12, y * .12) * .6 + vnoise(x * .26 + 9, y * .26 + 4) * .3
            + vnoise(x * .55, y * .55) * .1)


def island(i, j):
    """Land before the river and lakes are cut out (a warped superellipse)."""
    wx = i + (fbm(i, j) - .5) * 8
    wy = j + (fbm(i + 50, j + 30) - .5) * 6
    dx, dy = (wx - 31) / 27.0, (wy - 18.5) / 15.0
    if dx ** 2 * 1.0 and abs(dx) ** 3.2 + abs(dy) ** 3.2 > 1 and not (3 <= i < 16 and 2 <= j < 14):
        return False
    return True


def river_band(i, j):
    rj = river_j(i + .5) + (fbm(i, j + 80) - .5) * 3
    return abs(j + .5 - rj) < 1.6 and not any(f <= i < f + 2 for f in FORDS)


def lake(i, j):
    return any(math.hypot((i - x0) * .9 + (fbm(i, j) - .5) * 3, (j - y0) * 1.1) < r
               for x0, y0, r in LAKES)


def build():
    """-> (land, kinds): land[y][x] cells, kinds {(x, y): 'river'|'pond'} for inland water."""
    g = [[island(i, j) and not river_band(i, j) and not lake(i, j)
          for i in range(BW)] for j in range(BH)]
    tag = [[('pond' if lake(i, j) else 'river' if river_band(i, j) else None)
            for i in range(BW)] for j in range(BH)]
    for j in range(BH):                  # sea round the rim
        for i in range(BW):
            if i < RIM or j < RIM or i >= BW - RIM or j >= BH - RIM:
                g[j][i] = False
    for j in range(PY // B, (PY + PS) // B):          # the start plot is dry
        for i in range(PX // B, (PX + PS) // B):
            g[j][i] = True

    def nb(i, j):
        return sum(1 for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))
                   if 0 <= j + b < BH and 0 <= i + a < BW and g[j + b][i + a])
    start = {(i, j) for j in range(PY // B, (PY + PS) // B)
             for i in range(PX // B, (PX + PS) // B)}
    for _ in range(3):                   # no one-block spikes or pinholes
        h = [r[:] for r in g]
        for j in range(BH):
            for i in range(BW):
                n = nb(i, j)
                if g[j][i] and n <= 1 and (i, j) not in start:
                    h[j][i] = False
                if (not g[j][i] and n >= 3 and RIM <= i < BW - RIM
                        and RIM <= j < BH - RIM and tag[j][i] is None):
                    h[j][i] = True
        g = h

    def touches_sea(i0, j0):
        # flood through this pond's own blocks; true if one borders untagged water
        seen, todo = {(i0, j0)}, [(i0, j0)]
        while todo:
            i, j = todo.pop()
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ni, nj = i + a, j + b
                if not (0 <= ni < BW and 0 <= nj < BH) or g[nj][ni]:
                    continue
                if tag[nj][ni] is None:
                    return True
                if tag[nj][ni] == 'pond' and (ni, nj) not in seen:
                    seen.add((ni, nj))
                    todo.append((ni, nj))
        return False

    land = [[g[y // B][x // B] for x in range(COLS)] for y in range(ROWS)]
    kinds = {}
    for j in range(BH):
        for i in range(BW):
            k = tag[j][i]
            if g[j][i] or k is None:
                continue
            if k == 'river':             # only where land lies close on both banks
                col = [g[jj][i] for jj in range(BH)]
                if not (any(col[max(0, j - 4):j]) and any(col[j + 1:j + 5])):
                    continue
                # ...and the channel has banks upstream/downstream too: where it
                # runs out into the open sea it is sea, not a pale rectangle
                def bank(i0, i1):
                    return any(g[jj][ii] for ii in range(max(0, i0), min(BW, i1))
                               for jj in range(max(0, j - 2), min(BH, j + 3)))
                if not (bank(i - 4, i) and bank(i + 1, i + 5)):
                    continue
            if k == 'pond' and touches_sea(i, j):
                continue                 # a lake that opens to the sea is sea
            for y in range(j * B, (j + 1) * B):
                for x in range(i * B, (i + 1) * B):
                    kinds[(x, y)] = k
    return land, kinds


def kind_runs(kinds, which):
    out = []
    for y in range(ROWS):
        row, x = [], 0
        while x < COLS:
            if kinds.get((x, y)) != which:
                x += 1
                continue
            e = x
            while e < COLS and kinds.get((e, y)) == which:
                e += 1
            row += [x, e]
            x = e
        out.append(row)
    return out


def emit_kinds(kinds, path):
    def block(name, which, doc):
        runs = kind_runs(kinds, which)
        body = ',\n'.join('  [' + ', '.join(map(str, r)) + ']' for r in runs)
        return f'/// {doc}\nconst List<List<int>> {name} = [\n{body},\n];\n'
    text = ('// GENERATED by tool/map_shape.py \u2014 do not edit by hand.\n'
            '//\n// Which water is a river and which a pond; the rest of kWaterRuns is sea.\n\n'
            + block('kRiverRuns', 'river', 'River cells, row by row, as [start, end) column pairs.') + '\n'
            + block('kPondRuns', 'pond', 'Pond and lake cells, same format.'))
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    return sum(1 for v in kinds.values() if v == 'river'), sum(1 for v in kinds.values() if v == 'pond')


def runs_of(land):
    out = []
    for y in range(ROWS):
        row, x = [], 0
        while x < COLS:
            if land[y][x]:
                x += 1
                continue
            e = x
            while e < COLS and not land[y][e]:
                e += 1
            row += [x, e]
            x = e
        out.append(row)
    return out


def emit_dart(land, path):
    runs = runs_of(land)
    cells = sum(runs[y][i + 1] - runs[y][i] for y in range(ROWS)
                for i in range(0, len(runs[y]), 2))
    body = ',\n'.join('  [' + ', '.join(map(str, r)) + ']' for r in runs)
    text = (
        '// GENERATED by tool/map_shape.py \u2014 do not edit by hand.\n'
        '//\n'
        '// An island cut in two by a river with two fords (map 5 of\n'
        '// docs/mockups/karten). Shores follow the 6x6 Building Plot lattice, see\n'
        '// the script. This ONE list is both the rule (no building on water) and\n'
        '// what terrain_layer.dart paints, so the coast you see and the coast you\n'
        '// can build against cannot drift apart.\n'
        '//\n'
        f'// {cells} water cells of {COLS * ROWS}.\n'
        '\n'
        '/// Water, row by row, as flat [start, end) column pairs. Row y is\n'
        '/// index y.\n'
        'const List<List<int>> kWaterRuns = [\n'
        f'{body},\n'
        '];\n'
        '\n'
        '/// True when (x, y) is sea or river \u2014 the cells the settlement may\n'
        '/// not build on (user 2026-08-09: "Der Fluss ist nicht bebaubar").\n'
        '///\n'
        '/// Off-map counts as NOT water: callers already range-check, and\n'
        '/// answering "yes, water" for a cell that does not exist would quietly\n'
        '/// turn every out-of-bounds bug into a placement refusal instead of an\n'
        '/// error.\n'
        'bool isWaterCell(int x, int y) {\n'
        '  if (y < 0 || y >= kWaterRuns.length || x < 0) return false;\n'
        '  final row = kWaterRuns[y];\n'
        '  for (var i = 0; i < row.length; i += 2) {\n'
        '    if (x >= row[i] && x < row[i + 1]) return true;\n'
        '  }\n'
        '  return false;\n'
        '}\n'
    )
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    return cells


def preview(land, path, scale=5):
    W, H = COLS * scale, ROWS * scale
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        gy = y // scale
        for x in range(W):
            gx = x // scale
            if land[gy][gx]:
                c = (96, 160, 64)
            else:
                c = (70, 140, 190)
            if gx % B == 0 and x % scale == 0 or gy % B == 0 and y % scale == 0:
                c = tuple(int(v * 0.88) for v in c)
            if PX <= gx < PX + PS and PY <= gy < PY + PS:
                c = (230, 190, 70) if (gx in (PX, PX + PS - 1) or
                                       gy in (PY, PY + PS - 1)) else c
            raw += bytes(c)

    def chunk(t, d):
        c = struct.pack('>I', len(d)) + t + d
        return c + struct.pack('>I', zlib.crc32(t + d) & 0xFFFFFFFF)

    png = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(bytes(raw), 9)) + chunk(b'IEND', b''))
    with open(path, 'wb') as fh:
        fh.write(png)


def main():
    land, kinds = build()
    assert all(land[y][x] for y in range(PY, PY + PS) for x in range(PX, PX + PS))
    n = emit_dart(land, os.path.join(
        ROOT, 'lib', 'features', 'settlement', 'data', 'water_cells.dart'))
    rv, pd = emit_kinds(kinds, os.path.join(
        ROOT, 'lib', 'features', 'settlement', 'data', 'water_kinds.dart'))
    print(f'river {rv}, pond {pd}')
    preview(land, os.path.join(ROOT, 'docs', 'mockups', 'karten', 'shape.png'), scale=3)
    dry = COLS * ROWS - n
    print(f'water {n}, land {dry} of {COLS * ROWS} ({100 * dry // (COLS * ROWS)} %)')


main()
