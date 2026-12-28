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

  // Balance run 2026-12-25: a wanderer at the attacker's level whatever the
  // rating let a six-monster team farm Diamond from bots in under four days.
  test('wanderers rise one level per 40 rating above 1000', () {
    expect(arenaWandererLevel(10, 1000), 10);
    expect(arenaWandererLevel(10, 1080), 12);
    expect(arenaWandererLevel(10, 1300), 18);
    expect(arenaWandererLevel(10, 920), 8);
  });

  test('wanderer level stays within -4 / +12 and never under 1', () {
    expect(arenaWandererLevel(10, 0), 6);
    expect(arenaWandererLevel(10, 3000), 22);
    expect(arenaWandererLevel(2, 600), 1);
  });

  test('a wanderer fields as many monsters as the attacker can bring', () {
    expect(arenaWandererSize(0), 1);
    expect(arenaWandererSize(2), 2);
    expect(arenaWandererSize(6), kArenaTeamSize);
    expect(arenaWandererSize(40), kArenaTeamSize);
  });

  test('reference level = mean of the best [size] monsters', () {
    expect(arenaBaseLevel(const [], 3), 1);
    expect(arenaBaseLevel(const [10, 2, 8, 6], 2), 9);
    expect(arenaBaseLevel(const [10, 2, 8, 6], 6), 7);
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
