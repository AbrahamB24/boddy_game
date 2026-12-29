// Live fire for the Kindlet line: soft flickering flames (WebGL noise shader) anchored to the body parts through the
// per-frame matrices of the bake. The body hides whatever burns behind it (voxel ray test on a grid per flame).
const FIRE_E = {}, FIRE_M = {}, FIRE_O = {};
const NX = 9, NY = 13, Y0 = -0.15, Y1 = 1.4;             // vertex grid of one flame

function solidOf(o) {
  if (!o.data) o.data = Uint8Array.from(atob(o.bits), c => c.charCodeAt(0));
  return o;
}

/** Is there body between this screen point and the camera? Walks the view ray through every part. */
function hidden(solids, mats, sx, sy, depth) {
  for (let part = 0; part < solids.length; part++) {
    const o = solidOf(solids[part]), [nx, ny, nz] = o.n;
    const M = mats.slice(part * 12, part * 12 + 12);
    const p = [0, 0, 0], v = [sx, sy, depth];
    for (let r = 0; r < 3; r++) {                        // rows are orthogonal: invert by projecting
      const a = M[r * 4], b = M[r * 4 + 1], c = M[r * 4 + 2], k = (v[r] - M[r * 4 + 3]) / (a * a + b * b + c * c);
      p[0] += a * k; p[1] += b * k; p[2] += c * k;
    }
    for (let l = 0.9; l < 70; l += 0.9) {
      const x = Math.floor(p[0] - M[8] * l - o.o[0]), y = Math.floor(p[1] - M[9] * l - o.o[1]),
            z = Math.floor(p[2] - M[10] * l - o.o[2]);
      if (x < 0 || y < 0 || z < 0 || x >= nx || y >= ny || z >= nz) continue;
      const i = (x * ny + y) * nz + z;
      if (o.data[i >> 3] & (128 >> (i & 7))) return true;
    }
  }
  return false;
}

/** One look of fire; the first entry of every field is the default "campfire". */
const FIRE_LOOK = {
  c: ['#b81405', '#ff5c05', '#ffb314', '#fff2a8'], speed: 1, turb: 1, cel: 0, smoke: 0, solid: 0.86, soft: 0.28,
  tall: 1, wide: 1, glow: 0.3, sparks: 3, spark: '#ff9a3c', sparkSize: 1,
  // voxel-friendly extras: cell size in frame pixels (0 = smooth), shape of a cell, dark rim, square sparks
  px: 0, py: 0, shape: 'square', outline: 0, square: 0,
};

/** Triangles of all flames for one animation frame: x, y (frame pixels), u, v, seed, visibility. */
function fireMesh(emitters, solids, mats, look = FIRE_LOOK) {
  const flames = emitters.map((e, id) => {
    const M = mats.slice(e.part * 12, e.part * 12 + 12);
    const at = (r, q) => M[r] * q[0] + M[r + 1] * q[1] + M[r + 2] * q[2] + M[r + 3];
    const end = e.a.map((v, i) => v + e.d[i]);
    const base = [at(0, e.a), at(4, e.a)], tip = [at(0, end), at(4, end)];
    const px = Math.hypot(M[0], M[1], M[2]), L = Math.hypot(...e.d) * px;
    const collar = e.part === 0 && e.th < 1.5;           // ruffs stay flat, or they would cover the face
    const rise = L * (collar ? 0.08 : 0.3);
    let dx = tip[0] - base[0], dy = tip[1] - base[1] - rise;
    const len = Math.max(Math.hypot(dx, dy), e.w * px * 0.7);
    const l = Math.hypot(dx, dy) || 1;
    dx = dx / l * len * look.tall; dy = dy / l * len * look.tall;
    return { id, base, dx, dy, half: e.w * px * (collar ? 0.62 : 0.72) * look.wide, d0: at(8, e.a) - 2, d1: at(8, end) - 2 };
  }).sort((a, b) => (b.d0 + b.d1) - (a.d0 + a.d1));      // far flames first

  const out = [];
  for (const f of flames) {
    const len = Math.hypot(f.dx, f.dy), nx = -f.dy / len, ny = f.dx / len;
    const grid = [];
    for (let j = 0; j < NY; j++) {
      const v = Y0 + (Y1 - Y0) * j / (NY - 1);
      for (let i = 0; i < NX; i++) {
        const u = -1 + 2 * i / (NX - 1);
        const x = f.base[0] + f.dx * v + nx * u * f.half, y = f.base[1] + f.dy * v + ny * u * f.half;
        const depth = f.d0 + (f.d1 - f.d0) * Math.max(0, Math.min(1, v));
        grid.push([x, y, u, v, f.id * 7.31 % 19, hidden(solids, mats, x, y, depth) ? 0 : 1]);
      }
    }
    for (let j = 0; j < NY - 1; j++) {
      for (let i = 0; i < NX - 1; i++) {
        const a = j * NX + i;
        for (const k of [a, a + 1, a + NX, a + 1, a + NX + 1, a + NX]) out.push(...grid[k]);
      }
    }
  }
  return new Float32Array(out);
}

const VERT = `
attribute vec2 p; attribute vec2 uv; attribute float seed; attribute float vis;
varying vec2 vUv; varying float vSeed; varying float vVis;
void main() {
  vUv = uv; vSeed = seed; vVis = vis;
  gl_Position = vec4(p.x / 280.0 - 1.0, 1.0 - p.y / 224.0, 0.0, 1.0);
}`;
const FRAG = `
precision mediump float;
uniform float t;
uniform vec3 c0, c1, c2, c3;
uniform float turb, cel, smoke, solid, soft;
varying vec2 vUv; varying float vSeed; varying float vVis;
float hash(vec2 p) { p = fract(p * vec2(0.3183, 0.3678)); p += dot(p, p.yx + 19.19); return fract((p.x + p.y) * p.x * 17.0); }
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) { return 0.55 * noise(p) + 0.3 * noise(p * 2.1) + 0.15 * noise(p * 4.3); }
void main() {
  float n1 = fbm(vec2(vUv.x * 1.8 + vSeed, vUv.y * 2.4 - t * 2.8));
  float n2 = fbm(vec2(vUv.x * 4.0 - vSeed, vUv.y * 4.2 - t * 4.6));
  float up = clamp(vUv.y, 0.0, 1.4);
  float x = vUv.x + ((n1 - 0.5) * 1.3 * up + (n2 - 0.5) * 0.35) * turb;
  float y = vUv.y + (n2 - 0.5) * 0.7 * up * turb;
  float w = y < 0.3 ? mix(0.4, 0.82, smoothstep(-0.12, 0.3, y)) : 0.82 * clamp((1.18 - y) / 0.88, 0.0, 1.0);
  float body = 1.0 - abs(x) / max(w, 0.001);
  float heat = body * (1.05 - 0.55 * up) + (n2 - 0.5) * 0.55 * turb;
  float a = smoothstep(0.02, 0.02 + soft, heat) * smoothstep(-0.14, 0.08, y) * step(0.001, w) * vVis;
  a *= smoothstep(1.0, 0.82, abs(vUv.x)) * smoothstep(1.4, 1.2, vUv.y);
  if (cel > 0.5) heat = floor(clamp(heat, 0.0, 0.99) * 4.0) / 4.0 + 0.13;      // flat colour steps
  vec3 c = mix(c0, c1, smoothstep(0.08, 0.28, heat));
  c = mix(c, c2, smoothstep(0.30, 0.52, heat));
  c = mix(c, c3, smoothstep(0.55, 0.82, heat));
  vec4 fire = vec4(c * a, a * solid);
  float puff = fbm(vec2(vUv.x * 2.2 + vSeed * 3.0, vUv.y * 2.0 - t * 1.3));
  float sm = smoke * smoothstep(0.42, 0.75, puff) * smoothstep(0.55, 0.95, vUv.y) * smoothstep(1.4, 1.05, vUv.y)
           * smoothstep(0.95, 0.3, abs(vUv.x + (puff - 0.5))) * vVis;
  gl_FragColor = fire + vec4(vec3(0.16, 0.13, 0.13) * sm, sm) * (1.0 - fire.a);
}`;

const fireGL = (() => {
  const canvas = document.createElement('canvas');
  canvas.width = 560; canvas.height = 448;
  const gl = canvas.getContext('webgl', { premultipliedAlpha: true });
  if (!gl) return null;
  const program = gl.createProgram();
  for (const [kind, source] of [[gl.VERTEX_SHADER, VERT], [gl.FRAGMENT_SHADER, FRAG]]) {
    const s = gl.createShader(kind);
    gl.shaderSource(s, source);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(s));
    gl.attachShader(program, s);
  }
  gl.linkProgram(program);
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  let offset = 0;
  for (const [name, size] of [['p', 2], ['uv', 2], ['seed', 1], ['vis', 1]]) {
    const loc = gl.getAttribLocation(program, name);
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 24, offset);
    offset += size * 4;
  }
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  const uni = n => gl.getUniformLocation(program, n);
  const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
  return {
    draw(g, mesh, t, dx, look = FIRE_LOOK) {
      const w = look.px ? Math.round(560 / look.px) : 560, h = look.px ? Math.round(448 / (look.py || look.px)) : 448;
      gl.viewport(0, 448 - h, w, h);                      // top left corner of the canvas
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.bufferData(gl.ARRAY_BUFFER, mesh, gl.DYNAMIC_DRAW);
      gl.uniform1f(uni('t'), (t * look.speed) % 600);
      look.c.forEach((h, i) => gl.uniform3fv(uni('c' + i), rgb(h)));
      for (const k of ['turb', 'cel', 'smoke', 'solid', 'soft']) gl.uniform1f(uni(k), look[k]);
      gl.drawArrays(gl.TRIANGLES, 0, mesh.length / 6);
      if (look.px) {
        drawCells(g, canvas, w, h, dx, look);
        return;
      }
      g.drawImage(canvas, dx, 0);
      g.save();                                          // a soft glow around the flames
      g.globalCompositeOperation = 'lighter';
      g.globalAlpha = look.glow;
      g.filter = 'blur(9px)';
      g.drawImage(canvas, dx, 0);
      g.restore();
    },
  };
})();

/** Turns the low-resolution flame picture into blocks, cubes or triangles. */
const cellPad = document.createElement('canvas');
function drawCells(g, source, w, h, dx, look) {
  cellPad.width = w; cellPad.height = h;
  const pg = cellPad.getContext('2d', { willReadFrequently: true });
  pg.drawImage(source, 0, 0, w, h, 0, 0, w, h);
  const im = pg.getImageData(0, 0, w, h), d = im.data;
  const on = (x, y) => x >= 0 && y >= 0 && x < w && y < h && d[(y * w + x) * 4 + 3] > 90;
  const cells = [];
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      if (!on(x, y)) continue;
      const i = (y * w + x) * 4;
      const edge = look.outline && !(on(x - 1, y) && on(x + 1, y) && on(x, y - 1) && on(x, y + 1));
      cells.push([x, y, edge ? [110, 14, 4] : [d[i], d[i + 1], d[i + 2]]]);
    }
  }
  const sx = 560 / w, sy = 448 / h;
  const rgb = (c, k) => `rgb(${c.map(v => Math.min(255, v * k) | 0)})`;
  const poly = (colour, pts) => {
    g.fillStyle = g.strokeStyle = colour;
    g.beginPath();
    pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)));
    g.closePath();
    g.fill();
    g.stroke();
  };
  g.save();
  g.lineWidth = 0.7;
  if (look.glow) { g.shadowColor = 'rgba(255,120,20,0.9)'; g.shadowBlur = look.glow * 24; }
  for (const [x, y, c] of cells) {
    const X = dx + x * sx, Y = y * sy;
    if (look.shape === 'cube') {                          // small isometric cube: one colour, three shades
      const cx = X + sx / 2 + (y % 2 ? sx / 2 : 0), cy = Y + sy / 2, r = sx * 0.66, q = r * 0.5;
      poly(rgb(c, 1.12), [[cx, cy - r], [cx + r, cy - q], [cx, cy], [cx - r, cy - q]]);
      poly(rgb(c, 0.92), [[cx - r, cy - q], [cx, cy], [cx, cy + r], [cx - r, cy + q]]);
      poly(rgb(c, 0.72), [[cx + r, cy - q], [cx, cy], [cx, cy + r], [cx + r, cy + q]]);
    } else if (look.shape === 'tri') {
      const flip = (x + y) % 2;
      poly(rgb(c, 1.08), flip ? [[X, Y], [X + sx, Y], [X, Y + sy]] : [[X, Y], [X + sx, Y], [X + sx, Y + sy]]);
      poly(rgb(c, 0.86), flip ? [[X + sx, Y], [X + sx, Y + sy], [X, Y + sy]] : [[X, Y], [X + sx, Y + sy], [X, Y + sy]]);
    } else if (look.shape === 'gap') {
      g.fillStyle = rgb(c, 1);
      g.fillRect(X + 0.8, Y + 0.8, sx - 1.6, sy - 1.6);
    } else if (look.shape === 'layer') {                  // stacked plates with a lit top edge
      g.fillStyle = rgb(c, 0.95);
      g.fillRect(X, Y, sx + 0.5, sy);
      g.fillStyle = rgb(c, 1.18);
      g.fillRect(X, Y, sx + 0.5, 2);
      g.fillStyle = rgb(c, 0.68);
      g.fillRect(X, Y + sy - 2, sx + 0.5, 2);
    } else {
      g.fillStyle = rgb(c, 1);
      g.fillRect(X, Y, sx + 0.4, sy + 0.4);
    }
  }
  g.restore();
}

/** Small sparks drifting up from the flames; look.sparks = how many per third flame. */
function drawSparks(g, mesh, t, dx, look = FIRE_LOOK) {
  const perFlame = (NX - 1) * (NY - 1) * 6 * 6, root = 6 * (NX - 1) * 3 * 6 + 6 * 4 * 6;
  g.save();
  g.globalCompositeOperation = look.square ? 'source-over' : 'lighter';
  g.fillStyle = look.spark;
  for (let f = 0; f * perFlame < mesh.length; f++) {
    const o = f * perFlame + root;
    if (!mesh[o + 5]) continue;
    for (let n = 0; n < look.sparks; n++) {
      if ((f + n) % 3) continue;
      const q = (t * look.speed * (0.6 + ((f + n) % 4) * 0.14) + f * 0.37 + n * 0.29) % 1;
      g.globalAlpha = 1 - q;
      const x = mesh[o] + dx + Math.sin(q * 8 + f + n) * 14 * q, y = mesh[o + 1] - 10 - q * 70 * look.tall;
      const r = 2.3 * look.sparkSize * (1 - q * 0.6);
      if (look.square) {
        g.fillRect(Math.round(x / 3) * 3 - r, Math.round(y / 3) * 3 - r, r * 2, r * 2);
      } else {
        g.beginPath();
        g.arc(x, y, r, 0, 7);
        g.fill();
      }
    }
  }
  g.restore();
}
