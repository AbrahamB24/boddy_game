// Dev entry: the fire bull with its LIVE volcano (smoke, sparks, glow), all 3 stages.
//   flutter run -d chrome -t lib/bull_preview.dart
// "Ruhe" = calm loop with the special idle now and then (volcano erupts in it);
// Angriff / Treffer restart on every tap. The sheets and the aura are the real ones.
import 'package:flutter/material.dart';

import 'features/creatures/widgets/monster_sheet.dart';

void main() => runApp(
  MaterialApp(
    debugShowCheckedModeBanner: false,
    theme: ThemeData.dark(useMaterial3: true),
    home: const _Viewer(),
  ),
);

class _Viewer extends StatefulWidget {
  const _Viewer();
  @override
  State<_Viewer> createState() => _ViewerState();
}

class _ViewerState extends State<_Viewer> {
  String _anim = 'idle';
  bool _back = false;
  int _gen = 0;
  Color _bg = const Color(0xFF6F9E4C);

  Widget _btn(String label, bool on, VoidCallback f) => Padding(
    padding: const EdgeInsets.all(3),
    child: FilledButton(
      style: FilledButton.styleFrom(
        backgroundColor: on ? const Color(0xFFE8940F) : const Color(0xFF333D52),
        foregroundColor: on ? Colors.black : Colors.white,
      ),
      onPressed: () => setState(f),
      child: Text(label),
    ),
  );

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: _bg,
      body: SafeArea(
        child: Column(
          children: [
            Wrap(
              alignment: WrapAlignment.center,
              children: [
                _btn('Ruhe + Spezial', _anim == 'idle', () { _anim = 'idle'; _gen++; }),
                _btn('Angriff', _anim == 'attack', () { _anim = 'attack'; _gen++; }),
                _btn('Treffer', _anim == 'hurt', () { _anim = 'hurt'; _gen++; }),
                if (!_back) _btn('Flucht', _anim == 'flee', () { _anim = 'flee'; _gen++; }),
                _btn(_back ? 'Hinten' : 'Vorne', false, () { _back = !_back; if (_back && _anim == 'flee') _anim = 'idle'; _gen++; }),
                _btn('Hell/Dunkel', false, () {
                  _bg = _bg == const Color(0xFF6F9E4C) ? const Color(0xFF1A1E28) : const Color(0xFF6F9E4C);
                }),
              ],
            ),
            Expanded(
              child: Row(
                children: [
                  for (var s = 0; s < 3; s++)
                    Expanded(
                      child: MonsterSheetPlayer(
                        key: ValueKey('$s$_gen$_anim$_back'),
                        set: MonsterSheets.battle('cinderhawk', s, back: _back)!,
                        anim: _anim,
                        height: 420,
                      ),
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
