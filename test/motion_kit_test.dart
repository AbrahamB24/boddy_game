import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:boddygame/core/ui/motion.dart';

void main() {
  hopTests();
  testWidgets('FxAppear ends fully visible', (t) async {
    await t.pumpWidget(
      const MaterialApp(home: FxAppear(index: 3, child: Text('hi'))),
    );
    await t.pump();
    await t.pump(const Duration(milliseconds: 500));
    final o = t.widget<Opacity>(find.ancestor(of: find.text('hi'), matching: find.byType(Opacity)).first);
    expect(o.opacity, 1);
  });

  testWidgets('FxCounter follows drift at once, rolls on a jump', (t) async {
    Widget app(double v) => MaterialApp(
      home: FxCounter(
        value: v,
        jump: 5,
        builder: (_, shown) => Text(shown.round().toString()),
      ),
    );
    await t.pumpWidget(app(100));
    await t.pumpWidget(app(102));
    expect(find.text('102'), findsOneWidget); // drift: no animation
    await t.pumpWidget(app(200));
    await t.pump(const Duration(milliseconds: 100));
    final mid = int.parse(
      (t.widget(find.byType(Text)) as Text).data!,
    );
    expect(mid > 102 && mid < 200, isTrue); // rolling
    await t.pump(const Duration(seconds: 1));
    expect(find.text('200'), findsOneWidget);
  });

  testWidgets('ResourceFlow flies to a target and cleans up', (t) async {
    await t.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: Column(
            children: [
              const FxTarget(id: 'gold', child: SizedBox(width: 40, height: 40)),
              Builder(
                builder: (c) => TextButton(
                  onPressed: () => ResourceFlow.fly(c, {'gold': 5}),
                  child: const Text('go'),
                ),
              ),
            ],
          ),
        ),
      ),
    );
    ResourceFlow.lastTap = const Offset(100, 300);
    await t.tap(find.text('go'));
    await t.pump(const Duration(milliseconds: 200));
    await t.pump(const Duration(seconds: 2));
    expect(t.takeException(), isNull);
  });
}

void hopTests() {
  testWidgets('FxHop hops on touch and lets the tap through', (t) async {
    var taps = 0;
    await t.pumpWidget(
      MaterialApp(
        home: Center(
          child: FxHop(
            child: GestureDetector(
              behavior: HitTestBehavior.opaque,
              onTap: () => taps++,
              child: const SizedBox(key: Key('tgt'), width: 80, height: 80),
            ),
          ),
        ),
      ),
    );
    await t.tap(find.byKey(const Key('tgt')));
    await t.pump(const Duration(milliseconds: 150));
    expect(taps, 1);
    await t.pump(const Duration(seconds: 1));
    expect(t.takeException(), isNull);
  });

  testWidgets('FxPop settles at full size', (t) async {
    await t.pumpWidget(const MaterialApp(home: FxPop(child: Text('✓'))));
    await t.pump(const Duration(seconds: 1));
    expect(find.text('✓'), findsOneWidget);
  });
}
