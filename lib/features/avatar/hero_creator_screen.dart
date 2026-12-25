import 'package:flutter/material.dart' hide Text;

import '../../core/theme/kit_buttons.dart';
import '../../core/theme/kit_inputs.dart';
import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../../core/ui/game_text.dart';
import '../../core/ui/pressable.dart';
import 'hero_look.dart';

/// The hero creator (user 2026-12-22): build a little voxel figure for the
/// profile from a body, a head and an item. Pops the chosen [HeroLook] when
/// "Use this hero" is pressed, null when left — the portrait picker takes it
/// from there (preview first, Save there).
class HeroCreatorScreen extends StatefulWidget {
  final HeroLook? start;
  /// Which tab opens first (0 body, 1 head, 2 item) — for screenshots.
  final int tab;
  const HeroCreatorScreen({super.key, this.start, this.tab = 0});

  @override
  State<HeroCreatorScreen> createState() => _HeroCreatorScreenState();
}

enum _Tab { body, head, item }

const _tabFields = <_Tab, List<String>>{
  _Tab.body: ['body', 'bodyColor', 'skin'],
  _Tab.head: ['hair', 'hairColor', 'beard', 'gear', 'gearColor'],
  _Tab.item: ['item', 'accent'],
};

class _HeroCreatorScreenState extends State<HeroCreatorScreen> {
  late HeroLook _look = widget.start ?? HeroLook.wizard();
  late _Tab _tab = _Tab.values[widget.tab.clamp(0, 2)];
  int _dice = 0;

  void _set(String id, int v) => setState(() => _look = _look.with_(id, v));

  @override
  Widget build(BuildContext context) => MenuScaffold(
    title: 'Hero',
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SizedBox(width: 252, child: _stage()),
        const SizedBox(width: 12),
        Expanded(child: _controls()),
      ],
    ),
  );

  Widget _stage() => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Expanded(
        child: Container(
          decoration: raisedTile(),
          padding: const EdgeInsets.all(6),
          clipBehavior: Clip.hardEdge,
          child: LayoutBuilder(
            builder: (context, box) {
              // The figure fills the height of the stage; the empty sides of
              // its square canvas may spill past the plate.
              final s = box.maxHeight;
              return Stack(
                alignment: Alignment.bottomCenter,
                children: [
                  Positioned(
                    bottom: s * .075,
                    child: ClipOval(
                      child: Container(
                        width: s * .46,
                        height: s * .07,
                        color: const Color(0x44000000),
                      ),
                    ),
                  ),
                  OverflowBox(
                    minWidth: s,
                    maxWidth: s,
                    minHeight: s,
                    maxHeight: s,
                    child: HeroView(look: _look, live: true, size: s),
                  ),
                ],
              );
            },
          ),
        ),
      ),
      const SizedBox(height: 8),
      Row(
        children: [
          Expanded(
            child: TileButton(
              'Random',
              height: 36,
              onTap: () => setState(() {
                _look = HeroLook.random(
                  DateTime.now().microsecondsSinceEpoch + _dice++,
                );
              }),
            ),
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Pressable(
              onTap: () => Navigator.of(context).pop(_look),
              child: Container(
                height: 36,
                alignment: Alignment.center,
                decoration: goldButton(),
                child: Text(
                  'Use hero',
                  style: const TextStyle(
                    color: UiPalette.ink,
                    fontSize: 13,
                    fontWeight: FontWeight.w400,
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    ],
  );

  Widget _controls() => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      KitTabs<_Tab>(
        expand: true,
        items: const [
          (_Tab.body, 'Body'),
          (_Tab.head, 'Head'),
          (_Tab.item, 'Item'),
        ],
        value: _tab,
        onChanged: (t) => setState(() => _tab = t),
      ),
      const SizedBox(height: 8),
      Expanded(
        child: ListView(
          children: [
            for (final id in _tabFields[_tab]!)
              // The torch and lantern burn in their own colours.
              if (id != 'accent' || kHeroTintedItems.contains(_look.get('item')))
                _row(kHeroFields.firstWhere((f) => f.id == id)),
          ],
        ),
      ),
    ],
  );

  Widget _row(HeroField f) {
    final cur = _look.get(f.id);
    // Skin tones are shown light to dark whatever order they are saved in.
    final order = [for (var i = 0; i < f.count; i++) i];
    if (f.id == 'skin') {
      order.sort((a, b) => f.colors![b].computeLuminance().compareTo(f.colors![a].computeLuminance()));
    }
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 98,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const SizedBox(height: 3),
                Text(
                  f.label.toUpperCase(),
                  style: TextStyle(
                    fontSize: 11,
                    letterSpacing: 1.1,
                    color: UiPalette.accent,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  f.names[cur],
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: Ui.label(size: 12).copyWith(color: UiPalette.text),
                ),
              ],
            ),
          ),
          Expanded(
            child: Wrap(
              spacing: 6,
              runSpacing: 6,
              children: [
                for (final i in order)
                  f.isColor ? _swatch(f, i, cur == i) : _chip(f, i, cur == i),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _swatch(HeroField f, int i, bool on) => Pressable(
    onTap: () => _set(f.id, i),
    child: Container(
      key: ValueKey('${f.id}:$i'),
      width: 34,
      height: 34,
      decoration: BoxDecoration(
        color: f.colors![i],
        border: Border.all(
          color: on ? UiPalette.gold : UiPalette.tan,
          width: on ? 3 : 1.5,
        ),
      ),
    ),
  );

  Widget _chip(HeroField f, int i, bool on) => Pressable(
    onTap: () => _set(f.id, i),
    child: Container(
      key: ValueKey('${f.id}:$i'),
      height: 34,
      constraints: const BoxConstraints(minWidth: 58),
      padding: const EdgeInsets.symmetric(horizontal: 10),
      decoration: raisedTile(lit: on),
      child: Center(
        widthFactor: 1,
        child: Text(
          f.names[i],
          style: Ui.label(size: 12).copyWith(color: UiPalette.text),
        ),
      ),
    ),
  );
}
