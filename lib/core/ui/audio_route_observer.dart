import 'package:flutter/widgets.dart';

import 'ambience_director.dart';
import 'feel.dart';

/// Sounds that belong to navigation, in one place instead of a call in every
/// `showDialog` / `showModalBottomSheet` / `Navigator.push` (there are dozens, and a
/// new one would be silent until somebody remembered):
///
///  * a dialog or sheet opens / closes: a soft whoosh and its reverse;
///  * a full screen is pushed: a very soft air movement, and the map's wind and
///    birds step back (see [AmbienceDirector]).
///
/// These cues count as "richer than a click", so the central button click stands
/// down and one tap is never two sounds.
class AudioRouteObserver extends NavigatorObserver {
  @override
  void didPush(Route<dynamic> route, Route<dynamic>? previousRoute) {
    if (previousRoute == null) return;
    if (route is PopupRoute) {
      Feel.sfx(Sfx.uiOpen);
    } else if (route is PageRoute) {
      AmbienceDirector.cover(1);
      Feel.sfx(Sfx.page, volume: 0.7);
    }
  }

  @override
  void didPop(Route<dynamic> route, Route<dynamic>? previousRoute) {
    if (route is PopupRoute) {
      Feel.sfx(Sfx.uiClose);
    } else if (route is PageRoute && previousRoute != null) {
      AmbienceDirector.cover(-1);
    }
  }

  @override
  void didRemove(Route<dynamic> route, Route<dynamic>? previousRoute) {
    if (route is PageRoute && previousRoute != null) AmbienceDirector.cover(-1);
  }
}
