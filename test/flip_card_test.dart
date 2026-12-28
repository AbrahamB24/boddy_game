import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/common/widgets/flip_card.dart';
import 'package:boddygame/features/creatures/models/combatant.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/widgets/enemy_card.dart';

// The turning trading card (UX pass 2026-11-25).

class _Host extends StatefulWidget {
  const _Host();
  @override
  State<_Host> createState() => _HostState();
}

class _HostState extends State<_Host> {
  bool flipped = false;
  @override
  Widget build(BuildContext context) => GestureDetector(
    onTap: () => setState(() => flipped = !flipped),
    child: SizedBox(
      width: 100,
      height: 140,
      child: FlipCard(
        flipped: flipped,
        front: const ColoredBox(color: Colors.red, child: Text('FRONT')),
        back: (_) => const ColoredBox(color: Colors.blue, child: Text('BACK')),
      ),
    ),
  );
}

/// The x-scale of the transform the given text is painted through: positive
/// = readable, negative = mirrored.
double _xScale(WidgetTester t, String text) {
  final transform = t.widget<Transform>(
    find.ancestor(of: find.text(text), matching: find.byType(Transform)).first,
  );
  return transform.transform.storage[0];
}

Combatant _foe() => Combatant(
  id: 'foe',
  name: 'Emberling',
  element: CreatureElement.fire,
  rarity: CreatureRarity.common,
  isPlayerSide: false,
  level: 3,
  stage: 0,
  stats: {
    CreatureStat.hp: 120,
    CreatureStat.attack: 40,
    CreatureStat.defense: 30,
    CreatureStat.speed: 20,
    CreatureStat.catchRate: 5,
  },
  abilities: const [],
);

void main() {
  testWidgets('a tap turns the card, a second tap turns it back', (t) async {
    await t.pumpWidget(
      const MaterialApp(home: Scaffold(body: Center(child: _Host()))),
    );
    expect(find.text('FRONT'), findsOneWidget);
    expect(find.text('BACK'), findsNothing, reason: 'the back is built lazily');

    await t.tap(find.byType(_Host));
    await t.pump(const Duration(milliseconds: 100));
    expect(find.text('FRONT'), findsOneWidget, reason: 'still before 90°');
    await t.pumpAndSettle();
    expect(find.text('BACK'), findsOneWidget);
    expect(find.text('FRONT'), findsNothing);

    await t.tap(find.byType(_Host));
    await t.pumpAndSettle();
    expect(find.text('FRONT'), findsOneWidget);
    expect(find.text('BACK'), findsNothing);
  });

  testWidgets('the back is not mirrored', (t) async {
    await t.pumpWidget(
      const MaterialApp(home: Scaffold(body: Center(child: _Host()))),
    );
    expect(_xScale(t, 'FRONT'), greaterThan(0));
    await t.tap(find.byType(_Host));
    await t.pumpAndSettle();
    expect(_xScale(t, 'BACK'), greaterThan(0));
  });

  testWidgets('an enemy card turns to its matchups on tap', (t) async {
    await t.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: Center(
            child: SizedBox(width: 110, height: 160, child: EnemyCard(_foe())),
          ),
        ),
      ),
    );
    expect(find.text('STRONG VS. IT: USE'), findsNothing);
    await t.tap(find.byType(EnemyCard));
    await t.pumpAndSettle();
    expect(find.text('STRONG VS. IT: USE'), findsOneWidget);
    expect(find.text('WEAK VS. IT: AVOID'), findsOneWidget);
    expect(find.text('120'), findsOneWidget); // HP on the back
    expect(t.takeException(), isNull);
  });

  testWidgets('a still enemy card does not turn', (t) async {
    await t.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: Center(
            child: SizedBox(
              width: 110,
              height: 160,
              child: EnemyCard(_foe(), flippable: false),
            ),
          ),
        ),
      ),
    );
    await t.tap(find.byType(EnemyCard), warnIfMissed: false);
    await t.pumpAndSettle();
    expect(find.text('STRONG VS. IT: USE'), findsNothing);
  });
}
