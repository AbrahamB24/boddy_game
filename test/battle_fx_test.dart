import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/models/status_effects.dart';
import 'package:boddygame/features/creatures/widgets/battle_fx.dart';

Color _col(double f) => f < 0.3
    ? Colors.red
    : f < 0.6
    ? Colors.amber
    : Colors.green;

Widget _host(Widget child) => MaterialApp(
  home: Scaffold(body: Center(child: SizedBox(width: 160, height: 120, child: child))),
);

void main() {
  testWidgets('HP bar survives damage, heal and the low-health pulse', (
    tester,
  ) async {
    Widget bar(int hp) =>
        _host(BattleHpBar(hp: hp, maxHp: 100, colorOf: _col));
    await tester.pumpWidget(bar(100));
    await tester.pumpWidget(bar(40));
    await tester.pump(const Duration(milliseconds: 200));
    await tester.pump(const Duration(milliseconds: 1200));
    await tester.pumpWidget(bar(10)); // low → pulse starts
    await tester.pump(const Duration(milliseconds: 300));
    await tester.pumpWidget(bar(90)); // heal, pulse stops
    await tester.pump(const Duration(milliseconds: 500));
    await tester.pump(const Duration(milliseconds: 1500));
    expect(tester.takeException(), isNull);
  });

  for (final kind in BattleFxKind.values) {
    testWidgets('fx $kind plays and reports done', (tester) async {
      var done = false;
      await tester.pumpWidget(
        _host(
          BattleFxOverlay(
            spec: BattleFxSpec(
              id: 3,
              kind: kind,
              color: Colors.orange,
              status: kind == BattleFxKind.statusPop
                  ? MainStatusKind.burn
                  : null,
            ),
            onDone: () => done = true,
          ),
        ),
      );
      for (var i = 0; i < 30; i++) {
        await tester.pump(const Duration(milliseconds: 50));
      }
      expect(tester.takeException(), isNull);
      expect(done, isTrue);
    });
  }

  for (final kind in MainStatusKind.values) {
    testWidgets('ambient $kind paints', (tester) async {
      await tester.pumpWidget(
        _host(
          CustomPaint(
            size: const Size(100, 100),
            painter: StatusAmbientPainter(kind, 0.37),
          ),
        ),
      );
      expect(tester.takeException(), isNull);
    });
  }
}
