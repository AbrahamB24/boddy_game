// Dev entry: BUILDING REVIEW PLAYER — every bundled building, animated, with
// pins you can set on the picture to tell Claude what has to change.
//
//   flutter run -d chrome  -t lib/building_review.dart
//   flutter run -d windows -t lib/building_review.dart
//
// Overview grid -> tap a building -> viewer. In the viewer: tap the picture to
// drop a numbered pin, type what is wrong, then "Export" copies ALL notes as
// text (id, pin number, position in %, note) — paste that into the chat.
// Pins are saved on this device (shared_preferences) and survive a restart.
import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'features/settlement/data/building_art.dart';
import 'features/settlement/data/building_definitions.dart';
import 'features/settlement/data/building_model.dart';
import 'features/settlement/widgets/animated_building_art.dart';
import 'features/settlement/widgets/day_night.dart';

const _kPrefsKey = 'building_review_pins_v1';

class Pin {
  double x, y; // 0..1 of the picture
  String note;
  bool night;
  Pin(this.x, this.y, this.note, this.night);
  Map<String, dynamic> toJson() => {'x': x, 'y': y, 'n': note, 'night': night};
  static Pin fromJson(Map<String, dynamic> j) => Pin(
    (j['x'] as num).toDouble(),
    (j['y'] as num).toDouble(),
    j['n'] as String? ?? '',
    j['night'] == true,
  );
}

/// All pins by building id; the one place that saves.
class PinStore extends ChangeNotifier {
  final Map<String, List<Pin>> byId = {};
  SharedPreferences? _prefs;

  Future<void> load() async {
    _prefs = await SharedPreferences.getInstance();
    final raw = _prefs!.getString(_kPrefsKey);
    if (raw == null) return;
    try {
      final m = jsonDecode(raw) as Map<String, dynamic>;
      for (final e in m.entries) {
        byId[e.key] = [
          for (final p in e.value as List)
            Pin.fromJson(Map<String, dynamic>.from(p as Map)),
        ];
      }
    } catch (_) {}
    notifyListeners();
  }

  List<Pin> of(String id) => byId[id] ?? const [];
  int get total => byId.values.fold(0, (a, l) => a + l.length);
  int buildingsWithPins() => byId.values.where((l) => l.isNotEmpty).length;

  void changed() {
    byId.removeWhere((_, l) => l.isEmpty);
    _prefs?.setString(
      _kPrefsKey,
      jsonEncode({for (final e in byId.entries) e.key: e.value.map((p) => p.toJson()).toList()}),
    );
    notifyListeners();
  }

  void add(String id, Pin p) {
    (byId[id] ??= []).add(p);
    changed();
  }

  void remove(String id, Pin p) {
    byId[id]?.remove(p);
    changed();
  }

  void clear() {
    byId.clear();
    changed();
  }

  String export() {
    final b = StringBuffer('Gebäude-Review — $total Punkte in ${buildingsWithPins()} Gebäuden\n');
    for (final id in _ids) {
      final l = of(id);
      if (l.isEmpty) continue;
      b.writeln('\n$id (${_nameOf(id)}):');
      for (var i = 0; i < l.length; i++) {
        final p = l[i];
        b.writeln(
          '  ${i + 1}. [${(p.x * 100).round()} % von links, ${(p.y * 100).round()} % von oben'
          '${p.night ? ', Nacht' : ''}] ${p.note.isEmpty ? '(ohne Text)' : p.note}',
        );
      }
    }
    return b.toString();
  }
}

final List<String> _ids = (kBundledBuildingArt.toList()
  ..sort((a, b) {
    String base(String s) => s.replaceFirst(RegExp(r'_r\d$'), '');
    final c = base(a).compareTo(base(b));
    return c != 0 ? c : a.compareTo(b);
  }));

String _nameOf(String id) {
  final base = id.replaceFirst(RegExp(r'_r\d$'), '');
  final era = RegExp(r'_r(\d)$').firstMatch(id)?.group(1);
  String? name;
  for (final d in kBuildingDefs.values) {
    if (d.artId == id || d.id == id) {
      name = d.name;
      break;
    }
  }
  name ??= kBuildingDefs[base]?.name ?? base.replaceAll('_', ' ');
  return era == null ? name : '$name · Ära $era';
}

String _animSummary(String id) {
  final spec = kBuildingAnim[id];
  if (spec == null) return 'keine Animation';
  final c = <AnimKind, int>{};
  for (final l in spec.layers) {
    c[l.kind] = (c[l.kind] ?? 0) + 1;
  }
  return c.entries.map((e) => '${e.value}× ${e.key.name}').join(' · ');
}

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final store = PinStore();
  await store.load();
  runApp(ReviewApp(store: store));
}

class ReviewApp extends StatelessWidget {
  final PinStore store;
  const ReviewApp({super.key, required this.store});

  @override
  Widget build(BuildContext context) => MaterialApp(
    debugShowCheckedModeBanner: false,
    theme: ThemeData.dark(useMaterial3: true).copyWith(
      scaffoldBackgroundColor: const Color(0xFF23262B),
    ),
    home: Overview(store: store),
  );
}

// ── Overview: every building at a glance, animated ─────────────────────────

class Overview extends StatefulWidget {
  final PinStore store;
  const Overview({super.key, required this.store});
  @override
  State<Overview> createState() => _OverviewState();
}

class _OverviewState extends State<Overview> {
  bool _night = false;
  bool _onlyPins = false;
  bool _onlyAnim = false;

  @override
  void initState() {
    super.initState();
    widget.store.addListener(_r);
  }

  @override
  void dispose() {
    widget.store.removeListener(_r);
    super.dispose();
  }

  void _r() => setState(() {});

  @override
  Widget build(BuildContext context) {
    final store = widget.store;
    final ids = [
      for (final id in _ids)
        if ((!_onlyPins || store.of(id).isNotEmpty) &&
            (!_onlyAnim || kBuildingAnim[id] != null))
          id,
    ];
    return Scaffold(
      appBar: AppBar(
        title: Text('Gebäude-Review · ${ids.length}/${_ids.length}'),
        actions: [
          FilterChip(
            label: const Text('nur animierte'),
            selected: _onlyAnim,
            onSelected: (v) => setState(() => _onlyAnim = v),
          ),
          const SizedBox(width: 8),
          FilterChip(
            label: Text('nur mit Punkten (${store.buildingsWithPins()})'),
            selected: _onlyPins,
            onSelected: (v) => setState(() => _onlyPins = v),
          ),
          const SizedBox(width: 8),
          _NightToggle(night: _night, onChanged: (v) => setState(() => _night = v)),
          const SizedBox(width: 8),
          ExportButton(store: store),
          const SizedBox(width: 12),
        ],
      ),
      body: GridView.builder(
        padding: const EdgeInsets.all(12),
        gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
          maxCrossAxisExtent: 300,
          childAspectRatio: 1.0,
          crossAxisSpacing: 10,
          mainAxisSpacing: 10,
        ),
        itemCount: ids.length,
        itemBuilder: (_, i) {
          final id = ids[i];
          final n = store.of(id).length;
          return InkWell(
            onTap: () => Navigator.of(context).push(
              MaterialPageRoute(
                builder: (_) => Viewer(store: store, ids: ids, index: i, night: _night),
              ),
            ),
            child: Container(
              decoration: BoxDecoration(
                color: const Color(0xFF2E3238),
                border: Border.all(
                  color: n > 0 ? Colors.orangeAccent : Colors.white12,
                  width: n > 0 ? 2 : 1,
                ),
                borderRadius: BorderRadius.circular(6),
              ),
              padding: const EdgeInsets.all(6),
              child: Column(
                children: [
                  Expanded(
                    child: ArtView(id: id, night: _night, animated: true, pins: const []),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    '${_nameOf(id)}${n > 0 ? '  ·  $n ●' : ''}',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      fontSize: 12,
                      color: n > 0 ? Colors.orangeAccent : Colors.white,
                    ),
                  ),
                  Text(
                    _animSummary(id),
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 10, color: Colors.white54),
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }
}

class _NightToggle extends StatelessWidget {
  final bool night;
  final ValueChanged<bool> onChanged;
  const _NightToggle({required this.night, required this.onChanged});
  @override
  Widget build(BuildContext context) => SegmentedButton<bool>(
    showSelectedIcon: false,
    segments: const [
      ButtonSegment(value: false, label: Text('Tag')),
      ButtonSegment(value: true, label: Text('Nacht')),
    ],
    selected: {night},
    onSelectionChanged: (s) => onChanged(s.first),
  );
}

class ExportButton extends StatelessWidget {
  final PinStore store;
  const ExportButton({super.key, required this.store});
  @override
  Widget build(BuildContext context) => Row(
    mainAxisSize: MainAxisSize.min,
    children: [
      FilledButton.icon(
        icon: const Icon(Icons.copy),
        label: Text('Export (${store.total})'),
        onPressed: store.total == 0
            ? null
            : () async {
                final text = store.export();
                await Clipboard.setData(ClipboardData(text: text));
                if (!context.mounted) return;
                showDialog<void>(
                  context: context,
                  builder: (_) => AlertDialog(
                    title: const Text('In die Zwischenablage kopiert'),
                    content: SizedBox(
                      width: 560,
                      child: SingleChildScrollView(child: SelectableText(text)),
                    ),
                    actions: [
                      TextButton(
                        onPressed: () {
                          store.clear();
                          Navigator.pop(context);
                        },
                        child: const Text('Alle Punkte löschen'),
                      ),
                      TextButton(
                        onPressed: () => Navigator.pop(context),
                        child: const Text('Schliessen'),
                      ),
                    ],
                  ),
                );
              },
      ),
    ],
  );
}

// ── The picture: animated or still, day or night, pins on top ─────────────

class ArtView extends StatefulWidget {
  final String id;
  final bool night;
  final bool animated;
  final List<Pin> pins;
  final void Function(double x, double y)? onTapAt;
  final Pin? selected;
  final ValueChanged<Pin>? onPinTap;

  /// Counter-scale for the pins, so they keep their size while zoomed.
  final double pinScale;

  const ArtView({
    super.key,
    required this.id,
    required this.night,
    required this.animated,
    required this.pins,
    this.onTapAt,
    this.selected,
    this.onPinTap,
    this.pinScale = 1,
  });

  @override
  State<ArtView> createState() => _ArtViewState();
}

class _ArtViewState extends State<ArtView> {
  double? _aspect;
  ImageStream? _stream;
  ImageStreamListener? _l;

  @override
  void initState() {
    super.initState();
    _resolve();
  }

  @override
  void didUpdateWidget(ArtView old) {
    super.didUpdateWidget(old);
    if (old.id != widget.id) {
      _aspect = null;
      _resolve();
    }
  }

  void _resolve() {
    if (_l != null) _stream?.removeListener(_l!);
    final s = AssetImage('assets/images/buildings/${widget.id}.webp').resolve(ImageConfiguration.empty);
    _l = ImageStreamListener((info, _) {
      if (mounted) {
        setState(() => _aspect = info.image.height / info.image.width);
      }
    });
    _stream = s..addListener(_l!);
  }

  @override
  void dispose() {
    if (_l != null) _stream?.removeListener(_l!);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final aspect = kBuildingAnim[widget.id]?.aspect ?? _aspect;
    if (aspect == null) return const SizedBox();
    return LayoutBuilder(
      builder: (context, c) {
        var w = c.maxWidth;
        var h = w * aspect;
        if (h > c.maxHeight) {
          h = c.maxHeight;
          w = h / aspect;
        }
        final spec = widget.animated ? kBuildingAnim[widget.id] : null;
        Widget art(bool lights) => spec != null
            ? Align(
                alignment: Alignment.bottomCenter,
                child: AnimatedBuildingArt(
                  defId: widget.id,
                  spec: spec,
                  width: w,
                  phaseSeed: 7,
                  lightsOnly: lights,
                ),
              )
            : Image.asset(
                'assets/images/buildings/${widget.id}.webp',
                width: w,
                height: h,
                fit: BoxFit.fill,
              );
        final day = art(false);
        final picture = SizedBox(
          width: w,
          height: h,
          child: Stack(
            clipBehavior: Clip.none,
            children: [
              if (widget.night)
                ColorFiltered(
                  colorFilter: const ColorFilter.mode(kNightColor, BlendMode.modulate),
                  child: SizedBox(width: w, height: h, child: day),
                )
              else
                SizedBox(width: w, height: h, child: day),
              // Lit windows above the darkness, exactly as on the map.
              if (widget.night && spec != null)
                SizedBox(width: w, height: h, child: art(true)),
              if (widget.onTapAt != null)
                Positioned.fill(
                  child: GestureDetector(
                    behavior: HitTestBehavior.opaque,
                    onTapUp: (d) => widget.onTapAt!(
                      (d.localPosition.dx / w).clamp(0.0, 1.0),
                      (d.localPosition.dy / h).clamp(0.0, 1.0),
                    ),
                  ),
                ),
              for (var i = 0; i < widget.pins.length; i++)
                Positioned(
                  left: widget.pins[i].x * w - 13,
                  top: widget.pins[i].y * h - 13,
                  child: GestureDetector(
                    onTap: () => widget.onPinTap?.call(widget.pins[i]),
                    child: Transform.scale(
                      scale: widget.pinScale,
                      child: Container(
                        width: 26,
                        height: 26,
                        alignment: Alignment.center,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: widget.pins[i] == widget.selected
                              ? Colors.redAccent
                              : Colors.orangeAccent,
                          border: Border.all(color: Colors.white, width: 2),
                        ),
                        child: Text(
                          '${i + 1}',
                          style: const TextStyle(
                            color: Colors.black,
                            fontWeight: FontWeight.bold,
                            fontSize: 13,
                          ),
                        ),
                      ),
                    ),
                  ),
                ),
            ],
          ),
        );
        return Center(child: picture);
      },
    );
  }
}

// ── Viewer: one building big, pins, notes, prev/next ──────────────────────

class Viewer extends StatefulWidget {
  final PinStore store;
  final List<String> ids;
  final int index;
  final bool night;
  const Viewer({
    super.key,
    required this.store,
    required this.ids,
    required this.index,
    required this.night,
  });
  @override
  State<Viewer> createState() => _ViewerState();
}

class _ViewerState extends State<Viewer> {
  late int _i = widget.index;
  late bool _night = widget.night;
  bool _animated = true;
  bool _pinMode = true;
  Pin? _sel;
  final _focus = FocusNode();
  final _note = TextEditingController();
  final _tc = TransformationController();

  double get _zoom => _tc.value.getMaxScaleOnAxis();

  void _zoomBy(double f) {
    final z = (_zoom * f).clamp(1.0, 10.0);
    final k = z / _zoom;
    // Zoom about the middle of the picture area.
    final box = context.findRenderObject() as RenderBox?;
    final c = box == null
        ? Offset.zero
        : Offset((box.size.width - 320) / 2, box.size.height / 2);
    _tc.value = _tc.value.clone()
      ..translateByDouble(c.dx, c.dy, 0, 1)
      ..scaleByDouble(k, k, 1, 1)
      ..translateByDouble(-c.dx, -c.dy, 0, 1);
  }

  String get id => widget.ids[_i];

  @override
  void initState() {
    super.initState();
    widget.store.addListener(_r);
    _tc.addListener(_r);
  }

  @override
  void dispose() {
    widget.store.removeListener(_r);
    _tc.dispose();
    _focus.dispose();
    _note.dispose();
    super.dispose();
  }

  void _r() => setState(() {});

  void _go(int d) {
    final n = _i + d;
    if (n < 0 || n >= widget.ids.length) return;
    setState(() {
      _i = n;
      _tc.value = Matrix4.identity();
      _select(null);
    });
  }

  void _select(Pin? p) {
    _sel = p;
    _note.text = p?.note ?? '';
  }

  @override
  Widget build(BuildContext context) {
    final store = widget.store;
    final pins = store.of(id);
    return KeyboardListener(
      focusNode: _focus,
      autofocus: true,
      onKeyEvent: (e) {
        if (e is! KeyDownEvent) return;
        if (FocusManager.instance.primaryFocus?.context?.widget is EditableText) return;
        if (e.logicalKey == LogicalKeyboardKey.arrowLeft) _go(-1);
        if (e.logicalKey == LogicalKeyboardKey.arrowRight) _go(1);
        if (e.logicalKey == LogicalKeyboardKey.escape) Navigator.pop(context);
      },
      child: Scaffold(
        appBar: AppBar(
          title: Text('${_nameOf(id)}  ·  $id'),
          actions: [
            IconButton(
              icon: const Icon(Icons.chevron_left),
              onPressed: _i > 0 ? () => _go(-1) : null,
            ),
            Center(child: Text('${_i + 1}/${widget.ids.length}')),
            IconButton(
              icon: const Icon(Icons.chevron_right),
              onPressed: _i < widget.ids.length - 1 ? () => _go(1) : null,
            ),
            const SizedBox(width: 8),
            _NightToggle(night: _night, onChanged: (v) => setState(() => _night = v)),
            const SizedBox(width: 8),
            ExportButton(store: store),
            const SizedBox(width: 12),
          ],
        ),
        body: Row(
          children: [
            Expanded(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: InteractiveViewer(
                  transformationController: _tc,
                  minScale: 1,
                  maxScale: 10,
                  clipBehavior: Clip.hardEdge,
                  child: ArtView(
                    id: id,
                    night: _night,
                    animated: _animated,
                    pins: pins,
                    pinScale: 1 / _zoom,
                    selected: _sel,
                    onPinTap: (p) => setState(() => _select(p)),
                    onTapAt: _pinMode
                        ? (x, y) {
                            final p = Pin(x, y, '', _night);
                            store.add(id, p);
                            setState(() => _select(p));
                          }
                        : null,
                  ),
                ),
              ),
            ),
            Container(
              width: 320,
              color: const Color(0xFF2E3238),
              padding: const EdgeInsets.all(12),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(_animSummary(id), style: const TextStyle(color: Colors.white70)),
                  const SizedBox(height: 8),
                  SwitchListTile(
                    dense: true,
                    contentPadding: EdgeInsets.zero,
                    title: const Text('Animation'),
                    subtitle: const Text('aus = Standbild'),
                    value: _animated,
                    onChanged: (v) => setState(() => _animated = v),
                  ),
                  SwitchListTile(
                    dense: true,
                    contentPadding: EdgeInsets.zero,
                    title: const Text('Punkte setzen'),
                    subtitle: const Text('Tippen aufs Bild = neuer Punkt'),
                    value: _pinMode,
                    onChanged: (v) => setState(() => _pinMode = v),
                  ),
                  Row(
                    children: [
                      IconButton(
                        icon: const Icon(Icons.zoom_out),
                        onPressed: () => _zoomBy(1 / 1.5),
                      ),
                      Text('${(_zoom * 100).round()} %'),
                      IconButton(
                        icon: const Icon(Icons.zoom_in),
                        onPressed: () => _zoomBy(1.5),
                      ),
                      TextButton(
                        onPressed: () => _tc.value = Matrix4.identity(),
                        child: const Text('1:1'),
                      ),
                    ],
                  ),
                  const Text(
                    'Mausrad / Pinch = zoomen, ziehen = verschieben',
                    style: TextStyle(color: Colors.white38, fontSize: 11),
                  ),
                  const Divider(),
                  if (_sel != null) ...[
                    Text('Punkt ${pins.indexOf(_sel!) + 1}: was ist zu ändern?'),
                    const SizedBox(height: 6),
                    TextField(
                      controller: _note,
                      autofocus: true,
                      minLines: 2,
                      maxLines: 5,
                      decoration: const InputDecoration(
                        border: OutlineInputBorder(),
                        hintText: 'z. B. Fahne bewegt sich nicht / Dach zu dunkel',
                      ),
                      onChanged: (t) {
                        _sel!.note = t;
                        store.changed();
                      },
                    ),
                    Align(
                      alignment: Alignment.centerRight,
                      child: TextButton.icon(
                        icon: const Icon(Icons.delete_outline),
                        label: const Text('Punkt löschen'),
                        onPressed: () {
                          store.remove(id, _sel!);
                          setState(() => _select(null));
                        },
                      ),
                    ),
                    const Divider(),
                  ],
                  Expanded(
                    child: pins.isEmpty
                        ? const Text(
                            'Noch keine Punkte. Tippe auf die Stelle, die nicht stimmt.',
                            style: TextStyle(color: Colors.white54),
                          )
                        : ListView(
                            children: [
                              for (var k = 0; k < pins.length; k++)
                                ListTile(
                                  dense: true,
                                  selected: pins[k] == _sel,
                                  leading: CircleAvatar(
                                    radius: 12,
                                    backgroundColor: Colors.orangeAccent,
                                    child: Text(
                                      '${k + 1}',
                                      style: const TextStyle(color: Colors.black, fontSize: 12),
                                    ),
                                  ),
                                  title: Text(
                                    pins[k].note.isEmpty ? '(ohne Text)' : pins[k].note,
                                    maxLines: 2,
                                    overflow: TextOverflow.ellipsis,
                                  ),
                                  onTap: () => setState(() => _select(pins[k])),
                                ),
                            ],
                          ),
                  ),
                  const Text(
                    '← → = anderes Gebäude · Esc = zurück',
                    style: TextStyle(color: Colors.white38, fontSize: 11),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
