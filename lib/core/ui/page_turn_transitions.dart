import 'package:flutter/material.dart';

/// The screen change of the whole app: NONE (user 2026-12-29: "die Animation
/// für Seite wechseln löschen"). The new page is simply there.
class InstantTransitionsBuilder extends PageTransitionsBuilder {
  const InstantTransitionsBuilder();

  @override
  Duration get transitionDuration => Duration.zero;

  @override
  Duration get reverseTransitionDuration => Duration.zero;

  @override
  Widget buildTransitions<T>(
    PageRoute<T> route,
    BuildContext context,
    Animation<double> animation,
    Animation<double> secondaryAnimation,
    Widget child,
  ) => child;
}

/// All platforms, one feel.
const PageTransitionsTheme kInstantTransitions = PageTransitionsTheme(
  builders: {
    TargetPlatform.android: InstantTransitionsBuilder(),
    TargetPlatform.iOS: InstantTransitionsBuilder(),
    TargetPlatform.windows: InstantTransitionsBuilder(),
    TargetPlatform.macOS: InstantTransitionsBuilder(),
    TargetPlatform.linux: InstantTransitionsBuilder(),
    TargetPlatform.fuchsia: InstantTransitionsBuilder(),
  },
);
