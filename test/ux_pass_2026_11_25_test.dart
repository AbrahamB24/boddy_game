import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:supabase_flutter/supabase_flutter.dart' show AuthException;

import 'package:boddygame/core/theme/kit_buttons.dart';
import 'package:boddygame/core/theme/kit_inputs.dart';
import 'package:boddygame/core/theme/ui_kit.dart';
import 'package:boddygame/features/auth/auth_screens.dart';

// UX pass 2026-11-25: readable auth errors, the shared big tab, dark ink on
// gold.

void main() {
  group('authMessage', () {
    test('rate limit says to wait', () {
      expect(
        authMessage(const AuthException('email rate limit exceeded')),
        'Too many attempts. Please wait a few minutes and try again.',
      );
    });
    test('wrong credentials', () {
      expect(
        authMessage(const AuthException('Invalid login credentials')),
        'Wrong email or password.',
      );
    });
    test('unknown messages are capitalised and end with a full stop', () {
      expect(
        authMessage(const AuthException('something odd happened')),
        'Something odd happened.',
      );
    });
  });

  Widget host(Widget child) => MaterialApp(
    home: Scaffold(body: Center(child: SizedBox(width: 300, child: child))),
  );

  testWidgets('KitSegment: dark ink when selected, light when not', (t) async {
    var taps = 0;
    await t.pumpWidget(
      host(
        Row(
          children: [
            Expanded(
              child: KitSegment(
                title: 'Work',
                sub: '2/3 staffed',
                selected: true,
                onTap: () => taps++,
              ),
            ),
            Expanded(
              child: KitSegment(
                title: 'Housing',
                sub: '8/8 · full',
                subWarn: true,
                selected: false,
                onTap: () => taps++,
              ),
            ),
          ],
        ),
      ),
    );
    Color colorOf(String s) => t.widget<Text>(find.text(s)).style!.color!;
    expect(colorOf('Work'), selectedTabInk);
    expect(colorOf('Housing'), UiPalette.text);
    expect(colorOf('8/8 · full'), UiPalette.warn);
    await t.tap(find.text('Housing'));
    await t.pumpAndSettle();
    expect(taps, 1);
  });

  testWidgets('KitTabs expand shares the width and is a 36-px target', (
    t,
  ) async {
    await t.pumpWidget(
      host(
        KitTabs<int>(
          expand: true,
          items: const [(0, 'Sign in'), (1, 'Register')],
          value: 0,
          onChanged: (_) {},
        ),
      ),
    );
    final a = t.getRect(find.text('Sign in'));
    final b = t.getRect(find.text('Register'));
    expect(b.left, greaterThan(150), reason: 'second half starts mid-way');
    expect(a.center.dy, closeTo(b.center.dy, 0.5));
    final tab = t.getSize(
      find.ancestor(of: find.text('Sign in'), matching: find.byType(Container)).first,
    );
    expect(tab.height, greaterThanOrEqualTo(36));
  });

  testWidgets('CountBadge caps at 99+ and uses dark ink', (t) async {
    await t.pumpWidget(host(const CountBadge(120)));
    final text = t.widget<Text>(find.text('99+'));
    expect(text.style!.color, UiPalette.ink);
  });
}
