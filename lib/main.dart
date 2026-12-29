import 'package:flutter/material.dart';
import 'core/theme/voxel_kit.dart';
import 'package:flutter/services.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

import 'core/analytics/game_analytics.dart';
import 'core/diagnostics/crash_reporting.dart';
import 'core/ui/ambience_director.dart';
import 'core/ui/audio_route_observer.dart';
import 'core/ui/feel.dart';
import 'core/ui/game_keyboard.dart';
import 'core/ui/music_director.dart';
import 'core/supabase/supabase_client.dart';
import 'core/theme/app_theme.dart';
import 'core/ui/phone_frame.dart';
import 'core/ui/app_navigator.dart';
import 'features/auth/auth_screens.dart';
import 'features/creatures/services/breeding_controller.dart';
import 'features/creatures/services/creatures_controller.dart';
import 'features/creatures/services/expedition_controller.dart';
import 'features/settlement/data/iso_grid.dart' show kMapViewPref, setIsoView;
import 'features/settlement/settlement_screen.dart';
import 'features/social/services/alert_prefs.dart';
import 'features/social/services/message_notifier.dart';
import 'features/social/services/pvp_notifier.dart';
import 'features/social/widgets/pvp_banner.dart';

/// Bøddy — settlement & creature game.
///
/// Split out of the BoddyQuest fitness app: this is the strategy game
/// (settlement, buildings, research, eras, creatures, breeding, dungeons) on its
/// own. It talks to the SAME Supabase project as the fitness app, so an account
/// created there signs in here — and, since account creation used to only
/// exist over there, _LoginScreen now also registers one directly.
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  // Building art ships at up to 960px wide (tool/pack_art.py, 2026-09-06) —
  // ~92 MB of decoded RGBA for the current set, which leaves almost no
  // headroom under Flutter's 100 MB default before other art (roads,
  // creatures, UI chrome) evicts a building mid-frame. 200 MB matches the
  // decode cost with room to spare rather than fighting eviction thrash.
  PaintingBinding.instance.imageCache.maximumSizeBytes = 200 << 20;
  // Default is 1000 entries; the voxel scenery, animals and icons are many
  // small sprites that would evict each other long before the byte cap.
  PaintingBinding.instance.imageCache.maximumSize = 3000;
  // LANDSCAPE, APP-WIDE (2026-09-18 redesign) — one lock here rather than
  // per-screen: every screen's chrome (the phone frame, headers, sheets, the
  // settlement's own bottom carousel) is now built for a wide-short
  // viewport. This used to be SettlementScreen's own OrientationLock
  // override (portraitUp/portraitDown); that mixin is gone along with it —
  // nothing else in the app ever locked orientation, so one global call
  // covers every screen with nothing left to override it.
  await SystemChrome.setPreferredOrientations([
    DeviceOrientation.landscapeLeft,
    DeviceOrientation.landscapeRight,
  ]);
  // The system bars are hidden for the whole game from the first frame. The
  // settlement screen used to switch them off only when it appeared — the very
  // moment the map loads — and hiding the navigation bar resizes the window, so
  // the surface changed size mid-load (a half-drawn map on some phones).
  await SystemChrome.setEnabledSystemUIMode(SystemUiMode.immersiveSticky);
  // IN PARALLEL, because none of the three needs another's result
  // (2026-09-21). They ran one after the other, and two of them are
  // SharedPreferences reads that each pay their own platform-channel round
  // trip while Supabase's own disk read sits waiting its turn — serial cost
  // on the one stretch of the launch where nothing is on screen yet.
  //
  // The sound/vibration switches are in here so they are settled before the
  // first frame: a player who muted the game last time must not get one cue
  // back on launch.
  await Future.wait([
    Feel.load(),
    AlertPrefs.load(),
    Supabase.initialize(url: supabaseUrl, publishableKey: supabaseAnonKey),
    // Off in the browser, in debug builds and without a Firebase project — see
    // CrashReporting. Never throws.
    CrashReporting.init(),
    // The map's turn, read BEFORE the first frame: the settlement map sets its
    // starting camera once, and a view that arrived a moment later left it
    // looking at the wrong corner (user 2026-12-24: map rotation).
    SharedPreferences.getInstance().then(
      (p) => setIsoView(p.getInt(kMapViewPref) ?? 0),
      onError: (Object _) {},
    ),
  ]);
  // Music pauses when the app goes to the background and resumes on return.
  MusicDirector.attachLifecycle();
  AmbienceDirector.attachLifecycle();
  GameAnalytics.log('app_open');
  // The game's own keyboard instead of the system one (phones).
  if (GameKeyboard.wanted) GameKeyboard.install();
  runApp(const BoddyGameApp());
}

/// The default behaviour minus the (desktop/web) scrollbar.
class _NoScrollbarBehavior extends MaterialScrollBehavior {
  const _NoScrollbarBehavior();

  @override
  Widget buildScrollbar(
    BuildContext context,
    Widget child,
    ScrollableDetails details,
  ) => child;
}

class BoddyGameApp extends StatelessWidget {
  const BoddyGameApp({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
    navigatorKey: appNavigatorKey,
    navigatorObservers: [AudioRouteObserver()],
    title: 'Kingdom of the Wild',
    debugShowCheckedModeBanner: false,
    // No scrollbars anywhere (user 2026-12-05).
    scrollBehavior: const _NoScrollbarBehavior(),
    // ONE theme for the whole app (user 2026-07-27) — see app_theme.dart
    // for why a theme rather than a sweep of call sites.
    theme: buildParchmentTheme(),
    // Wraps the Navigator, so pushed routes, dialogs and sheets are all inside
    // the phone viewport rather than around it.
    // The PvP banner hangs above the navigator, so a lobby invitation shows on
    // whatever screen the player is on.
    builder: (context, child) => MediaQuery(
      // The pixel face is small for its size; one app-wide step up keeps every
      // line as readable as the old face was (user 2026-11-03: voxel UI).
      data: MediaQuery.of(context).copyWith(textScaler: const VoxelTextScaler()),
      // A browser keeps audio locked until the first touch: this hands the
      // music its cue (a no-op once it is playing).
      child: Listener(
        behavior: HitTestBehavior.translucent,
        onPointerDown: (_) => Feel.unlockAudio(),
        // Touch browsers (iOS Safari, Chrome on Android) count the RELEASE of a
        // tap as the user gesture that unlocks audio, not the press.
        onPointerUp: (_) => Feel.unlockAudio(),
        child: PhoneFrame(
          child: Stack(
            fit: StackFit.expand,
            children: [
              child!,
              const PvpBannerHost(),
              const GameKeyboardHost(),
            ],
          ),
        ),
      ),
    ),
    home: const _AuthGate(),
  );
}

/// Everything in the game is keyed by user id, so it waits for a Supabase
/// session before handing over to the settlement.
///
/// Also the one place that sees the password-recovery link's own auth event
/// (2026-09-15's "Passwort vergessen" — see [_LoginScreen]'s "Forgot
/// password?" button): clicking that emailed link signs the browser into a
/// short-lived RECOVERY session, which `onAuthStateChange` flags with
/// [AuthChangeEvent.passwordRecovery]. A recovery session is still a
/// non-null [Session], so without this the gate would just drop the player
/// straight into the settlement with their OLD password still active — the
/// one thing "forgot password" has to prevent. Once seen, `_recovering`
/// stays true (even across subsequent events) until [_ResetPasswordScreen]
/// reports success.
class _AuthGate extends StatefulWidget {
  const _AuthGate();

  @override
  State<_AuthGate> createState() => _AuthGateState();
}

class _AuthGateState extends State<_AuthGate> {
  bool _recovering = false;

  /// The last account this gate saw signed in — null before the first
  /// sign-in, or after a sign-out. Used only to spot a SWITCH to a different
  /// account (sign out, then sign back in as someone else) without a full
  /// app restart: `CreaturesController`/`BreedingController`/
  /// `ExpeditionController` are singletons that fetch once per app run (see
  /// their own `_loadedOnce` guard), so without resetting them here they keep
  /// serving the PREVIOUS account's data under the new one's session — user
  /// report 2026-09-30, "bei meinem anderen Account wurden die Monster
  /// zurückgesetzt" (the other account's monsters looked wiped; they were
  /// never touched, the collection screen was just still showing the first
  /// account's post-reset list).
  String? _lastUserId;

  /// Whether this session has already been greeted (one soft chord per sign-in).
  bool _welcomed = false;

  @override
  Widget build(BuildContext context) => StreamBuilder<AuthState>(
    stream: supabase.auth.onAuthStateChange,
    builder: (context, snapshot) {
      if (snapshot.data?.event == AuthChangeEvent.passwordRecovery) {
        _recovering = true;
      }
      final session = supabase.auth.currentSession;
      final uid = session?.user.id;
      final switchedAccount =
          uid != null && _lastUserId != null && uid != _lastUserId;
      // Only overwritten on a real sign-in, never cleared back to null on
      // sign-out — the normal switch-profile flow is sign out (session goes
      // null momentarily) THEN sign back in as someone else, and clearing
      // this on the null step would erase the very memory this exists to
      // keep, making `switchedAccount` above never fire (bug found live,
      // 2026-09-30: the reset added for this never actually ran).
      if (uid != null) _lastUserId = uid;
      // PvP is watched for as long as somebody is signed in — challenges and
      // lobby arrivals are announced wherever the player happens to be.
      WidgetsBinding.instance.addPostFrameCallback((_) {
        // Same deferral as the calls below: the controllers' notifyListeners
        // must not fire while the outgoing (previous account's) screen is
        // still mid-build.
        if (switchedAccount) {
          CreaturesController().resetForAccountSwitch();
          BreedingController().resetForAccountSwitch();
          ExpeditionController().resetForAccountSwitch();
        }
        // Crash reports carry the account id (never a name or address).
        CrashReporting.setUser(session?.user.id);
        // Music for everything but a fight: three pieces taking turns, signed in or not.
        Feel.startCalmMusic();
        if (session != null && !_welcomed) {
          _welcomed = true;
          // No sound on sign-in (user 2026-12-01).
        } else if (session == null) {
          _welcomed = false;
        }
        if (session == null) {
          PvpNotifier.instance.stop();
          MessageNotifier.instance.stop();
        } else {
          PvpNotifier.instance.start();
          MessageNotifier.instance.start();
        }
      });
      if (session == null) return const LoginScreen();
      if (_recovering) {
        return ResetPasswordScreen(
          onDone: () => setState(() => _recovering = false),
        );
      }
      return const SettlementScreen();
    },
  );
}
