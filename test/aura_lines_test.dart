import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/creatures/widgets/aura_overlay.dart';
import 'package:boddygame/features/creatures/widgets/monster_sheet.dart';

// The four lines on the monster standard with a live aura (docs/monster_standard.md):
// dragon (cinderhawk), owl (solarion), griffin (cragmole), gorilla (terraking).
// Pinned: calm + idle + attack + hurt in both battle views, calm + walk on the
// map, every sheet bundled, the aura json carries every anchor its look uses for
// every clip, and the simulation runs on real anchor rows.
/// The calm sheets and aura data of these four lines were never baked, and all
/// monsters are being redrawn (2026-12-26). Run these again once a line has its
/// new art with a live effect.
const _notBaked = 'aura art not baked yet; monsters are being redrawn';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  const lines = {
    'cinderhawk': 'dragon',
    'solarion': 'owl',
    'cragmole': 'griffin',
    'terraking': 'gorilla',
  };

  test('standard clips in both battle views and on the map', () {
    for (final id in lines.keys) {
      expect(MonsterSheets.hasBaked(id), isTrue, reason: id);
      for (var st = 0; st < 3; st++) {
        for (final back in [false, true]) {
          final s = MonsterSheets.battle(id, st, back: back)!;
          for (final a in ['calm', 'idle', 'attack', 'hurt']) {
            final an = s.anims[a];
            expect(an, isNotNull, reason: '$id $st $back $a');
            expect(File(an!.asset).existsSync(), isTrue, reason: an.asset);
            expect(an.frames, inInclusiveRange(2, 40));
          }
          expect(s.anims['idle']!.loop, isFalse, reason: 'idle = special');
          expect(s.anims['calm']!.loop, isTrue);
          expect(s.auraAsset, isNotNull, reason: '$id aura');
          expect(s.auraView, back ? 'back' : 'front');
        }
        for (final h in ['se', 'ne', 'nw', 'sw']) {
          final m = MonsterSheets.map(id, st, h)!;
          expect(m.anims['idle']!.asset, contains('${h}_calm'));
          expect(File(m.anims['walk']!.asset).existsSync(), isTrue);
          expect(File(m.anims['idle']!.asset).existsSync(), isTrue);
          expect(m.auraView, h);
          final iso = MonsterSheets.battleIso(id, st, mine: h == 'ne');
          expect(iso, isNotNull);
        }
      }
    }
  }, skip: _notBaked);

  test('aura json has every anchor of the look for every clip', () {
    for (final id in lines.keys) {
      for (var st = 0; st < 3; st++) {
        final s = MonsterSheets.battle(id, st, back: false)!;
        final j =
            jsonDecode(File(s.auraAsset!).readAsStringSync())
                as Map<String, dynamic>;
        final names = [for (final n in j['names'] as List) n as String];
        for (final l in s.auraStyle.layers) {
          for (final a in [...l.anchors, ?l.from]) {
            expect(names, contains(a), reason: '$id $st $a');
          }
        }
        final views = j['views'] as Map<String, dynamic>;
        for (final v in ['front', 'back']) {
          final clips = views[v] as Map<String, dynamic>;
          for (final c in ['calm', 'idle', 'attack', 'hurt']) {
            final fr = clips[c] as List;
            expect(fr.length, s.anims[c]!.frames, reason: '$id $st $v $c');
            expect((fr.first as List).length, names.length * 4);
          }
        }
        for (final h in ['se', 'ne', 'nw', 'sw']) {
          final clips = views[h] as Map<String, dynamic>;
          expect((clips['walk'] as List).length, 8);
          expect((clips['idle'] as List).length, 40);
        }
      }
    }
  }, skip: _notBaked);

  test('the aura simulation runs on real anchors', () async {
    for (final id in lines.keys) {
      final s = MonsterSheets.battle(id, 2, back: false)!;
      final j =
          jsonDecode(File(s.auraAsset!).readAsStringSync())
              as Map<String, dynamic>;
      final names = [for (final n in j['names'] as List) n as String];
      final rows = [
        for (final f in ((j['views'] as Map)['front'] as Map)['attack'] as List)
          Float32List.fromList([
            for (final n in f as List) (n as num).toDouble(),
          ]),
      ];
      final d = AuraData(names, {'attack': rows});
      final sim = AuraSim(style: s.auraStyle)..boostTarget = 1;
      for (var i = 0; i < 120; i++) {
        sim.step(1 / 60, d, rows[i % rows.length]);
      }
      expect(sim.count, greaterThan(0), reason: id);
      expect(sim.count, lessThanOrEqualTo(AuraSim.maxParticles));
    }
  }, skip: _notBaked);
}
