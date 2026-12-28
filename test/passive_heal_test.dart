import 'package:boddygame/features/creatures/services/passive_heal.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  final t0 = DateTime.utc(2026, 12, 26, 12);

  test('the first look only starts the clock', () {
    final r = passiveHealStep(hp: 10, maxHp: 100, since: null, now: t0);
    expect(r.gained, 0);
    expect(r.since, t0);
  });

  test('an hour heals about 2 %, and the remainder is kept', () {
    final r = passiveHealStep(
      hp: 0,
      maxHp: 100,
      since: t0,
      now: t0.add(const Duration(hours: 1)),
    );
    expect(r.gained, 2);
    expect(r.since.isBefore(t0.add(const Duration(hours: 1))), isTrue);
    expect(r.since.isAfter(t0), isTrue);
  });

  test('never past full', () {
    final r = passiveHealStep(
      hp: 90,
      maxHp: 100,
      since: t0,
      now: t0.add(const Duration(days: 30)),
    );
    expect(r.gained, 10);
  });

  test('nothing due yet leaves the clock alone', () {
    final r = passiveHealStep(
      hp: 1,
      maxHp: 100,
      since: t0,
      now: t0.add(const Duration(minutes: 5)),
    );
    expect(r.gained, 0);
    expect(r.since, t0);
  });
}
