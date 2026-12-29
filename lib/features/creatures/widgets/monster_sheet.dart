import 'dart:convert' show jsonDecode;
import 'dart:math' as math;
import 'dart:typed_data' show Float32List;
import 'dart:ui' as ui;

import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';
import 'package:flutter/services.dart' show rootBundle;

import '../models/species_def.dart' show kPlaceholderArtSpecies;
import 'aura_overlay.dart';
import 'fire_overlay.dart';
import 'ice_overlay.dart';
import 'lamp_overlay.dart';
import 'live_styles.dart';

/// One animation inside a baked sprite sheet (tool/blender/monster_anim_pro.py
/// and monster_walk.py write them): [frames] cells laid out left-to-right,
/// top-to-bottom, [cols] per row, every cell [MonsterSheetSet.frameW] x
/// [MonsterSheetSet.frameH]. [loop] false = plays once and holds the last
/// frame until the caller switches back.
class SheetAnim {
  final String asset;
  final int frames;
  final int fps;
  final bool loop;

  /// Which clip of the live-element anchors (fire/ice/lamp/aura json) belongs
  /// to this sheet when that is not its own name: the arena plays the CALM
  /// sheet under the name 'idle' ([MonsterSheets.battleIso]), so its anchors
  /// are the calm ones, not the special idle's. Null = the clip's own name.
  final String? anchorClip;
  const SheetAnim(
    this.asset,
    this.frames,
    this.fps, {
    this.loop = true,
    this.anchorClip,
  });
}

/// Where a named live-element anchor of a [MonsterSheetPlayer] is on screen
/// RIGHT NOW (monster-moves pass 2026-12-29): the bull's volcano crater, so a
/// signature attack can burst out of the crater and follow the body through
/// its lunge, flip and scale. Hand one to [MonsterSheetPlayer.anchorProbe] and
/// ask it while the player is on screen.
class MonsterAnchorProbe {
  _MonsterSheetPlayerState? _player;

  bool get attached => _player != null;

  /// The anchor [name] in GLOBAL coordinates, the on-screen length of 0.1
  /// model units at it, and how tall the creature is drawn (global px), or null
  /// when the player has no such anchor, is not laid out yet or is gone.
  ({Offset at, double unit, double body})? global(String name) =>
      _player?._anchorGlobal(name);
}

/// Everything one creature view needs: its animations by name ('idle',
/// 'attack', 'hurt', 'walk') and the cell size they share.
class MonsterSheetSet {
  final double frameW;
  final double frameH;
  final int cols;
  final Map<String, SheetAnim> anims;

  /// The fraction of its own resolution a sheet is DECODED at. The map
  /// walkers are drawn ~50 px tall from 435 px frames, so their sheets decode
  /// at half size — a quarter of the texture memory, still sharp at the map's
  /// closest zoom. [frameW]/[frameH] stay in the source's own pixels; the
  /// painter scales its cell rects to whatever size the image really has.
  final double decodeScale;

  /// How much larger than the pup this creature is DRAWN (an evolution is
  /// bigger and mightier). Multiplies the player's ill, capped so the art
  /// never leaves its box.
  final double scale;

  /// Where the creature's FEET stand inside one cell, as fractions of its width
  /// and height. The side-view battle art is cut with the feet at the bottom
  /// edge (1.0), the isometric art keeps its shadow below the feet, so its feet
  /// sit higher in the cell (see [MonsterSheets.battleIso]). The player plants
  /// this point, not the cell's edge, on the ground.
  final double footX;
  final double footY;

  /// Live fire drawn over a fire-free bake (the fire tiger line): the json the
  /// bake wrote (tool/blender/tiger_anim.py --fire), which of its views this
  /// set is ('front' | 'back'), and the stage's look. Null = no fire.
  final String? fireAsset;
  final String fireView;
  final FireStyle fireStyle;

  /// Live ice drawn over an ice-free bake (the frost otter line): the json the
  /// bake wrote (tool/blender/otter_anim.py --live), which view this set is
  /// and the stage's pulse. Null = no ice.
  final String? iceAsset;
  final String iceView;
  final IceStyle iceStyle;

  /// Live lamp light drawn over a dark-window bake (the lantern golem line):
  /// the json the bake wrote (lamp.json, see lamp_overlay.dart), which view this
  /// set is and the stage's look. Null = no lamp.
  final String? lampAsset;
  final String lampView;
  final LampStyle lampStyle;

  /// Live element over named anchors (dragon, owl, griffin, gorilla lines): the
  /// json the bake wrote (aura.json, tool/blender/std_anim.py --aura), which view
  /// this set is ('front' | 'back' | map heading) and the look. Null = none.
  final String? auraAsset;
  final String auraView;
  final AuraStyle auraStyle;

  const MonsterSheetSet({
    required this.frameW,
    required this.frameH,
    this.cols = 8,
    required this.anims,
    this.decodeScale = 1,
    this.scale = 1,
    this.footX = 0.5,
    this.footY = 1.0,
    this.fireAsset,
    this.fireView = 'front',
    this.fireStyle = const FireStyle(),
    this.iceAsset,
    this.iceView = 'front',
    this.iceStyle = const IceStyle(),
    this.lampAsset,
    this.lampView = 'front',
    this.lampStyle = const LampStyle(),
    this.auraAsset,
    this.auraView = 'front',
    this.auraStyle = const AuraStyle(),
  });

  double get aspect => frameW / frameH;
}

/// Which creatures have baked, animated 3D sprites. Everything else keeps its
/// flat network PNG, so a species can move over one at a time.
abstract final class MonsterSheets {
  // Every 560 x 448 battle sheet decodes at HALF size (user 2026-11-09: slow on
  // phones). A full 16-frame sheet is 4480 x 896 = 16 MB of texture; at 0.5 it
  // is 4 MB, decodes ~4x faster, and is still sharp at the ~200 px it is shown.
  static const double _battleDecode = 0.5;

  /// A line baked to the fire tiger standard by tool/blender/std_bake_queue.sh
  /// (shipped with tool/blender/std_ship.sh): calm (always-on soft loop) +
  /// idle (the special that comes now and then) + attack + hurt in BOTH
  /// battle views, the live element ([LiveStyles]) over fire.json.
  /// Folder: assets/images/monsters/[folder]_s[stage]/.
  static MonsterSheetSet std(
    String folder,
    int stage, {
    required bool back,
    required double scale,
    required FireStyle style,
    int idleFrames = 40,
  }) {
    final d = 'assets/images/monsters/${folder}_s$stage';
    final v = back ? 'back' : 'front';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: scale,
      anims: {
        'calm': SheetAnim('$d/${v}_calm.webp', 40, 12),
        'idle': SheetAnim('$d/${v}_idle.webp', idleFrames, 12, loop: false),
        'attack': SheetAnim('$d/${v}_attack.webp', 26, 16, loop: false),
        'hurt': SheetAnim('$d/${v}_hurt.webp', 10, 14, loop: false),
      },
      fireAsset: '$d/fire.json',
      fireView: v,
      fireStyle: style,
    );
  }

  /// The map headings of a [std] line: walk + calm, the live element too.
  static Map<String, MonsterSheetSet> stdWalk(
    String folder,
    int stage, {
    required double scale,
    required FireStyle style,
    double frameW = 544,
    double frameH = 435,
  }) {
    final d = 'assets/images/monsters/${folder}_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: frameW,
          frameH: frameH,
          decodeScale: 0.5,
          scale: scale,
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_calm.webp', 40, 12),
          },
          fireAsset: '$d/fire.json',
          fireView: h,
          fireStyle: style,
        ),
    };
  }

  // A phone has less texture memory than a browser tab.
  static const double _arenaDecode = kIsWeb ? 0.75 : 0.625;

  static final Map<String, MonsterSheetSet> _isoCache = {};
  static const List<double> _isoScale = [1.0, 1.2, 1.4];

  /// Battle art for the ISOMETRIC arena (user 2026-11-08). [mine] stands at
  /// the lower left facing up-right, seen from behind; the enemy at the upper
  /// right faces down-left.
  ///
  /// SHARP (user 2026-12-28: "beim Kampf wirken die Monster verwaschen"): the
  /// battle bakes, not the map walkers. Both look from the same camera, but in
  /// a map sheet the creature is only ~170 px of a 544 px cell (85 px decoded)
  /// and was blown up to several times that; a battle cell holds it about
  /// twice as large, and is decoded larger too ([_arenaDecode]).
  ///
  /// The special idle of the two-tier lines is left out: its sheet would be
  /// another ~20 MB of texture per fighter. Lines without attack/hurt bakes
  /// (in this view) play their idle there. Null when there is no baked art.
  static MonsterSheetSet? battleIso(
    String? speciesId,
    int stage, {
    required bool mine,
  }) {
    if (stage < 0 || stage > 2) return null;
    final base = battle(speciesId, stage, back: mine);
    if (base == null) return null;
    return _isoCache.putIfAbsent('$speciesId/$stage/$mine', () {
      final calm = base.anims['calm'];
      // The calm loop stands in as 'idle': its live element must follow the
      // calm anchors (the special idle's moved the bull's smoke off the crater).
      final idle = calm == null
          ? base.anims['idle']!
          : SheetAnim(
              calm.asset,
              calm.frames,
              calm.fps,
              loop: calm.loop,
              anchorClip: 'calm',
            );
      return MonsterSheetSet(
        frameW: base.frameW,
        frameH: base.frameH,
        decodeScale: _arenaDecode,
        scale: _isoScale[stage],
        lampAsset: base.lampAsset,
        lampView: base.lampView,
        lampStyle: base.lampStyle,
        auraAsset: base.auraAsset,
        auraView: base.auraView,
        auraStyle: base.auraStyle,
        fireAsset: base.fireAsset,
        fireView: base.fireView,
        fireStyle: base.fireStyle,
        iceAsset: base.iceAsset,
        iceView: base.iceView,
        iceStyle: base.iceStyle,
        anims: {
          'idle': idle,
          'attack': base.anims['attack'] ?? idle,
          'hurt': base.anims['hurt'] ?? idle,
        },
      );
    });
  }

  // ── Glimmergnaw (tool/blender/glimmergnaw_bake.py) ──
  // One folder per stage, assets/images/monsters/glimmergnaw_s<stage>/, the
  // same sheet layout as the Tidelord: battle cells 560 x 448, map cells as
  // meta_map.json says. The evolutions are drawn bigger by [scale].
  static const List<double> _ggBattleScale = [1.0, 1.2, 1.4];
  static const List<double> _ggMapScale = [1.0, 1.15, 1.3];

  static MonsterSheetSet _ggView(int stage, String v) {
    final d = 'assets/images/monsters/glimmergnaw_s$stage';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: _ggBattleScale[stage],
      anims: {'idle': SheetAnim('$d/${v}_idle.webp', 16, 12)},
    );
  }

  static final List<MonsterSheetSet> _ggFront = [
    for (var s = 0; s < 3; s++) _ggView(s, 'front'),
  ];
  static final List<MonsterSheetSet> _ggBack = [
    for (var s = 0; s < 3; s++) _ggView(s, 'back'),
  ];

  static Map<String, MonsterSheetSet> _ggWalkSets(int stage) {
    final d = 'assets/images/monsters/glimmergnaw_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: stage == 0 ? 543 : 544,
          frameH: stage == 0 ? 434 : 435,
          decodeScale: 0.5,
          scale: _ggMapScale[stage],
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_idle.webp', 8, 8),
          },
        ),
    };
  }

  static final List<Map<String, MonsterSheetSet>> _ggMap = [
    for (var s = 0; s < 3; s++) _ggWalkSets(s),
  ];

  // ── Kindlet line (tool/blender/kindlet.py + kindlet_anim.py) ──
  // The fire starter, a voxel red panda: Kindlet, Blazepaw, Pyrelord. Wired to
  // the species id 'infernoclaw' (supabase/kindlet_fire_starter.sql sets the
  // names). The flames are part of the body: no live overlay. Calm loop + a
  // special idle now and then, attack, hurt, and 'flee' (side view, facing
  // left) for the catch screen; map: calm + walk.
  // Folders: assets/images/monsters/kindlet_s<stage>/.
  static const String _kindletId = 'infernoclaw';
  static const List<double> _kdScale = [1.0, 1.1, 1.2];

  static MonsterSheetSet _kdView(int stage, bool back) {
    final d = 'assets/images/monsters/kindlet_s$stage';
    final v = back ? 'back' : 'front';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: _kdScale[stage],
      anims: {
        'calm': SheetAnim('$d/${v}_calm.webp', 40, 12),
        'idle': SheetAnim('$d/${v}_idle.webp', 40, 12, loop: false),
        'attack': SheetAnim('$d/${v}_attack.webp', 26, 16, loop: false),
        'hurt': SheetAnim('$d/${v}_hurt.webp', 10, 14, loop: false),
        if (!back) 'flee': SheetAnim('$d/side_flee.webp', 8, 14),
      },
    );
  }

  static final List<MonsterSheetSet> _kdFront = [
    for (var s = 0; s < 3; s++) _kdView(s, false),
  ];
  static final List<MonsterSheetSet> _kdBack = [
    for (var s = 0; s < 3; s++) _kdView(s, true),
  ];

  static Map<String, MonsterSheetSet> _kdWalkSets(int stage) {
    final d = 'assets/images/monsters/kindlet_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: 544,
          frameH: 435,
          decodeScale: 0.5,
          scale: _kdScale[stage],
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_calm.webp', 40, 12),
          },
        ),
    };
  }

  static final List<Map<String, MonsterSheetSet>> _kdMap = [
    for (var s = 0; s < 3; s++) _kdWalkSets(s),
  ];

  // ── Bull line (tool/blender/bull.py + bull_anim.py) ──
  // The fire bull, a voxel bull with a volcano on its back: Embull, Forgehorn,
  // Volcanox. Wired to the species id 'cinderhawk' (supabase/monster_names_2026-12-29.sql
  // sets the names). The flames are part of the body: no live overlay. Calm loop + a
  // special idle now and then, attack, hurt, and 'flee' (side view, facing
  // left) for the catch screen; map: calm + walk.
  // Folders: assets/images/monsters/bull_s<stage>/.
  static const String _bullId = 'cinderhawk';
  static const List<double> _blScale = [1.0, 1.1, 1.2];

  static MonsterSheetSet _blView(int stage, bool back) {
    final d = 'assets/images/monsters/bull_s$stage';
    final v = back ? 'back' : 'front';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: _blScale[stage],
      // the live volcano: smoke, sparks and glow on the crater (aura.json from bull_anim.py aura)
      auraAsset: '$d/aura.json',
      auraView: v,
      auraStyle: AuraLooks.bull(stage),
      anims: {
        'calm': SheetAnim('$d/${v}_calm.webp', 40, 12),
        'idle': SheetAnim('$d/${v}_idle.webp', 40, 12, loop: false),
        'attack': SheetAnim('$d/${v}_attack.webp', 26, 16, loop: false),
        'hurt': SheetAnim('$d/${v}_hurt.webp', 10, 14, loop: false),
        if (!back) 'flee': SheetAnim('$d/side_flee.webp', 8, 14),
      },
    );
  }

  static final List<MonsterSheetSet> _blFront = [
    for (var s = 0; s < 3; s++) _blView(s, false),
  ];
  static final List<MonsterSheetSet> _blBack = [
    for (var s = 0; s < 3; s++) _blView(s, true),
  ];

  static Map<String, MonsterSheetSet> _blWalkSets(int stage) {
    final d = 'assets/images/monsters/bull_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: 544,
          frameH: 435,
          decodeScale: 0.5,
          scale: _blScale[stage],
          auraAsset: '$d/aura.json',
          auraView: h,
          auraStyle: AuraLooks.bull(stage),
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_calm.webp', 40, 12),
          },
        ),
    };
  }

  static final List<Map<String, MonsterSheetSet>> _blMap = [
    for (var s = 0; s < 3; s++) _blWalkSets(s),
  ];

  // ── Octopus line (tool/blender/octopus.py + octopus_anim.py) ──
  // The uncommon shadow monster, a voxel octopus: Inklet, Umbrapus,
  // Noctkraken. Wired to the species id 'umbros' (supabase/octopus_shadow.sql
  // sets the names). No live overlay. Calm loop + a special idle now and then,
  // attack, hurt, and 'flee' (side view, facing left) for the catch screen;
  // map: calm + walk. Folders: assets/images/monsters/octopus_s<stage>/.
  static const String _octopusId = 'umbros';
  static const List<double> _ocScale = [1.0, 1.1, 1.2];

  static MonsterSheetSet _ocView(int stage, bool back) {
    final d = 'assets/images/monsters/octopus_s$stage';
    final v = back ? 'back' : 'front';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: _ocScale[stage],
      anims: {
        'calm': SheetAnim('$d/${v}_calm.webp', 40, 12),
        'idle': SheetAnim('$d/${v}_idle.webp', 40, 12, loop: false),
        'attack': SheetAnim('$d/${v}_attack.webp', 26, 16, loop: false),
        'hurt': SheetAnim('$d/${v}_hurt.webp', 10, 14, loop: false),
        if (!back) 'flee': SheetAnim('$d/side_flee.webp', 8, 14),
      },
    );
  }

  static final List<MonsterSheetSet> _ocFront = [
    for (var s = 0; s < 3; s++) _ocView(s, false),
  ];
  static final List<MonsterSheetSet> _ocBack = [
    for (var s = 0; s < 3; s++) _ocView(s, true),
  ];

  static Map<String, MonsterSheetSet> _ocWalkSets(int stage) {
    final d = 'assets/images/monsters/octopus_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: 544,
          frameH: 435,
          decodeScale: 0.5,
          scale: _ocScale[stage],
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_calm.webp', 40, 12),
          },
        ),
    };
  }

  static final List<Map<String, MonsterSheetSet>> _ocMap = [
    for (var s = 0; s < 3; s++) _ocWalkSets(s),
  ];

  // ── Salamander line (tool/blender/salamander.py + salamander_anim.py) ──
  // The common fire monster, a voxel lava salamander: Cindle, Ashscale,
  // Lavazard. Wired to the species id 'emberkit' (names:
  // supabase/monster_names_2026-12-29.sql). The flames are part of the body and
  // lick on their own; the vein glow, the nose puffs (stage 2 idle) and the
  // sparks of the mace slam (stage 3 idle) are baked into the sheets, so there
  // is no live overlay. Calm loop + a special idle now and then (1 chases its
  // tail flame, 2 scrapes and snorts fire, 3 stamps, roars and slams its mace),
  // attack, hurt, and 'flee' (side view, facing left) for the catch screen;
  // map: calm + walk. Folders: assets/images/monsters/salamander_s<stage>/.
  static const String _salamanderId = 'emberkit';
  static const List<double> _slScale = [1.0, 1.1, 1.2];

  static MonsterSheetSet _slView(int stage, bool back) {
    final d = 'assets/images/monsters/salamander_s$stage';
    final v = back ? 'back' : 'front';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: _slScale[stage],
      anims: {
        'calm': SheetAnim('$d/${v}_calm.webp', 40, 12),
        'idle': SheetAnim('$d/${v}_idle.webp', 40, 12, loop: false),
        'attack': SheetAnim('$d/${v}_attack.webp', 26, 16, loop: false),
        'hurt': SheetAnim('$d/${v}_hurt.webp', 10, 14, loop: false),
        if (!back) 'flee': SheetAnim('$d/side_flee.webp', 8, 14),
      },
    );
  }

  static final List<MonsterSheetSet> _slFront = [
    for (var s = 0; s < 3; s++) _slView(s, false),
  ];
  static final List<MonsterSheetSet> _slBack = [
    for (var s = 0; s < 3; s++) _slView(s, true),
  ];

  static Map<String, MonsterSheetSet> _slWalkSets(int stage) {
    final d = 'assets/images/monsters/salamander_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: 544,
          frameH: 435,
          decodeScale: 0.5,
          scale: _slScale[stage],
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_calm.webp', 40, 12),
          },
        ),
    };
  }

  static final List<Map<String, MonsterSheetSet>> _slMap = [
    for (var s = 0; s < 3; s++) _slWalkSets(s),
  ];

  // ── Axolotl line (tool/blender/axolotl.py + axolotl_anim.py) ──
  // The water starter, a voxel axolotl: Bubbli, Ripplotl, Abyssotl. Wired to
  // the species id 'tidelord' (supabase/axolotl_water_starter.sql sets the
  // names). Calm loop + a special idle now and then, attack, hurt, and 'flee'
  // (side view, facing left) for the catch screen; map: calm + walk.
  // Folders: assets/images/monsters/axolotl_s<stage>/.
  static const String _axolotlId = 'tidelord';
  static const List<double> _axScale = [1.0, 1.1, 1.2];

  static MonsterSheetSet _axView(int stage, bool back) {
    final d = 'assets/images/monsters/axolotl_s$stage';
    final v = back ? 'back' : 'front';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: _axScale[stage],
      anims: {
        'calm': SheetAnim('$d/${v}_calm.webp', 40, 12),
        'idle': SheetAnim('$d/${v}_idle.webp', 40, 12, loop: false),
        'attack': SheetAnim('$d/${v}_attack.webp', 26, 16, loop: false),
        'hurt': SheetAnim('$d/${v}_hurt.webp', 10, 14, loop: false),
        if (!back) 'flee': SheetAnim('$d/side_flee.webp', 8, 14),
      },
    );
  }

  static final List<MonsterSheetSet> _axFront = [
    for (var s = 0; s < 3; s++) _axView(s, false),
  ];
  static final List<MonsterSheetSet> _axBack = [
    for (var s = 0; s < 3; s++) _axView(s, true),
  ];

  static Map<String, MonsterSheetSet> _axWalkSets(int stage) {
    final d = 'assets/images/monsters/axolotl_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: 544,
          frameH: 435,
          decodeScale: 0.5,
          scale: _axScale[stage],
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_calm.webp', 40, 12),
          },
        ),
    };
  }

  static final List<Map<String, MonsterSheetSet>> _axMap = [
    for (var s = 0; s < 3; s++) _axWalkSets(s),
  ];

  // ── Hedgehog line (tool/blender/hedgehog.py + hedgehog_anim.py) ──
  // The plant starter, a voxel leaf hedgehog: Thornling, Bramblepaw,
  // Grovelord. Wired to the species id 'vineguard'
  // (supabase/hedgehog_plant_starter.sql sets the names). The leaves are part
  // of the body: no live overlay. Calm loop + a special idle now and then,
  // attack, hurt, and 'flee' (side view, facing left) for the catch screen;
  // map: calm + walk. Folders: assets/images/monsters/hedgehog_s<stage>/.
  static const String _hedgehogId = 'vineguard';
  static const List<double> _hhScale = [1.0, 1.1, 1.2];

  static MonsterSheetSet _hhView(int stage, bool back) {
    final d = 'assets/images/monsters/hedgehog_s$stage';
    final v = back ? 'back' : 'front';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: _hhScale[stage],
      anims: {
        'calm': SheetAnim('$d/${v}_calm.webp', 40, 12),
        'idle': SheetAnim('$d/${v}_idle.webp', 40, 12, loop: false),
        'attack': SheetAnim('$d/${v}_attack.webp', 26, 16, loop: false),
        'hurt': SheetAnim('$d/${v}_hurt.webp', 10, 14, loop: false),
        if (!back) 'flee': SheetAnim('$d/side_flee.webp', 8, 14),
      },
    );
  }

  static final List<MonsterSheetSet> _hhFront = [
    for (var s = 0; s < 3; s++) _hhView(s, false),
  ];
  static final List<MonsterSheetSet> _hhBack = [
    for (var s = 0; s < 3; s++) _hhView(s, true),
  ];

  static Map<String, MonsterSheetSet> _hhWalkSets(int stage) {
    final d = 'assets/images/monsters/hedgehog_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: 544,
          frameH: 435,
          decodeScale: 0.5,
          scale: _hhScale[stage],
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_calm.webp', 40, 12),
          },
        ),
    };
  }

  static final List<Map<String, MonsterSheetSet>> _hhMap = [
    for (var s = 0; s < 3; s++) _hhWalkSets(s),
  ];

  // ── Phoenix line (tool/blender/phoenix_fire.py + phoenix_fire_anim.py) ──
  // The uncommon fire bird, voxel: Cinderchick, Flamewing, Solarphoenix, wired
  // to the species id 'blazeling' (supabase/rename_blazeling_to_phoenix.sql
  // sets the names). Wings rest folded and open in the clips. No live overlay.
  // Idles: first flight attempt, preening and stretching, rising with a call.
  // Calm loop, attack, hurt, 'flee' (side view, facing left); map: calm + walk.
  // The camera holds the spread wings, so the resting bird sits smaller in its
  // frame: the battle scale makes up for it.
  // Folders: assets/images/monsters/phoenix_s<stage>/.
  static const String _phoenixId = 'blazeling';
  static const List<double> _pxBattleScale = [1.0, 1.3, 1.4];
  static const List<double> _pxMapScale = [1.0, 1.1, 1.2];

  static MonsterSheetSet _pxView(int stage, bool back) {
    final d = 'assets/images/monsters/phoenix_s$stage';
    final v = back ? 'back' : 'front';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: _pxBattleScale[stage],
      anims: {
        'calm': SheetAnim('$d/${v}_calm.webp', 40, 12),
        'idle': SheetAnim('$d/${v}_idle.webp', 40, 10, loop: false),
        'attack': SheetAnim('$d/${v}_attack.webp', 26, 16, loop: false),
        'hurt': SheetAnim('$d/${v}_hurt.webp', 10, 14, loop: false),
        if (!back) 'flee': SheetAnim('$d/side_flee.webp', 8, 14),
      },
    );
  }

  static final List<MonsterSheetSet> _pxFront = [
    for (var s = 0; s < 3; s++) _pxView(s, false),
  ];
  static final List<MonsterSheetSet> _pxBack = [
    for (var s = 0; s < 3; s++) _pxView(s, true),
  ];

  static Map<String, MonsterSheetSet> _pxWalkSets(int stage) {
    final d = 'assets/images/monsters/phoenix_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: 544,
          frameH: 435,
          decodeScale: 0.5,
          scale: _pxMapScale[stage],
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_calm.webp', 40, 12),
          },
        ),
    };
  }

  static final List<Map<String, MonsterSheetSet>> _pxMap = [
    for (var s = 0; s < 3; s++) _pxWalkSets(s),
  ];

  // ── Dragon line (tool/blender/dragon_anim.py) ──
  // Hatchling, Young dragon, Great dragon, wired to the species id 'terraking'
  // (30-monster list: 24 Drache; cinderhawk is the bull now). One idle per stage.
  // Battle front also has attack and hurt, the back view only idle.
  // Folders: assets/images/monsters/dragon_s<stage>/.
  static const String _dragonId = 'terraking';
  static const List<int> _drIdleFrames = [30, 30, 30];
  static const List<double> _drBattleScale = [0.95, 1.1, 1.3];
  static const List<double> _drMapScale = [0.95, 1.1, 1.3];

  static MonsterSheetSet _drView(int stage, bool back) {
    final d = 'assets/images/monsters/dragon_s$stage';
    final v = back ? 'back' : 'front';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: _drBattleScale[stage],
      anims: {
        'idle': SheetAnim('$d/${v}_idle.webp', _drIdleFrames[stage], 12),
        if (!back) ...{
          'attack': SheetAnim('$d/front_attack.webp', 16, 16, loop: false),
          'hurt': SheetAnim('$d/front_hurt.webp', 10, 14, loop: false),
        },
      },
    );
  }

  static final List<MonsterSheetSet> _drFront = [
    for (var s = 0; s < 3; s++) _drView(s, false),
  ];
  static final List<MonsterSheetSet> _drBack = [
    for (var s = 0; s < 3; s++) _drView(s, true),
  ];

  static Map<String, MonsterSheetSet> _drWalkSets(int stage) {
    final d = 'assets/images/monsters/dragon_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: stage == 0 ? 543 : 544,
          frameH: stage == 0 ? 434 : 435,
          decodeScale: 0.5,
          scale: _drMapScale[stage],
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_idle.webp', _drIdleFrames[stage], 12),
          },
        ),
    };
  }

  static final List<Map<String, MonsterSheetSet>> _drMap = [
    for (var s = 0; s < 3; s++) _drWalkSets(s),
  ];

  // ── Duck line (tool/blender/duck_anim.py) ──
  // Quackling, Paddlewing, Stormduck, wired to the species id 'droplet'
  // (supabase/rename_droplet_to_duck.sql renames it). One idle per stage.
  // Folders: assets/images/monsters/duck_s<stage>/.
  static const String _duckId = 'droplet';
  static const List<int> _dkIdleFrames = [28, 30, 30];
  static const List<double> _dkBattleScale = [1.0, 1.2, 1.4];
  static const List<double> _dkMapScale = [1.0, 1.15, 1.3];

  static MonsterSheetSet _dkView(int stage, bool back) {
    final d = 'assets/images/monsters/duck_s$stage';
    final v = back ? 'back' : 'front';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: _dkBattleScale[stage],
      anims: {
        'idle': SheetAnim('$d/${v}_idle.webp', _dkIdleFrames[stage], 12),
        if (!back) ...{
          'attack': SheetAnim('$d/front_attack.webp', 16, 16, loop: false),
          'hurt': SheetAnim('$d/front_hurt.webp', 10, 14, loop: false),
        },
      },
    );
  }

  static final List<MonsterSheetSet> _dkFront = [
    for (var s = 0; s < 3; s++) _dkView(s, false),
  ];
  static final List<MonsterSheetSet> _dkBack = [
    for (var s = 0; s < 3; s++) _dkView(s, true),
  ];

  static Map<String, MonsterSheetSet> _dkWalkSets(int stage) {
    final d = 'assets/images/monsters/duck_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: stage == 1 ? 543 : 544,
          frameH: stage == 1 ? 434 : 435,
          decodeScale: 0.5,
          scale: _dkMapScale[stage],
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_idle.webp', _dkIdleFrames[stage], 12),
          },
        ),
    };
  }

  static final List<Map<String, MonsterSheetSet>> _dkMap = [
    for (var s = 0; s < 3; s++) _dkWalkSets(s),
  ];

  // ── Owl line (tool/blender/owl_anim.py) ──
  // Three stages of the Gemini owl sheet. ONE idle per stage: s0 looks around
  // and hops with a wing flap, s1 turns its head 180 degrees and back, s2 opens
  // its wings, flaps once and folds them. Folders: assets/images/monsters/owl_s<stage>/.
  // The owl takes over the legendary species 'solarion' (user 2026-11-13); the
  // ids stay, supabase/rename_solarion_to_owl.sql renames the three stages.
  static const String _owlId = 'solarion';
  static const List<int> _owIdleFrames = [40, 40, 36];
  static const List<double> _owBattleScale = [1.0, 1.2, 1.4];
  static const List<double> _owMapScale = [1.0, 1.15, 1.3];

  static MonsterSheetSet _owView(int stage, bool back) {
    final d = 'assets/images/monsters/owl_s$stage';
    final v = back ? 'back' : 'front';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: _owBattleScale[stage],
      anims: {
        'idle': SheetAnim('$d/${v}_idle.webp', _owIdleFrames[stage], 12),
        if (!back) ...{
          'attack': SheetAnim('$d/front_attack.webp', 20, 16, loop: false),
          'hurt': SheetAnim('$d/front_hurt.webp', 10, 14, loop: false),
        },
      },
    );
  }

  static final List<MonsterSheetSet> _owFront = [
    for (var s = 0; s < 3; s++) _owView(s, false),
  ];
  static final List<MonsterSheetSet> _owBack = [
    for (var s = 0; s < 3; s++) _owView(s, true),
  ];

  static Map<String, MonsterSheetSet> _owWalkSets(int stage) {
    final d = 'assets/images/monsters/owl_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: stage == 1 ? 543 : 544,
          frameH: stage == 1 ? 434 : 435,
          decodeScale: 0.5,
          scale: _owMapScale[stage],
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_idle.webp', _owIdleFrames[stage], 12),
          },
        ),
    };
  }

  static final List<Map<String, MonsterSheetSet>> _owMap = [
    for (var s = 0; s < 3; s++) _owWalkSets(s),
  ];

  // ── Griffin line (tool/blender/griffin_anim.py) ──
  // Three stages of the user's griffin sheet (chick, juvenile with small wings,
  // adult with spread feathered wings). ONE idle per stage: s0 looks around and
  // pecks the ground, s1 ruffles and flutters its wings, s2 rears up and beats
  // its wings once. Folders: assets/images/monsters/griffin_s<stage>/.
  // The griffin is a STONE monster (user 2026-11-17) and takes over the species 'cragmole' (
  // uncommon tank); the id stays, supabase/rename_cragmole_to_griffin.sql
  // renames the three stages.
  static const String _griffinId = 'cragmole';
  static const List<int> _gfIdleFrames = [40, 36, 36];
  static const List<double> _gfBattleScale = [1.0, 1.15, 1.35];
  static const List<double> _gfMapScale = [1.0, 1.15, 1.3];

  static MonsterSheetSet _gfView(int stage, bool back) {
    final d = 'assets/images/monsters/griffin_s$stage';
    final v = back ? 'back' : 'front';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: _gfBattleScale[stage],
      anims: {
        'idle': SheetAnim('$d/${v}_idle.webp', _gfIdleFrames[stage], 12),
        if (!back) ...{
          'attack': SheetAnim('$d/front_attack.webp', 20, 16, loop: false),
          'hurt': SheetAnim('$d/front_hurt.webp', 10, 14, loop: false),
        },
      },
    );
  }

  static final List<MonsterSheetSet> _gfFront = [
    for (var s = 0; s < 3; s++) _gfView(s, false),
  ];
  static final List<MonsterSheetSet> _gfBack = [
    for (var s = 0; s < 3; s++) _gfView(s, true),
  ];

  static Map<String, MonsterSheetSet> _gfWalkSets(int stage) {
    final d = 'assets/images/monsters/griffin_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: stage == 1 ? 543 : 544,
          frameH: stage == 1 ? 434 : 435,
          decodeScale: 0.5,
          scale: _gfMapScale[stage],
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_idle.webp', _gfIdleFrames[stage], 12),
          },
        ),
    };
  }

  static final List<Map<String, MonsterSheetSet>> _gfMap = [
    for (var s = 0; s < 3; s++) _gfWalkSets(s),
  ];

  // ── Turtle line (tool/blender/turtle_anim.py) ──
  // The user's shell-turtle sheet: Stufe 1 green sea turtle hatchling, Stufe 2
  // mossy sea turtle, Stufe 3 olive tortoise with ferns and bark. ONE idle per
  // stage: s0 pulls its head into the shell and paddles, s1 looks left and
  // right and waves a flipper, s2 lifts its head and snorts. Wired to the
  // water species 'tidewhisker'; supabase/tidewhisker_turtle_art.sql sets the
  // stage names + image URLs. Folders: assets/images/monsters/turtle_s<stage>/.
  static const String _turtleId = 'tidewhisker';
  static const List<int> _tuIdleFrames = [40, 36, 40];
  static const List<double> _tuBattleScale = [1.0, 1.1, 1.3];
  static const List<double> _tuMapScale = [1.0, 1.1, 1.3];

  static MonsterSheetSet _tuView(int stage, bool back) {
    final d = 'assets/images/monsters/turtle_s$stage';
    final v = back ? 'back' : 'front';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: _tuBattleScale[stage],
      anims: {
        'idle': SheetAnim('$d/${v}_idle.webp', _tuIdleFrames[stage], 12),
        if (!back) ...{
          'attack': SheetAnim('$d/front_attack.webp', 20, 16, loop: false),
          'hurt': SheetAnim('$d/front_hurt.webp', 10, 14, loop: false),
        },
      },
    );
  }

  static final List<MonsterSheetSet> _tuFront = [
    for (var s = 0; s < 3; s++) _tuView(s, false),
  ];
  static final List<MonsterSheetSet> _tuBack = [
    for (var s = 0; s < 3; s++) _tuView(s, true),
  ];

  static Map<String, MonsterSheetSet> _tuWalkSets(int stage) {
    final d = 'assets/images/monsters/turtle_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: stage == 1 ? 543 : 544,
          frameH: stage == 1 ? 434 : 435,
          decodeScale: 0.5,
          scale: _tuMapScale[stage],
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_idle.webp', _tuIdleFrames[stage], 12),
          },
        ),
    };
  }

  static final List<Map<String, MonsterSheetSet>> _tuMap = [
    for (var s = 0; s < 3; s++) _tuWalkSets(s),
  ];

  // ── Shadow cat line (tool/blender/shadowcat_anim.py) ──
  // The user's Nightblade sheet: Stufe 1 kitten, Stufe 2 lynx with violet
  // back/tail flames, Stufe 3 lion with violet mane and a big tail flame.
  // ONE idle per stage: s0 lifts and licks a front paw, s1 looks round while
  // its flames surge, s2 throws the head back and roars (mane bristles).
  // Wired to the shadow species 'nightblade'; supabase/nightblade_shadowcat_art.sql
  // sets the stage names + image URLs. Folders: assets/images/monsters/shadowcat_s<stage>/.
  static const String _shadowcatId = 'nightblade';
  static const List<int> _scIdleFrames = [40, 40, 40];
  static const List<double> _scBattleScale = [1.0, 1.15, 1.35];
  static const List<double> _scMapScale = [1.0, 1.15, 1.3];

  static MonsterSheetSet _scView(int stage, bool back) {
    final d = 'assets/images/monsters/shadowcat_s$stage';
    final v = back ? 'back' : 'front';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: _scBattleScale[stage],
      anims: {
        'idle': SheetAnim('$d/${v}_idle.webp', _scIdleFrames[stage], 12),
        if (!back) ...{
          'attack': SheetAnim('$d/front_attack.webp', 20, 16, loop: false),
          'hurt': SheetAnim('$d/front_hurt.webp', 10, 14, loop: false),
        },
      },
    );
  }

  static final List<MonsterSheetSet> _scFront = [
    for (var s = 0; s < 3; s++) _scView(s, false),
  ];
  static final List<MonsterSheetSet> _scBack = [
    for (var s = 0; s < 3; s++) _scView(s, true),
  ];

  static Map<String, MonsterSheetSet> _scWalkSets(int stage) {
    final d = 'assets/images/monsters/shadowcat_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: _scMapFrame[stage][0],
          frameH: _scMapFrame[stage][1],
          decodeScale: 0.5,
          scale: _scMapScale[stage],
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_idle.webp', _scIdleFrames[stage], 12),
          },
        ),
    };
  }

  static const List<List<double>> _scMapFrame = [
    [544, 435],
    [544, 435],
    [544, 435],
  ];
  static final List<Map<String, MonsterSheetSet>> _scMap = [
    for (var s = 0; s < 3; s++) _scWalkSets(s),
  ];

  // â”€â”€ Leafwing line (tool/blender/leafwing_anim.py) â”€â”€
  // Three stages of the green leaf-winged dragon (Stufe 1 hovering leaf-manta,
  // Stufe 2 baby dragon, Stufe 3 upright dragon). ONE idle per stage. Wired to
  // the plant species 'mossgator' (user 2026-11-16; supabase/rename_mossfang_to_leafwing.sql
  // renames it). Folders: assets/images/monsters/leafwing_s<stage>/.
  static const String _leafId = 'mossgator';
  static const List<int> _lwIdleFrames = [40, 40, 40];
  static const List<double> _lwBattleScale = [1.0, 1.1, 1.2];
  static const List<double> _lwMapScale = [1.0, 1.1, 1.2];

  static MonsterSheetSet _lwView(int stage, bool back) {
    final d = 'assets/images/monsters/leafwing_s$stage';
    final v = back ? 'back' : 'front';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: _lwBattleScale[stage],
      anims: {
        'idle': SheetAnim('$d/${v}_idle.webp', _lwIdleFrames[stage], 12),
        if (!back) ...{
          'attack': SheetAnim('$d/front_attack.webp', 20, 16, loop: false),
          'hurt': SheetAnim('$d/front_hurt.webp', 10, 14, loop: false),
        },
      },
    );
  }

  static final List<MonsterSheetSet> _lwFront = [
    for (var s = 0; s < 3; s++) _lwView(s, false),
  ];
  static final List<MonsterSheetSet> _lwBack = [
    for (var s = 0; s < 3; s++) _lwView(s, true),
  ];

  static Map<String, MonsterSheetSet> _lwWalkSets(int stage) {
    final d = 'assets/images/monsters/leafwing_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: 544,
          frameH: 435,
          decodeScale: 0.5,
          scale: _lwMapScale[stage],
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_idle.webp', _lwIdleFrames[stage], 12),
          },
        ),
    };
  }

  static final List<Map<String, MonsterSheetSet>> _lwMap = [
    for (var s = 0; s < 3; s++) _lwWalkSets(s),
  ];

  // ── Ice penguin line (tool/blender/penguin_anim.py) ──
  // Stufe 1 round chick, Stufe 2 crystal penguin with a feather crown, Stufe 3
  // ice sovereign with spread feather wings. ONE idle per stage. Wired to the
  // ice species 'glacielle' (my choice, the user named no species;
  // supabase/rename_glacielle_to_penguin.sql renames it). Folders:
  // assets/images/monsters/penguin_s<stage>/.
  static const String _penguinId = 'glacielle';
  static const List<int> _pgIdleFrames = [40, 40, 40];
  static const List<double> _pgBattleScale = [1.0, 1.1, 1.15];
  static const List<double> _pgMapScale = [1.0, 1.1, 1.41];

  static MonsterSheetSet _pgView(int stage, bool back) {
    final d = 'assets/images/monsters/penguin_s$stage';
    final v = back ? 'back' : 'front';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: _pgBattleScale[stage],
      anims: {
        'idle': SheetAnim('$d/${v}_idle.webp', _pgIdleFrames[stage], 12),
        if (!back) ...{
          'attack': SheetAnim('$d/front_attack.webp', 20, 16, loop: false),
          'hurt': SheetAnim('$d/front_hurt.webp', 10, 14, loop: false),
        },
      },
    );
  }

  static final List<MonsterSheetSet> _pgFront = [
    for (var s = 0; s < 3; s++) _pgView(s, false),
  ];
  static final List<MonsterSheetSet> _pgBack = [
    for (var s = 0; s < 3; s++) _pgView(s, true),
  ];

  static Map<String, MonsterSheetSet> _pgWalkSets(int stage) {
    final d = 'assets/images/monsters/penguin_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: 544,
          frameH: 435,
          decodeScale: 0.5,
          scale: _pgMapScale[stage],
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_idle.webp', _pgIdleFrames[stage], 12),
          },
        ),
    };
  }

  static final List<Map<String, MonsterSheetSet>> _pgMap = [
    for (var s = 0; s < 3; s++) _pgWalkSets(s),
  ];

  // ── Blossom deer line (tool/blender/deer_anim.py) ──
  // Stufe 1 fawn with antler stumps, Stufe 2 young deer with slim antlers and
  // a leaf vine, Stufe 3 stag with wide antlers and a flower wreath. ONE idle
  // per stage (60 frames): songbirds fly in from outside the frame, land on
  // the antlers and fly out again. Wired to the plant species 'sprout';
  // supabase/sprout_blossom_deer_art.sql renames it. Folders:
  // assets/images/monsters/deer_s<stage>/. Map frames are baked at half size
  // (272x217), so they decode at 1.0.
  static const String _deerId = 'sprout';
  static const List<int> _dvIdleFrames = [60, 60, 60];
  static const List<double> _dvBattleScale = [1.0, 1.1, 1.25];
  static const List<double> _dvMapScale = [1.0, 1.1, 1.25];

  static MonsterSheetSet _dvView(int stage, bool back) {
    final d = 'assets/images/monsters/deer_s$stage';
    final v = back ? 'back' : 'front';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: _dvBattleScale[stage],
      anims: {
        'idle': SheetAnim('$d/${v}_idle.webp', _dvIdleFrames[stage], 12),
        if (!back) ...{
          'attack': SheetAnim('$d/front_attack.webp', 20, 16, loop: false),
          'hurt': SheetAnim('$d/front_hurt.webp', 10, 14, loop: false),
        },
      },
    );
  }

  static final List<MonsterSheetSet> _dvFront = [
    for (var s = 0; s < 3; s++) _dvView(s, false),
  ];
  static final List<MonsterSheetSet> _dvBack = [
    for (var s = 0; s < 3; s++) _dvView(s, true),
  ];

  static Map<String, MonsterSheetSet> _dvWalkSets(int stage) {
    final d = 'assets/images/monsters/deer_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: 272,
          frameH: 217,
          decodeScale: 1.0,
          scale: _dvMapScale[stage],
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_idle.webp', _dvIdleFrames[stage], 12),
          },
        ),
    };
  }

  static final List<Map<String, MonsterSheetSet>> _dvMap = [
    for (var s = 0; s < 3; s++) _dvWalkSets(s),
  ];

  // ── Ice jellyfish line (tool/blender/jelly_anim.py) ──
  // Stufe 1 pearl jelly, Stufe 2 crowned jelly with curled arms, Stufe 3 frost
  // sovereign. ONE idle per stage (60 frames). Wired to the ice species
  // 'snowmote'; supabase/snowmote_jellyfish_art.sql sets names + image URLs.
  // Folders: assets/images/monsters/jelly_s<stage>/.
  static const String _jellyId = 'snowmote';
  static const int _jyIdleFrames = 60;

  static MonsterSheetSet _jyView(int stage, bool back) {
    final d = 'assets/images/monsters/jelly_s$stage';
    final v = back ? 'back' : 'front';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: 1.0,
      anims: {
        'idle': SheetAnim('$d/${v}_idle.webp', _jyIdleFrames, 12),
        if (!back) ...{
          'attack': SheetAnim('$d/front_attack.webp', 20, 16, loop: false),
          'hurt': SheetAnim('$d/front_hurt.webp', 10, 14, loop: false),
        },
      },
    );
  }

  static final List<MonsterSheetSet> _jyFront = [
    for (var s = 0; s < 3; s++) _jyView(s, false),
  ];
  static final List<MonsterSheetSet> _jyBack = [
    for (var s = 0; s < 3; s++) _jyView(s, true),
  ];

  static Map<String, MonsterSheetSet> _jyWalkSets(int stage) {
    final d = 'assets/images/monsters/jelly_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: 544,
          frameH: 435,
          decodeScale: 0.5,
          scale: 1.0,
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_idle.webp', _jyIdleFrames, 12),
          },
        ),
    };
  }

  static final List<Map<String, MonsterSheetSet>> _jyMap = [
    for (var s = 0; s < 3; s++) _jyWalkSets(s),
  ];

  // ── Frost otter line (tool/blender/otter.py + otter_anim.py) ──
  // Stufe 1 pup with one tiny tail crystal, Stufe 2 with a hinted crystal comb,
  // Stufe 3 guardian with a full comb and a big tail fan. Wired to the ice
  // species 'frostpup'; supabase/frostpup_otter_art.sql sets names + image URLs.
  // Body baked WITHOUT crystals/whiskers; they are live (ice_overlay.dart) and
  // pulse. Calm loop + a special idle now and then, attack, hurt; map: calm + walk.
  // Folders: assets/images/monsters/otter_s<stage>/ with front_*/back_*.webp,
  // <heading>_*.webp and ice.json.
  static const String _otterId = 'frostpup';
  static const List<double> _otScale = [1.0, 1.1, 1.2];
  static const List<IceStyle> _otIce = [
    IceStyle(pattern: 0, glow: .8),
    IceStyle(pattern: 1, glow: .9),
    IceStyle(pattern: 2, glow: 1.0),
  ];

  static MonsterSheetSet _otView(int stage, bool back) {
    final d = 'assets/images/monsters/otter_s$stage';
    final v = back ? 'back' : 'front';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: _otScale[stage],
      anims: {
        'calm': SheetAnim('$d/${v}_calm.webp', 40, 12),
        'idle': SheetAnim('$d/${v}_idle.webp', 40, 12, loop: false),
        'attack': SheetAnim('$d/${v}_attack.webp', 26, 16, loop: false),
        'hurt': SheetAnim('$d/${v}_hurt.webp', 10, 14, loop: false),
      },
      iceAsset: '$d/ice.json',
      iceView: v,
      iceStyle: _otIce[stage],
    );
  }

  static final List<MonsterSheetSet> _otFront = [
    for (var s = 0; s < 3; s++) _otView(s, false),
  ];
  static final List<MonsterSheetSet> _otBack = [
    for (var s = 0; s < 3; s++) _otView(s, true),
  ];

  static Map<String, MonsterSheetSet> _otWalkSets(int stage) {
    final d = 'assets/images/monsters/otter_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: 544,
          frameH: 435,
          decodeScale: 0.5,
          scale: _otScale[stage],
          iceAsset: '$d/ice.json',
          iceView: h,
          iceStyle: _otIce[stage],
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_calm.webp', 40, 12),
          },
        ),
    };
  }

  static final List<Map<String, MonsterSheetSet>> _otMap = [
    for (var s = 0; s < 3; s++) _otWalkSets(s),
  ];

  // ── Lantern golem line (tool/blender/lantern.py + lantern_anim.py) ──
  // Stufe 1 small lantern, Stufe 2 with small wings, Stufe 3 with big wings that
  // are FOLDED in calm/walk and open in the special idle and in the attack.
  // Wired to the stone species 'monolith'; supabase/monolith_lantern_art.sql sets
  // names + image URLs. The window is baked DARK; the lamp light (breath, flicker,
  // sparks) is live (lamp_overlay.dart) over the anchors in lamp.json.
  // Folders: assets/images/monsters/lantern_s<stage>/ with front_*/back_*.webp,
  // <heading>_*.webp and lamp.json (battle views front/back + map headings).
  static const String _lanternId = 'monolith';
  static const List<double> _lnScale = [1.0, 1.1, 1.2];
  static const List<LampStyle> _lnLamp = [
    LampStyle(glow: .8, sparks: .4),
    LampStyle(glow: .9, sparks: .55),
    LampStyle(glow: 1.0, sparks: .7, diamond: true),
  ];

  static MonsterSheetSet _lnView(int stage, bool back) {
    final d = 'assets/images/monsters/lantern_s$stage';
    final v = back ? 'back' : 'front';
    return MonsterSheetSet(
      frameW: 560,
      frameH: 448,
      decodeScale: _battleDecode,
      scale: _lnScale[stage],
      anims: {
        'calm': SheetAnim('$d/${v}_calm.webp', 40, 12),
        'idle': SheetAnim('$d/${v}_idle.webp', 40, 12, loop: false),
        'attack': SheetAnim('$d/${v}_attack.webp', 26, 16, loop: false),
        'hurt': SheetAnim('$d/${v}_hurt.webp', 10, 14, loop: false),
      },
      lampAsset: '$d/lamp.json',
      lampView: v,
      lampStyle: _lnLamp[stage],
    );
  }

  static final List<MonsterSheetSet> _lnFront = [
    for (var s = 0; s < 3; s++) _lnView(s, false),
  ];
  static final List<MonsterSheetSet> _lnBack = [
    for (var s = 0; s < 3; s++) _lnView(s, true),
  ];

  static Map<String, MonsterSheetSet> _lnWalkSets(int stage) {
    final d = 'assets/images/monsters/lantern_s$stage';
    return {
      for (final h in const ['se', 'ne', 'nw', 'sw'])
        h: MonsterSheetSet(
          frameW: 544,
          frameH: 435,
          decodeScale: 0.5,
          scale: _lnScale[stage],
          lampAsset: '$d/lamp.json',
          lampView: h,
          lampStyle: _lnLamp[stage],
          anims: {
            'walk': SheetAnim('$d/${h}_walk.webp', 8, 10),
            'idle': SheetAnim('$d/${h}_calm.webp', 40, 12),
          },
        ),
    };
  }

  static final List<Map<String, MonsterSheetSet>> _lnMap = [
    for (var s = 0; s < 3; s++) _lnWalkSets(s),
  ];

  // ── Placeholder ([kPlaceholderArtSpecies]) ──
  // One still picture answers every animation of every view.
  static const String placeholderAsset =
      'assets/images/monsters/placeholder/placeholder.webp';

  static MonsterSheetSet _placeholder(int stage, {double? decode}) =>
      MonsterSheetSet(
        frameW: 560,
        frameH: 448,
        cols: 1,
        decodeScale: decode ?? _battleDecode,
        scale: const [1.0, 1.1, 1.2][stage],
        anims: const {
          'calm': SheetAnim(placeholderAsset, 1, 1),
          'idle': SheetAnim(placeholderAsset, 1, 1, loop: false),
          'attack': SheetAnim(placeholderAsset, 1, 1, loop: false),
          'hurt': SheetAnim(placeholderAsset, 1, 1, loop: false),
          'walk': SheetAnim(placeholderAsset, 1, 1),
        },
      );

  static final List<MonsterSheetSet> _phBattle = [
    for (var s = 0; s < 3; s++) _placeholder(s),
  ];
  static final List<MonsterSheetSet> _phMap = [
    for (var s = 0; s < 3; s++) _placeholder(s, decode: 0.5),
  ];

  /// Species that have baked, animated art (battle, lists, map).
  static bool hasBaked(String? speciesId) =>
      kPlaceholderArtSpecies.contains(speciesId) ||
      speciesId == _axolotlId ||
      speciesId == _salamanderId ||
      speciesId == 'glimmergnaw' ||
      speciesId == _kindletId ||
      speciesId == _bullId ||
      speciesId == _octopusId ||
      speciesId == _hedgehogId ||
      speciesId == _phoenixId ||
      speciesId == _dragonId ||
      speciesId == _duckId ||
      speciesId == _owlId ||
      speciesId == _griffinId ||
      speciesId == _turtleId ||
      speciesId == _shadowcatId ||
      speciesId == _leafId ||
      speciesId == _deerId ||
      speciesId == _penguinId ||
      speciesId == _jellyId ||
      speciesId == _otterId ||
      speciesId == _lanternId;

  /// The map headings, named by the screen direction of the world axis they
  /// walk along: se = +x, ne = +y, nw = -x, sw = -y.
  ///
  /// All three stages share one frame size; the evolutions fill it like the
  /// pup does, and [MonsterSheetSet.scale] draws them bigger on the map (a
  /// little less than in battle, so the roads do not look crowded).
  /// Battle art for a creature, or null when it has none (-> flat sprite).
  /// [back] is the player's own monster seen from behind.
  static MonsterSheetSet? battle(
    String? speciesId,
    int stage, {
    required bool back,
  }) {
    if (kPlaceholderArtSpecies.contains(speciesId)) {
      return stage >= 0 && stage < 3 ? _phBattle[stage] : null;
    }
    if (speciesId == _axolotlId && stage >= 0 && stage < 3) {
      return (back ? _axBack : _axFront)[stage];
    }
    if (speciesId == _salamanderId && stage >= 0 && stage < 3) {
      return (back ? _slBack : _slFront)[stage];
    }
    if (speciesId == 'glimmergnaw' && stage >= 0 && stage < 3) {
      return (back ? _ggBack : _ggFront)[stage];
    }
    if (speciesId == _kindletId && stage >= 0 && stage < 3) {
      return (back ? _kdBack : _kdFront)[stage];
    }
    if (speciesId == _bullId && stage >= 0 && stage < 3) {
      return (back ? _blBack : _blFront)[stage];
    }
    if (speciesId == _octopusId && stage >= 0 && stage < 3) {
      return (back ? _ocBack : _ocFront)[stage];
    }
    if (speciesId == _hedgehogId && stage >= 0 && stage < 3) {
      return (back ? _hhBack : _hhFront)[stage];
    }
    if (speciesId == _phoenixId && stage >= 0 && stage < 3) {
      return (back ? _pxBack : _pxFront)[stage];
    }
    if (speciesId == _dragonId && stage >= 0 && stage < 3) {
      return (back ? _drBack : _drFront)[stage];
    }
    if (speciesId == _duckId && stage >= 0 && stage < 3) {
      return (back ? _dkBack : _dkFront)[stage];
    }
    if (speciesId == _owlId && stage >= 0 && stage < 3) {
      return (back ? _owBack : _owFront)[stage];
    }
    if (speciesId == _shadowcatId && stage >= 0 && stage < 3) {
      return (back ? _scBack : _scFront)[stage];
    }
    if (speciesId == _turtleId && stage >= 0 && stage < 3) {
      return (back ? _tuBack : _tuFront)[stage];
    }
    if (speciesId == _griffinId && stage >= 0 && stage < 3) {
      return (back ? _gfBack : _gfFront)[stage];
    }
    if (speciesId == _leafId && stage >= 0 && stage < 3) {
      return (back ? _lwBack : _lwFront)[stage];
    }
    if (speciesId == _penguinId && stage >= 0 && stage < 3) {
      return (back ? _pgBack : _pgFront)[stage];
    }
    if (speciesId == _otterId && stage >= 0 && stage < 3) {
      return (back ? _otBack : _otFront)[stage];
    }
    if (speciesId == _lanternId && stage >= 0 && stage < 3) {
      return (back ? _lnBack : _lnFront)[stage];
    }
    if (speciesId == _jellyId && stage >= 0 && stage < 3) {
      return (back ? _jyBack : _jyFront)[stage];
    }
    if (speciesId == _deerId && stage >= 0 && stage < 3) {
      return (back ? _dvBack : _dvFront)[stage];
    }
    return null;
  }

  /// The baked art standing in for a creature's flat network sprite, found by
  /// the sprite's URL — so every screen that draws a species' picture (lists,
  /// cards, detail, battle) switches over with no change of its own. Null when
  /// the URL is not one of ours. [back] is the back-view sprite.
  static ({MonsterSheetSet set, bool back})? forUrl(String? url) {
    if (url == null) return null;
    for (final id in kPlaceholderArtSpecies) {
      if (!url.contains('creature-images/${id}_')) continue;
      for (var s = 0; s < 3; s++) {
        if (url.contains('creature-images/${id}_${s}_back.png')) {
          return (set: _phBattle[s], back: true);
        }
        if (url.contains('creature-images/${id}_$s.png')) {
          return (set: _phBattle[s], back: false);
        }
      }
    }
    for (var s = 0; s < 3; s++) {
      if (url.contains('creature-images/${_axolotlId}_${s}_back.png')) {
        return (set: _axBack[s], back: true);
      }
      if (url.contains('creature-images/${_axolotlId}_$s.png')) {
        return (set: _axFront[s], back: false);
      }
      if (url.contains('creature-images/${_salamanderId}_${s}_back.png')) {
        return (set: _slBack[s], back: true);
      }
      if (url.contains('creature-images/${_salamanderId}_$s.png')) {
        return (set: _slFront[s], back: false);
      }
      if (url.contains('creature-images/glimmergnaw_${s}_back.png')) {
        return (set: _ggBack[s], back: true);
      }
      if (url.contains('creature-images/glimmergnaw_$s.png')) {
        return (set: _ggFront[s], back: false);
      }
      if (url.contains('creature-images/${_kindletId}_${s}_back.png')) {
        return (set: _kdBack[s], back: true);
      }
      if (url.contains('creature-images/${_kindletId}_$s.png')) {
        return (set: _kdFront[s], back: false);
      }
      if (url.contains('creature-images/${_bullId}_${s}_back.png')) {
        return (set: _blBack[s], back: true);
      }
      if (url.contains('creature-images/${_bullId}_$s.png')) {
        return (set: _blFront[s], back: false);
      }
      if (url.contains('creature-images/${_octopusId}_${s}_back.png')) {
        return (set: _ocBack[s], back: true);
      }
      if (url.contains('creature-images/${_octopusId}_$s.png')) {
        return (set: _ocFront[s], back: false);
      }
      if (url.contains('creature-images/${_hedgehogId}_${s}_back.png')) {
        return (set: _hhBack[s], back: true);
      }
      if (url.contains('creature-images/${_hedgehogId}_$s.png')) {
        return (set: _hhFront[s], back: false);
      }
      if (url.contains('creature-images/${_phoenixId}_${s}_back.png')) {
        return (set: _pxBack[s], back: true);
      }
      if (url.contains('creature-images/${_phoenixId}_$s.png')) {
        return (set: _pxFront[s], back: false);
      }
      if (url.contains('creature-images/${_dragonId}_${s}_back.png')) {
        return (set: _drBack[s], back: true);
      }
      if (url.contains('creature-images/${_dragonId}_$s.png')) {
        return (set: _drFront[s], back: false);
      }
      if (url.contains('creature-images/${_duckId}_${s}_back.png')) {
        return (set: _dkBack[s], back: true);
      }
      if (url.contains('creature-images/${_duckId}_$s.png')) {
        return (set: _dkFront[s], back: false);
      }
      if (url.contains('creature-images/${_owlId}_${s}_back.png')) {
        return (set: _owBack[s], back: true);
      }
      if (url.contains('creature-images/${_owlId}_$s.png')) {
        return (set: _owFront[s], back: false);
      }
      if (url.contains('creature-images/${_shadowcatId}_${s}_back.png')) {
        return (set: _scBack[s], back: true);
      }
      if (url.contains('creature-images/${_shadowcatId}_$s.png')) {
        return (set: _scFront[s], back: false);
      }
      if (url.contains('creature-images/${_turtleId}_${s}_back.png')) {
        return (set: _tuBack[s], back: true);
      }
      if (url.contains('creature-images/${_turtleId}_$s.png')) {
        return (set: _tuFront[s], back: false);
      }
      if (url.contains('creature-images/${_griffinId}_${s}_back.png')) {
        return (set: _gfBack[s], back: true);
      }
      if (url.contains('creature-images/${_griffinId}_$s.png')) {
        return (set: _gfFront[s], back: false);
      }
      if (url.contains('creature-images/${_leafId}_${s}_back.png')) {
        return (set: _lwBack[s], back: true);
      }
      if (url.contains('creature-images/${_leafId}_$s.png')) {
        return (set: _lwFront[s], back: false);
      }
      if (url.contains('creature-images/${_penguinId}_${s}_back.png')) {
        return (set: _pgBack[s], back: true);
      }
      if (url.contains('creature-images/${_penguinId}_$s.png')) {
        return (set: _pgFront[s], back: false);
      }
      if (url.contains('creature-images/${_otterId}_${s}_back.png')) {
        return (set: _otBack[s], back: true);
      }
      if (url.contains('creature-images/${_otterId}_$s.png')) {
        return (set: _otFront[s], back: false);
      }
      if (url.contains('creature-images/${_lanternId}_${s}_back.png')) {
        return (set: _lnBack[s], back: true);
      }
      if (url.contains('creature-images/${_lanternId}_$s.png')) {
        return (set: _lnFront[s], back: false);
      }
      if (url.contains('creature-images/${_jellyId}_${s}_back.png')) {
        return (set: _jyBack[s], back: true);
      }
      if (url.contains('creature-images/${_jellyId}_$s.png')) {
        return (set: _jyFront[s], back: false);
      }
      if (url.contains('creature-images/${_deerId}_${s}_back.png')) {
        return (set: _dvBack[s], back: true);
      }
      if (url.contains('creature-images/${_deerId}_$s.png')) {
        return (set: _dvFront[s], back: false);
      }
    }
    return null;
  }

  /// Map-walking art for a creature heading [heading] ('se', 'ne', 'nw',
  /// 'sw'), or null — what the road walkers ask for.
  static MonsterSheetSet? map(String? speciesId, int stage, String heading) {
    if (kPlaceholderArtSpecies.contains(speciesId)) {
      return stage >= 0 && stage < 3 && const ['se', 'ne', 'nw', 'sw'].contains(heading)
          ? _phMap[stage]
          : null;
    }
    if (speciesId == _axolotlId && stage >= 0 && stage < _axMap.length) {
      return _axMap[stage][heading];
    }
    if (speciesId == _salamanderId && stage >= 0 && stage < _slMap.length) {
      return _slMap[stage][heading];
    }
    if (speciesId == 'glimmergnaw' && stage >= 0 && stage < _ggMap.length) {
      return _ggMap[stage][heading];
    }
    if (speciesId == _kindletId && stage >= 0 && stage < _kdMap.length) {
      return _kdMap[stage][heading];
    }
    if (speciesId == _bullId && stage >= 0 && stage < _blMap.length) {
      return _blMap[stage][heading];
    }
    if (speciesId == _octopusId && stage >= 0 && stage < _ocMap.length) {
      return _ocMap[stage][heading];
    }
    if (speciesId == _hedgehogId && stage >= 0 && stage < _hhMap.length) {
      return _hhMap[stage][heading];
    }
    if (speciesId == _phoenixId && stage >= 0 && stage < _pxMap.length) {
      return _pxMap[stage][heading];
    }
    if (speciesId == _dragonId && stage >= 0 && stage < _drMap.length) {
      return _drMap[stage][heading];
    }
    if (speciesId == _duckId && stage >= 0 && stage < _dkMap.length) {
      return _dkMap[stage][heading];
    }
    if (speciesId == _owlId && stage >= 0 && stage < _owMap.length) {
      return _owMap[stage][heading];
    }
    if (speciesId == _shadowcatId && stage >= 0 && stage < _scMap.length) {
      return _scMap[stage][heading];
    }
    if (speciesId == _turtleId && stage >= 0 && stage < _tuMap.length) {
      return _tuMap[stage][heading];
    }
    if (speciesId == _griffinId && stage >= 0 && stage < _gfMap.length) {
      return _gfMap[stage][heading];
    }
    if (speciesId == _leafId && stage >= 0 && stage < _lwMap.length) {
      return _lwMap[stage][heading];
    }
    if (speciesId == _penguinId && stage >= 0 && stage < _pgMap.length) {
      return _pgMap[stage][heading];
    }
    if (speciesId == _otterId && stage >= 0 && stage < _otMap.length) {
      return _otMap[stage][heading];
    }
    if (speciesId == _lanternId && stage >= 0 && stage < _lnMap.length) {
      return _lnMap[stage][heading];
    }
    if (speciesId == _jellyId && stage >= 0 && stage < _jyMap.length) {
      return _jyMap[stage][heading];
    }
    if (speciesId == _deerId && stage >= 0 && stage < _dvMap.length) {
      return _dvMap[stage][heading];
    }
    return null;
  }
}

/// Decoded sheets, kept for the life of the app: a sheet is one image, so ten
/// monsters sharing a species decode it once.
final Map<String, Future<ui.Image>> _sheetImages = {};

/// The opaque bounds of a sheet's first frame, as fractions of one cell,
/// keyed by sheet and decoded width ([MonsterSheetPlayer.tight]).
final Map<String, Rect> _cropCache = {};

Future<Rect> _opaqueBounds(ui.Image img, MonsterSheetSet set) async {
  final data = await img.toByteData(format: ui.ImageByteFormat.rawRgba);
  if (data == null) return const Rect.fromLTRB(0, 0, 1, 1);
  final k = img.width / (set.cols * set.frameW);
  final cw = (set.frameW * k).floor(), ch = (set.frameH * k).floor();
  var x0 = cw, y0 = ch, x1 = -1, y1 = -1;
  for (var y = 0; y < ch; y++) {
    final row = y * img.width * 4;
    for (var x = 0; x < cw; x++) {
      // Near-opaque only: the baked ground shadow is translucent, and counted
      // as part of the creature it pushed it off centre and shrank it.
      if (data.getUint8(row + x * 4 + 3) > 215) {
        if (x < x0) x0 = x;
        if (x > x1) x1 = x;
        if (y < y0) y0 = y;
        if (y > y1) y1 = y;
      }
    }
  }
  if (x1 < 0) return const Rect.fromLTRB(0, 0, 1, 1);
  return Rect.fromLTRB(x0 / cw, y0 / ch, (x1 + 1) / cw, (y1 + 1) / ch);
}

/// Works out a sheet's opaque first-frame bounds ahead of time — what every
/// monster card ([MonsterSheetPlayer.tight]) crops to.
///
/// FIRST OPEN OF A SCREEN (performance round 3, 2026-12-03): the card used to
/// do this itself on its first build — `toByteData` reads the WHOLE decoded
/// sheet (10 MB for the big lines) back from the GPU, a synchronous GPU stall
/// on the web, then scans a frame in Dart. That was part of the 1.2–1.7 s
/// hitch when the Monsters screen first opened. Done here, behind the loading
/// bar, the card finds the crop in [_cropCache] and draws at once.
Future<void> _warmCrop(ui.Image img, MonsterSheetSet set, String asset) async {
  final key = '$asset@${img.width}';
  if (_cropCache.containsKey(key)) return;
  _cropCache[key] = await _opaqueBounds(img, set);
}

@visibleForTesting
bool debugCropKnown(String asset) =>
    _cropCache.keys.any((k) => k.startsWith('$asset@'));

/// The same sheets once decoded, for a synchronous look-up.
final Map<String, ui.Image> _sheetDone = {};

String _sheetKey(String asset, int? width) =>
    width == null ? asset : '$asset@$width';

// ── A BUDGET FOR THE SHEETS (performance round 2, 2026-12-03) ──
// The decoded sheets used to stay for the life of the app. One species stage
// of the big lines is ~63 MB at half size, and every new opponent in a fight
// added its arena sheets (~19 MB) for good — a long session in a browser tab
// grew towards a crash. Now the cache holds at most [sheetCacheBudgetBytes];
// past that the least recently used sheets go, EXCEPT:
//  * pinned ones — the player's own monsters (see [precacheMonsterSheets]):
//    they walk the map and fill every list, so they always stay;
//  * ones a [MonsterSheetPlayer] is drawing right now (the fight on screen);
//  * ones asked for within the last [_kSheetGrace] — a battle loads its
//    combatants' sheets before the fighters walk on, and those must still be
//    there when they do.
// Dropping an entry only forgets it; whoever still holds the image keeps
// drawing it, and the next request decodes it again.

/// The cap on decoded sheet bytes before unpinned, unused sheets are dropped.
/// A browser tab gets more than a phone: its texture heap is the limit there,
/// and the web build is what the player actually plays.
int sheetCacheBudgetBytes = kIsWeb ? 256 << 20 : 128 << 20;

// A phone lets go sooner: 60 s of grace kept the whole loading burst alive.
const Duration _kSheetGrace = Duration(seconds: kIsWeb ? 60 : 15);

@visibleForTesting
Duration debugSheetGrace = _kSheetGrace;

class _SheetMeta {
  int bytes = 0;
  int users = 0;
  final Stopwatch since = Stopwatch()..start();
  void touch() => since
    ..reset()
    ..start();
}

final Map<String, _SheetMeta> _sheetMeta = {};
Set<String> _pinnedSheets = const {};

/// Decoded bytes currently held by the sheet cache.
int get sheetCacheBytes => _sheetMeta.values.fold(0, (sum, m) => sum + m.bytes);

@visibleForTesting
Set<String> get debugSheetKeys => _sheetDone.keys.toSet();

void _acquireSheet(String key) =>
    (_sheetMeta[key] ??= _SheetMeta()..touch()).users++;

void _releaseSheet(String key) {
  final m = _sheetMeta[key];
  if (m == null) return;
  if (m.users > 0) m.users--;
  m.touch();
  _trimSheets();
}

void _trimSheets() {
  var total = sheetCacheBytes;
  if (total <= sheetCacheBudgetBytes) return;
  // Oldest first: the longest unused.
  final candidates = [
    for (final e in _sheetMeta.entries)
      if (e.value.users == 0 &&
          e.value.bytes > 0 &&
          !_pinnedSheets.contains(e.key) &&
          e.value.since.elapsed >= debugSheetGrace)
        e,
  ]..sort((a, b) => b.value.since.elapsed.compareTo(a.value.since.elapsed));
  for (final e in candidates) {
    if (total <= sheetCacheBudgetBytes) break;
    total -= e.value.bytes;
    _sheetMeta.remove(e.key);
    _sheetImages.remove(e.key);
    _sheetDone.remove(e.key);
  }
}

/// Every sheet [speciesId] at [stage] uses: battle front/back, map walkers
/// (which the isometric arena shares), at the widths they decode at.
Iterable<String> _sheetKeysOf(String speciesId, int stage) sync* {
  for (final back in const [false, true]) {
    final set = MonsterSheets.battle(speciesId, stage, back: back);
    if (set == null) continue;
    for (final a in set.anims.values) {
      yield _sheetKey(a.asset, _decodeWidthOf(set));
    }
  }
  for (final mine in const [true, false]) {
    final set = MonsterSheets.battleIso(speciesId, stage, mine: mine);
    if (set == null) continue;
    for (final a in set.anims.values) {
      yield _sheetKey(a.asset, _decodeWidthOf(set));
    }
  }
  for (final heading in const ['se', 'ne', 'nw', 'sw']) {
    final set = MonsterSheets.map(speciesId, stage, heading);
    if (set == null) continue;
    for (final a in set.anims.values) {
      yield _sheetKey(a.asset, _decodeWidthOf(set));
    }
  }
}

/// The player's own monsters never leave the sheet cache (see
/// [sheetCacheBudgetBytes]). Replaces the pinned set: call it with the whole
/// collection whenever it changes — a monster caught, hatched or evolved
/// mid-session is pinned at once, not only on the next launch. Loads nothing.
void pinMonsterSheets(Iterable<({String speciesId, int stage})> creatures) {
  final budget = sheetPreloadBudgetBytes;
  if (budget == null) {
    _pinnedSheets = {
      for (final c in creatures) ..._sheetKeysOf(c.speciesId, c.stage),
    };
    return;
  }
  // On a phone only sheets that are ALREADY decoded can be pinned, and only up
  // to the preload budget: pinning everything the player owns kept the whole
  // collection's textures resident for good (LOW_MEMORY kill, 2026-12-04).
  final pinned = <String>{};
  var bytes = 0;
  for (final c in creatures) {
    for (final key in _sheetKeysOf(c.speciesId, c.stage)) {
      final m = _sheetMeta[key];
      if (m == null || m.bytes == 0) continue;
      if (bytes + m.bytes > budget) continue;
      if (pinned.add(key)) bytes += m.bytes;
    }
  }
  _pinnedSheets = pinned;
}

@visibleForTesting
bool debugSheetPinned(String key) => _pinnedSheets.contains(key);

/// [width] is the decoded width wanted (null = the file's own); the height
/// follows the aspect. Keyed by it, so a full-size and a reduced decode of
/// one file never stand in for each other.
Future<ui.Image> _loadSheet(String asset, {int? width}) {
  final key = _sheetKey(asset, width);
  (_sheetMeta[key] ??= _SheetMeta()).touch();
  return _sheetImages.putIfAbsent(key, () async {
    final data = await rootBundle.load(asset);
    // instantiateImageCodec's targetWidth, not ImageDescriptor: the latter is
    // not implemented on web, where it failed silently and the walkers had no
    // picture at all (2026-11-03).
    final codec = await ui.instantiateImageCodec(
      data.buffer.asUint8List(),
      targetWidth: width,
    );
    final frame = await codec.getNextFrame();
    codec.dispose();
    final image = frame.image;
    final meta = _sheetMeta[key] ??= _SheetMeta();
    meta
      ..bytes = image.width * image.height * 4
      ..touch();
    _sheetDone[key] = image;
    _trimSheets();
    return image;
  });
}

/// The first idle frame of the baked sheet standing in for [url], with the
/// pixel rect of that cell in the decoded image — or null when [url] has no
/// baked art. What the voxel effects sample their colours from.
Future<({ui.Image image, Rect cell})?> monsterFrameZero(String url) async {
  final baked = MonsterSheets.forUrl(url);
  if (baked == null) return null;
  final set = baked.set;
  final anim = set.anims['idle'] ?? set.anims.values.first;
  final img = await _loadSheet(anim.asset, width: _decodeWidthOf(set));
  final k = img.width / (set.cols * set.frameW);
  return (
    image: img,
    cell: Rect.fromLTWH(
      0,
      0,
      (set.frameW * k).floorToDouble(),
      (set.frameH * k).floorToDouble(),
    ),
  );
}

/// The decode width [set] asks for, or null for the file's own.
int? _decodeWidthOf(MonsterSheetSet set) => set.decodeScale == 1
    ? null
    : (set.cols * set.frameW * set.decodeScale).round();

/// Decodes every map-walking sheet of [speciesId] at [stage], so a walker on
/// the settlement map never turns a corner onto a heading whose picture is
/// still loading. Never throws.
Future<void> precacheMonsterWalkSheets(String speciesId, int stage) =>
    Future.wait([
      for (final heading in const ['se', 'ne', 'nw', 'sw'])
        if (MonsterSheets.map(speciesId, stage, heading) case final set?)
          for (final anim in set.anims.values)
            _loadSheet(
              anim.asset,
              width: _decodeWidthOf(set),
            ).then<void>((_) {}, onError: (Object _) {}),
    ]).then<void>((_) {});

/// Decodes the art of the given creatures up front (user 2026-11-03: "alle
/// Assets beim Ladescreen vorladen"). Never throws.
///
/// REWORKED 2026-11-09 (user: "läuft auf dem Handy ziemlich schlecht"): this
/// used to decode EVERY species at EVERY stage, front and back, all three
/// animations, at full size - hundreds of MB of textures, on the loading
/// screen. Now it takes only the creatures asked for ([creatures]: species id
/// + stage), loads the resting pose lists/cards draw, plus the map walkers'
/// and the arena's sheets, all at the reduced decode width. Attack/hurt of the
/// old side-view art load on demand.
/// How many decoded sheet bytes the loading screen may spend on the player's
/// own monsters. A phone has far less texture memory than a browser: an APK
/// that preloaded every owned species and stage held ~1.5 GB of graphics
/// memory and was killed by Android (LOW_MEMORY, 2026-12-04). Past this the
/// rest load when a screen first asks for them (a short hitch instead of a
/// kill) and are NOT pinned, so the LRU budget can drop them again. Null =
/// no limit (web).
int? sheetPreloadBudgetBytes = kIsWeb ? null : 96 << 20;

Future<void> precacheMonsterSheets(
  Iterable<({String speciesId, int stage})> creatures,
) async {
  final budget = sheetPreloadBudgetBytes;
  final seen = <String>{};
  final loaded = <({String speciesId, int stage})>[];
  // One creature at a time, the resting poses first, until the budget is
  // spent: the list order is the player's own (team first).
  for (final c in creatures) {
    if (!seen.add('${c.speciesId}#${c.stage}')) continue;
    if (budget != null && sheetCacheBytes >= budget) break;
    loaded.add(c);
    final jobs = <Future<void>>[];
    for (final back in const [false, true]) {
      final set = MonsterSheets.battle(c.speciesId, c.stage, back: back);
      final idle = set?.anims['idle'];
      if (set != null && idle != null) {
        jobs.add(
          _loadSheet(idle.asset, width: _decodeWidthOf(set))
              .then<void>((img) => _warmCrop(img, set, idle.asset))
              .then<void>((_) {}, onError: (Object _) {}),
        );
      }
    }
    await Future.wait(jobs);
  }
  // Only what was loaded stays pinned.
  pinMonsterSheets(budget == null ? creatures : loaded);
  // Walker sheets are the bulk: they
  // load in the BACKGROUND, one after the other, and are not waited for -
  // and stop when the budget is spent. The arena's sheets are too big to load
  // for the whole collection: the battle screen loads its combatants'.
  () async {
    for (final c in loaded) {
      if (budget != null && sheetCacheBytes >= budget) break;
      await precacheMonsterWalkSheets(c.speciesId, c.stage);
    }
  }();
}

/// The isometric arena's sheets for one creature - what a fight draws. The
/// battle screen calls this for every combatant before the fighters walk on. Never
/// throws.
Future<void> precacheBattleSheets(String? speciesId, int stage, {bool? mine}) =>
    Future.wait([
      // A fighter only ever stands on ONE side ([mine] true = lower left),
      // so the battle asks for just that heading: half the decodes.
      for (final m in mine == null ? const [true, false] : [mine])
        if (MonsterSheets.battleIso(speciesId, stage, mine: m) case final set?)
          for (final anim in set.anims.values.toSet())
            _loadSheet(
              anim.asset,
              width: _decodeWidthOf(set),
            ).then<void>((_) {}, onError: (Object _) {}),
    ]).then<void>((_) {});

/// Plays one named animation of a [MonsterSheetSet].
///
/// It draws into a box [height] tall that matches how the flat sprite it
/// replaces sits there: the creature art occupies [fill] of the height and
/// stands [lift] above the bottom edge, so swapping a species over does not
/// move or resize it on screen. Smooth filtering, not the pixel-art
/// `FilterQuality.none` of the flat sprites — this art is rendered 3D.
class MonsterSheetPlayer extends StatefulWidget {
  final MonsterSheetSet set;
  final String anim;
  final double height;

  /// 0..1 tint toward [flashColor] (the hit flash the flat sprites use).
  final double flash;
  final Color flashColor;
  final double fill;
  final double lift;

  /// False = show the first frame and never tick (thumbnails, long lists).
  final bool animate;

  /// Trading-card mode (user 2026-11-15: the monster must fill the card): the
  /// player fills its whole box, scaling the creature's OPAQUE bounds (measured
  /// once from the first frame) up until they nearly touch an edge, centred.
  /// [height], [fill] and [lift] are ignored.
  final bool tight;

  /// Equal-size mode (user 2026-11-16: all monsters about the same size in a
  /// fight): the creature's OPAQUE bounds are scaled to [normH] of the box's
  /// height (width capped at [normMaxAspect] times that), standing on the foot
  /// line, whatever its sheet's cell holds around it. [fill] is ignored.
  final double? normH;
  final double normMaxAspect;

  /// Reports where the live-element anchors are on screen (see
  /// [MonsterAnchorProbe]); null = nobody asks.
  final MonsterAnchorProbe? anchorProbe;

  const MonsterSheetPlayer({
    super.key,
    required this.set,
    this.anim = 'idle',
    required this.height,
    this.flash = 0,
    this.flashColor = Colors.white,
    this.fill = 0.70,
    this.lift = 0.042,
    this.animate = true,
    this.tight = false,
    this.normH,
    this.normMaxAspect = 1.5,
    this.anchorProbe,
  });

  @override
  State<MonsterSheetPlayer> createState() => _MonsterSheetPlayerState();
}

class _MonsterSheetPlayerState extends State<MonsterSheetPlayer>
    with SingleTickerProviderStateMixin {
  late final Ticker _ticker;
  final ValueNotifier<int> _frame = ValueNotifier<int>(0);
  ui.Image? _image;
  String? _shownAsset; // the asset of the sheet in [_image]
  String? _loading;
  Duration _now = Duration.zero;
  Duration _t0 = Duration.zero;

  /// Two-tier rest (user 2026-12-07): a set with a 'calm' sheet keeps a soft
  /// always-on loop ('calm') and plays the special 'idle' only now and then.
  bool get _twoTier =>
      widget.anim == 'idle' && widget.set.anims.containsKey('calm');
  bool _special = false;

  // ── Live fire (fire tiger line) ──
  FireSim? _fire;
  String? _fireFor;
  Map<String, List<FireAnchors>>? _fireData;
  final ValueNotifier<FireAnchors?> _fireAnch = ValueNotifier<FireAnchors?>(
    null,
  );
  final ValueNotifier<int> _fireTick = ValueNotifier<int>(0);
  Duration _fireLast = Duration.zero;

  /// Name of the clip that is showing right now.
  String get _animKey {
    if (_twoTier) {
      // The clip whose sheet is ON SCREEN, not the one that is wanted: while the
      // idle sheet is still decoding, the calm sheet shows and the lamp/fx rows
      // must stay on calm, or the light moves and the monster does not.
      final sa = _shownAsset;
      if (sa != null) {
        if (widget.set.anims['idle']?.asset == sa) return 'idle';
        if (widget.set.anims['calm']?.asset == sa) return 'calm';
      }
      return _special ? 'idle' : 'calm';
    }
    return widget.set.anims.containsKey(widget.anim) ? widget.anim : 'idle';
  }

  /// The anchor clip of the sheet that is showing ([SheetAnim.anchorClip]).
  String get _anchorKey => (_twoTier ? null : _anim.anchorClip) ?? _animKey;

  // ── Anchor probe (signature attacks, monster_moves.dart) ──
  final _DstBox _dst = _DstBox();

  void _bindProbe(MonsterAnchorProbe? old) {
    if (old != null && old != widget.anchorProbe && old._player == this) {
      old._player = null;
    }
    widget.anchorProbe?._player = this;
  }

  ({Offset at, double unit, double body})? _anchorGlobal(String name) {
    final n = _auraNow();
    final dst = _dst.rect;
    if (n == null || dst == null || !mounted) return null;
    final i = n.$1.indexOf(name);
    final row = n.$2;
    if (i < 0 || row.length < i * 4 + 4) return null;
    final box = context.findRenderObject();
    if (box is! RenderBox || !box.attached || !box.hasSize) return null;
    final sc = dst.width / widget.set.frameW;
    final p = dst.topLeft + Offset(row[i * 4], row[i * 4 + 1]) * sc;
    final up = Offset(row[i * 4 + 2], row[i * 4 + 3]) * sc;
    // The creature's own drawn height (its opaque bounds), whatever the zoom.
    final bodyPx = (_crop?.height ?? 0.45) * dst.height;
    final g = box.localToGlobal(p);
    return (
      at: g,
      unit: (box.localToGlobal(p + up) - g).distance,
      body: (box.localToGlobal(p + Offset(0, bodyPx)) - g).distance,
    );
  }

  void _ensureFire() {
    final set = widget.set;
    final asset = set.fireAsset;
    if (asset == null) {
      _fire?.dispose();
      _fire = null;
      _fireData = null;
      _fireFor = null;
      _fireAnch.value = null;
      return;
    }
    final key = '$asset#${set.fireView}';
    if (_fireFor == key) return;
    _fireFor = key;
    _fireData = null;
    _fire?.dispose();
    final sim = FireSim(style: set.fireStyle);
    _fire = sim;
    sim.init().then((_) {
      if (mounted && _fire == sim) setState(() {});
    });
    _loadFire(asset, set.fireView).then((d) {
      if (mounted && _fireFor == key) _fireData = d;
    }, onError: (_) {});
  }

  // ── Live lamp (lantern golem line) ──
  LampSim? _lamp;
  String? _lampFor;
  LampData? _lampData;

  void _ensureLamp() {
    final set = widget.set;
    final asset = set.lampAsset;
    if (asset == null) {
      _lamp = null;
      _lampData = null;
      _lampFor = null;
      return;
    }
    final key = '$asset#${set.lampView}';
    if (_lampFor == key) return;
    _lampFor = key;
    _lampData = null;
    _lamp = LampSim(style: set.lampStyle);
    loadLamp(asset, set.lampView).then((d) {
      if (mounted && _lampFor == key) _lampData = d;
    }, onError: (_) {});
  }

  /// The window row of the frame that is showing, or null (no window in this view / not loaded).
  List<double>? _lampNow() {
    final d = _lampData;
    if (d == null) return null;
    final list =
        d.clips[_anchorKey] ??
        d.clips['calm'] ??
        (d.clips.isEmpty ? null : d.clips.values.first);
    if (list == null || list.isEmpty) return null;
    return list[_frame.value.clamp(0, list.length - 1)];
  }

  void _lampStep(Duration elapsed) {
    final sim = _lamp;
    if (sim == null) return;
    final dt = (elapsed - _fireLast).inMicroseconds / 1e6;
    _fireLast = elapsed;
    final key = _animKey;
    // the light flares on the strong moves
    sim.boostTarget =
        widget.set.anims.containsKey('attack') &&
            (key == 'attack' || key == 'idle')
        ? 1.0
        : 0.0;
    final row = _lampNow();
    sim.step(
      dt,
      row == null || row.length < 11 ? null : Offset.zero,
      row == null || row.length < 11 ? 0 : row[10],
    );
    _fireTick.value++;
  }

  // ── Live aura (dragon / owl / griffin / gorilla lines) ──
  AuraSim? _aura;
  String? _auraFor;
  AuraData? _auraData;

  void _ensureAura() {
    final set = widget.set;
    final asset = set.auraAsset;
    if (asset == null) {
      _aura = null;
      _auraData = null;
      _auraFor = null;
      return;
    }
    final key = '$asset#${set.auraView}';
    if (_auraFor == key) return;
    _auraFor = key;
    _auraData = null;
    _aura = AuraSim(style: set.auraStyle);
    AuraSim.init().then((_) {
      if (mounted) setState(() {});
    }, onError: (_) {});
    loadAura(asset, set.auraView).then((d) {
      if (mounted && _auraFor == key) _auraData = d;
    }, onError: (_) {});
  }

  /// The anchors of the frame that is showing, or null (not loaded / no clip).
  (AuraData, Float32List)? _auraNow() {
    final d = _auraData;
    if (d == null) return null;
    final list = d.clips[_anchorKey] ?? d.clips['calm'] ?? d.clips['idle'];
    if (list == null || list.isEmpty) return null;
    return (d, list[_frame.value.clamp(0, list.length - 1)]);
  }

  void _auraStep(Duration elapsed) {
    final sim = _aura;
    if (sim == null) return;
    final dt = (elapsed - _fireLast).inMicroseconds / 1e6;
    _fireLast = elapsed;
    final key = _animKey;
    // the element flares on the strong moves
    sim.boostTarget =
        widget.set.anims.containsKey('attack') &&
            (key == 'attack' || (key == 'idle' && _twoTier))
        ? 1.0
        : 0.0;
    final n = _auraNow();
    sim.step(dt, n?.$1, n?.$2);
    _fireTick.value++;
  }

  // ── Live ice (frost otter line) ──
  IceSim? _ice;
  String? _iceFor;
  IceData? _iceData;

  void _ensureIce() {
    final set = widget.set;
    final asset = set.iceAsset;
    if (asset == null) {
      _ice = null;
      _iceData = null;
      _iceFor = null;
      return;
    }
    final key = '$asset#${set.iceView}';
    if (_iceFor == key) return;
    _iceFor = key;
    _iceData = null;
    _ice = IceSim(style: set.iceStyle);
    loadIce(asset, set.iceView).then((d) {
      if (mounted && _iceFor == key) _iceData = d;
    }, onError: (_) {});
  }

  /// The anchors of the frame that is showing, or null (not loaded / no clip).
  (IceData, List<double>)? _iceNow() {
    final d = _iceData;
    if (d == null) return null;
    final list = d.clips[_anchorKey] ?? d.clips['calm'];
    if (list == null || list.isEmpty) return null;
    return (d, list[_frame.value.clamp(0, list.length - 1)]);
  }

  void _iceStep(Duration elapsed) {
    final sim = _ice;
    if (sim == null) return;
    final dt = (elapsed - _fireLast).inMicroseconds / 1e6;
    _fireLast = elapsed;
    final key = _animKey;
    // the crystals flare on the strong moves
    sim.boostTarget =
        widget.set.anims.containsKey('attack') &&
            (key == 'attack' || key == 'idle')
        ? 1.0
        : 0.0;
    sim.step(dt);
    _fireTick.value++;
  }

  void _fireStep(Duration elapsed) {
    final sim = _fire;
    final data = _fireData;
    if (sim == null || data == null) return;
    final dt = (elapsed - _fireLast).inMicroseconds / 1e6;
    _fireLast = elapsed;
    final key = _animKey;
    final list = data[_anchorKey] ?? data['idle'] ?? data['calm'];
    if (list == null || list.isEmpty) return;
    final a = list[_frame.value.clamp(0, list.length - 1)];
    _fireAnch.value = a;
    // flames surge on the strong moves
    sim.boostTarget = key == 'attack' || key == 'idle' ? 1.0 : 0.0;
    sim.step(dt, a);
    _fireTick.value++;
  }

  SheetAnim get _anim {
    if (_twoTier) {
      return widget.set.anims[_special ? 'idle' : 'calm']!;
    }
    return widget.set.anims[widget.anim] ?? widget.set.anims['idle']!;
  }

  @override
  void initState() {
    super.initState();
    _ticker = createTicker(_tick);
    if (widget.animate) _ticker.start();
    _ensureImage();
    _ensureFire();
    _ensureIce();
    _ensureLamp();
    _ensureAura();
    _bindProbe(null);
  }

  @override
  void didUpdateWidget(MonsterSheetPlayer old) {
    super.didUpdateWidget(old);
    _bindProbe(old.anchorProbe);
    if (old.animate != widget.animate) {
      if (widget.animate && !_ticker.isActive) _ticker.start();
      if (!widget.animate && _ticker.isActive) _ticker.stop();
    }
    if (old.anim != widget.anim || old.set != widget.set) {
      _t0 = _now; // a new animation starts from its first frame
      _frame.value = 0;
      _playing = false;
      _special = false;
      _nextPlay = Duration.zero;
      _ensureImage();
      _ensureFire();
      _ensureIce();
      _ensureLamp();
      _ensureAura();
    }
  }

  /// The sheet this player holds in the cache (see [_acquireSheet]): one in
  /// use is never dropped by the budget.
  String? _held;

  void _hold(String? key) {
    if (key == _held) return;
    final old = _held;
    _held = key;
    if (key != null) _acquireSheet(key);
    if (old != null) _releaseSheet(old);
  }

  void _ensureImage({bool rebuild = false}) {
    final asset = _anim.asset;
    if (_loading == asset) return;
    _loading = asset;
    final width = _decodeWidthOf(widget.set);
    _hold(_sheetKey(asset, width));
    if (_twoTier) {
      // Warm the other tier so the hand-over never waits for a decode.
      final other = widget.set.anims[_special ? 'calm' : 'idle'];
      if (other != null) {
        _loadSheet(other.asset, width: width).then((_) {}, onError: (_) {});
      }
    }
    // Already decoded: switch in THIS frame. Waiting a microtask for the
    // future drew the new animation's frame numbers on the old sheet for a
    // frame — a visible flicker each time a walker turns a corner.
    final ready = _sheetDone[width == null ? asset : '$asset@$width'];
    if (ready != null) {
      // From the ticker (rebuild) the painter must get the new picture too: it holds
      // the image it was built with, so without a rebuild the OLD sheet stayed on
      // screen while the new clip's frame numbers (and the lamp) already ran.
      if (rebuild && mounted) {
        setState(() {
          _image = ready;
          _shownAsset = asset;
        });
      } else {
        _image = ready;
        _shownAsset = asset;
      }
      _ensureCrop();
      return;
    }
    _loadSheet(asset, width: width).then((img) {
      if (!mounted || _loading != asset) return;
      setState(() {
        _image = img;
        _shownAsset = asset;
      });
      _ensureCrop();
    }, onError: (_) {});
  }

  Rect? _crop;

  void _ensureCrop() {
    final img = _image;
    if ((!widget.tight && widget.normH == null) || img == null) return;
    final key = '${_anim.asset}@${img.width}';
    final known = _cropCache[key];
    if (known != null) {
      _crop = known;
      return;
    }
    _opaqueBounds(img, widget.set).then((r) {
      _cropCache[key] = r;
      if (mounted && _image == img) setState(() => _crop = r);
    }, onError: (_) {});
  }

  // ── Rest between idles (user 2026-11-08) ──
  // The idle sheet no longer loops forever: the creature rests on its first
  // frame, breathing (a code-driven squash at the feet, no extra art), and
  // every few seconds plays the baked idle once. Nothing to re-bake.
  final ValueNotifier<double> _breath = ValueNotifier<double>(0);
  final math.Random _rng = math.Random();
  bool _playing = false;
  Duration _nextPlay = Duration.zero;
  Duration _lastBreath = Duration.zero;

  bool get _resting => widget.anim == 'idle' && _anim.loop;

  Duration _gap(Duration from) =>
      from + Duration(milliseconds: 2500 + _rng.nextInt(5500));

  // ── Off-screen pause (perf 2026-12-09) ──
  // A picker's card strip builds EVERY card (a Wrap in a scroll view) and a
  // grid keeps a cache band of cards beyond its edges: 60 owned monsters
  // were 60 players repainting ~22 times a frame, though a dozen showed.
  // Inside a scroll view a player now holds its picture while it is farther
  // than half a viewport outside the visible area, and picks its clock up
  // again before it scrolls into view. Outside a scroll view (battle, map
  // walkers, detail screens) nothing changes.
  ScrollableState? _scrollable;
  ScrollPosition? _scrollPos;
  bool _offscreen = false;
  bool _visDirty = true;
  Duration? _visAt;

  void _onScrolled() => _visDirty = true;

  void _watchScroll(ScrollableState? s) {
    final pos = s?.position;
    _scrollable = s;
    if (identical(pos, _scrollPos)) return;
    _scrollPos?.removeListener(_onScrolled);
    _scrollPos = pos?..addListener(_onScrolled);
    _visDirty = true;
  }

  bool _onScreen() {
    final s = _scrollable;
    if (s == null || !s.mounted) return true;
    final box = context.findRenderObject();
    final vp = s.context.findRenderObject();
    if (box is! RenderBox ||
        vp is! RenderBox ||
        !box.attached ||
        !vp.attached ||
        !box.hasSize ||
        !vp.hasSize) {
      return true;
    }
    final r = MatrixUtils.transformRect(
      box.getTransformTo(vp),
      Offset.zero & box.size,
    );
    final view = Offset.zero & vp.size;
    return r.overlaps(view.inflate(vp.size.longestSide * 0.5));
  }

  void _tick(Duration elapsed) {
    if (_scrollable != null) {
      final at = _visAt;
      if (_visDirty ||
          at == null ||
          elapsed < at ||
          elapsed - at >= const Duration(milliseconds: 250)) {
        _visDirty = false;
        _visAt = elapsed;
        final was = _offscreen;
        _offscreen = !_onScreen();
        // The fire sim steps by wall time: no giant step after a pause.
        if (was && !_offscreen) _fireLast = elapsed;
      }
      if (_offscreen) return;
    }
    _tickClip(elapsed);
    if (_fire != null) _fireStep(elapsed);
    if (_ice != null) _iceStep(elapsed);
    if (_lamp != null) _lampStep(elapsed);
    if (_aura != null) _auraStep(elapsed);
  }

  void _tickClip(Duration elapsed) {
    _now = elapsed;
    final a = _anim;
    if (_twoTier) {
      if (_nextPlay == Duration.zero) _nextPlay = _gap(elapsed);
      final n = ((elapsed - _t0).inMicroseconds * a.fps / 1e6).floor();
      if (_special) {
        if (_shownAsset != a.asset) {
          // the idle sheet is not on screen yet: wait on its first frame instead of
          // running the idle's frame numbers over the calm sheet
          _t0 = elapsed;
          if (_frame.value != 0) _frame.value = 0;
        } else if (n >= a.frames) {
          // Special done: back to the calm loop, which starts on its rest pose
          // exactly like the special ends on it (seam gate 0.000).
          _special = false;
          _t0 = elapsed;
          _nextPlay = _gap(elapsed);
          _frame.value = 0;
          _ensureImage(rebuild: true);
        } else if (n != _frame.value) {
          _frame.value = n;
        }
      } else {
        final idx = n % a.frames;
        // Switch only at the loop boundary so the calm loop never jumps.
        if (elapsed >= _nextPlay && idx == 0 && n > 0) {
          _special = true;
          _t0 = elapsed;
          _frame.value = 0;
          _ensureImage(rebuild: true);
        } else if (idx != _frame.value) {
          _frame.value = idx;
        }
      }
      if (_breath.value != 0) _breath.value = 0;
      return;
    }
    if (_resting) {
      if (_nextPlay == Duration.zero) _nextPlay = _gap(elapsed);
      // No waiting for the breath to die down first: that was a dead stop
      // before every idle (user 2026-11-08). The breath is handed over to the
      // idle's own motion below instead.
      if (!_playing && elapsed >= _nextPlay) {
        _playing = true;
        _t0 = elapsed;
      }
      // How much of the breath shows: all of it at rest, fading out over the
      // first 0.35 s of the idle while the idle's motion takes over, and back in
      // over its last 0.35 s. The phase never stops, so the squash at the feet
      // flows into the baked motion and out of it again without a seam.
      var amp = 1.0;
      if (_playing) {
        final tp0 = (elapsed - _t0).inMicroseconds / 1e6;
        final d0 = a.frames / a.fps;
        final edge = (math.min(tp0, d0 - tp0) / 0.35).clamp(0.0, 1.0);
        amp = 1 - edge * edge * (3 - 2 * edge);
      }
      if (_playing) {
        final tp = (elapsed - _t0).inMicroseconds / 1e6;
        final dur = a.frames / a.fps;
        if (tp >= dur) {
          _playing = false;
          _nextPlay = _gap(elapsed);
          if (_frame.value != 0) _frame.value = 0;
        } else {
          // EASED TEMPO (user 2026-11-08: "nur das Tempo der Animation sollte
          // ease in und out sein"): the same frames, shown whole and sharp, but
          // the clock they are picked by is eased — slower leaving the rest
          // pose, quickest in the middle, slower settling back into it.
          // (A cross-fade of two frames made the idle look washed out, so there
          // is none.) Only 60 % of the smoothstep is mixed in: a full one
          // stands almost still at both ends, and that read as a stop right
          // before and after the idle.
          final u = tp / dur;
          final e = 0.4 * u + 0.6 * (u * u * (3 - 2 * u));
          final n = math.min(a.frames - 1, (e * a.frames).floor());
          if (n != _frame.value) _frame.value = n;
        }
      } else {
        if (_frame.value != 0) _frame.value = 0;
      }
      // ~4.2 s per breath. The squash is so slow that ~20 updates a second look
      // the same as 60, and every update is a repaint of the whole creature:
      // while the rest pose is held (nothing else changing) a resting monster
      // now repaints a third as often. Always updated while the baked idle
      // plays, so its hand-over stays seamless.
      if (!_playing && (elapsed - _lastBreath).inMilliseconds < 48) return;
      _lastBreath = elapsed;
      final v = amp * math.sin(elapsed.inMilliseconds / 1000 * 1.5);
      if (v != _breath.value) _breath.value = v;
      return;
    }
    final n = ((elapsed - _t0).inMicroseconds * a.fps / 1e6).floor();
    final idx = a.loop ? n % a.frames : (n < a.frames ? n : a.frames - 1);
    if (idx != _frame.value) _frame.value = idx;
  }

  @override
  void dispose() {
    final probe = widget.anchorProbe;
    if (probe != null && probe._player == this) probe._player = null;
    _scrollPos?.removeListener(_onScrolled);
    _hold(null);
    _ticker.dispose();
    _frame.dispose();
    _breath.dispose();
    _fire?.dispose();
    _fireAnch.dispose();
    _fireTick.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (widget.animate) _watchScroll(Scrollable.maybeOf(context));
    final set = widget.set;
    final fill = (widget.fill * set.scale).clamp(0.0, 0.98);
    if (widget.tight) {
      final tightArt = SizedBox.expand(
        child: RepaintBoundary(
          child: CustomPaint(
            painter: _SheetPainter(
              image: _image,
              frame: _frame,
              breath: _breath,
              set: set,
              fill: fill,
              lift: widget.lift,
              crop: _crop,
              tight: true,
              fire: _fire,
              fireAnchors: _fireAnch,
              fireTick: _fireTick,
              ice: _ice,
              iceNow: _iceNow,
              lamp: _lamp,
              lampNow: _lampNow,
              aura: _aura,
              auraNow: _auraNow,
              dstOut: _dst,
            ),
          ),
        ),
      );
      if (widget.flash <= 0) return tightArt;
      return ColorFiltered(
        colorFilter: ColorFilter.mode(
          widget.flashColor.withValues(alpha: widget.flash),
          BlendMode.srcATop,
        ),
        child: tightArt,
      );
    }
    final art = SizedBox(
      width: widget.height * fill * set.aspect,
      height: widget.height,
      child: RepaintBoundary(
        child: CustomPaint(
          painter: _SheetPainter(
            image: _image,
            frame: _frame,
            breath: _breath,
            set: set,
            fill: fill,
            lift: widget.lift,
            crop: widget.normH == null ? null : _crop,
            normH: widget.normH,
            normMaxAspect: widget.normMaxAspect,
            fire: _fire,
            fireAnchors: _fireAnch,
            fireTick: _fireTick,
            ice: _ice,
            iceNow: _iceNow,
            lamp: _lamp,
            lampNow: _lampNow,
            aura: _aura,
            auraNow: _auraNow,
            dstOut: _dst,
          ),
        ),
      ),
    );
    if (widget.flash <= 0) return art;
    return ColorFiltered(
      colorFilter: ColorFilter.mode(
        widget.flashColor.withValues(alpha: widget.flash),
        BlendMode.srcATop,
      ),
      child: art,
    );
  }
}

/// The cell rect a [_SheetPainter] last drew into (its own canvas pixels).
class _DstBox {
  Rect? rect;
}

/// Fire anchors by asset, then clip name -> one [FireAnchors] per frame.
final Map<String, Future<Map<String, List<FireAnchors>>>> _fireCache = {};

Future<Map<String, List<FireAnchors>>> _loadFire(String asset, String view) {
  return _fireCache.putIfAbsent('$asset#$view', () async {
    final j =
        jsonDecode(await rootBundle.loadString(asset)) as Map<String, dynamic>;
    final clips =
        (j['views'] as Map<String, dynamic>)[view] as Map<String, dynamic>;
    return {
      for (final e in clips.entries)
        e.key: [
          for (final f in e.value as List)
            FireAnchors.fromFlat([
              for (final n in f as List) (n as num).toDouble(),
            ]),
        ],
    };
  });
}

class _SheetPainter extends CustomPainter {
  final ui.Image? image;
  final ValueNotifier<int> frame;
  final ValueNotifier<double> breath;
  final MonsterSheetSet set;
  final double fill;
  final double lift;
  final FireSim? fire;
  final ValueNotifier<FireAnchors?>? fireAnchors;
  final IceSim? ice;
  final (IceData, List<double>)? Function()? iceNow;
  final LampSim? lamp;
  final List<double>? Function()? lampNow;
  final AuraSim? aura;
  final (AuraData, Float32List)? Function()? auraNow;

  /// Receives the cell rect each paint, for [MonsterAnchorProbe].
  final _DstBox? dstOut;
  final Rect? crop;
  final bool tight;
  final double? normH;
  final double normMaxAspect;

  _SheetPainter({
    required this.image,
    required this.frame,
    required this.breath,
    required this.set,
    required this.fill,
    required this.lift,
    this.crop,
    this.tight = false,
    this.normH,
    this.normMaxAspect = 1.5,
    this.fire,
    this.fireAnchors,
    this.ice,
    this.iceNow,
    this.lamp,
    this.lampNow,
    this.aura,
    this.auraNow,
    this.dstOut,
    Listenable? fireTick,
  }) : super(repaint: Listenable.merge([frame, breath, ?fireTick]));

  void _behind(Canvas c, Rect dst) {
    _auraBehind(c, dst);
    final a = fireAnchors?.value;
    if (a != null) fire?.paintHalo(c, dst, Size(set.frameW, set.frameH), a);
    fire?.paintBehind(c, dst, Size(set.frameW, set.frameH));
  }

  void _auraBehind(Canvas c, Rect dst) {
    final a = aura;
    if (a != null) {
      final n = auraNow?.call();
      a.paintBehind(c, dst, Size(set.frameW, set.frameH), n?.$1, n?.$2);
    }
  }

  void _auraOver(Canvas c, Rect dst) {
    final a = aura;
    if (a != null) {
      final n = auraNow?.call();
      a.paintOver(c, dst, Size(set.frameW, set.frameH), n?.$1, n?.$2);
    }
  }

  void _iceDraw(Canvas c, Rect dst) {
    final s = ice;
    final n = iceNow?.call();
    if (s != null && n != null) {
      s.paint(c, dst, Size(set.frameW, set.frameH), n.$1, n.$2);
    }
  }

  void _lampDraw(Canvas c, Rect dst) {
    final s = lamp;
    final row = lampNow?.call();
    if (s != null && row != null) {
      s.paint(c, dst, Size(set.frameW, set.frameH), row);
    }
  }

  void _glow(Canvas c, Rect dst) {
    final a = fireAnchors?.value;
    if (a != null) fire?.paintGlow(c, dst, Size(set.frameW, set.frameH), a);
  }

  @override
  void paint(Canvas canvas, Size size) {
    final img = image;
    if (img == null) return;
    final f = frame.value;
    // Cells in the DECODED image's pixels — see [MonsterSheetSet.decodeScale].
    final k = img.width / (set.cols * set.frameW);
    final src = Rect.fromLTWH(
      (f % set.cols) * set.frameW * k,
      (f ~/ set.cols) * set.frameH * k,
      set.frameW * k,
      set.frameH * k,
    );
    if (tight) {
      final cr = crop;
      if (cr == null) return;
      // The opaque bounds (fractions of the cell) scaled to nearly touch the
      // box, centred; the whole cell is drawn so a frame that reaches past the
      // first frame's bounds is not cut.
      final cw = src.width, ch = src.height;
      final bw = cr.width * cw, bh = cr.height * ch;
      if (bw <= 0 || bh <= 0) return;
      final m = 0.04 * (size.width < size.height ? size.width : size.height);
      final s = math.min((size.width - 2 * m) / bw, (size.height - 2 * m) / bh);
      final dstT = Rect.fromLTWH(
        size.width / 2 - cr.center.dx * cw * s,
        size.height / 2 - cr.center.dy * ch * s,
        cw * s,
        ch * s,
      );
      final b = breath.value;
      if (b != 0) {
        final px = size.width / 2;
        final py = size.height / 2 + bh * s / 2;
        canvas.save();
        canvas.translate(px, py);
        canvas.scale(1 - 0.008 * b, 1 + 0.025 * b);
        canvas.translate(-px, -py);
      }
      dstOut?.rect = dstT;
      _behind(canvas, dstT);
      canvas.drawImageRect(img, src, dstT, _paint);
      _glow(canvas, dstT);
      _iceDraw(canvas, dstT);
      _lampDraw(canvas, dstT);
      _auraOver(canvas, dstT);
      if (b != 0) canvas.restore();
      return;
    }
    final nh = normH;
    final crN = crop;
    // Until the bounds are measured the old fill-based drawing stands in.
    if (nh != null && crN != null && crN.height > 0 && crN.width > 0) {
      final cr = crN;
      // Cell height at which the opaque part is nh*size.height tall (and not
      // wider than normMaxAspect times that), feet on the box's foot line.
      final wantH = nh * size.height;
      var dhN = wantH / cr.height;
      final wantW = wantH * normMaxAspect;
      final dwN0 = dhN * set.aspect;
      if (cr.width * dwN0 > wantW) dhN *= wantW / (cr.width * dwN0);
      final dwN = dhN * set.aspect;
      final footY = size.height * (1 - lift);
      final dstN = Rect.fromLTWH(
        size.width / 2 - cr.center.dx * dwN,
        footY - cr.bottom * dhN,
        dwN,
        dhN,
      );
      final bN = breath.value;
      if (bN != 0) {
        final px = size.width / 2;
        canvas.save();
        canvas.translate(px, footY);
        canvas.scale(1 - 0.008 * bN, 1 + 0.025 * bN);
        canvas.translate(-px, -footY);
      }
      dstOut?.rect = dstN;
      _behind(canvas, dstN);
      canvas.drawImageRect(img, src, dstN, _paint);
      _glow(canvas, dstN);
      _iceDraw(canvas, dstN);
      _lampDraw(canvas, dstN);
      _auraOver(canvas, dstN);
      if (bN != 0) canvas.restore();
      return;
    }
    final dh = size.height * fill;
    final dw = dh * set.aspect;
    // The foot point (not the cell's edge) is what stands on the box's bottom.
    final dst = Rect.fromLTWH(
      (size.width - dw) / 2 - dw * (set.footX - 0.5),
      size.height * (1 - lift) - dh * set.footY,
      dw,
      dh,
    );
    final b = breath.value;
    if (b != 0) {
      // Breathing: grow a hair taller and narrower, pivoting on the feet.
      final px = dst.left + dw * set.footX;
      final py = size.height * (1 - lift);
      canvas.save();
      canvas.translate(px, py);
      canvas.scale(1 - 0.008 * b, 1 + 0.025 * b);
      canvas.translate(-px, -py);
    }
    dstOut?.rect = dst;
    _behind(canvas, dst);
    canvas.drawImageRect(img, src, dst, _paint);
    _glow(canvas, dst);
    _iceDraw(canvas, dst);
    _lampDraw(canvas, dst);
    _auraOver(canvas, dst);
    if (b != 0) canvas.restore();
  }

  /// One Paint for every frame of every creature: it never changes.
  static final Paint _paint = Paint()
    ..filterQuality = FilterQuality.medium
    ..isAntiAlias = true;

  @override
  bool shouldRepaint(_SheetPainter old) =>
      old.image != image ||
      old.set != set ||
      old.fire != fire ||
      old.fill != fill ||
      old.crop != crop ||
      old.normH != normH ||
      old.tight != tight;
}
