import 'dart:async';

import 'package:flutter/material.dart';
import 'package:boddygame/features/creatures/widgets/monster_sheet.dart';

/// Throwaway preview: the lantern golem line, every animation, drawn by the REAL
/// MonsterSheetPlayer (with the live lamp light). Run:
///   flutter run -d chrome -t tool/preview/lantern_preview.dart
void main() => runApp(const _App());

class _App extends StatelessWidget {
  const _App();
  @override
  Widget build(BuildContext context) => MaterialApp(
    debugShowCheckedModeBanner: false,
    theme: ThemeData.dark(),
    home: const _Page(),
  );
}

class _Page extends StatefulWidget {
  const _Page();
  @override
  State<_Page> createState() => _PageState();
}

class _PageState extends State<_Page> {
  bool bright = false;
  double h = 230;
  int round = 0;
  Timer? _t;

  @override
  void initState() {
    super.initState();
    // one-shot clips (idle / attack / hurt) are replayed every few seconds
    _t = Timer.periodic(const Duration(seconds: 5), (_) => setState(() => round++));
  }

  @override
  void dispose() {
    _t?.cancel();
    super.dispose();
  }

  Widget cell(String label, MonsterSheetSet set, String anim) => Padding(
    padding: const EdgeInsets.all(4),
    child: Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        SizedBox(
          width: h * 1.25,
          height: h,
          child: MonsterSheetPlayer(
            key: ValueKey(anim == 'idle' || anim == 'calm' ? label : '$label$round'),
            set: set,
            anim: anim,
            height: h,
          ),
        ),
        Text(label, style: const TextStyle(fontSize: 12)),
      ],
    ),
  );

  @override
  Widget build(BuildContext context) {
    final rows = <Widget>[];
    for (var s = 0; s < 3; s++) {
      rows.add(Padding(
        padding: const EdgeInsets.fromLTRB(8, 18, 8, 4),
        child: Text('Stufe ${s + 1}', style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
      ));
      for (final back in [false, true]) {
        final set = MonsterSheets.battle('monolith', s, back: back)!;
        rows.add(Wrap(children: [
          for (final a in ['calm', 'idle', 'attack', 'hurt'])
            cell('${back ? 'hinten' : 'vorne'} $a${a == 'idle' ? ' (nach 3-8 s)' : ''}', set, a),
        ]));
      }
      rows.add(Wrap(children: [
        for (final hd in ['se', 'ne', 'nw', 'sw'])
          cell('Karte $hd walk', MonsterSheets.map('monolith', s, hd)!, 'walk'),
        cell('Karte se calm', MonsterSheets.map('monolith', s, 'se')!, 'idle'),
      ]));
    }
    return Scaffold(
      backgroundColor: bright ? const Color(0xFF8DA66A) : const Color(0xFF2B2B3A),
      appBar: AppBar(
        title: const Text('Laternen-Golem – alle Animationen'),
        actions: [
          const Text('hell'),
          Switch(value: bright, onChanged: (v) => setState(() => bright = v)),
          const Text('Grösse'),
          SizedBox(
            width: 160,
            child: Slider(min: 140, max: 360, value: h, onChanged: (v) => setState(() => h = v)),
          ),
        ],
      ),
      body: ListView(children: rows),
    );
  }
}
