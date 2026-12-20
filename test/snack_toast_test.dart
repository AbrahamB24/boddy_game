import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/core/ui/feel.dart';
import 'package:boddygame/core/ui/snack.dart';

// Messages are back (user 2026-11-02: "Meldungen dürfen wieder kommen") —
// context.snack was a no-op from 2026-08-29 until then.
void main() {
  setUp(Feel.debugMute);

  testWidgets('a message shows, and a new one replaces it', (t) async {
    late BuildContext ctx;
    await t.pumpWidget(
      MaterialApp(
        home: Builder(
          builder: (c) {
            ctx = c;
            return const SizedBox();
          },
        ),
      ),
    );
    ctx.snack('Not enough gold');
    await t.pump(const Duration(milliseconds: 300));
    expect(find.text('Not enough gold'), findsOneWidget);

    ctx.snack('Settlement full', error: true);
    await t.pump(const Duration(milliseconds: 300));
    expect(find.text('Not enough gold'), findsNothing);
    expect(find.text('Settlement full'), findsOneWidget);
    expect(t.takeException(), isNull);
  });

  testWidgets('it shows above an open dialog', (t) async {
    late BuildContext ctx;
    await t.pumpWidget(
      MaterialApp(
        home: Builder(
          builder: (c) {
            ctx = c;
            return const SizedBox();
          },
        ),
      ),
    );
    showDialog<void>(
      context: ctx,
      builder: (d) => AlertDialog(
        content: Builder(
          builder: (inner) => TextButton(
            onPressed: () => inner.snack('From the dialog'),
            child: const Text('go'),
          ),
        ),
      ),
    );
    await t.pumpAndSettle();
    await t.tap(find.text('go'));
    await t.pump(const Duration(milliseconds: 300));
    expect(find.text('From the dialog'), findsOneWidget);
  });

  // ── Motion (sound-pass 2026-12-10): it rises in, an error one shakes its
  //    head "no" (and is answered with the refusal cue). Under flutter_test the
  //    toast stays up (no pending timer).

  Future<BuildContext> host(WidgetTester tester) async {
    late BuildContext ctx;
    await tester.pumpWidget(
      MaterialApp(
        home: Builder(
          builder: (c) {
            ctx = c;
            return const SizedBox.expand();
          },
        ),
      ),
    );
    return ctx;
  }

  testWidgets('an error toast shakes sideways and settles in place', (tester) async {
    final ctx = await host(tester);
    ctx.snack('Not enough wood.', error: true);
    await tester.pump();
    final finder = find.text('Not enough wood.');
    expect(finder, findsOneWidget);
    final xs = <double>[];
    for (var i = 0; i < 8; i++) {
      await tester.pump(const Duration(milliseconds: 45));
      xs.add(tester.getCenter(finder).dx);
    }
    await tester.pump(const Duration(milliseconds: 200));
    final rest = tester.getCenter(finder).dx;
    expect(xs.any((x) => (x - rest).abs() > 0.5), isTrue);
    expect(xs.last, closeTo(rest, 3));
  });

  testWidgets('a plain toast does not shake', (tester) async {
    final ctx = await host(tester);
    ctx.snack('Saved.');
    await tester.pump();
    final x0 = tester.getCenter(find.text('Saved.')).dx;
    await tester.pump(const Duration(milliseconds: 90));
    expect(tester.getCenter(find.text('Saved.')).dx, closeTo(x0, 0.01));
    await tester.pump(const Duration(milliseconds: 400));
  });
}
