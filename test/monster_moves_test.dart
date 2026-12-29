// Monster moves (2026-12-29): every line with new art gets its own voice and
// signature attack (lib/features/creatures/widgets/monster_moves.dart).
import 'dart:convert';
import 'dart:io';

import 'package:boddygame/core/ui/sfx.g.dart';
import 'package:boddygame/features/creatures/models/ability_def.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/species_def.dart';
import 'package:boddygame/features/creatures/widgets/monster_moves.dart';
import 'package:boddygame/features/creatures/widgets/monster_sheet.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

/// The 30 species ids of the 2026-12-29 list (supabase/monster_names_2026-12-29.sql).
const _all = [
  'infernoclaw', 'emberkit', 'blazeling', 'cinderhawk', 'tidelord', 'droplet',
  'waveshark', 'tidewhisker', 'sprout', 'vineguard', 'mossgator', 'thornwood',
  'frostpup', 'snowmote', 'glacielle', 'permafrost', 'sparkit', 'zappuppy',
  'voltglider', 'thunderwake', 'pebblet', 'cragmole', 'monolith', 'terraking',
  'glimmergnaw', 'prismalynx', 'solarion', 'shadowmouse', 'umbros', 'nightblade',
];

/// New art, move not built yet: waits for the user's go (docs/monster_moves.md).
const _pending = {'infernoclaw', 'emberkit', 'blazeling', 'tidelord', 'vineguard', 'umbros'};

AbilityDef _move(String id, CreatureElement el, {String? signature}) => AbilityDef(
  id: id,
  name: id,
  element: el,
  kind: AbilityKind.damage,
  target: AbilityTarget.enemy,
  power: 30,
  signatureSpecies: signature,
);

void main() {
  test('every species with new art has a move, or is knowingly pending', () {
    final art = _all.where((id) => !kPlaceholderArtSpecies.contains(id));
    for (final id in art) {
      expect(
        kMonsterMoves.containsKey(id) || _pending.contains(id),
        isTrue,
        reason: '$id has new art but neither a move nor a pending mark',
      );
    }
    for (final id in kMonsterMoves.keys) {
      expect(kPlaceholderArtSpecies.contains(id), isFalse, reason: id);
      expect(_pending.contains(id), isFalse, reason: '$id is built, drop it from _pending');
      for (var s = 0; s < 3; s++) {
        expect(MonsterSheets.battleIso(id, s, mine: true), isNotNull, reason: '$id s$s');
        expect(MonsterSheets.battleIso(id, s, mine: false), isNotNull, reason: '$id s$s');
      }
    }
  });

  test('every referenced sound exists as a file', () {
    for (final spec in kMonsterMoves.values) {
      expect(spec.cries.length, greaterThanOrEqualTo(2), reason: spec.line);
      for (final cue in [...spec.cries, spec.cast, spec.hit]) {
        for (final a in cue.assets) {
          expect(File('assets/$a').existsSync(), isTrue, reason: a);
        }
      }
    }
  });

  test('the source anchor exists in every battle view, clip and stage', () {
    for (final spec in kMonsterMoves.values) {
      for (var s = 0; s < 3; s++) {
        final f = File('assets/images/monsters/${spec.line}_s$s/aura.json');
        final j = jsonDecode(f.readAsStringSync()) as Map<String, dynamic>;
        expect((j['names'] as List).contains(spec.source), isTrue, reason: '${f.path}');
        final views = j['views'] as Map<String, dynamic>;
        for (final v in const ['front', 'back']) {
          final clips = views[v] as Map<String, dynamic>;
          for (final c in const ['calm', 'attack']) {
            expect((clips[c] as List).isNotEmpty, isTrue, reason: '${f.path} $v/$c');
          }
        }
      }
    }
  });

  test('round-robin never plays the same take twice in a row', () {
    for (var n = 2; n <= 3; n++) {
      int? last;
      for (var i = 0; i < 200; i++) {
        final k = MonsterMoves.nextTake('test$n', n);
        expect(k, inInclusiveRange(0, n - 1));
        expect(k, isNot(last));
        last = k;
      }
    }
    Sfx? last;
    for (var i = 0; i < 50; i++) {
      final c = MonsterMoves.cry('cinderhawk');
      expect(c, isNotNull);
      expect(c, isNot(last));
      last = c;
    }
    expect(MonsterMoves.cry('droplet'), isNull);
  });

  test('signature: own-element moves and the signature ability, never neutral', () {
    MonsterMoveSpec? sig(AbilityDef? a, CreatureElement hit) => MonsterMoves.signature(
      speciesId: 'cinderhawk',
      own: CreatureElement.fire,
      hit: hit,
      ability: a,
    );
    expect(sig(_move('flame', CreatureElement.fire), CreatureElement.fire), isNotNull);
    expect(sig(_move('attack', CreatureElement.neutral), CreatureElement.neutral), isNull);
    expect(sig(_move('rock', CreatureElement.stone), CreatureElement.stone), isNull);
    expect(sig(null, CreatureElement.fire), isNull);
    expect(
      sig(_move('own', CreatureElement.stone, signature: 'cinderhawk'), CreatureElement.stone),
      isNotNull,
    );
    expect(
      MonsterMoves.signature(
        speciesId: 'droplet',
        own: CreatureElement.water,
        hit: CreatureElement.water,
        ability: _move('splash', CreatureElement.water),
      ),
      isNull,
    );
  });

  testWidgets('the volcano plays through and reports done', (tester) async {
    var done = 0;
    await tester.pumpWidget(
      MaterialApp(
        home: Stack(
          children: [
            Positioned.fill(
              child: SignatureMoveFx(
                spec: kMonsterMoves['cinderhawk']!,
                stage: 2,
                probe: MonsterAnchorProbe(),
                fallbackSource: const Offset(100, 300),
                stomp: const Offset(100, 340),
                targets: const [Offset(500, 120), Offset(600, 140)],
                targetFeet: const [Offset(500, 160), Offset(600, 180)],
                landAt: const Duration(milliseconds: 460),
                onDone: () => done++,
              ),
            ),
          ],
        ),
      ),
    );
    // The soft-dot texture is made asynchronously.
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 50)));
    for (var ms = 0; ms <= 1200; ms += 40) {
      await tester.pump(const Duration(milliseconds: 40));
    }
    expect(tester.takeException(), isNull);
    expect(done, 1);
  });
}
