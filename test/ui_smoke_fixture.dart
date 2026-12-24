import 'package:boddygame/features/creatures/models/breeding_job.dart';
import 'package:boddygame/features/creatures/models/creature_enums.dart';
import 'package:boddygame/features/creatures/models/expedition.dart';
import 'package:boddygame/features/creatures/services/breeding_controller.dart';
import 'package:boddygame/features/social/models/pvp_match.dart';
import 'package:boddygame/features/creatures/models/creature_instance.dart';
import 'package:boddygame/features/creatures/models/saved_team.dart';
import 'package:boddygame/features/creatures/models/species_def.dart';
import 'package:boddygame/features/creatures/services/creatures_controller.dart';
import 'package:boddygame/features/settlement/models/energy_model.dart';
import 'package:boddygame/features/settlement/models/placed_building.dart';
import 'package:boddygame/features/settlement/models/resource_model.dart';
import 'package:boddygame/features/settlement/models/settlement.dart';
import 'package:boddygame/features/settlement/settlement_controller.dart';

/// A "someone has been playing" state for the UI smoke tests: a settlement with
/// the Era-I buildings, big resource numbers, 14 monsters (one with a very long
/// name), three saved teams. The populated case is the one the rest of the
/// suite under-covers (see memory: empty fixtures hid real crashes).
const kLongName = 'Sir Reginald Featherstonehaugh III';

SpeciesDef smokeSpecies(String id, CreatureElement e, CreatureRarity r) =>
    SpeciesDef(
      id: id,
      name: id[0].toUpperCase() + id.substring(1),
      element: e,
      rarity: r,
      stats: {
        for (final s in CreatureStat.values)
          s: const StatCurve(stageBase: [20, 24, 28], growth: 1),
      },
      stages: [
        for (var i = 0; i < 3; i++) SpeciesStage(name: '$id ${i + 1}'),
      ],
    );

PlacedBuilding smokeBuilding(String id, String type, int x, int y,
        {int level = 3, bool complete = true}) =>
    PlacedBuilding(
      id: id,
      settlementId: 's',
      buildingTypeId: type,
      gridX: x,
      gridY: y,
      level: level,
      constructionSecondsRequired: complete ? 0 : 600,
      constructionSecondsBuilt: complete ? 0 : 200,
      isComplete: complete,
      placedAt: DateTime(2026),
    );

void seedSmokeFixture() {
  final species = [
    smokeSpecies('tidelord', CreatureElement.water, CreatureRarity.common),
    smokeSpecies('blazeling', CreatureElement.fire, CreatureRarity.epic),
    smokeSpecies('frostpup', CreatureElement.ice, CreatureRarity.rare),
    smokeSpecies('voltglider', CreatureElement.lightning, CreatureRarity.legendary),
  ];
  kSpeciesDefs
    ..clear()
    ..addEntries(species.map((s) => MapEntry(s.id, s)));

  final s = SettlementController();
  s.settlement = SettlementModel(
    id: 's',
    userId: 'u',
    name: 'Riverside Hollow of the Long Name',
    eraIndex: 0,
    mainBuildingLevel: 5,
    items: const {'minor_potion': 12, 'potion': 3, 'revive_charm': 1},
    createdAt: DateTime(2026),
  );
  s.dungeonMaxStage = 1;
  s.battlesCleared = 17;
  s.resources = ResourceModel(
    settlementId: 's',
    wood: 1234567,
    stone: 98765,
    gold: 45210,
    lastUpdatedAt: DateTime.now(),
  );
  s.energy = EnergyModel(
    settlementId: 's',
    energyPct: 87,
    stepsToday: 6543,
    lastUpdatedAt: DateTime.now(),
  );
  s.buildings = [
    smokeBuilding('castle1', 'castle', 0, 0, level: 5),
    smokeBuilding('heal1', 'healing_hut', 5, 0),
    smokeBuilding('breed1', 'breeding_hut', 10, 0),
    smokeBuilding('hatch1', 'hatchery', 15, 0),
    smokeBuilding('scout1', 'scout_post', 0, 5),
    smokeBuilding('store1', 'storehouse', 5, 5),
    smokeBuilding('vault1', 'gold_vault', 10, 5),
    smokeBuilding('trade1', 'trading_post', 15, 5),
    smokeBuilding('work1', 'workshop', 0, 10),
    smokeBuilding('train1', 'training_grounds', 5, 10, complete: false),
    smokeBuilding('camp1', 'builder_camp', 10, 10),
  ];

  final c = CreaturesController();
  CreatureInstance mob(int i) => CreatureInstance(
    id: 'm$i',
    userId: 'u',
    speciesId: species[i % species.length].id,
    gender: i.isEven ? CreatureGender.male : CreatureGender.female,
    nickname: i == 0 ? kLongName : null,
    level: 1 + i * 6,
    stage: i % 3,
    statBase: {for (final st in CreatureStat.values) st: 20.0 + i},
    statSlope: const {},
    assignedBuildingId: i == 3 ? 'work1' : null,
  );
  c.creatures
    ..clear()
    ..addAll([for (var i = 0; i < 14; i++) mob(i)]);
  c.savedTeams
    ..clear()
    ..addAll([
      SavedTeam(id: 't1', userId: 'u', name: 'Main team', memberIds: const ['m0', 'm1', 'm2'], isActive: true),
      SavedTeam(id: 't2', userId: 'u', name: kLongName, memberIds: const ['m4', 'm5']),
      SavedTeam(id: 't3', userId: 'u', name: 'Sprinter', memberIds: const ['m6']),
    ]);

  // Two eggs in the bag (one of a legendary), one incubating.
  BreedingController().jobs = [
    BreedingJob(id: 'egg1', userId: 'u', parentAId: 'm1', parentBId: 'm5', speciesId: 'blazeling',
        startedAt: DateTime(2026), readyAt: DateTime(2026), status: BreedingStatus.egg),
    BreedingJob(id: 'egg2', userId: 'u', parentAId: 'm3', parentBId: 'm7', speciesId: 'voltglider',
        startedAt: DateTime(2026), readyAt: DateTime(2026), status: BreedingStatus.egg),
    BreedingJob(id: 'egg3', userId: 'u', parentAId: 'm2', parentBId: 'm6', speciesId: 'frostpup',
        startedAt: DateTime.now(), readyAt: DateTime.now().add(const Duration(hours: 5)),
        status: BreedingStatus.hatching),
  ];
}

/// A finished hunt with three finds (one legendary), for the catch screens.
Expedition smokeHunt() => Expedition(
  id: 'x1',
  userId: 'u',
  type: ExpeditionType.capture,
  areaId: 'meadow',
  memberIds: const ['m1', 'm2', 'm4'],
  startedAt: DateTime(2026),
  state: ExpeditionState.active,
  payload: const {
    'level': 14,
    'speciesIds': ['frostpup', 'voltglider', 'tidelord'],
  },
);

/// A PvP challenge both sides have opened.
PvpMatch smokeMatch() => PvpMatch(
  id: 'p1',
  playerA: 'u',
  playerB: 'f',
  status: PvpMatchStatus.accepted,
  createdAt: DateTime.now(),
  inLobbyA: true,
  inLobbyB: true,
  lobbyExpiresAt: DateTime.now().add(const Duration(minutes: 3)),
);
