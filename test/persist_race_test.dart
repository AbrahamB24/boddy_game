import 'dart:async';

import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/settlement/models/energy_model.dart';
import 'package:boddygame/features/settlement/models/placed_building.dart';
import 'package:boddygame/features/settlement/models/resource_model.dart';
import 'package:boddygame/features/settlement/models/settlement.dart';
import 'package:boddygame/features/settlement/services/settlement_service.dart';
import 'package:boddygame/features/settlement/settlement_controller.dart';

/// Records the progress writes; the FIRST resources write blocks until
/// [release] completes, so a persist is provably "in flight".
class _FakeSvc extends SettlementService {
  final release = Completer<void>();
  bool _blockedOnce = false;
  final cleared = <int>[];
  final stars = <Map<int, int>>[];

  @override
  Future<void> saveResources(ResourceModel r) async {
    if (!_blockedOnce) {
      _blockedOnce = true;
      await release.future;
    }
  }

  @override
  Future<void> saveEnergy(EnergyModel e) async {}
  @override
  Future<void> saveBuildings(List<PlacedBuilding> buildings) async {}
  @override
  Future<void> saveSettlement(SettlementModel s) async {}
  @override
  Future<void> saveBattlesCleared(String userId, int count) async =>
      cleared.add(count);
  @override
  Future<void> saveDungeonMaxStage(String userId, int stage) async {}
  @override
  Future<void> saveExpansionsUnlocked(String userId, int count) async {}
  @override
  Future<void> saveSurvivalBestFloor(String userId, int floor) async {}
  @override
  Future<void> saveBattleStars(String userId, Map<int, int> s) async =>
      stars.add(Map.of(s));
}

// Balance-Lauf Systeme 2026-11-30: "battles_cleared steigt nach einem Sieg
// nicht". _persist cleared _progressDirty AFTER its awaits, so a win that
// raised the flag while a tick persist was in flight was wiped by a write that
// never carried it — the DB kept the old count until some later progress change.
void main() {
  test('a progress change during an in-flight persist still reaches the DB',
      () async {
    final c = SettlementController();
    final svc = _FakeSvc();
    c.debugService = svc;
    c.debugUserId = 'u';
    c.resources = ResourceModel(
      settlementId: 's',
      wood: 0,
      stone: 0,
      lastUpdatedAt: DateTime(2026),
    );
    c.energy = EnergyModel(
      settlementId: 's',
      energyPct: 100,
      lastUpdatedAt: DateTime(2026),
    );
    c.settlement = SettlementModel(
      id: 's',
      userId: 'u',
      name: 'S',
      eraIndex: 1,
      mainBuildingLevel: 1,
      createdAt: DateTime(2026),
    );
    c.battlesCleared = 2;

    // A tick persist starts and hangs on the network.
    final tick = c.debugPersist();
    // The player wins battle 3 meanwhile.
    final win = c.advanceBattlesCleared(toBattle: 3);
    svc.release.complete();
    await win;
    await tick;

    expect(c.battlesCleared, 3);
    expect(svc.cleared, contains(3),
        reason: 'the win must be written, not swallowed by the tick persist');
  });
}
