import 'package:flutter_test/flutter_test.dart';
import 'package:boddygame/features/arena/arena_service.dart';

// The page promises "+N / −M" before a fight; arena_begin (0093_arena.sql)
// books it. These pin the numbers the two must agree on.
void main() {
  test('equal ratings: a win and a loss are worth the same 12', () {
    final s = arenaStakes(1000, 1000);
    expect(s.win, 12);
    expect(s.loss, 12);
  });

  test('beating a stronger player pays more than losing to them costs', () {
    final s = arenaStakes(1000, 1200);
    expect(s.win, greaterThan(s.loss));
  });

  test('a fight is never worth less than 3', () {
    expect(arenaStakes(1000, 2500).loss, 3);
    expect(arenaStakes(2500, 1000).win, 3);
  });

  test('league thresholds match arena_claim', () {
    expect(arenaLeagueIndex(0), 0);
    expect(arenaLeagueIndex(999), 0);
    expect(arenaLeagueIndex(1000), 1);
    expect(arenaLeagueIndex(1099), 1);
    expect(arenaLeagueIndex(1100), 2);
    expect(arenaLeagueIndex(1200), 3);
    expect(arenaLeagueIndex(1300), 4);
    expect(arenaLeagueIndex(5000), 4);
  });
}
