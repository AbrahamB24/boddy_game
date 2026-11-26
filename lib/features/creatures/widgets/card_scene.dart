import 'package:flutter/material.dart';

import '../../../core/theme/voxel_kit.dart' show VoxelBackdrop;
import '../models/creature_enums.dart';

/// The picture behind a monster on its trading card: a small scene built from
/// the game's own terrain and props, chosen by the monster's type (a few
/// species have a scene of their own). The images live in
/// assets/images/cards/ and are rendered once from the card mock-up.
class CardScene extends StatelessWidget {
  final CreatureElement element;
  final String? speciesId;

  const CardScene({super.key, required this.element, this.speciesId});

  /// Every monster with baked art has a scene of its own; any other species
  /// gets the scene of its type.
  static const Map<String, String> _bySpecies = {
    'tidelord': 'water',
    'droplet': 'pond',
    'glimmergnaw': 'light',
    'solarion': 'temple',
    'blazeling': 'fire2',
    'cinderhawk': 'fire',
    'cragmole': 'stone',
    'nightblade': 'shadow',
    'mossgator': 'plant',
    'glacielle': 'ice',
  };

  /// How many layout variants of each type exist (bg_<type>_1 .. _N).
  static const int _variants = 5;

  /// A stable number for a species id (String.hashCode may differ between runs).
  static int _hash(String id) {
    var h = 17;
    for (final c in id.codeUnits) {
      h = (h * 31 + c) & 0x7fffffff;
    }
    return h;
  }

  static String _typeName(CreatureElement e) => switch (e) {
    CreatureElement.fire => 'fire',
    CreatureElement.ice => 'ice',
    CreatureElement.plant => 'plant',
    CreatureElement.lightning => 'lightning',
    CreatureElement.water => 'water',
    CreatureElement.stone => 'stone',
    CreatureElement.light => 'light',
    CreatureElement.shadow => 'shadow',
    CreatureElement.neutral => 'stone',
  };

  /// The scene of a monster: its own if it has baked art, otherwise one of the
  /// type's variants picked by its id, so two species of one type differ.
  static String keyFor(CreatureElement element, String? speciesId) {
    final own = _bySpecies[speciesId];
    if (own != null) return own;
    final n = _hash(speciesId ?? '') % _variants + 1;
    return '${_typeName(element)}_$n';
  }

  /// Mirrors the scene for every second species, doubling the variety.
  static bool mirrored(String? speciesId, String key) =>
      !_bySpecies.containsValue(key) && (_hash(speciesId ?? '') >> 5).isOdd;

  static String assetFor(String key) => 'assets/images/cards/bg_$key.webp';

  static const List<String> _all = [
    'fire',
    'fire2',
    'pond',
    'temple',
    'ice',
    'plant',
    'lightning',
    'water',
    'stone',
    'light',
    'shadow',
  ];

  /// Decodes every scene once, so the first card of a type does not pop in.
  static Future<void> precache(BuildContext context) => Future.wait([
    for (final k in _all)
      precacheImage(
        ResizeImage(AssetImage(assetFor(k)), width: _decodeWidth),
        context,
      ),
  ]);

  // Cards are never wider than ~300 px on screen; this keeps the texture small.
  static const int _decodeWidth = 360;

  @override
  Widget build(BuildContext context) {
    final key = keyFor(element, speciesId);
    Widget img = Image(
      image: ResizeImage(AssetImage(assetFor(key)), width: _decodeWidth),
      fit: BoxFit.cover,
      alignment: Alignment.bottomCenter,
      filterQuality: FilterQuality.medium,
      gaplessPlayback: true,
      errorBuilder: (_, __, ___) => VoxelBackdrop(
        color: element.color,
        vignette: 0.7,
        darken: 0.22,
        cell: 18,
      ),
    );
    if (mirrored(speciesId, key)) {
      img = Transform.flip(flipX: true, child: img);
    }
    return img;
  }
}
