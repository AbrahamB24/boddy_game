import 'package:flutter/material.dart';

import '../creatures/models/species_def.dart';
import '../creatures/widgets/creature_sprite.dart';
import 'hero_look.dart';

/// A player's picture: one stage of one monster line from their bestiary
/// (user 2026-11-13: "wir nehmen dafür ein Portrait von den Monster").
/// Stored as `species:stage` in `profiles.avatar_species` (migration 0070).
class PortraitRef {
  final String speciesId;
  final int stage;
  const PortraitRef(this.speciesId, this.stage) : hero = null;

  /// A figure from the hero creator instead of a monster (user 2026-12-22).
  PortraitRef.hero(HeroLook look)
    : speciesId = 'hero',
      stage = 0,
      hero = look;

  /// Set when this portrait is a creator figure, not a monster.
  final HeroLook? hero;

  String get code => hero?.code ?? '$speciesId:$stage';

  /// Null for anything that is not a known species and stage, so a species that
  /// is renamed or dropped later just falls back to the letter avatar.
  static PortraitRef? parse(Object? raw) {
    if (raw is! String) return null;
    final look = HeroLook.parse(raw);
    if (look != null) return PortraitRef.hero(look);
    final i = raw.lastIndexOf(':');
    if (i <= 0) return null;
    final stage = int.tryParse(raw.substring(i + 1));
    final id = raw.substring(0, i);
    if (kSpeciesDefs[id] == null || stage == null || stage < 0 || stage > 2) {
      return null;
    }
    return PortraitRef(id, stage);
  }

  SpeciesDef? get species => kSpeciesDefs[speciesId];
  String? get imageUrl => species?.stageAt(stage).imageUrl;
  String get name =>
      hero != null ? 'Hero' : (species?.stageAt(stage).name ?? speciesId);

  @override
  bool operator ==(Object other) => other is PortraitRef && other.code == code;

  @override
  int get hashCode => code.hashCode;
}

/// The monster's picture, to fill a square of [size].
class PortraitView extends StatelessWidget {
  final PortraitRef ref;
  final double size;

  const PortraitView({super.key, required this.ref, required this.size});

  @override
  Widget build(BuildContext context) {
    final hero = ref.hero;
    if (hero != null) return HeroView(look: hero, size: size, bust: true);
    final url = ref.imageUrl;
    return SizedBox(
      width: size,
      height: size,
      child: url == null
          ? null
          : CreatureSprite(url: url, width: size, height: size),
    );
  }
}
