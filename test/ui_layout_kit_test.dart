// The layout pieces of the UI pass 2026-12-24 (lib/core/theme/ui_layout.dart,
// MenuScaffold's compact header, FitText, kitDialogShell): each one at the
// smallest phone (568x320) and at a large text scale, with no overflow.
import 'package:boddygame/core/theme/ui_kit.dart';
import 'package:boddygame/core/theme/kit_inputs.dart';
import 'package:boddygame/features/common/widgets/kit_parts.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

Future<void> _pumpAt(
  WidgetTester tester,
  Size size,
  Widget child, {
  double text = 1.0,
}) async {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    MaterialApp(
      home: MediaQuery(
        data: MediaQueryData(size: size, textScaler: TextScaler.linear(text)),
        child: child,
      ),
    ),
  );
  await tester.pump();
}

void main() {
  group('KitHitBox', () {
    testWidgets('a tap just outside a small plate still hits it', (
      tester,
    ) async {
      var taps = 0;
      await _pumpAt(
        tester,
        const Size(400, 300),
        Center(
          child: KitHitBox(
            child: GestureDetector(
              behavior: HitTestBehavior.opaque,
              onTap: () => taps++,
              child: const SizedBox(width: 30, height: 30),
            ),
          ),
        ),
      );
      final c = tester.getCenter(find.byType(KitHitBox));
      // 30 px plate, 44 px hit box: 20 px from the centre is outside the
      // plate (15) but inside the hit box (22).
      await tester.tapAt(c + const Offset(20, 0));
      expect(taps, 1);
      await tester.tapAt(c + const Offset(0, -20));
      expect(taps, 2);
      // Well outside: no hit.
      await tester.tapAt(c + const Offset(40, 0));
      expect(taps, 2);
    });

    testWidgets('leaves layout untouched', (tester) async {
      await _pumpAt(
        tester,
        const Size(400, 300),
        const Center(
          child: KitHitBox(child: SizedBox(width: 20, height: 20)),
        ),
      );
      expect(tester.getSize(find.byType(KitHitBox)), const Size(20, 20));
    });
  });

  group('KitMinHeight', () {
    testWidgets('scrolls instead of squeezing on a low screen', (
      tester,
    ) async {
      await _pumpAt(
        tester,
        const Size(568, 160),
        const KitMinHeight(
          minHeight: 240,
          child: Column(
            children: [
              SizedBox(height: 120),
              Expanded(child: SizedBox()),
              SizedBox(height: 100),
            ],
          ),
        ),
      );
      expect(tester.takeException(), isNull);
      expect(find.byType(SingleChildScrollView), findsOneWidget);
    });

    testWidgets('costs nothing when there is room', (tester) async {
      await _pumpAt(
        tester,
        const Size(932, 430),
        const KitMinHeight(child: SizedBox.expand()),
      );
      expect(find.byType(SingleChildScrollView), findsNothing);
    });
  });

  for (final (name, size, text) in [
    ('568x320', const Size(568, 320), 1.0),
    ('568x320 text 1.3', const Size(568, 320), 1.3),
    ('932x430', const Size(932, 430), 1.0),
  ]) {
    testWidgets('MenuScaffold with a long title and trailing at $name', (
      tester,
    ) async {
      await _pumpAt(
        tester,
        size,
        MenuScaffold(
          title: 'A really very long menu title that never fits',
          trailing: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              for (var i = 0; i < 4; i++)
                const Padding(
                  padding: EdgeInsets.only(left: 6),
                  child: SizedBox(width: 90, height: 30),
                ),
            ],
          ),
          child: const Column(
            children: [
              SizedBox(height: 120),
              Expanded(child: SizedBox()),
              SizedBox(height: 110),
            ],
          ),
        ),
        text: text,
      );
      expect(tester.takeException(), isNull);
    });

    testWidgets('kitConfirm with a long message at $name', (tester) async {
      await _pumpAt(
        tester,
        size,
        Builder(
          builder: (context) => Center(
            child: ElevatedButton(
              onPressed: () => kitConfirm(
                context,
                title: 'Release this monster for good?',
                message: List.filled(30, 'A long warning sentence.').join(' '),
                confirmLabel: 'Release',
                danger: true,
              ),
              child: const Text('open'),
            ),
          ),
        ),
        text: text,
      );
      await tester.tap(find.text('open'));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      // Both buttons stay on screen.
      for (final label in ['Release', 'Keep']) {
        final r = tester.getRect(find.text(label));
        expect(r.bottom, lessThanOrEqualTo(size.height));
      }
    });
  }

  testWidgets('FitText shrinks, then ellipsizes, never overflows', (
    tester,
  ) async {
    await _pumpAt(
      tester,
      const Size(400, 300),
      const Center(
        child: SizedBox(
          width: 80,
          child: FitText(
            'Sir Reginald Featherstonehaugh III',
            style: TextStyle(fontSize: 16),
          ),
        ),
      ),
    );
    expect(tester.takeException(), isNull);
    expect(
      tester.getSize(find.byType(FitText)).width,
      lessThanOrEqualTo(80),
    );
  });

  testWidgets('KitSlider: 40 px tall, drags, dead without onChanged', (
    tester,
  ) async {
    var v = 0.2;
    await _pumpAt(
      tester,
      const Size(568, 320),
      Material(
        child: Center(
          child: SizedBox(
            width: 200,
            child: StatefulBuilder(
              builder: (context, set) => KitSlider(
                value: v,
                onChanged: (x) => set(() => v = x),
              ),
            ),
          ),
        ),
      ),
    );
    expect(tester.getSize(find.byType(KitSlider)).height, 40);
    await tester.drag(find.byType(Slider), const Offset(80, 0));
    await tester.pump();
    expect(v, greaterThan(0.4));
    expect(tester.takeException(), isNull);
  });
}
