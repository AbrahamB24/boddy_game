import 'package:flutter/material.dart';

/// The screen change of the whole app (user 2026-12-01, mock-up T11 "Umblättern,
/// sehr dezent", deliberately SUBTLE).
///
/// The new page fades in with the faintest settle (98.5 % → 100 %); the page it
/// covers tips away a few degrees about its left edge, like a leaf being lifted,
/// and slides back when the new page is popped. Nothing travels across the
/// screen, so a quick tap through three menus never feels slow.
///
/// Used for every platform through the theme (see `buildParchmentTheme`), so a
/// plain `MaterialPageRoute` anywhere in the game gets it. Dialogs, sheets and
/// the FX overlays are not page routes and are unaffected.
class SubtleTurnTransitionsBuilder extends PageTransitionsBuilder {
  const SubtleTurnTransitionsBuilder();

  @override
  Widget buildTransitions<T>(
    PageRoute<T> route,
    BuildContext context,
    Animation<double> animation,
    Animation<double> secondaryAnimation,
    Widget child,
  ) {
    // Reduced motion: no turn, no fade — the page simply is there.
    if (MediaQuery.maybeDisableAnimationsOf(context) ?? false) return child;

    final inCurve = CurvedAnimation(parent: animation, curve: Curves.easeOut);
    final turn = CurvedAnimation(
      parent: secondaryAnimation,
      curve: Curves.easeInOut,
    );
    return AnimatedBuilder(
      animation: turn,
      child: FadeTransition(
        opacity: inCurve,
        child: ScaleTransition(
          scale: Tween<double>(begin: .985, end: 1).animate(inCurve),
          child: child,
        ),
      ),
      builder: (context, page) {
        if (turn.value == 0) return page!;
        return Transform(
          alignment: Alignment.centerLeft,
          transform: Matrix4.identity()
            ..setEntry(3, 2, .0008)
            ..rotateY(-.1 * turn.value),
          child: page,
        );
      },
    );
  }
}

/// All platforms, one feel.
const PageTransitionsTheme kSubtleTurnTransitions = PageTransitionsTheme(
  builders: {
    TargetPlatform.android: SubtleTurnTransitionsBuilder(),
    TargetPlatform.iOS: SubtleTurnTransitionsBuilder(),
    TargetPlatform.windows: SubtleTurnTransitionsBuilder(),
    TargetPlatform.macOS: SubtleTurnTransitionsBuilder(),
    TargetPlatform.linux: SubtleTurnTransitionsBuilder(),
    TargetPlatform.fuchsia: SubtleTurnTransitionsBuilder(),
  },
);
