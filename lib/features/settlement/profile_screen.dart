import 'package:flutter/material.dart' hide Text;
import '../../core/theme/kit_inputs.dart';
import '../../core/ui/snack.dart';
import '../../core/theme/kit_buttons.dart';

import '../../core/supabase/supabase_client.dart';
import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../../core/ui/feel.dart';
import '../../core/ui/pressable.dart';
import '../creatures/services/creatures_controller.dart';
import '../social/models/pvp_match.dart';
import '../social/services/alert_prefs.dart';
import '../social/services/friends_service.dart';
import '../social/services/pvp_service.dart';
import '../social/social_actions.dart' show confirmDialog;
import '../avatar/portrait_picker_screen.dart';
import '../dev/fx_lab_screen.dart';
import '../social/widgets/social_kit.dart';
import '../arena/arena_service.dart';
import '../creatures/bestiary_screen.dart' show bestiaryProgress;
import '../creatures/services/pvp_combatant_snapshot.dart'
    show combatantFromSnapshot;
import '../guild/guild_service.dart';
import '../creatures/widgets/creature_family.dart' show SockelAvatar;
import 'profile_overview.dart';
import 'data/building_definitions.dart';
import 'settlement_controller.dart';
import 'widgets/day_night.dart';
import '../../core/theme/voxel_kit.dart' show vr;
import '../../core/theme/voxel_icons.dart';
import '../../core/ui/game_text.dart';

/// The player's page (user 2026-09-19, "Variante 2, Spielerkarte"): on the left
/// a PLAYER CARD — avatar, @username, e-mail, "Edit username" and four figures
/// (PvP rating, wins–losses, monsters, buildings); on the right the
/// PREFERENCES (sound, vibration, banners) and the ACCOUNT row of sign out,
/// reset and — for a developer — authoring.
///
/// The three dialogs it opens are cream: username (max 24), sign out, and the
/// reset, which stays locked until the word RESET is typed — wiping a whole
/// settlement should not be one careless tap.
class ProfileScreen extends StatefulWidget {
  /// Only tests pass these: the Overview's figures and the tab to open on.
  @visibleForTesting
  final ProfileFigures? figures;
  @visibleForTesting
  final bool startOnSettings;

  const ProfileScreen({super.key, this.figures, this.startOnSettings = false});

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  final _friendsSvc = FriendsService();
  String? _username;
  bool _usernameLoaded = false;
  PvpStats? _stats;
  late bool _settingsTab = widget.startOnSettings;
  ProfileFigures? _figures;

  @override
  void initState() {
    super.initState();
    _figures = widget.figures;
    if (widget.figures == null) _load();
  }

  Future<void> _load() async {
    try {
      final name = await _friendsSvc.loadMyUsername();
      if (mounted) {
        setState(() {
          _username = name;
          _usernameLoaded = true;
        });
      }
    } catch (_) {
      if (mounted) setState(() => _usernameLoaded = true);
    }
    try {
      final stats = await PvpService().loadMyStats();
      if (mounted) setState(() => _stats = stats);
    } catch (_) {
      // The card shows dashes; nothing else depends on it.
    }
    await _loadFigures();
  }

  /// The Overview's numbers: the settlement and collection are already in
  /// memory; the season, the defence and the guild come from the server, each
  /// on its own so one failing leaves the rest.
  Future<void> _loadFigures() async {
    final settlement = SettlementController();
    final owned = CreaturesController().creatures;
    final best = bestiaryProgress(owned);
    final arena = await ArenaService.status();
    final defense = await ArenaService.myDefense();
    String? guild;
    try {
      guild = (await GuildService().loadMyGuild())?.name;
    } catch (_) {}
    if (!mounted) return;
    setState(() {
      _figures = ProfileFigures(
        arena: arena,
        defense: [
          for (final j in defense)
            combatantFromSnapshot(j, isPlayerSide: false),
        ],
        pvp: _stats,
        battlesCleared: settlement.battlesCleared,
        stars: settlement.totalStars,
        survivalFloor: settlement.survivalBestFloor,
        bestiarySeen: best.seen,
        bestiaryTotal: best.total,
        monsters: owned.length,
        buildings: _buildingCount,
        guildName: guild,
      );
    });
  }

  ArenaStatus? get _arena => _figures?.arena;

  String get _email {
    try {
      return supabase.auth.currentUser?.email ?? 'Unknown account';
    } catch (_) {
      return 'Unknown account'; // no client yet (a widget test)
    }
  }

  /// Finished buildings the player has — roads and plots are ground, not
  /// buildings, and unfinished ones are still a plan.
  int get _buildingCount => SettlementController().buildings.where((b) {
    if (!b.isComplete) return false;
    final def = kBuildingDefs[b.buildingTypeId];
    return def != null && !def.isRoad && !def.isBuildPlot;
  }).length;

  @override
  Widget build(BuildContext context) {
    return MenuScaffold(
      title: 'Profile',
      // The way to the other page. Settings are rare, so they sit behind a
      // button up here (the @name it replaced is on the player card already)
      // instead of a header row's height on every visit.
      trailing: TileButton(
        _settingsTab ? 'Overview' : 'Settings',
        height: 30,
        onTap: () => setState(() => _settingsTab = !_settingsTab),
      ),
      // Identity/stats and Settings ARE different Gebiete (user 2026-09-29,
      // "Trennlinien und Zonen gemischt", app-wide), so the player card gets
      // a [zoneBox] of its own; its edge is separation enough beside the
      // settings list, which already sections itself. (MenuScaffold is the
      // one card now — no [pageCard] here.)
      child: Padding(
        padding: const EdgeInsets.only(bottom: 10),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            SizedBox(width: 262, child: _playerCard()),
            const SizedBox(width: 14),
            Expanded(
              child: _settingsTab
                  ? _settings()
                  : (_figures == null
                        ? const Center(child: KitSpinner())
                        : ProfileOverview(_figures!)),
            ),
          ],
        ),
      ),
    );
  }

  // ── The player card ───────────────────────────────────────────────────

  Widget _playerCard() {
    // Scrolls rather than overflows on a short phone (the stat tiles at the
    // bottom were cut off at 430 px tall); IntrinsicHeight keeps the Spacer
    // pushing them to the bottom whenever there IS room.
    return Container(
      padding: const EdgeInsets.all(8),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [UiPalette.paperTop, UiPalette.paperBottom],
        ),
        borderRadius: vr(14),
        border: Border.all(color: UiPalette.tanShadow, width: 4),
        boxShadow: const [
          BoxShadow(color: Color(0xFF18383E), offset: Offset(0, 4)),
        ],
      ),
      child: _playerCardBody(_stats),
    );
  }

  /// The portrait picker; the player card picks the new portrait up through
  /// [AvatarService], so nothing has to be passed back.
  Future<void> _editAvatar() async {
    await pushMenu<Object>(context, const PortraitPickerScreen());
    if (mounted) setState(() {});
  }

  Widget _playerCardBody(PvpStats? s) {
    const plate = UiPalette.tileTop;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        // Name plate
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
          decoration: BoxDecoration(color: plate, borderRadius: vr(8)),
          child: Row(
            children: [
              Expanded(
                child: Text(
                  _usernameLoaded
                      ? (_username == null ? 'No username yet' : '@$_username')
                      : '…',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: Ui.title(size: 17).copyWith(color: UiPalette.text),
                ),
              ),
              Text(
                _arena != null
                    ? '${kArenaLeagues[arenaLeagueIndex(_arena!.rating)]} ${_arena!.rating}'
                    : (s == null ? '' : 'PvP ${s.rating}'),
                style: Ui.dim(size: 10).copyWith(color: UiPalette.textSoft),
              ),
            ],
          ),
        ),
        const SizedBox(height: 6),
        // Art window with the portrait
        Expanded(
          child: Pressable(
            onTap: _editAvatar,
            child: Container(
              decoration: BoxDecoration(
                color: UiPalette.well,
                borderRadius: vr(8),
                border: Border.all(color: UiPalette.tanShadow, width: 3),
              ),
              alignment: Alignment.center,
              child: LayoutBuilder(
                builder: (_, c) => SocialAvatar(
                  _username ?? _email,
                  size: (c.biggest.shortestSide - 16).clamp(48.0, 150.0),
                ),
              ),
            ),
          ),
        ),
        const SizedBox(height: 6),
        // The team that defends for you, shown like a shelf.
        Container(
          padding: const EdgeInsets.fromLTRB(8, 5, 8, 6),
          decoration: BoxDecoration(color: plate, borderRadius: vr(8)),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                'DEFENCE TEAM',
                style: Ui.dim(size: 9).copyWith(color: UiPalette.textSoft),
              ),
              const SizedBox(height: 3),
              SizedBox(
                height: 34,
                child: (_figures?.defense ?? const []).isEmpty
                    ? Align(
                        alignment: Alignment.centerLeft,
                        child: Text(
                          'None set — see Social › Arena',
                          style: Ui.dim(size: 10).copyWith(color: UiPalette.textSoft),
                        ),
                      )
                    : Row(
                        children: [
                          for (final g in _figures!.defense.take(6))
                            Padding(
                              padding: const EdgeInsets.only(right: 6),
                              child: SockelAvatar.combatant(g, size: 32),
                            ),
                        ],
                      ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 4),
        Text(
          _email,
          maxLines: 1,
          textAlign: TextAlign.center,
          overflow: TextOverflow.ellipsis,
          style: Ui.dim(size: 10).copyWith(color: plate, shadows: const [Shadow(color: Color(0xAA0B252A), blurRadius: 2)]),
        ),
      ],
    );
  }

  // ── Preferences and account ───────────────────────────────────────────

  Widget _settings() => SingleChildScrollView(
    padding: const EdgeInsets.fromLTRB(16, 16, 16, 14),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            TileButton(
              _username == null ? 'Set a username' : 'Edit username',
              height: 32,
              onTap: _editUsername,
            ),
            TileButton('Change portrait', height: 32, onTap: _editAvatar),
            // Every big animation on demand, with real art (user 2026-12-01).
            TileButton(
              'Animation lab',
              height: 32,
              onTap: () => Navigator.of(context).push(
                MaterialPageRoute<void>(builder: (_) => const FxLabScreen()),
              ),
            ),
          ],
        ),
        const SizedBox(height: 14),
        socialSection('Preferences'),
        _switchRow(
          icon: Icons.volume_up_outlined,
          title: 'Sound effects',
          subtitle: 'Clicks, coins, hits, hatching and level-ups.',
          value: Feel.soundOn,
          onChanged: (v) async {
            await Feel.setSoundOn(v);
            if (v) Feel.tap();
            if (mounted) setState(() {});
          },
        ),
        const SizedBox(height: 8),
        _switchRow(
          icon: Icons.music_note_outlined,
          title: 'Music',
          subtitle: 'Village, hunting and battle themes.',
          value: Feel.musicOn,
          onChanged: (v) async {
            await Feel.setMusicOn(v);
            if (mounted) setState(() {});
          },
        ),
        const SizedBox(height: 8),
        _volumeRow(
          icon: Icons.graphic_eq,
          title: 'Effects volume',
          value: Feel.sfxVolume,
          onChanged: (v) {
            Feel.setSfxVolume(v);
            setState(() {});
          },
          // Let go of the slider: hear what you set.
          onChangeEnd: (_) => Feel.tap(),
        ),
        const SizedBox(height: 8),
        _volumeRow(
          icon: Icons.music_note,
          title: 'Music volume',
          value: Feel.musicVolume,
          onChanged: (v) {
            Feel.setMusicVolume(v);
            setState(() {});
          },
        ),
        const SizedBox(height: 8),
        _switchRow(
          icon: Icons.dark_mode_outlined,
          title: 'Night mode',
          subtitle: 'The village darkens in the evening, by your clock.',
          value: nightModeOn.value,
          onChanged: (v) async {
            await setNightMode(v);
            if (mounted) setState(() {});
          },
        ),
        const SizedBox(height: 8),
        _switchRow(
          icon: Icons.vibration,
          title: 'Vibration',
          subtitle: 'A nudge for placing, hiring, hatching and refusals.',
          value: Feel.hapticsOn,
          onChanged: (v) async {
            await Feel.setHapticsOn(v);
            if (mounted) setState(() {});
          },
        ),
        const SizedBox(height: 8),
        _switchRow(
          icon: Icons.notifications_active_outlined,
          title: 'Banners',
          subtitle:
              'A friend in the PvP lobby, a message, your move. Off: the '
              'badge on Social still counts.',
          value: AlertPrefs.bannersOn,
          onChanged: (v) async {
            await AlertPrefs.setBannersOn(v);
            if (mounted) setState(() {});
          },
        ),
        const SizedBox(height: 16),
        socialSection('Account'),
        Row(
          children: [
            Expanded(
              child: _accountTile(
                icon: Icons.logout,
                label: 'Sign out',
                onTap: _confirmSignOut,
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: _accountTile(
                icon: Icons.restart_alt,
                label: 'Reset progress',
                danger: true,
                onTap: _confirmReset,
              ),
            ),
          ],
        ),
        const SizedBox(height: 10),
        _accountTile(
          icon: Icons.delete_forever,
          label: 'Delete account',
          danger: true,
          onTap: _confirmDeleteAccount,
        ),
      ],
    ),
  );

  /// Store rule: a player can delete the account and all its data in the app.
  /// Server side: `delete_my_account()` (migration 0076).
  Future<void> _confirmDeleteAccount() async {
    final ok = await confirmDialog(
      context,
      title: 'Delete account?',
      body:
          'Your account and ALL its data (settlement, monsters, guild '
          'membership) are deleted permanently. This cannot be undone.',
      confirmLabel: 'Delete forever',
    );
    if (!ok || !mounted) return;
    try {
      await supabase.rpc('delete_my_account');
      await supabase.auth.signOut();
      if (!mounted) return;
      Navigator.of(context).popUntil((route) => route.isFirst);
    } catch (e) {
      if (!mounted) return;
      context.snack('Could not delete the account: $e', error: true);
    }
  }

  /// A 0..1 volume slider in the same row frame as the switches.
  Widget _volumeRow({
    required IconData icon,
    required String title,
    required double value,
    required ValueChanged<double> onChanged,
    ValueChanged<double>? onChangeEnd,
  }) => socialRow(
    height: 54,
    child: Row(
      children: [
        PixelIcon(icon, size: 20, color: UiPalette.accent),
        const SizedBox(width: 10),
        SizedBox(
          width: 118,
          child: Text(
            title,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: Ui.label(size: 13).copyWith(color: UiPalette.text, fontWeight: FontWeight.w400),
          ),
        ),
        Expanded(
          child: KitSlider(
            value: value,
            onChanged: onChanged,
            onChangeEnd: onChangeEnd,
          ),
        ),
        SizedBox(
          width: 34,
          child: Text(
            '${(value * 100).round()}',
            textAlign: TextAlign.right,
            style: Ui.dim(size: 11).copyWith(color: UiPalette.textSoft),
          ),
        ),
      ],
    ),
  );

  Widget _switchRow({
    required IconData icon,
    required String title,
    required String subtitle,
    required bool value,
    required ValueChanged<bool> onChanged,
  }) => socialRow(
    height: 54,
    onTap: () => onChanged(!value),
    child: Row(
      children: [
        PixelIcon(icon, size: 20, color: UiPalette.accent),
        const SizedBox(width: 10),
        Expanded(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: Ui.label(
                  size: 13,
                ).copyWith(color: UiPalette.text, fontWeight: FontWeight.w400),
              ),
              Text(
                subtitle,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: Ui.dim(size: 10.5).copyWith(color: UiPalette.textSoft),
              ),
            ],
          ),
        ),
        const SizedBox(width: 10),
        _Switch(value: value),
      ],
    ),
  );

  Widget _accountTile({
    required IconData icon,
    required String label,
    required VoidCallback onTap,
    bool danger = false,
  }) => socialRow(
    height: 46,
    onTap: onTap,
    child: Row(
      children: [
        PixelIcon(
          icon,
          size: 19,
          color: danger ? UiPalette.warn : UiPalette.accent,
        ),
        const SizedBox(width: 8),
        Expanded(
          child: Text(
            label,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: Ui.label(size: 12.5).copyWith(
              color: danger ? UiPalette.warn : UiPalette.text,
              fontWeight: FontWeight.w400,
            ),
          ),
        ),
      ],
    ),
  );

  // ── Dialogs ───────────────────────────────────────────────────────────

  Future<void> _editUsername() async {
    final ctrl = TextEditingController(text: _username ?? '');
    final result = await showDialog<String>(
      context: context,
      barrierColor: UiPalette.dim,
      builder: (ctx) => Dialog(
        backgroundColor: Colors.transparent,
        elevation: 0,
        child: SizedBox(
          width: 320,
          child: uiCard(
            padding: const EdgeInsets.fromLTRB(18, 16, 18, 16),
            child: StatefulBuilder(
              builder: (ctx, setInner) => Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(
                    'Username',
                    textAlign: TextAlign.center,
                    style: Ui.title(size: 15).copyWith(color: UiPalette.text),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    'How friends find you in Social search.',
                    textAlign: TextAlign.center,
                    style: Ui.dim(size: 12).copyWith(color: UiPalette.textSoft),
                  ),
                  const SizedBox(height: 12),
                  _dialogField(
                    ctrl,
                    maxLength: 24,
                    onChanged: (_) => setInner(() {}),
                    onSubmitted: (v) => Navigator.pop(ctx, v),
                  ),
                  Align(
                    alignment: Alignment.centerRight,
                    child: Padding(
                      padding: const EdgeInsets.only(top: 4),
                      child: Text(
                        '${ctrl.text.length}/24',
                        style: Ui.dim(
                          size: 10.5,
                        ).copyWith(color: UiPalette.textFaint),
                      ),
                    ),
                  ),
                  const SizedBox(height: 10),
                  Row(
                    children: [
                      Expanded(
                        child: _dialogButton(
                          'Cancel',
                          onTap: () => Navigator.pop(ctx),
                        ),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: _dialogButton(
                          'Save',
                          gold: true,
                          onTap: () => Navigator.pop(ctx, ctrl.text),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
    final name = result?.trim();
    if (name == null || name.isEmpty || name == _username) return;
    try {
      await _friendsSvc.setUsername(name);
      if (!mounted) return;
      setState(() => _username = name);
    } catch (e) {
      if (!mounted) return;
      final taken =
          e.toString().toLowerCase().contains('duplicate') ||
          e.toString().contains('23505');
      context.snack(
                    taken ? 'That username is taken.' : 'Could not save: $e',
        error: true,
      );
    }
  }

  Future<void> _confirmSignOut() async {
    final ok = await confirmDialog(
      context,
      title: 'Sign out?',
      body: 'You can sign back in any time with the same account.',
      confirmLabel: 'Sign out',
    );
    if (!ok || !mounted) return;
    await supabase.auth.signOut();
    if (!mounted) return;
    Navigator.of(context).popUntil((route) => route.isFirst);
  }

  /// Resetting wipes the whole settlement, so the button stays locked until the
  /// player has typed the word.
  Future<void> _confirmReset() async {
    const word = 'RESET';
    final ctrl = TextEditingController();
    final ok = await showDialog<bool>(
      context: context,
      barrierColor: UiPalette.dim,
      builder: (ctx) => Dialog(
        backgroundColor: Colors.transparent,
        elevation: 0,
        child: SizedBox(
          width: 360,
          child: uiCard(
            padding: const EdgeInsets.fromLTRB(18, 16, 18, 16),
            child: StatefulBuilder(
              builder: (ctx, setInner) {
                final unlocked = ctrl.text.trim() == word;
                return Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      'Reset EVERYTHING?',
                      textAlign: TextAlign.center,
                      style: Ui.title(size: 15).copyWith(color: UiPalette.text),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      'Wipes this account back to a first launch: every '
                      'monster you own, all buildings, resources, breeding, '
                      'expeditions, and your level and region progress. The '
                      'intro starts over.\n\nThis cannot be undone.',
                      textAlign: TextAlign.center,
                      style: Ui.dim(size: 12).copyWith(color: UiPalette.textSoft),
                    ),
                    const SizedBox(height: 12),
                    Text.rich(
                      TextSpan(
                        text: 'Type ',
                        children: [
                          TextSpan(
                            text: word,
                            style: const TextStyle(
                              color: UiPalette.warn,
                              fontWeight: FontWeight.w400,
                            ),
                          ),
                          const TextSpan(text: ' to confirm'),
                        ],
                      ),
                      textAlign: TextAlign.center,
                      style: Ui.dim(size: 11.5).copyWith(color: UiPalette.textSoft),
                    ),
                    const SizedBox(height: 6),
                    _dialogField(
                      ctrl,
                      center: true,
                      onChanged: (_) => setInner(() {}),
                      onSubmitted: (_) {
                        if (unlocked) Navigator.pop(ctx, true);
                      },
                    ),
                    const SizedBox(height: 14),
                    Row(
                      children: [
                        Expanded(
                          child: _dialogButton(
                            'Cancel',
                            onTap: () => Navigator.pop(ctx, false),
                          ),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: _dialogButton(
                            'Reset',
                            gold: true,
                            onTap: unlocked
                                ? () => Navigator.pop(ctx, true)
                                : null,
                          ),
                        ),
                      ],
                    ),
                  ],
                );
              },
            ),
          ),
        ),
      ),
    );
    if (ok != true || !mounted) return;
    await SettlementController().resetSettlement();
    if (!mounted) return;
    Navigator.of(context).popUntil((route) => route.isFirst);
  }

  Widget _dialogField(
    TextEditingController ctrl, {
    int? maxLength,
    bool center = false,
    ValueChanged<String>? onChanged,
    ValueChanged<String>? onSubmitted,
  }) => KitField(
    controller: ctrl,
    autofocus: true,
    maxLength: maxLength,
    center: center,
    fontSize: 13,
    height: 38,
    onChanged: onChanged,
    onSubmitted: onSubmitted,
  );

  Widget _dialogButton(
    String label, {
    required VoidCallback? onTap,
    bool gold = false,
  }) => Pressable(
    onTap: onTap,
    child: Container(
      height: 36,
      alignment: Alignment.center,
      decoration: gold
          ? goldButton(active: onTap != null)
          : menuButton(),
      child: Text(
        label,
        style: Ui.label(size: 13).copyWith(
          color: gold ? goldButtonInk(active: onTap != null) : UiPalette.text,
        ),
      ),
    ),
  );
}

/// The kit's on/off switch: an amber track with a dark knob when on, a sunk
/// groove with a tan knob when off. The row around it takes the tap.
class _Switch extends StatelessWidget {
  final bool value;
  const _Switch({required this.value});

  @override
  Widget build(BuildContext context) => AnimatedContainer(
    duration: const Duration(milliseconds: 140),
    width: 40,
    height: 23,
    padding: const EdgeInsets.all(3),
    alignment: value ? Alignment.centerRight : Alignment.centerLeft,
    decoration: BoxDecoration(
      color: value
          ? UiPalette.gold
          : UiPalette.tan.withValues(alpha: 0.22),
      borderRadius: vr(12),
      boxShadow: value
          ? const [
              BoxShadow(color: UiPalette.tanShadow, offset: Offset(0, 2)),
            ]
          : null,
    ),
    child: Container(
      width: 17,
      height: 17,
      decoration: BoxDecoration(
        shape: BoxShape.rectangle,
        color: value ? UiPalette.ink : UiPalette.tan,
      ),
    ),
  );
}
