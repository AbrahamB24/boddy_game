import 'dart:math' as math;

import 'package:flutter/material.dart' hide Text;

import '../../core/theme/kit_buttons.dart';
import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../../core/ui/feel.dart';
import '../../core/ui/fx_kit.dart';
import '../../core/ui/game_text.dart';
import '../../core/ui/motion.dart' show FxNudge;
import '../../core/ui/snack.dart';
import '../creatures/models/breeding_job.dart';
import '../creatures/models/combatant.dart';
import '../creatures/models/creature_enums.dart';
import '../creatures/models/creature_instance.dart';
import '../creatures/models/species_def.dart';
import '../creatures/services/breeding_controller.dart';
import '../creatures/services/creatures_controller.dart' show LevelUpResult;
import '../creatures/widgets/catch_success_fx.dart';
import '../creatures/widgets/creature_sprite.dart';
import '../creatures/widgets/evolution_fx.dart';
import '../creatures/widgets/fight_cinema.dart';
import '../creatures/widgets/hatch_reveal.dart';
import '../creatures/widgets/level_up_fx.dart';
import '../creatures/widgets/monster_moves.dart';
import '../creatures/widgets/monster_sheet.dart'
    show MonsterAnchorProbe, MonsterSheetPlayer, MonsterSheets;
import '../creatures/widgets/monster_voxels.dart';
import '../settlement/widgets/build_pop_fx.dart';
import '../settlement/widgets/building_icon.dart';

// ─────────────────────────────────────────────────────────────────────────────
// ANIMATION LAB (user 2026-12-01: "eine Seite, bei der ich alles testen kann
// mit echter Grafik")
//
// Every big animation, playable on demand with a REAL species from the game's
// own data — no fight, egg, catch or building needed. Pick a monster and a
// stage on the left, tap an effect on the right. Nothing here touches game
// state: the scenes are the same overlays the game uses, fed with throwaway
// objects that are never saved.
// ─────────────────────────────────────────────────────────────────────────────

class FxLabScreen extends StatefulWidget {
  const FxLabScreen({super.key});

  @override
  State<FxLabScreen> createState() => _FxLabScreenState();
}

class _FxLabScreenState extends State<FxLabScreen> {
  late final List<SpeciesDef> _species =
      (kSpeciesDefs.values.where((s) => s.stages.isNotEmpty).toList()
        ..sort((a, b) => a.name.compareTo(b.name)));
  int _i = 0;
  int _stage = 0;
  bool _buildingDone = false;
  int _buildingKey = 0;
  int _nudgeN = 0;

  SpeciesDef? get _sp => _species.isEmpty ? null : _species[_i % _species.length];

  void _step(int d) => setState(() {
    _i = (_i + d) % _species.length;
    if (_i < 0) _i += _species.length;
    _stage = _stage.clamp(0, _sp!.stages.length - 1);
  });

  String? _url(SpeciesDef s, int stage) => s.stageAt(stage).imageUrl;

  int _levelFor(SpeciesDef s, int stage) =>
      stage <= 0 ? 1 : (stage == 1 ? s.evoLevel1 : s.evoLevel2);

  Combatant _fighter(SpeciesDef s, String id) =>
      Combatant.fromSpecies(s, level: _levelFor(s, _stage) + 4, id: id);

  // ── the effects ───────────────────────────────────────────────────────────

  /// The egg being incubated right now (user 2026-12-01: "nimm das Ei,
  /// welches aktuell produziert wird"); with none, an egg of the chosen species.
  BreedingJob _eggInProduction() {
    final b = BreedingController();
    final live = b.hatchingJobs.isNotEmpty
        ? b.hatchingJobs.first
        : (b.eggs.isNotEmpty ? b.eggs.first : null);
    return live ??
        BreedingJob(
          id: 'lab',
          userId: 'lab',
          parentAId: 'a',
          parentBId: 'b',
          speciesId: _sp!.id,
          startedAt: DateTime.now(),
          readyAt: DateTime.now(),
        );
  }

  Future<void> _hatch() {
    final job = _eggInProduction();
    final s = kSpeciesDefs[job.speciesId] ?? _sp!;
    final baby = CreatureInstance(
      id: 'lab',
      userId: 'lab',
      speciesId: s.id,
      gender: CreatureGender.male,
      level: 1,
      stage: 0,
      statBase: CreatureInstance.rollBaseGenes(s, _rng),
      statSlope: CreatureInstance.rollSlopeGenes(s, _rng),
    )..backfillAbilities();
    return showHatchReveal(context, job: job, baby: baby);
  }

  static final _rng = math.Random();

  Future<void> _evolve() {
    final s = _sp!;
    final from = _stage.clamp(0, s.stages.length - 1);
    final to = (from + 1).clamp(0, s.stages.length - 1);
    return showEvolution(
      context,
      fromUrl: _url(s, from),
      toUrl: _url(s, to),
      toName: s.name,
    );
  }

  Future<void> _levelUp() => showLevelUps(context, [
    LevelUpResult(
      creatureId: 'lab',
      name: _sp!.name,
      imageUrl: _url(_sp!, _stage),
      fromLevel: 6,
      toLevel: 7,
      statGains: const {
        CreatureStat.hp: 4,
        CreatureStat.attack: 3,
        CreatureStat.defense: 2,
        CreatureStat.speed: 2,
      },
      stats: const {
        CreatureStat.hp: 150,
        CreatureStat.attack: 41,
        CreatureStat.defense: 33,
        CreatureStat.speed: 28,
      },
      powerBefore: 438,
      powerAfter: 461,
    ),
  ]);

  Future<void> _catch(bool isNew) async {
    final wild = _fighter(_sp!, 'lab-wild');
    final pal = await loadMonsterPalette(wild.imageUrl, wild.element.color);
    if (!mounted) return;
    return showFx(
      context,
      duration: const Duration(milliseconds: 6600),
      hold: const Duration(milliseconds: 1600),
      builder: (context, t, size) => catchSceneFor(t, size, wild, isNew, palette: pal),
    );
  }

  Future<void> _pvpIntro() {
    // the three each side starts with
    final mineTeam = [
      for (var i = 0; i < 3; i++)
        _fighter(_species[(_i + i) % _species.length], 'lab-mine$i'),
    ];
    final foeTeam = [
      for (var i = 0; i < 3; i++)
        _fighter(_species[(_i + 3 + i) % _species.length], 'lab-foe$i'),
    ];
    final mine = mineTeam.first;
    final foe = foeTeam.first;
    return showGeneralDialog<void>(
      context: context,
      barrierDismissible: false,
      barrierColor: Colors.black54,
      transitionDuration: Duration.zero,
      pageBuilder: (ctx, _, _) => Material(
        type: MaterialType.transparency,
        child: FightIntro(
          mine: mine,
          foe: foe,
          mineRating: 1240,
          foeRating: 1185,
          mineTeam: mineTeam,
          foeTeam: foeTeam,
          onDone: () => Navigator.of(ctx).pop(),
        ),
      ),
    );
  }

  void _pageTurn() => Navigator.of(context).push(
    MaterialPageRoute<void>(builder: (_) => const _LabPageB()),
  );

  // ── layout ────────────────────────────────────────────────────────────────

  @override
  Widget build(BuildContext context) => MenuScaffold(
    title: 'Animation Lab',
    child: _species.isEmpty
        ? Center(
            child: Text(
              'No species loaded yet — open the game once online.',
              style: Ui.dim(size: 13),
            ),
          )
        : Padding(
            padding: const EdgeInsets.all(10),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                SizedBox(width: 210, child: _picker()),
                const SizedBox(width: 12),
                Expanded(child: _buttons()),
              ],
            ),
          ),
  );

  Widget _picker() {
    final s = _sp!;
    final url = _url(s, _stage);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Expanded(
          child: Container(
            decoration: BoxDecoration(
              color: UiPalette.well,
              borderRadius: BorderRadius.circular(8),
            ),
            padding: const EdgeInsets.all(8),
            child: url == null
                ? const SizedBox.shrink()
                : CreatureSprite(url: url),
          ),
        ),
        const SizedBox(height: 6),
        Text(
          s.name,
          textAlign: TextAlign.center,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: Ui.title(size: 15).copyWith(color: UiPalette.text),
        ),
        const SizedBox(height: 6),
        Row(
          children: [
            Expanded(child: TileButton('', icon: Icons.chevron_left, height: 32, onTap: () => _step(-1))),
            const SizedBox(width: 6),
            Expanded(child: TileButton('', icon: Icons.chevron_right, height: 32, onTap: () => _step(1))),
          ],
        ),
        const SizedBox(height: 6),
        Row(
          children: [
            for (var i = 0; i < s.stages.length; i++) ...[
              if (i > 0) const SizedBox(width: 6),
              Expanded(
                child: TileButton(
                  _stage == i ? '● ${i + 1}' : '${i + 1}',
                  height: 32,
                  onTap: () => setState(() => _stage = i),
                ),
              ),
            ],
          ],
        ),
      ],
    );
  }

  Widget _buttons() {
    Widget b(String label, VoidCallback onTap) => SizedBox(
      width: 200,
      child: GoldButton(label, height: 38, onTap: onTap),
    );
    return SingleChildScrollView(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              b('Egg hatches (egg in production)', _hatch),
              b('Evolution', _evolve),
              b('Level-up', _levelUp),
              b('Catch · new species', () => _catch(true)),
              b('Catch · known species', () => _catch(false)),
              b('PvP intro (ratings)', _pvpIntro),
              b('Page turn', _pageTurn),
              // Sound-pass 2026-12-10: the refusal toast (deny + head shake)
              // and the nudge a too-expensive ability tile gives.
              b('Toast · refusal', () => context.snack('Not enough wood.', error: true)),
              b('Toast · plain', () => context.snack('Helped Mira.')),
              FxNudge(
                trigger: _nudgeN,
                child: b('Nudge (too little AP)', () {
                  Feel.deny();
                  setState(() => _nudgeN++);
                }),
              ),
            ],
          ),
          const SizedBox(height: 14),
          Text(
            'Building finished',
            style: Ui.title(size: 13).copyWith(color: UiPalette.text),
          ),
          const SizedBox(height: 6),
          Wrap(
            spacing: 10,
            runSpacing: 6,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              SizedBox(
                width: 150,
                height: 120,
                child: BuildPopFx(
                  key: ValueKey(_buildingKey),
                  done: _buildingDone,
                  child: const Center(
                    child: BuildingIcon(defId: 'castle', emoji: '🏰', size: 96),
                  ),
                ),
              ),
              Column(
                children: [
                  SizedBox(
                    width: 160,
                    child: GoldButton(
                      'Finish it',
                      height: 34,
                      onTap: () => setState(() => _buildingDone = true),
                    ),
                  ),
                  const SizedBox(height: 6),
                  SizedBox(
                    width: 160,
                    child: TileButton(
                      'Reset',
                      height: 34,
                      onTap: () => setState(() {
                        _buildingDone = false;
                        _buildingKey++;
                      }),
                    ),
                  ),
                ],
              ),
            ],
          ),
          const SizedBox(height: 14),
          Text(
            'Signature moves (stage from the picker)',
            style: Ui.title(size: 13).copyWith(color: UiPalette.text),
          ),
          const SizedBox(height: 6),
          _MoveLab(stage: _stage),
          const SizedBox(height: 8),
          Text(
            'Tap any scene to skip it. Nothing here is saved.',
            style: Ui.dim(size: 11),
          ),
        ],
      ),
    );
  }
}

/// A small arena to play every signature move (monster_moves.dart) with the
/// real battle sheets: mine at the lower left (seen from behind, mirrored like
/// the arena), the foe at the upper right. Both directions, the cry, and the
/// sounds at the same moments as in a fight.
class _MoveLab extends StatefulWidget {
  final int stage;
  const _MoveLab({required this.stage});

  @override
  State<_MoveLab> createState() => _MoveLabState();
}

class _MoveLabState extends State<_MoveLab> {
  final List<String> _ids = kMonsterMoves.keys.toList();
  int _i = 0;
  final _probeMine = MonsterAnchorProbe(), _probeFoe = MonsterAnchorProbe();
  final _keyMine = GlobalKey(), _keyFoe = GlobalKey();
  bool _mineAttacks = false, _foeAttacks = false;
  int _seq = 0;
  final List<({int id, bool mine})> _live = [];

  // As in the fight: the lunge (attack clip) runs 460 ms, the blow lands at
  // its end plus the hit-stop.
  static const Duration _lunge = Duration(milliseconds: 460);
  static const Duration _hitStop = Duration(milliseconds: 45);

  String get _id => _ids[_i % _ids.length];
  int get _stage => widget.stage.clamp(0, 2);

  Offset? _at(GlobalKey k, double fy) {
    final b = k.currentContext?.findRenderObject();
    if (b is! RenderBox || !b.hasSize) return null;
    return b.localToGlobal(Offset(b.size.width / 2, b.size.height * fy));
  }

  void _play(bool mine) {
    final spec = kMonsterMoves[_id]!;
    setState(() {
      if (mine) {
        _mineAttacks = true;
      } else {
        _foeAttacks = true;
      }
      _live.add((id: _seq++, mine: mine));
    });
    final vol = MonsterMoves.volume(_stage);
    Feel.sfx(spec.cast, volume: 0.85 * vol);
    Feel.sfxLater(spec.hit, _lunge + _hitStop, volume: 0.9 * vol);
    Future<void>.delayed(_lunge, () {
      if (mounted) setState(() => mine ? _mineAttacks = false : _foeAttacks = false);
    });
  }

  Widget _monster(bool mine) {
    final set = MonsterSheets.battleIso(_id, _stage, mine: mine);
    final attacking = mine ? _mineAttacks : _foeAttacks;
    return SizedBox(
      key: mine ? _keyMine : _keyFoe,
      width: 190,
      height: 150,
      child: set == null
          ? const SizedBox.shrink()
          : Transform.flip(
              flipX: mine,
              child: MonsterSheetPlayer(
                set: set,
                anim: attacking ? 'attack' : 'idle',
                height: 150,
                normH: 0.62,
                normMaxAspect: 2.0,
                anchorProbe: mine ? _probeMine : _probeFoe,
              ),
            ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final spec = kMonsterMoves[_id];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Wrap(
          spacing: 8,
          runSpacing: 6,
          children: [
            for (var i = 0; i < _ids.length; i++)
              TileButton(
                '${i == _i ? '● ' : ''}${kMonsterMoves[_ids[i]]!.line} · ${_ids[i]}',
                height: 32,
                onTap: () => setState(() => _i = i),
              ),
            SizedBox(
              width: 150,
              child: GoldButton('Mine attacks', height: 32, onTap: () => _play(true)),
            ),
            SizedBox(
              width: 150,
              child: GoldButton('Foe attacks', height: 32, onTap: () => _play(false)),
            ),
            SizedBox(
              width: 110,
              child: TileButton(
                'Cry',
                height: 32,
                onTap: () {
                  final c = MonsterMoves.cry(_id);
                  if (c != null) Feel.sfx(c, volume: MonsterMoves.volume(_stage));
                },
              ),
            ),
          ],
        ),
        const SizedBox(height: 6),
        Container(
          width: 460,
          height: 270,
          decoration: BoxDecoration(
            color: const Color(0xFF3E5A34),
            borderRadius: BorderRadius.circular(8),
          ),
          child: Stack(
            clipBehavior: Clip.none,
            children: [
              Positioned(left: 10, bottom: 6, child: _monster(true)),
              Positioned(right: 10, top: 6, child: _monster(false)),
              if (spec != null)
                for (final m in _live)
                  Positioned.fill(
                    child: IgnorePointer(
                      child: Builder(
                        builder: (context) {
                          final from = m.mine ? _keyMine : _keyFoe;
                          final to = m.mine ? _keyFoe : _keyMine;
                          final src = _at(from, 0.35), tgt = _at(to, 0.62);
                          final feet = _at(to, 0.97);
                          if (src == null || tgt == null || feet == null) {
                            return const SizedBox.shrink();
                          }
                          return SignatureMoveFx(
                            key: ValueKey('labmove${m.id}'),
                            spec: spec,
                            stage: _stage,
                            probe: m.mine ? _probeMine : _probeFoe,
                            fallbackSource: src,
                            stomp: _at(from, 0.97),
                            targets: [tgt],
                            targetFeet: [feet],
                            landAt: _lunge,
                            seed: m.id + 1,
                            onDone: () {
                              if (mounted) {
                                setState(() => _live.removeWhere((x) => x.id == m.id));
                              }
                            },
                          );
                        },
                      ),
                    ),
                  ),
            ],
          ),
        ),
      ],
    );
  }
}

class _LabPageB extends StatelessWidget {
  const _LabPageB();

  @override
  Widget build(BuildContext context) => MenuScaffold(
    title: 'Page B',
    child: Center(
      child: Text(
        'This is the next screen.\nGo back to see the page turn in reverse.',
        textAlign: TextAlign.center,
        style: Ui.dim(size: 14),
      ),
    ),
  );
}
