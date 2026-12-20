"""The shape of the land: an island cut in two by a river ("Flusstal", map 5
of docs/mockups/karten, picked by the user 2026-12-18).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b \
        --python tool/map_shape.py

(Blender is only used because it ships a Python; nothing here imports bpy.)
Writes lib/features/settlement/data/water_cells.dart — the ONE list of water
cells that both the rule ("you cannot build on water") and the painter
(terrain_layer.dart) read — and a preview PNG next to the mock-ups.

── Why it is built from 5x5 blocks ──
A Building Plot is 5x5 and snaps to multiples of 5 (snapPlacement). A coast that
ignores that leaves every plot along it a random sliver of land. So the shape is
first drawn on a 40x24 grid of plot-sized BLOCKS (every straight stretch of
coast, the river's banks and the fords then lie on plot lines and the plots
tile it exactly), and only afterwards softened: the block picture is blurred and
re-thresholded, which rounds the corners and turns every one-block step into a
gentle S-curve, plus a little noise so no shore is ruler-straight.

── What must stay true ──
 * The starting plot (kInitialPlotX/Y/Size) and a margin round it is DRY — a new
   player's castle is placed there, existing settlements stand there.
 * The river splits the island, so it has FORDS: land strips one plot wide
   across it. A plot may only be placed next to land you already own; without a
   ford the far bank could never be claimed.
 * Everything outside the island, and the whole rim of the grid, is sea.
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
B = 5                                   # a Building Plot is B x B
BW, BH = COLS // B, ROWS // B           # 40 x 24 blocks

# ── 1. The island in blocks ─────────────────────────────────
# Rounded rectangle, one radius per corner. The north-west corner (the grid's
# top tip on screen) is where the start plot lives, so it stays nearly square;
# the other three are the diamond's left, right and bottom tips and are rounded.
I0, I1, J0, J1 = 3, 37, 2, 23           # land blocks [I0, I1) x [J0, J1)
RADII = {"nw": 1.5, "ne": 9.0, "se": 11.0, "sw": 9.0}


def in_island(i, j):
    cx, cy = i + 0.5, j + 0.5
    if not (I0 <= cx <= I1 and J0 <= cy <= J1):
        return False
    for key, (qx, qy, sx, sy) in {
        'nw': (I0, J0, 1, 1), 'ne': (I1, J0, -1, 1),
        'se': (I1, J1, -1, -1), 'sw': (I0, J1, 1, -1),
    }.items():
        r = RADII[key]
        dx, dy = (cx - qx) * sx, (cy - qy) * sy
        if dx < r and dy < r and math.hypot(r - dx, r - dy) > r:
            return False
    return True


def river_j(i):
    """The river's centre line, in blocks (y), at block column i."""
    return 12.6 + 3.4 * math.sin(i * 0.205 + 0.55)


POND = (21, 22, 23, 24, 33, 34)
FORDS = (13, 27)                        # block columns that stay land


def is_river(i, j):
    if i in FORDS:
        return False
    # Exactly two blocks wide in every column; neighbouring columns shift by at
    # most one block, so the two always touch and the river never breaks.
    j0 = round(river_j(i + 0.5) - 1.0)
    extra = 1 if i in POND else 0          # the river swells to a pond here
    return j0 - extra <= j <= j0 + 1 + extra


# Small islets off the coast: scenery and landmark ground, not reachable.
ISLETS = [(b[0] + dx, b[1] + dy) for b in [(38, 3), (37, 18), (20, 22), (0, 17), (28, 0)]
          for dx in (0, 1) for dy in (0, 1)]


LAKE = {(9, 18), (10, 18), (10, 19), (9, 19), (11, 18), (29, 4), (30, 4), (29, 5), (30, 5), (31, 5)}


def block_land(i, j):
    if 0 <= i < BW and 0 <= j < BH:
        if in_island(i, j) and not is_river(i, j) and (i, j) not in LAKE:
            return True
        if (i, j) in ISLETS:
            return True
    return False


# ── 2. Blocks → cells, softened ─────────────────────────────
SIGMA = 3.0
WARP = 10.0                             # cells: how far the shores wander off the lattice
RIM = 3                                 # the grid's own edge is always sea


def noise(x, y, seed):
    def h(a, b):
        n = (a * 374761393 + b * 668265263 + seed * 2147483647) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFFFFFF) / 4294967296.0
    i, j = math.floor(x), math.floor(y)
    fx, fy = x - i, y - j
    ux, uy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b, c, d = h(i, j), h(i + 1, j), h(i, j + 1), h(i + 1, j + 1)
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def build():
    # Upsample to cells, then separable gaussian blur.
    pad = 12
    W, H = COLS + 2 * pad, ROWS + 2 * pad
    def warped(x, y):
        gx, gy = x - pad, y - pad
        wx = (noise(gx * 0.035, gy * 0.035, 3) - 0.5) * 2 * WARP + (noise(gx * 0.09, gy * 0.09, 5) - 0.5) * 5
        wy = (noise(gx * 0.035, gy * 0.035, 4) - 0.5) * 2 * WARP + (noise(gx * 0.09, gy * 0.09, 6) - 0.5) * 5
        return math.floor((gx + wx) / B), math.floor((gy + wy) / B)
    base = [[1.0 if block_land(*warped(x, y)) else 0.0
             for x in range(W)] for y in range(H)]
    # (floor division of negatives keeps the pad as sea: block_land bounds-checks)
    r = int(SIGMA * 3)
    k = [math.exp(-(d * d) / (2 * SIGMA * SIGMA)) for d in range(-r, r + 1)]
    s = sum(k)
    k = [v / s for v in k]

    def blur_rows(m):
        out = [[0.0] * W for _ in range(H)]
        for y in range(H):
            row = m[y]
            for x in range(W):
                acc = 0.0
                for t, kv in enumerate(k):
                    xx = x + t - r
                    if 0 <= xx < W:
                        acc += row[xx] * kv
                out[y][x] = acc
        return out

    tmp = blur_rows(base)
    # transpose, blur again, transpose back
    tr = [[tmp[y][x] for y in range(H)] for x in range(W)]
    W, H = H, W
    tr = blur_rows(tr)
    W, H = H, W
    soft = [[tr[x][y] for x in range(W)] for y in range(H)]

    land = [[False] * COLS for _ in range(ROWS)]
    for y in range(ROWS):
        for x in range(COLS):
            v = soft[y + pad][x + pad]
            # a little noise on the shore, never more than about a cell
            v += (noise(x * 0.10, y * 0.10, 7) - 0.5) * 0.45 + (noise(x * 0.25, y * 0.25, 8) - 0.5) * 0.2
            land[y][x] = v > 0.5 and RIM <= x < COLS - RIM and RIM <= y < ROWS - RIM
    # The start plot and a margin round it: always land.
    for y in range(PY - 4, PY + PS + 4):
        for x in range(PX - 4, PX + PS + 4):
            land[y][x] = True
    return land


def classify(land):
    """Which kind of water each water cell is: 'river' (the channel), 'pond'
    (the swellings and the two small lakes) or sea (everything else). Read off
    the same warped block lattice the island was cut from; cells the blur added
    next to a river/pond block take that block's kind (within 3 cells)."""
    pad = 12
    def warped(x, y):
        gx, gy = x, y
        wx = (noise(gx * 0.035, gy * 0.035, 3) - 0.5) * 2 * WARP + (noise(gx * 0.09, gy * 0.09, 5) - 0.5) * 5
        wy = (noise(gx * 0.035, gy * 0.035, 4) - 0.5) * 2 * WARP + (noise(gx * 0.09, gy * 0.09, 6) - 0.5) * 5
        return math.floor((gx + wx) / B), math.floor((gy + wy) / B)
    kind = {}
    for y in range(ROWS):
        for x in range(COLS):
            if land[y][x]:
                continue
            i, j = warped(x, y)
            if not in_island(i, j):
                continue                    # the river band runs on past the island: that is sea
            if (i, j) in LAKE or (is_river(i, j) and i in POND):
                kind[(x, y)] = 'pond'
            elif is_river(i, j):
                kind[(x, y)] = 'river'
    out = dict(kind)
    for y in range(ROWS):
        for x in range(COLS):
            if land[y][x] or (x, y) in out:
                continue
            best = None
            for d in range(1, 4):
                for dy in range(-d, d + 1):
                    for dx in range(-d, d + 1):
                        k = kind.get((x + dx, y + dy))
                        if k and best is None:
                            best = k
                if best:
                    break
            if best:
                out[(x, y)] = best
    return out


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


def emit_kinds(land, path):
    kinds = classify(land)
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
        '// docs/mockups/karten). Shores follow the 5x5 Building Plot lattice, see\n'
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
    land = build()
    # Hard rule: the start plot is dry.
    assert all(land[y][x] for y in range(PY, PY + PS) for x in range(PX, PX + PS))
    n = emit_dart(land, os.path.join(
        ROOT, 'lib', 'features', 'settlement', 'data', 'water_cells.dart'))
    rv, pd = emit_kinds(land, os.path.join(
        ROOT, 'lib', 'features', 'settlement', 'data', 'water_kinds.dart'))
    print(f'river {rv}, pond {pd}')
    preview(land, os.path.join(ROOT, 'docs', 'mockups', 'karten', 'shape.png'))
    dry = COLS * ROWS - n
    print(f'water {n}, land {dry} of {COLS * ROWS} ({100 * dry // (COLS * ROWS)} %)')


main()
