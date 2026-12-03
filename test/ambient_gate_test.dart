import 'package:boddygame/features/settlement/widgets/ambient_gate.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';

class _Clock extends ChangeNotifier {
  void tick() => notifyListeners();
}

// The map's smoke, lights and swaying parts skip the clock while far off
// screen (performance round 2026-12-02) — and must never be stale once they
// can be seen.
void main() {
  test('ticks pass only near the view, and entering repaints at once', () {
    final clock = _Clock();
    final view = ValueNotifier(const Rect.fromLTWH(0, 0, 1000, 500));
    final gate = AmbientGate(clock);
    var repaints = 0;
    gate.addListener(() => repaints++);

    // A building 4000 px to the right: outside view + half a view.
    gate.attach(view, const Rect.fromLTWH(4000, 100, 200, 300));
    expect(gate.active, isFalse);
    clock.tick();
    clock.tick();
    expect(repaints, 0);

    // The camera pans to it: one repaint right away, before any tick.
    view.value = const Rect.fromLTWH(3600, 0, 1000, 500);
    expect(gate.active, isTrue);
    expect(repaints, 1);
    clock.tick();
    expect(repaints, 2);

    // Within the margin but not yet on screen still ticks (it may come into
    // view on the next frame).
    view.value = const Rect.fromLTWH(2600, 0, 1000, 500);
    expect(gate.active, isTrue);

    // No view at all (menus, tests): never gated.
    gate.attach(null, const Rect.fromLTWH(4000, 100, 200, 300));
    expect(gate.active, isTrue);
    gate.dispose();
  });

  test('the area reaches above the footprint, where the art and smoke are', () {
    const iso = Rect.fromLTWH(100, 400, 128, 64);
    final a = ambientAreaOf(iso);
    expect(a.contains(iso.topLeft), isTrue);
    expect(a.top, lessThanOrEqualTo(iso.top - iso.width * 2));
  });
}
