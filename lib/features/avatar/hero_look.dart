import 'dart:collection';
import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart' show rootBundle;

// ── Hero: a little voxel figure for the profile (user 2026-12-22) ────────────
// Like the tutorial wizard, built from a handful of choices — body, head,
// item. The parts are rendered in Blender (tool/blender/hero_layers.py, the
// wizard's voxel kit) as transparent layers on one canvas, recoloured and
// stacked here, so every combination exists without a baked picture each.
//
// Stored as `hero:` + one base-36 digit per field inside the existing
// `profiles.avatar_species` text (see PortraitRef.parse): no new column.

/// Items whose glow or face takes the player's item colour (staff gem, book
/// seal, wand star, shield); the torch and lantern keep their own fire.
const kHeroTintedItems = {1, 4, 7, 8};

/// One thing the player can change.
class HeroField {
  final String id;
  final String label;
  final List<String> names; // style names, or colour names
  final List<Color>? colors; // set for colour fields
  const HeroField(this.id, this.label, this.names, [this.colors]);
  int get count => names.length;
  bool get isColor => colors != null;
}

const _outfitColors = <(String, Color)>[
  ('Blue', Color(0xFF3F5FB0)),
  ('Red', Color(0xFFB03A3A)),
  ('Green', Color(0xFF4A8F4F)),
  ('Purple', Color(0xFF7B4FA8)),
  ('Orange', Color(0xFFD9822B)),
  ('Teal', Color(0xFF2F9A9A)),
  ('Gold', Color(0xFFD8B840)),
  ('Brown', Color(0xFF7A5535)),
  ('Grey', Color(0xFF6E7480)),
  ('Night', Color(0xFF32323C)),
];
const _hairColors = <(String, Color)>[
  ('Black', Color(0xFF2B2520)),
  ('Brown', Color(0xFF6B4423)),
  ('Blonde', Color(0xFFD9B25F)),
  ('Red', Color(0xFFB5502A)),
  ('Grey', Color(0xFFA9A9A9)),
  ('White', Color(0xFFECECEC)),
  ('Auburn', Color(0xFF8A3B1E)),
  ('Chestnut', Color(0xFF8B5A2B)),
];
const _skinColors = <(String, Color)>[
  ('Light', Color(0xFFF6D3B3)),
  ('Fair', Color(0xFFE8B78D)),
  ('Tan', Color(0xFFC98B5F)),
  ('Brown', Color(0xFFA1693F)),
  ('Dark', Color(0xFF6E4427)),
  ('Pale', Color(0xFFFBDAC2)),
  ('Olive', Color(0xFFB98F62)),
  ('Deep', Color(0xFF4A2E1B)),
];
const _accentColors = <(String, Color)>[
  ('Ice', Color(0xFF6FD8FF)),
  ('Gold', Color(0xFFFFD45A)),
  ('Ruby', Color(0xFFFF5A5A)),
  ('Leaf', Color(0xFF7DFF7D)),
  ('Violet', Color(0xFFC07DFF)),
  ('Amber', Color(0xFFFF9A3A)),
  ('Pearl', Color(0xFFFFFFFF)),
  ('Rose', Color(0xFFFF8AD8)),
];

/// The choices, in the order they are stored. Order is part of the saved
/// format: only ever append.
final List<HeroField> kHeroFields = [
  const HeroField('body', 'Outfit', ['Robe', 'Tunic', 'Armor', 'Explorer']),
  HeroField(
    'bodyColor',
    'Colour',
    [for (final c in _outfitColors) c.$1],
    [for (final c in _outfitColors) c.$2],
  ),
  HeroField(
    'skin',
    'Skin',
    [for (final c in _skinColors) c.$1],
    [for (final c in _skinColors) c.$2],
  ),
  const HeroField('hair', 'Hair', ['None', 'Short', 'Long', 'Spiky', 'Bun']),
  HeroField(
    'hairColor',
    'Hair colour',
    [for (final c in _hairColors) c.$1],
    [for (final c in _hairColors) c.$2],
  ),
  const HeroField('beard', 'Beard', ['None', 'Short', 'Long', 'Mustache']),
  const HeroField('gear', 'Headgear', [
    'None',
    'Wizard hat',
    'Helmet',
    'Crown',
    'Hood',
    'Cap',
    'Horns',
  ]),
  HeroField(
    'gearColor',
    'Gear colour',
    [for (final c in _outfitColors) c.$1],
    [for (final c in _outfitColors) c.$2],
  ),
  const HeroField('item', 'Item', [
    'None',
    'Staff',
    'Sword',
    'Axe',
    'Book',
    'Torch',
    'Lantern',
    'Wand',
    'Shield',
  ]),
  HeroField(
    'accent',
    'Item glow',
    [for (final c in _accentColors) c.$1],
    [for (final c in _accentColors) c.$2],
  ),
];

/// An immutable set of choices. [v] holds one index per [kHeroFields] entry.
class HeroLook {
  final List<int> v;
  const HeroLook._(this.v);

  /// The wizard from the tutorial, near enough: the default for everyone.
  factory HeroLook.wizard() => HeroLook.of(const {
    'body': 0, 'bodyColor': 0, 'skin': 1, 'hair': 0, 'hairColor': 5,
    'beard': 2, 'gear': 1, 'gearColor': 0, 'item': 1, 'accent': 0,
  });

  factory HeroLook.of(Map<String, int> by) => HeroLook._([
    for (final f in kHeroFields) ((by[f.id] ?? 0) % f.count),
  ]);

  factory HeroLook.random([int? seed]) {
    final r = math.Random(seed);
    return HeroLook._([for (final f in kHeroFields) r.nextInt(f.count)]);
  }

  int get(String id) => v[kHeroFields.indexWhere((f) => f.id == id)];

  HeroLook with_(String id, int value) {
    final i = kHeroFields.indexWhere((f) => f.id == id);
    final n = List<int>.of(v);
    n[i] = value % kHeroFields[i].count;
    return HeroLook._(n);
  }

  static const prefix = 'hero:';

  String get code =>
      prefix + [for (final x in v) x.toRadixString(36)].join();

  /// Null for anything that is not a hero code. Missing digits (a code saved
  /// before a field was appended) fall back to 0; a digit out of range wraps.
  static HeroLook? parse(Object? raw) {
    if (raw is! String || !raw.startsWith(prefix)) return null;
    final s = raw.substring(prefix.length);
    final out = <int>[];
    for (var i = 0; i < kHeroFields.length; i++) {
      final d = i < s.length ? int.tryParse(s[i], radix: 36) : 0;
      out.add((d ?? 0) % kHeroFields[i].count);
    }
    return HeroLook._(out);
  }

  Color color(String id) {
    final f = kHeroFields.firstWhere((f) => f.id == id);
    return f.colors![get(id)];
  }

  @override
  bool operator ==(Object other) => other is HeroLook && other.code == code;

  @override
  int get hashCode => code.hashCode;
}

// ── Drawing: stacked Blender layers ──────────────────────────────────────

/// Canvas of every layer (tool/blender/hero_layers.py: W x H).
const kHeroW = 320, kHeroH = 440;

/// Multiplies a layer with [c] (the layers are rendered white, so the voxel
/// shading survives) with a little gain, because the lit tops of the render
/// are not pure white.
ColorFilter _tint(Color c) {
  const g = 1.16;
  return ColorFilter.matrix(<double>[
    c.r * g, 0, 0, 0, 0, //
    0, c.g * g, 0, 0, 0,
    0, 0, c.b * g, 0, 0,
    0, 0, 0, 1, 0,
  ]);
}

/// A finished figure plus where its light sources are (fractions of the
/// canvas), so the live view can pulse them.
class HeroImage {
  final ui.Image image;
  final List<({Offset at, Color color})> lights;
  const HeroImage(this.image, this.lights);
}

/// Builds and remembers composites. Layers are decoded only while one is being
/// built and dropped again (decoded bytes are what a phone runs out of), the
/// finished figures are kept, least recently used out first.
class HeroComposer {
  HeroComposer._();
  static final HeroComposer instance = HeroComposer._();

  static const _keep = 24;
  final LinkedHashMap<String, HeroImage> _done = LinkedHashMap();
  final Map<String, Future<HeroImage>> _busy = {};

  HeroImage? peek(HeroLook l) => _done[l.code];

  Future<HeroImage> get(HeroLook l) {
    final hit = _done.remove(l.code);
    if (hit != null) {
      _done[l.code] = hit;
      return Future.value(hit);
    }
    return _busy.putIfAbsent(l.code, () async {
      try {
        final r = await _compose(l);
        _done[l.code] = r;
        while (_done.length > _keep) {
          // Not disposed: a widget may still be drawing the oldest one.
          _done.remove(_done.keys.first);
        }
        return r;
      } finally {
        _busy.remove(l.code);
      }
    });
  }

  Future<ui.Image?> _layer(String name) async {
    try {
      final data = await rootBundle.load('assets/images/hero/$name.png');
      final codec = await ui.instantiateImageCodec(data.buffer.asUint8List());
      final f = await codec.getNextFrame();
      codec.dispose();
      return f.image;
    } catch (_) {
      return null; // a layer this look does not have
    }
  }

  /// Centre of the opaque pixels (alpha > 128) of [im], optionally only the
  /// top [topShare] of their height, as a fraction of the canvas.
  Future<Offset?> _centre(ui.Image im, {double topShare = 1}) async {
    final bd = await im.toByteData();
    if (bd == null) return null;
    final w = im.width, h = im.height;
    var minY = h, maxY = -1;
    for (var y = 0; y < h; y++) {
      for (var x = 0; x < w; x++) {
        if (bd.getUint8((y * w + x) * 4 + 3) > 128) {
          if (y < minY) minY = y;
          if (y > maxY) maxY = y;
        }
      }
    }
    if (maxY < 0) return null;
    final limit = minY + ((maxY - minY) * topShare).round();
    var sx = 0, sy = 0, n = 0;
    for (var y = minY; y <= limit; y++) {
      for (var x = 0; x < w; x++) {
        if (bd.getUint8((y * w + x) * 4 + 3) > 128) {
          sx += x;
          sy += y;
          n++;
        }
      }
    }
    return n == 0 ? null : Offset(sx / n / w, sy / n / h);
  }

  Future<HeroImage> _compose(HeroLook l) async {
    final body = l.get('body'), hair = l.get('hair'), beard = l.get('beard');
    final gear = l.get('gear'), item = l.get('item');
    // Hats and helmets own the top of the head; hair under them would poke out,
    // and spikes would stand up through a crown.
    final hairShown =
        hair > 0 &&
        gear != 1 &&
        gear != 2 &&
        gear != 4 &&
        gear != 5 &&
        gear != 6 &&
        !(gear == 3 && hair == 3);
    final stack = <(String, Color?)>[
      ('skin_$body', l.color('skin')), // skin that no clothing covers (layers of a body never overlap)
      ('body_${body}_c', l.color('bodyColor')),
      ('body_${body}_f', null),
      ('face', null),
      if (beard > 0 && gear != 4) ('beard_$beard', l.color('hairColor')),
      if (hairShown) ('hair_$hair', l.color('hairColor')),
      if (gear > 0) ('gear_${gear}_c', l.color('gearColor')),
      if (gear > 0) ('gear_${gear}_f', null),
      // a hood's cowl lies on the shoulders: the beard hangs over it, not under it
      if (beard > 0 && gear == 4) ('beard_$beard', l.color('hairColor')),
      if (item > 0) ('item_${item}_f', null),
      if (item > 0) ('item_${item}_c', kHeroTintedItems.contains(item) ? l.color('accent') : null),
    ];
    final rec = ui.PictureRecorder();
    final canvas = Canvas(rec);
    final lights = <({Offset at, Color color})>[];
    for (final (name, tint) in stack) {
      final im = await _layer(name);
      if (im == null) continue;
      final paint = Paint()..filterQuality = FilterQuality.none;
      if (tint != null) paint.colorFilter = _tint(tint);
      canvas.drawImage(im, Offset.zero, paint);
      if (name == 'item_${item}_c' && (item == 1 || item == 6 || item == 7)) {
        final c = await _centre(im);
        if (c != null) {
          lights.add((at: c, color: item == 6 ? const Color(0xFFFFC24A) : l.color('accent')));
        }
      }
      if (name == 'item_${item}_f' && item == 5) {
        final c = await _centre(im, topShare: 0.14);
        if (c != null) lights.add((at: c, color: const Color(0xFFFFB347)));
      }
      im.dispose();
    }
    final pic = rec.endRecording();
    final out = await pic.toImage(kHeroW, kHeroH);
    pic.dispose();
    return HeroImage(out, lights);
  }
}

/// The figure, to fill a square of [size]. [live] adds a gentle breath and the
/// pulsing light of the item (the live element, like every monster's); off it
/// is static and cheap, which is what lists want. [bust] crops to head and
/// shoulders for small pictures.
class HeroView extends StatefulWidget {
  final HeroLook look;
  final double size;
  final bool live;
  final bool bust;

  const HeroView({
    super.key,
    required this.look,
    required this.size,
    this.live = false,
    this.bust = false,
  });

  @override
  State<HeroView> createState() => _HeroViewState();
}

class _HeroViewState extends State<HeroView>
    with SingleTickerProviderStateMixin {
  AnimationController? _c;
  HeroImage? _img;

  @override
  void initState() {
    super.initState();
    _img = HeroComposer.instance.peek(widget.look);
    if (_img == null) _load();
    _sync();
  }

  @override
  void didUpdateWidget(covariant HeroView old) {
    super.didUpdateWidget(old);
    if (old.look != widget.look) {
      final cached = HeroComposer.instance.peek(widget.look);
      if (cached != null) {
        _img = cached;
      } else {
        _load();
      }
    }
    _sync();
  }

  Future<void> _load() async {
    final want = widget.look;
    final r = await HeroComposer.instance.get(want);
    if (mounted && widget.look == want) setState(() => _img = r);
  }

  void _sync() {
    if (widget.live && _c == null) {
      _c = AnimationController(
        vsync: this,
        duration: const Duration(milliseconds: 2600),
      )..repeat();
    } else if (!widget.live && _c != null) {
      _c!.dispose();
      _c = null;
    }
  }

  @override
  void dispose() {
    _c?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final img = _img;
    final s = widget.size;
    return SizedBox(
      width: s,
      height: s,
      child: img == null
          ? null
          : RepaintBoundary(
              child: _c == null
                  ? CustomPaint(
                      painter: _HeroPainter(img, 0, false, widget.bust),
                    )
                  : AnimatedBuilder(
                      animation: _c!,
                      builder: (_, _) => CustomPaint(
                        painter: _HeroPainter(img, _c!.value, true, widget.bust),
                      ),
                    ),
            ),
    );
  }
}

class _HeroPainter extends CustomPainter {
  final HeroImage img;
  final double t;
  final bool live;
  final bool bust;
  _HeroPainter(this.img, this.t, this.live, this.bust);

  @override
  void paint(Canvas canvas, Size size) {
    // The whole figure fits the square; a bust shows head and shoulders,
    // filling the width.
    final src = bust
        ? Rect.fromLTWH(kHeroW * 0.12, kHeroH * 0.22, kHeroW * 0.76, kHeroH * 0.50)
        : Rect.fromLTWH(0, 0, kHeroW.toDouble(), kHeroH.toDouble());
    final scale = math.min(size.width / src.width, size.height / src.height);
    final dw = src.width * scale, dh = src.height * scale;
    final dst = Rect.fromLTWH((size.width - dw) / 2, size.height - dh, dw, dh);

    canvas.save();
    if (live) {
      // Breathing: stretch up from the feet, as Wick does.
      final b = math.sin(t * math.pi * 2);
      canvas.translate(size.width / 2, size.height);
      canvas.scale(1 - b * 0.004, 1 + b * 0.012);
      canvas.translate(-size.width / 2, -size.height);
    }
    canvas.drawImageRect(
      img.image,
      src,
      dst,
      Paint()..filterQuality = FilterQuality.medium,
    );
    if (live) {
      final pulse = 0.55 + 0.45 * math.sin(t * math.pi * 4);
      for (final l in img.lights) {
        final px = img.image.width * l.at.dx, py = img.image.height * l.at.dy;
        final c = Offset(
          dst.left + (px - src.left) * scale,
          dst.top + (py - src.top) * scale,
        );
        final r = dw * 0.24;
        canvas.drawCircle(
          c,
          r,
          Paint()
            ..blendMode = BlendMode.plus
            ..shader = RadialGradient(
              colors: [
                l.color.withValues(alpha: 0.5 * pulse),
                l.color.withValues(alpha: 0),
              ],
            ).createShader(Rect.fromCircle(center: c, radius: r)),
        );
      }
    }
    canvas.restore();
  }

  @override
  bool shouldRepaint(covariant _HeroPainter old) =>
      old.img != img || old.t != t || old.live != live || old.bust != bust;
}
