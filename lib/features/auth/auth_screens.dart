import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/material.dart' hide Text;
import 'package:supabase_flutter/supabase_flutter.dart';

import '../../core/supabase/supabase_client.dart';
import '../../core/theme/ui_kit.dart';
import '../../core/theme/kit_inputs.dart' show KitTabs, KitSpinner;
import '../../core/theme/fachwerk.dart';
import '../../core/ui/feel.dart';
import '../../core/ui/pressable.dart';
import '../settlement/widgets/building_icon.dart';
import '../../core/theme/strategy_theme.dart' show voxelButtonDecoration;
import '../../core/theme/voxel_kit.dart' show Voxel, VoxelShape;
import '../../core/ui/game_text.dart';
import '../../core/theme/voxel_icons.dart' show PixelIcon;

// ── The front door ──────────────────────────────────────────
// "Variante 1, Karte rechts, im Holz" (user 2026-09-20): the game's name as a
// wood plate on the left, with the sentence the welcome card uses and the castle
// under it; on the right a cream card with the Sign in / Register switch, the
// fields and the one gold button. Landscape first (a portrait column of title +
// tabs + fields + button does not fit a 430px-tall screen once the keyboard is
// up), and the card scrolls, so a field is never hidden behind the keyboard.

/// The sentence the guided intro's welcome card opens with.
const String kGameTagline =
    'Grow a settlement, raise monsters, and send them out to fight, gather and '
    'explore.';

/// The front door's frame: [heading] on a wood plate with [tagline] under it, and
/// [child] on a cream card beside it. Always side by side — the game is
/// landscape-only, and stacking them below 720 px (the old rule) put the whole
/// form below the fold of a 568x320 phone (UI pass 2026-12-24). A small screen
/// shrinks the brand instead.
class AuthShell extends StatelessWidget {
  final String heading;
  final String tagline;
  final Widget child;

  const AuthShell({
    super.key,
    required this.heading,
    required this.child,
    this.tagline = kGameTagline,
  });

  @override
  Widget build(BuildContext context) {
    final low = context.uiLowHeight;
    final screenH = MediaQuery.sizeOf(context).height;
    return Scaffold(
      backgroundColor: UiPalette.groundBottom,
      body: VoxelGround(
        child: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              padding: EdgeInsets.all(low ? UiSpace.l : 20),
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 900),
                child: LayoutBuilder(
                  builder: (context, box) {
                    final wide = box.maxWidth >= 720;
                    final card = SizedBox(
                      width: wide ? 394 : (box.maxWidth * 0.56).clamp(280.0, 394.0),
                      child: uiCard(
                        padding: low
                            ? const EdgeInsets.fromLTRB(16, 12, 16, 14)
                            : const EdgeInsets.fromLTRB(22, 20, 22, 22),
                        framed: true,
                        roof: true,
                        child: child,
                      ),
                    );
                    final brand = _Brand(
                      heading: heading,
                      tagline: tagline,
                      compact: !wide || low,
                      // The castle takes what the height leaves — in three
                      // fixed steps, so the decode cache sees at most three
                      // sizes of it (docs/performance.md).
                      castle: screenH >= 400 ? 250 : (screenH >= 350 ? 160 : 120),
                    );
                    return Row(
                      crossAxisAlignment: CrossAxisAlignment.center,
                      children: [
                        Expanded(child: brand),
                        SizedBox(width: wide ? 40 : UiSpace.xl),
                        card,
                      ],
                    );
                  },
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// The name on a wood plate (a gold hairline under it), the tagline, the castle.
class _Brand extends StatelessWidget {
  final String heading;
  final String tagline;

  /// A small phone: a smaller name plate and tagline.
  final bool compact;
  final double castle;
  const _Brand({
    required this.heading,
    required this.tagline,
    this.compact = false,
    this.castle = 250,
  });

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(horizontal: 8),
    child: Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.center,
      children: [
        // Fachwerk (2026-11-02): the name hangs as a timber SIGN under a
        // course of roof tiles, the way the buildings wear them. Scales down
        // as one piece when the name is wider than the brand column
        // ("Kingdom of the Wild" on a 568 px phone, UI pass 2026-12-24).
        FittedBox(
          fit: BoxFit.scaleDown,
          child: IntrinsicWidth(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              // The name on the main menu's plate (stepped corners, outline,
              // lit rim, hard shadow), like every button and panel.
              DecoratedBox(
                decoration: voxelButtonDecoration(notch: 3, depth: 3),
                child: Padding(
                  padding: compact
                      ? const EdgeInsets.fromLTRB(16, 6, 16, 8)
                      : const EdgeInsets.fromLTRB(30, 10, 30, 12),
                  child: Text(
                    heading,
                    maxLines: 1,
                    softWrap: false,
                    style: TextStyle(
                      fontSize: compact ? 30 : 44,
                      height: 1.05,
                      fontWeight: FontWeight.w400,
                      letterSpacing: 0.4,
                      color: Fachwerk.windowGlow,
                      shadows: const [
                        Shadow(color: Color(0x99000000), offset: Offset(0, 2)),
                      ],
                    ),
                  ),
                ),
              ),
            ],
          ),
          ),
        ),
        // One centred axis: name, castle, tagline.
        const SizedBox(height: 6),
        BuildingIcon(defId: 'castle', emoji: '🏠', size: castle),
        const SizedBox(height: 4),
        ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 360),
          child: Text(
            tagline,
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: compact ? 13 : 15,
              height: compact ? 1.3 : 1.5,
              color: UiPalette.text.withValues(alpha: 0.78),
            ),
          ),
        ),
      ],
    ),
  );
}

/// A cream input: its caption in small capitals above, an inset well with a gold
/// ring while it has the focus. The theme's own InputDecoration is bypassed
/// ([InputDecoration.collapsed]) — the well is drawn here.
class _CreamField extends StatefulWidget {
  final TextEditingController controller;
  final String label;
  final bool obscure;
  final TextInputAction action;
  final TextInputType? keyboardType;
  final bool autofocus;
  final VoidCallback? onDone;

  const _CreamField({
    required this.controller,
    required this.label,
    this.obscure = false,
    this.action = TextInputAction.next,
    this.keyboardType,
    this.autofocus = false,
    this.onDone,
  });

  @override
  State<_CreamField> createState() => _CreamFieldState();
}

class _CreamFieldState extends State<_CreamField> {
  final _focus = FocusNode();
  bool _revealed = false;

  @override
  void initState() {
    super.initState();
    _focus.addListener(() => setState(() {}));
  }

  @override
  void dispose() {
    _focus.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    mainAxisSize: MainAxisSize.min,
    children: [
      Text(
        widget.label.toUpperCase(),
        style: const TextStyle(
          fontSize: 11,
          fontWeight: FontWeight.w400,
          letterSpacing: 1.1,
          color: UiPalette.accent,
        ),
      ),
      const SizedBox(height: 4),
      Container(
        height: 40,
        padding: const EdgeInsets.symmetric(horizontal: 12),
        alignment: Alignment.centerLeft,
        // The kit's plate, dug in: a dark well with the same stepped corners
        // and outline as the buttons; the outline turns gold while focused.
        decoration: ShapeDecoration(
          color: const Color(0xFF3B2118),
          shape: VoxelShape(
            notch: 2,
            bevel: false,
            shade: false,
            lines: _focus.hasFocus ? 1.5 : 1,
            edge: _focus.hasFocus ? UiPalette.gold : Voxel.outline,
          ),
        ),
        child: Row(
          children: [
            Expanded(child: _buildField(context)),
            if (widget.obscure)
              // The pixel eye (a Material Icon drew as an empty box where
              // its font was missing) with a 44 px hit area (UI pass
              // 2026-12-24); crossed out while the password shows.
              KitHitBox(
                child: GestureDetector(
                  behavior: HitTestBehavior.opaque,
                  onTap: () => setState(() => _revealed = !_revealed),
                  child: Padding(
                    padding: const EdgeInsets.fromLTRB(10, 6, 2, 6),
                    child: PixelIcon(
                      _revealed ? Icons.visibility_off : Icons.visibility,
                      size: 22,
                      color: UiPalette.gold,
                    ),
                  ),
                ),
              ),
          ],
        ),
      ),
    ],
  );

  Widget _buildField(BuildContext context) => TextField(
    controller: widget.controller,
    focusNode: _focus,
    obscureText: widget.obscure && !_revealed,
    autofocus: widget.autofocus,
    keyboardType: widget.keyboardType,
    textInputAction: widget.action,
    cursorColor: UiPalette.text,
    style: const TextStyle(
      fontSize: 14,
      fontWeight: FontWeight.w400,
      color: UiPalette.text,
    ),
    // The theme's enabled/focused borders and fill win over `collapsed`'s own
    // `border: none` (applyDefaults), which drew a second bar inside the
    // well (user 2026-12-05: "die schwarzen Balken passen nicht"). Every
    // border is switched off here; the well around it is the only bar.
    decoration: const InputDecoration(
      isCollapsed: true,
      filled: false,
      border: InputBorder.none,
      enabledBorder: InputBorder.none,
      focusedBorder: InputBorder.none,
      disabledBorder: InputBorder.none,
      errorBorder: InputBorder.none,
      focusedErrorBorder: InputBorder.none,
      contentPadding: EdgeInsets.zero,
    ),
    // Enter submits — moves to the next field, or logs in/signs up from
    // the last one, whichever mode is active.
    onSubmitted: (_) {
      if (widget.action == TextInputAction.done) {
        widget.onDone?.call();
      } else {
        FocusScope.of(context).nextFocus();
      }
    },
  );
}

/// The gold commit button, with a spinner while [busy].
class _SubmitButton extends StatelessWidget {
  final String label;
  final bool busy;
  final VoidCallback onTap;
  const _SubmitButton({
    required this.label,
    required this.busy,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) => Pressable(
    onTap: busy ? null : onTap,
    child: Container(
      height: 44,
      alignment: Alignment.center,
      decoration: goldButton(active: !busy),
      child: busy
          ? const KitSpinner(size: 18)
          : Text(
              label,
              style: TextStyle(
                fontSize: 15,
                fontWeight: FontWeight.w400,
                color: goldButtonInk(),
              ),
            ),
    ),
  );
}

/// The Sign in / Register switch: two halves in a sand track, the live one gold.
class _ModeSwitch extends StatelessWidget {
  final bool signUp;
  final ValueChanged<bool> onChanged;
  const _ModeSwitch({required this.signUp, required this.onChanged});

  // The kit's tab switch (UX pass 2026-11-25): two full gold buttons here read
  // as two equal actions, and the lit "Sign in" half competed with the gold
  // "Sign in" submit right under it. Tabs are a recessed track; the submit
  // stays the one gold button of the card.
  @override
  Widget build(BuildContext context) => KitTabs<bool>(
    expand: true,
    height: 34,
    fontSize: 14,
    items: const [(false, 'Sign in'), (true, 'Register')],
    value: signUp,
    onChanged: onChanged,
  );
}

/// Shown when the request never got an answer (no network, server down).
const String kOfflineMessage =
    'Could not reach the server. Check your connection and try again.';

/// Supabase's raw auth errors ("email rate limit exceeded", "Invalid login
/// credentials") are lower-case server strings; a player gets a sentence that
/// says what to do next instead (UX pass 2026-11-25).
String authMessage(AuthException e) {
  final m = e.message.toLowerCase();
  if (m.contains('rate limit')) {
    return 'Too many attempts. Please wait a few minutes and try again.';
  }
  if (m.contains('invalid login')) return 'Wrong email or password.';
  if (m.contains('not confirmed')) {
    return 'Please confirm your email first — check your inbox.';
  }
  if (m.contains('already registered') || m.contains('already exists')) {
    return 'This email already has an account. Sign in instead.';
  }
  if (m.contains('password') && m.contains('least')) {
    return 'Password must be at least 6 characters.';
  }
  if (m.contains('invalid') && m.contains('email')) {
    return 'That email address does not look right.';
  }
  // The app only signs in with email, so never mention "phone".
  if (m.contains('missing email') || m.contains('missing')) {
    return 'Please enter your email address.';
  }
  final t = e.message.trim();
  if (t.isEmpty) return kOfflineMessage;
  return t[0].toUpperCase() + t.substring(1) + (t.endsWith('.') ? '' : '.');
}

/// An error (warn colour) or an info line under the fields.
Widget _messageLine(String text, {required bool error}) => Padding(
  padding: const EdgeInsets.only(top: 2),
  child: Text(
    text,
    textAlign: TextAlign.center,
    style: TextStyle(
      fontSize: 12,
      fontWeight: FontWeight.w400,
      color: error ? UiPalette.warn : UiPalette.textSoft,
    ),
  ),
);

/// Sign-in AND sign-up against the shared Supabase project — an account
/// created in the fitness app signs in here just the same, but this no
/// longer requires that app: _signUp() below registers one directly.
class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _email = TextEditingController();
  final _password = TextEditingController();
  final _passwordConfirm = TextEditingController();
  bool _busy = false;
  bool _isSignUp = false;
  String? _error;
  String? _info;

  @override
  void dispose() {
    _email.dispose();
    _password.dispose();
    _passwordConfirm.dispose();
    super.dispose();
  }

  /// Flips the form; the message of the other mode goes with it.
  void _setMode(bool signUp) {
    if (signUp == _isSignUp) return;
    setState(() {
      _isSignUp = signUp;
      _error = null;
      _info = null;
    });
  }

  Future<void> _submit() => _isSignUp ? _signUp() : _signIn();

  /// "Forgot password?" (user 2026-09-15). Asks for the email once more in
  /// its own small dialog (pre-filled from the form) rather than reusing
  /// [_password]'s neighbour field inline — the request has nothing to do
  /// with whatever half-typed password is currently in that field, and a
  /// dialog makes the "a link is on its way" confirmation its own moment
  /// instead of overloading the sign-in form's single `_info` line.
  Future<void> _forgotPassword() async {
    final email = await showDialog<String>(
      context: context,
      builder: (_) => _ResetDialog(initialEmail: _email.text.trim()),
    );
    if (email == null || email.isEmpty) return;
    setState(() {
      _busy = true;
      _error = null;
      _info = null;
    });
    try {
      await supabase.auth.resetPasswordForEmail(
        email,
        // Only meaningful on web (Netlify — see netlify.toml): the emailed
        // link brings the browser back here with a recovery session, which
        // _AuthGate picks up. On mobile there is no registered deep-link
        // scheme for this yet, so redirectTo is left unset there and
        // Supabase falls back to its own default (still emails a working
        // link, just not one that reopens this app directly).
        redirectTo: kIsWeb ? Uri.base.origin : null,
      );
      if (mounted) {
        setState(() {
          _info =
              'If an account exists for that email, a reset link is on its way.';
        });
      }
    } on AuthException catch (e) {
      if (mounted) {
        Feel.deny();
        setState(() => _error = authMessage(e));
      }
    } catch (e) {
      if (mounted) {
        Feel.deny();
        setState(() => _error = kOfflineMessage);
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _signIn() async {
    setState(() {
      _busy = true;
      _error = null;
      _info = null;
    });
    try {
      await supabase.auth.signInWithPassword(
        email: _email.text.trim(),
        password: _password.text,
      );
      // The door opens: the welcome cue existed but was never played.
      Feel.duckMusic(const Duration(milliseconds: 2600));
      Feel.sfx(Sfx.welcome, haptic: FeelHaptic.light);
    } on AuthException catch (e) {
      if (mounted) {
        Feel.deny();
        setState(() => _error = authMessage(e));
      }
    } catch (e) {
      if (mounted) {
        Feel.deny();
        setState(() => _error = kOfflineMessage);
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _signUp() async {
    if (_password.text != _passwordConfirm.text) {
      Feel.deny();
      setState(() => _error = 'Passwords do not match.');
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
      _info = null;
    });
    try {
      final res = await supabase.auth.signUp(
        email: _email.text.trim(),
        password: _password.text,
      );
      // With email confirmation ON (the project default), signUp returns a
      // user but no session — there is nothing to sign in TO yet. Without
      // it, the session comes back populated and _AuthGate's own stream
      // picks it up on its own; nothing else to do here either way.
      if (mounted && res.session == null) {
        _passwordConfirm.clear();
        setState(() {
          _isSignUp = false;
          _info =
              'Account created — check your email to confirm it, '
              'then sign in.';
        });
      }
    } on AuthException catch (e) {
      if (mounted) {
        Feel.deny();
        setState(() => _error = authMessage(e));
      }
    } catch (e) {
      if (mounted) {
        Feel.deny();
        setState(() => _error = kOfflineMessage);
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => AuthShell(
    heading: 'Kingdom of the Wild',
    child: Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _ModeSwitch(signUp: _isSignUp, onChanged: _setMode),
        const SizedBox(height: 12),
        _CreamField(
          controller: _email,
          label: 'Email',
          keyboardType: TextInputType.emailAddress,
        ),
        const SizedBox(height: 10),
        _CreamField(
          controller: _password,
          label: 'Password',
          obscure: true,
          // One more field follows while registering — Enter should
          // move on, not submit a form that isn't filled in yet.
          action: _isSignUp ? TextInputAction.next : TextInputAction.done,
          onDone: _busy ? null : _submit,
        ),
        if (_isSignUp) ...[
          const SizedBox(height: 10),
          _CreamField(
            controller: _passwordConfirm,
            label: 'Repeat password',
            obscure: true,
            action: TextInputAction.done,
            onDone: _busy ? null : _submit,
          ),
        ] else
          Align(
            alignment: Alignment.centerRight,
            child: Pressable(
              onTap: _busy ? null : _forgotPassword,
              child: const Padding(
                padding: EdgeInsets.fromLTRB(8, 8, 0, 4),
                child: Text(
                  'Forgot password?',
                  style: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.w400,
                    color: UiPalette.accent,
                    decoration: TextDecoration.underline,
                  ),
                ),
              ),
            ),
          ),
        if (_error != null) _messageLine(_error!, error: true),
        if (_info != null) _messageLine(_info!, error: false),
        const SizedBox(height: 10),
        _SubmitButton(
          label: _isSignUp ? 'Create account' : 'Sign in',
          busy: _busy,
          onTap: _submit,
        ),
      ],
    ),
  );
}

/// The small "Reset password" dialog: the address once more, pre-filled. Pops
/// with the trimmed address, or null on Cancel.
class _ResetDialog extends StatefulWidget {
  final String initialEmail;
  const _ResetDialog({required this.initialEmail});

  @override
  State<_ResetDialog> createState() => _ResetDialogState();
}

class _ResetDialogState extends State<_ResetDialog> {
  late final _email = TextEditingController(text: widget.initialEmail);

  @override
  void dispose() {
    _email.dispose();
    super.dispose();
  }

  void _send() => Navigator.pop(context, _email.text.trim());

  @override
  Widget build(BuildContext context) => Dialog(
    backgroundColor: Colors.transparent,
    elevation: 0,
    insetPadding: const EdgeInsets.all(24),
    child: ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 340),
      child: uiCard(
        padding: const EdgeInsets.fromLTRB(20, 18, 20, 18),
        framed: true,
        roof: true,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text(
              'Reset password',
              style: TextStyle(
                fontSize: 17,
                fontWeight: FontWeight.w400,
                color: UiPalette.text,
              ),
            ),
            const SizedBox(height: 3),
            Text(
              'We send a link to this address.',
              style: TextStyle(fontSize: 11, color: UiPalette.textSoft),
            ),
            const SizedBox(height: 12),
            _CreamField(
              controller: _email,
              label: 'Email',
              keyboardType: TextInputType.emailAddress,
              autofocus: true,
              action: TextInputAction.done,
              onDone: _send,
            ),
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                Pressable(
                  onTap: () => Navigator.pop(context),
                  child: Container(
                    height: 36,
                    padding: const EdgeInsets.symmetric(horizontal: 20),
                    alignment: Alignment.center,
                    decoration: raisedTile(radius: 12),
                    child: const Text(
                      'Cancel',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w400,
                        color: UiPalette.text,
                      ),
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                Pressable(
                  onTap: _send,
                  child: Container(
                    height: 36,
                    padding: const EdgeInsets.symmetric(horizontal: 22),
                    alignment: Alignment.center,
                    decoration: goldButton(),
                    child: Text(
                      'Send link',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w400,
                        color: goldButtonInk(),
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    ),
  );
}

/// The far end of the "Forgot password?" email link: sets a new password on
/// the short-lived recovery session [_AuthGate] detected, then hands back
/// via [onDone] so the gate re-evaluates into the settlement.
class ResetPasswordScreen extends StatefulWidget {
  final VoidCallback onDone;
  const ResetPasswordScreen({super.key, required this.onDone});

  @override
  State<ResetPasswordScreen> createState() => _ResetPasswordScreenState();
}

class _ResetPasswordScreenState extends State<ResetPasswordScreen> {
  final _password = TextEditingController();
  final _confirm = TextEditingController();
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _password.dispose();
    _confirm.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (_password.text.length < 6) {
      setState(() => _error = 'Password must be at least 6 characters.');
      return;
    }
    if (_password.text != _confirm.text) {
      setState(() => _error = 'Passwords do not match.');
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await supabase.auth.updateUser(UserAttributes(password: _password.text));
      widget.onDone();
    } on AuthException catch (e) {
      if (mounted) {
        Feel.deny();
        setState(() => _error = authMessage(e));
      }
    } catch (e) {
      if (mounted) {
        Feel.deny();
        setState(() => _error = kOfflineMessage);
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => AuthShell(
    heading: 'Kingdom of the Wild',
    tagline:
        'You came back through the link in your email. Pick a password you '
        'will remember.',
    child: Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const Text(
          'Choose a new password',
          style: TextStyle(
            fontSize: 18,
            fontWeight: FontWeight.w400,
            color: UiPalette.text,
          ),
        ),
        const SizedBox(height: 12),
        _CreamField(
          controller: _password,
          label: 'New password',
          obscure: true,
          autofocus: true,
        ),
        const SizedBox(height: 10),
        _CreamField(
          controller: _confirm,
          label: 'Repeat new password',
          obscure: true,
          action: TextInputAction.done,
          onDone: _busy ? null : _submit,
        ),
        if (_error != null) ...[
          const SizedBox(height: 8),
          _messageLine(_error!, error: true),
        ],
        const SizedBox(height: 12),
        _SubmitButton(label: 'Save password', busy: _busy, onTap: _submit),
      ],
    ),
  );
}
