import 'package:flutter_test/flutter_test.dart';
import 'package:boddygame/features/settlement/data/item_definitions.dart';
import 'package:boddygame/features/settlement/services/daily_tasks.dart';
import 'package:boddygame/features/settlement/services/starter_goals.dart';

void main() {
  test('goal ids are unique and every reward item exists', () {
    final ids = kStarterGoals.map((g) => g.id).toList();
    expect(ids.toSet().length, ids.length);
    for (final g in kStarterGoals) {
      for (final item in g.items.keys) {
        expect(kItemDefs.containsKey(item), isTrue, reason: '${g.id}: $item');
      }
      expect(g.reward.isNotEmpty || g.items.isNotEmpty, isTrue);
    }
  });

  test('a fresh account has nothing claimable; progress is read from state', () {
    const fresh = StarterProgress();
    expect(claimableStarterGoals(fresh, {}), 0);
    const grown = StarterProgress(
      builtByType: {'builder_camp': 1, 'scout_post': 1},
      maxBuildingLevel: 2,
      battlesCleared: 3,
      monsters: 3,
    );
    final done = kStarterGoals.where((g) => g.doneFor(grown)).map((g) => g.id);
    expect(
      done,
      containsAll([
        'build_builder_camp',
        'win_3',
        'build_scout_post',
        'monsters_3',
        'upgrade_2',
      ]),
    );
    expect(claimableStarterGoals(grown, {'win_3'}), done.length - 1);
  });

  test('the list shows the next four unclaimed goals in order', () {
    final first = visibleStarterGoals({});
    expect(first.length, kStarterGoalsShown);
    expect(first.first.id, kStarterGoals.first.id);
    final after = visibleStarterGoals({kStarterGoals.first.id});
    expect(after.first.id, kStarterGoals[1].id);
    expect(visibleStarterGoals(kStarterGoals.map((g) => g.id).toSet()), isEmpty);
  });

  test('claimed goals survive json and the daily roll', () {
    final state = rollDailyTasks(DateTime.utc(2026, 12, 6))
      ..goalsClaimed.add('win_3');
    final back = DailyTasksState.fromJson(state.toJson());
    expect(back.goalsClaimed, {'win_3'});
    final next = rollDailyTasks(DateTime.utc(2026, 12, 7), carry: back);
    expect(next.goalsClaimed, {'win_3'});
    // An old blob without the key still loads.
    final old = DailyTasksState.fromJson({'date': 'x', 'tasks': []});
    expect(old.goalsClaimed, isEmpty);
  });

  test('the level ladder counts buildings per level (docs/balancing.md §13)', () {
    final town = StarterProgress(
      builtByType: const {'small_wood_camp': 4, 'small_quarry': 4},
      maxBuildingLevel: 5,
      buildingLevels: const [5, 5, 5, 5, 4, 4, 3, 1],
    );
    expect(town.atLeastLevel(3), 7);
    expect(town.atLeastLevel(4), 6);
    expect(town.atLeastLevel(5), 4);
    final done = kStarterGoals.where((g) => g.doneFor(town)).map((g) => g.id);
    expect(done, containsAll(['upgrade_4', 'level3_x4', 'upgrade_5', 'level4_x6', 'level5_x4']));
    expect(done, isNot(contains('level5_x8')));
    expect(done, isNot(contains('upgrade_7')));
    // The whole chain stays a refill, not a full town: below 20 000 wood.
    final wood = kStarterGoals.fold<double>(0, (a, g) => a + (g.reward['wood'] ?? 0));
    expect(wood, lessThan(20000));
  });
}
