import 'dart:math' as math;

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';

/// What the settlement map's camera shows, handed down to the ambient
/// painters on it (smoke, lamplight, swaying parts, night lights) so the ones
/// far off screen can sit out the [AmbientClock] ticks.
///
/// Performance round 2026-12-02: every finished building on the map repainted
/// two to three layers eleven times a second — a village of 120 buildings,
/// ~3 000 picture recordings a second, whether the camera showed them or not.
/// Only the map provides this; anywhere without it (menus, the visit map,
/// tests) every painter ticks as before.
class AmbientView extends InheritedWidget {
  /// The camera's rect on the map canvas — the coordinate space the building
  /// tiles are positioned in.
  final ValueListenable<Rect> visible;

  const AmbientView({super.key, required this.visible, required super.child});

  /// The nearest map view, or null. No dependency is registered: the rect is
  /// listened to directly, and the listenable itself never changes.
  static ValueListenable<Rect>? of(BuildContext context) =>
      context.getInheritedWidgetOfExactType<AmbientView>()?.visible;

  @override
  bool updateShouldNotify(AmbientView oldWidget) =>
      !identical(oldWidget.visible, visible);
}

/// A painter's `repaint` listenable that forwards [clock] ticks only while
/// [area] (in map-canvas pixels) lies within the camera's view plus half a
/// view on every side.
///
/// The moment the view moves so that [area] comes within that margin, it
/// notifies at once — inside the same frame, before that frame paints — so a
/// building is always repainted with the current time before it can come on
/// screen. What the camera shows is therefore exactly what it showed before;
/// only the off-screen repaints are gone.
class AmbientGate extends ChangeNotifier {
  final Listenable clock;
  ValueListenable<Rect>? _view;
  Rect? _area;
  bool _active = true;

  /// An extra condition for a tick to pass, asked on every tick (null: none).
  /// For a painter that draws nothing most of the time — the night lights by
  /// day — so its empty picture is not re-recorded eleven times a second. It
  /// must return true once more on the tick after it stops drawing, so that
  /// last picture is cleared.
  final bool Function()? when;

  AmbientGate(this.clock, {this.when}) {
    clock.addListener(_onClock);
  }

  @visibleForTesting
  bool get active => _active;

  /// Points the gate at [view] (null: no gating) for a painter covering
  /// [area] (null: unknown, never gated).
  void attach(ValueListenable<Rect>? view, Rect? area) {
    if (!identical(view, _view)) {
      _view?.removeListener(_onView);
      _view = view?..addListener(_onView);
    }
    _area = area;
    _onView();
  }

  bool _compute() {
    final view = _view?.value;
    final area = _area;
    if (view == null || area == null) return true;
    final m = math.max(view.width, view.height) * 0.5;
    return area.overlaps(view.inflate(m));
  }

  void _onClock() {
    if (_active && (when?.call() ?? true)) notifyListeners();
  }

  void _onView() {
    final was = _active;
    _active = _compute();
    if (_active && !was) notifyListeners();
  }

  @override
  void dispose() {
    clock.removeListener(_onClock);
    _view?.removeListener(_onView);
    super.dispose();
  }
}

/// The rect on the map canvas a building's art, smoke and lights can reach,
/// for a tile whose footprint box is [iso]: generous on purpose — the art
/// rises far above its footprint (a castle about its own width), smoke rises
/// another ~half width over the roof, and over-estimating only means a few
/// more repaints, never a missing one.
Rect ambientAreaOf(Rect iso) => Rect.fromLTRB(
  iso.left - iso.width * 0.5,
  iso.top - iso.width * 2.5,
  iso.right + iso.width * 0.5,
  iso.bottom + iso.width * 0.25,
);
