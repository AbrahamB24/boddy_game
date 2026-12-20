import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/settlement/services/daily_tasks.dart';

// Balance-Lauf Systeme 2026-11-30: before the Scout Post stands there is no
// expedition slot at all (base pool 0), yet gather/catch/haul tasks were dealt
// — each one cost the day's chest and the streak.
void main() {
  const trips = {
    DailyTaskKind.gatherTrips,
    DailyTaskKind.catchMonsters,
    DailyTaskKind.haulWood,
  };

  test('no trip slot: no trip tasks over a whole year of rolls', () {
    final ex = impossibleDailyTaskKinds(
      hatchery: false,
      breedingHut: false,
      healingHut: true,
      workshop: false,
      tripSlots: 0,
    );
    expect(ex, containsAll(trips));
    for (var d = 0; d < 365; d++) {
      final s = rollDailyTasks(
        DateTime.utc(2026, 1, 1).add(Duration(days: d)),
        exclude: ex,
      );
      expect(s.tasks.length, 3, reason: 'still three tasks on day $d');
      for (final t in s.tasks) {
        expect(ex.contains(t.kind), isFalse, reason: '${t.kind} on day $d');
      }
    }
  });

  test('a trip slot brings the trip tasks back', () {
    final ex = impossibleDailyTaskKinds(
      hatchery: true,
      breedingHut: true,
      healingHut: true,
      workshop: true,
      tripSlots: 2,
    );
    expect(ex, isEmpty);
  });

  test('eggs need the Breeding Farm as well as the Hatchery', () {
    expect(
      impossibleDailyTaskKinds(
        hatchery: true,
        breedingHut: false,
        healingHut: true,
        workshop: true,
        tripSlots: 2,
      ),
      {DailyTaskKind.hatchEggs},
    );
  });
}
