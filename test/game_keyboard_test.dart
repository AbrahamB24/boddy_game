import 'package:boddygame/core/theme/app_theme.dart';
import 'package:boddygame/core/ui/feel.dart';
import 'package:boddygame/core/ui/game_keyboard.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  setUp(() {
    Feel.debugMute();
    GameKeyboard.install();
  });
  tearDown(GameKeyboard.uninstall);

  Future<void> pump(WidgetTester tester, Widget field, Size size) async {
    tester.view.physicalSize = size;
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(
      MaterialApp(
        theme: buildParchmentTheme(),
        builder: (context, child) => Stack(
          fit: StackFit.expand,
          children: [child!, const GameKeyboardHost()],
        ),
        home: Scaffold(body: Align(alignment: Alignment.topCenter, child: field)),
      ),
    );
  }

  Future<void> key(WidgetTester tester, Finder finder) async {
    await tester.tap(finder);
    await tester.pump();
  }

  for (final size in const [Size(932, 430), Size(568, 320)]) {
    testWidgets('types, deletes and sends at $size', (tester) async {
      final text = TextEditingController();
      String? sent;
      await pump(
        tester,
        TextField(
          controller: text,
          textInputAction: TextInputAction.send,
          onSubmitted: (v) => sent = v,
        ),
        size,
      );
      expect(find.byKey(const ValueKey('kb-enter')), findsNothing);

      await tester.tap(find.byType(TextField));
      await tester.pumpAndSettle();
      expect(find.byKey(const ValueKey('kb-enter')), findsOneWidget);

      await key(tester, find.text('h'));
      await key(tester, find.byKey(const ValueKey('kb-shift')));
      await key(tester, find.text('I'));
      await key(tester, find.byKey(const ValueKey('kb-space')));
      await key(tester, find.text('ä'));
      await key(tester, find.byKey(const ValueKey('kb-backspace')));
      expect(text.text, 'hI ');

      await key(tester, find.byKey(const ValueKey('kb-enter')));
      await tester.pumpAndSettle();
      expect(sent, 'hI ');
      expect(tester.takeException(), isNull);
    });
  }

  testWidgets('number pad, hidden password, back button', (tester) async {
    final text = TextEditingController();
    await pump(
      tester,
      TextField(
        controller: text,
        obscureText: true,
        keyboardType: TextInputType.number,
      ),
      const Size(932, 430),
    );
    await tester.tap(find.byType(TextField));
    await tester.pumpAndSettle();
    expect(find.text('q'), findsNothing);
    await key(tester, find.text('4'));
    await key(tester, find.text('2'));
    expect(text.text, '42');
    expect(
      find.descendant(
        of: find.byKey(const ValueKey('kb-preview')),
        matching: find.textContaining('••', findRichText: true),
      ),
      findsOneWidget,
    );

    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('kb-preview')), findsNothing);
  });
}
