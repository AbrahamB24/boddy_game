import 'dart:async';
import '../../core/ui/kit_pager.dart';
import '../../core/theme/kit_inputs.dart';
import '../../core/theme/kit_buttons.dart';
import 'dart:math' as math;

import 'package:flutter/material.dart' hide Text;
import 'package:supabase_flutter/supabase_flutter.dart';

import '../../core/theme/ui_kit.dart';
import '../../core/theme/voxel_kit.dart' show vr, VoxelBar;
import '../../core/ui/feel.dart';
import '../../core/ui/motion.dart' show FxSwap;
import '../../core/ui/snack.dart';
import '../settlement/settlement_controller.dart';
import '../social/social_actions.dart' show confirmDialog;
import '../social/widgets/social_kit.dart';
import '../../core/theme/voxel_icons.dart';
import 'guild_kit.dart';
import 'guild_crest.dart';
import 'guild_help.dart';
import 'guild_boss.dart';
import 'guild_tower.dart';
import 'guild_models.dart';
import 'guild_studs.dart';
import '../creatures/models/creature_instance.dart';
import '../creatures/models/xp_balance.dart' show kGuildTowerXpFactor;
import '../creatures/monster_picker_screen.dart';
import '../creatures/models/species_def.dart';
import '../creatures/services/breeding_controller.dart';
import '../creatures/services/creatures_controller.dart';
import 'guild_quests.dart';
import 'guild_service.dart';
import '../onboarding/context_hint.dart';

enum _Tab { overview, tower, members, chat, help, board, boss, ranking, requests, manage }

/// The guild menu. Without a guild it is a browse list plus "Found a guild";
/// with one it is the guild's page: members, chat, join requests (officers) and
/// the leader's settings.
///
/// The game never needs a guild — this screen is only ever opened on purpose.
/// Everything the screen would load, handed in by a test so a page can be
/// drawn without a database.
@visibleForTesting
class GuildSeed {
  final String myId;
  final Guild? guild;
  final List<GuildMember> members;
  final List<GuildRequest> requests;
  final List<GuildQuest> quests;
  final List<GuildDailyQuest> daily;
  final List<GuildMessage> chat;
  final TowerState? tower;
  final List<TowerRow> towerBoard;
  final GuildBossState? boss;
  final List<BossDamageRow> bossBoard;
  final List<RankedGuild> ranking;
  final List<Guild> browse;
  final String tab;
  final bool creating;

  const GuildSeed({
    required this.myId,
    this.guild,
    this.members = const [],
    this.requests = const [],
    this.quests = const [],
    this.daily = const [],
    this.chat = const [],
    this.tower,
    this.towerBoard = const [],
    this.boss,
    this.bossBoard = const [],
    this.ranking = const [],
    this.browse = const [],
    this.tab = 'overview',
    this.creating = false,
  });
}

class GuildScreen extends StatefulWidget {
  @visibleForTesting
  final GuildSeed? seed;

  const GuildScreen({super.key, this.seed});

  @override
  State<GuildScreen> createState() => _GuildScreenState();
}

class _GuildScreenState extends State<GuildScreen> {
  final _svc = GuildService();

  bool _loading = true;
  bool _busy = false;
  Guild? _guild;
  List<GuildMember> _members = [];
  List<GuildRequest> _requests = [];

  // Browse (no guild)
  List<Guild> _browse = [];
  Set<String> _pending = {};
  final _searchCtrl = TextEditingController();
  Timer? _searchDebounce;
  bool _creating = false;
  final _newName = TextEditingController();
  final _newDesc = TextEditingController();
  bool _newOpen = true;
  GuildCrest _newCrest = GuildCrest.random(math.Random());

  // Guild page
  _Tab _tab = _Tab.overview;
  List<GuildQuest> _quests = [];
  List<GuildDailyQuest> _daily = [];
  DateTime? _questsEnd;

  // Chat
  List<GuildMessage> _chat = [];
  RealtimeChannel? _chatChannel;
  final _chatInput = TextEditingController();
  final _chatScroll = ScrollController();

  String get _myId => widget.seed?.myId ?? _svc.myId;

  GuildRole get _myRole => _members
      .firstWhere(
        (m) => m.userId == _myId,
        orElse: () => GuildMember(
          userId: _myId,
          name: '',
          role: GuildRole.member,
          joinedAt: DateTime.now(),
        ),
      )
      .role;

  @override
  void initState() {
    super.initState();
    final seed = widget.seed;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      ContextHints.showOnce(
        context,
        id: 'guild',
        title: 'The Guild',
        body:
            'Join a guild to share daily quests and earn marks together. '
            'Check back every day — the quests refresh.',
      );
    });
    if (seed != null) {
      _guild = seed.guild;
      _members = seed.members;
      _requests = seed.requests;
      _quests = seed.quests;
      _daily = seed.daily;
      _questsEnd = DateTime.now().add(const Duration(days: 3, hours: 4));
      _chat = seed.chat;
      _tower = seed.tower;
      _towerBoard = seed.towerBoard;
      _boss = seed.boss;
      _bossBoard = seed.bossBoard;
      _ranking = seed.ranking;
      _browse = seed.browse;
      _creating = seed.creating;
      _tab = _Tab.values.firstWhere((t) => t.name == seed.tab);
      _loading = false;
      return;
    }
    GuildHelp.instance.addListener(_onHelp);
    GuildStuds.instance.addListener(_onHelp);
    unawaited(GuildStuds.instance.refresh());
    unawaited(GuildHelp.instance.refresh());
    _reload();
  }

  @override
  void dispose() {
    GuildHelp.instance.removeListener(_onHelp);
    GuildStuds.instance.removeListener(_onHelp);
    _searchDebounce?.cancel();
    _chatChannel?.unsubscribe();
    _searchCtrl.dispose();
    _newName.dispose();
    _newDesc.dispose();
    _chatInput.dispose();
    _chatScroll.dispose();
    super.dispose();
  }

  void _onHelp() {
    if (mounted) setState(() {});
  }

  Future<void> _reload() async {
    try {
      final g = await _svc.loadMyGuild();
      unawaited(GuildMembership.instance.refresh());
      if (g == null) {
        _chatChannel?.unsubscribe();
        _chatChannel = null;
        final results = await Future.wait([
          _svc.browse(query: _searchCtrl.text),
          _svc.myPendingRequests(),
        ]);
        if (!mounted) return;
        setState(() {
          _guild = null;
          _members = [];
          _requests = [];
          _browse = results[0] as List<Guild>;
          _pending = results[1] as Set<String>;
          _loading = false;
        });
        return;
      }
      final members = await _svc.loadMembers(g.id);
      final q = await GuildQuests.current();
      final daily = await GuildDailyQuest.current();
      final me = members.where((m) => m.userId == _myId);
      final canModerate = me.isNotEmpty && me.first.role.canModerate;
      final requests = canModerate
          ? await _svc.loadRequests(g.id)
          : <GuildRequest>[];
      if (!mounted) return;
      setState(() {
        _guild = g;
        _quests = q?.quests ?? _quests;
        _daily = daily;
        _questsEnd = q?.endsAt ?? _questsEnd;
        _members = members;
        _requests = requests;
        _loading = false;
        if (!canModerate && (_tab == _Tab.requests)) _tab = _Tab.members;
        if (_myRole != GuildRole.leader && _tab == _Tab.manage) {
          _tab = _Tab.members;
        }
      });
      await _openChat(g.id);
    } catch (e) {
      if (!mounted) return;
      setState(() => _loading = false);
      context.snack(guildErrorText(e), error: true);
    }
  }

  Future<void> _openChat(String guildId) async {
    if (_chatChannel != null) return;
    _chat = await _svc.loadChat(guildId);
    _chatChannel = _svc.subscribeChat(guildId, (m) {
      if (!mounted || _chat.any((x) => x.id == m.id)) return;
      setState(() => _chat = [..._chat, m]);
      _scrollChatDown();
    });
    if (mounted) setState(() {});
    _scrollChatDown();
  }

  void _scrollChatDown() => WidgetsBinding.instance.addPostFrameCallback((_) {
    if (_chatScroll.hasClients) {
      _chatScroll.jumpTo(_chatScroll.position.maxScrollExtent);
    }
  });

  /// Runs a guild action, shows its failure as a toast, reloads afterwards.
  Future<void> _do(Future<void> Function() action, {String? done}) async {
    if (_busy) return;
    setState(() => _busy = true);
    try {
      await action();
      if (done != null && mounted) {
        Feel.success();
        context.snack(done);
      }
    } catch (e) {
      if (mounted) context.snack(guildErrorText(e), error: true);
    }
    if (mounted) setState(() => _busy = false);
    await _reload();
  }

  // ── build ─────────────────────────────────────────────────

  @override
  Widget build(BuildContext context) => MenuScaffold(
    title: _guild?.name ?? 'Guilds',
    trailing: _guild == null
        ? (_creating ? null : const KitReadout('No guild yet'))
        : Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              KitReadout('Level ${_guild!.level}'),
              const SizedBox(width: 6),
              KitReadout('${_members.length}/$kGuildMaxMembers members'),
            ],
          ),
    child: _loading
        ? Center(child: KitSpinner())
        : (_guild == null
              ? (SettlementController().introStep.isActive
                    ? Padding(
                        padding: const EdgeInsets.all(16),
                        child: socialHint(
                          'Guilds open up once you have finished the tutorial.',
                        ),
                      )
                    : _noGuild())
              : _guildPage()),
  );

  Widget _field(
    TextEditingController c,
    String hint, {
    ValueChanged<String>? onChanged,
    int? maxLength,
    int maxLines = 1,
  }) => KitField(
    controller: c,
    hint: hint,
    onChanged: onChanged,
    maxLength: maxLength,
    maxLines: maxLines,
  );

  Widget _gap(Widget w) =>
      Padding(padding: const EdgeInsets.only(bottom: 8), child: w);

  // ── no guild: browse + found ──────────────────────────────

  Widget _noGuild() => _creating ? _createPage() : _browsePage();

  String _browseFilter = 'a';

  Widget _browsePage() {
    final shown = _browse
        .where(
          (g) =>
              _browseFilter == 'a' ||
              (_browseFilter == 'o' ? g.isOpen : !g.isOpen),
        )
        .toList();
    return Padding(
      padding: const EdgeInsets.fromLTRB(14, 12, 14, 12),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          SizedBox(
            width: 268,
            child: flexTile(
              pad: const EdgeInsets.all(14),
              // The pitch scrolls, the button stays pinned at the foot (UI pass
              // 2026-12-24: on a low phone the Spacer pushed it off the card).
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Expanded(
                    child: SingleChildScrollView(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                  Center(child: CrestView(_newCrest, size: context.uiLowHeight ? 44 : 62)),
                  const SizedBox(height: 8),
                  gt('Found your own guild', size: 15, align: TextAlign.center),
                  const SizedBox(height: 10),
                  for (final b in const [
                    ('help', 'Shorten every build, breed and heal'),
                    ('flag', 'Climb the endless tower'),
                    ('skull', 'Beat the weekly boss together'),
                    ('paw', 'Borrow breeding partners'),
                  ])
                    Padding(
                      padding: const EdgeInsets.only(bottom: 7),
                      child: Row(
                        children: [
                          GameIcon(b.$1, size: 18),
                          const SizedBox(width: 8),
                          Expanded(child: gt(b.$2, size: 11, dim: true)),
                        ],
                      ),
                    ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 6),
                  GoldButton(
                    'Found a guild',
                    expand: true,
                    onTap: () => setState(() => _creating = true),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(width: 16),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: _field(
                        _searchCtrl,
                        'Search by name',
                        onChanged: (_) {
                          _searchDebounce?.cancel();
                          _searchDebounce = Timer(
                            const Duration(milliseconds: 350),
                            _reload,
                          );
                        },
                      ),
                    ),
                    const SizedBox(width: 10),
                    KitTabs<String>(
                      items: const [
                        ('a', 'All'),
                        ('o', 'Open'),
                        ('r', 'By request'),
                      ],
                      value: _browseFilter,
                      onChanged: (v) => setState(() => _browseFilter = v),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                Expanded(
                  child: shown.isEmpty
                      ? Center(child: socialHint('No guilds found.'))
                      : _paged([for (final g in shown) _gap(_guildRow(g))],
                        ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  /// A list of equal rows, paged instead of scrolled (user 2026-12-27).
  Widget _paged(List<Widget> rows) => KitPagedGrid.rows(
    runSpacing: 0,
    itemCount: rows.length,
    itemBuilder: (_, i) => rows[i],
  );

  Widget _createPage() => Padding(
    padding: const EdgeInsets.fromLTRB(14, 12, 14, 12),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SizedBox(
          width: 300,
          child: KitMinHeight(
            minHeight: 340,
            child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              flexTile(
                pad: const EdgeInsets.all(12),
                child: Row(
                  children: [
                    CrestView(_newCrest, size: 70),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          gt(
                            _newName.text.trim().isEmpty
                                ? 'Your guild'
                                : _newName.text.trim(),
                            size: 19,
                            lines: 1,
                          ),
                          gt('Level 1 · 1/$kGuildMaxMembers members', size: 10.5, dim: true),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 10),
              _field(
                _newName,
                'Guild name (3–24 characters)',
                maxLength: 24,
                onChanged: (_) => setState(() {}),
              ),
              const SizedBox(height: 8),
              _field(
                _newDesc,
                'Description (optional)',
                maxLength: 280,
                maxLines: 3,
              ),
              const Spacer(),
              Row(
                children: [
                  Expanded(
                    child: KitSegment(
                      title: 'Open',
                      sub: 'anyone joins',
                      icon: Icons.groups_2_outlined,
                      selected: _newOpen,
                      onTap: () => setState(() => _newOpen = true),
                      height: 44,
                    ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: KitSegment(
                      title: 'By request',
                      sub: 'you decide',
                      icon: Icons.lock_outline,
                      selected: !_newOpen,
                      onTap: () => setState(() => _newOpen = false),
                      height: 44,
                    ),
                  ),
                ],
              ),
            ],
          ),
          ),
        ),
        const SizedBox(width: 16),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              socialSection(
                'Crest',
                trailing: TileButton(
                  'Surprise me',
                  icon: Icons.restart_alt,
                  height: 30,
                  onTap: () => setState(
                    () => _newCrest = GuildCrest.random(math.Random()),
                  ),
                ),
              ),
              Expanded(
                child: SingleChildScrollView(
                  child: CrestCreator(
                    crest: _newCrest,
                    showPreview: false,
                    onChanged: (c) => setState(() => _newCrest = c),
                  ),
                ),
              ),
              const SizedBox(height: 6),
              Row(
                children: [
                  const Spacer(),
                  TileButton(
                    'Cancel',
                    onTap: () => setState(() => _creating = false),
                  ),
                  const SizedBox(width: 8),
                  GoldButton(
                    'Found it',
                    onTap: _busy
                        ? null
                        : () => _do(
                            () => _svc.create(
                              name: _newName.text,
                              description: _newDesc.text,
                              crest: _newCrest,
                              isOpen: _newOpen,
                            ),
                            done: 'Guild founded.',
                          ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ],
    ),
  );

  Widget _guildRow(Guild g) {
    final asked = _pending.contains(g.id);
    final Widget action;
    if (g.isFull) {
      action = gChip('Full');
    } else if (asked) {
      action = TileButton(
        'Cancel request',
        height: 34,
        onTap: _busy ? null : () => _do(() => _svc.cancelRequest(g.id)),
      );
    } else {
      // A quiet row action: "Found a guild" is the page's one gold button
      // (UX pass 2026-11-26).
      action = TileButton(
        g.isOpen ? 'Join' : 'Request',
        height: 34,
        onTap: _busy
            ? null
            : () => _do(() async {
                final r = await _svc.join(g.id);
                if (r == 'requested' && mounted) {
                  context.snack('Request sent.');
                }
              }),
      );
    }
    return socialRow(
      height: 58,
      child: Row(
        children: [
          CrestView(g.crest, size: 34),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                gt(g.name, size: 13.5, lines: 1),
                gt(
                  (context.uiCompactWidth
                          ? 'Lv ${g.level} · ${g.memberCount}/$kGuildMaxMembers · '
                          : '') +
                      (g.description.isEmpty
                          ? (g.isOpen ? 'Open to everyone' : 'By request')
                          : g.description),
                  size: 10.5,
                  dim: true,
                  lines: 1,
                ),
              ],
            ),
          ),
          if (!context.uiCompactWidth)
          SizedBox(
            width: 120,
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                gt(
                  'Level ${g.level} · ${g.memberCount}/$kGuildMaxMembers',
                  size: 10.5,
                  dim: true,
                ),
                const SizedBox(height: 4),
                VoxelBar(
                  value: g.memberCount / kGuildMaxMembers,
                  height: 7,
                  block: 8,
                  color: UiPalette.gold,
                ),
              ],
            ),
          ),
          SizedBox(width: context.uiCompactWidth ? 8 : 12),
          action,
        ],
      ),
    );
  }

  // ── with a guild ──────────────────────────────────────────

  /// COMPACT page (a 568-699 px phone): the rail shrinks to icons and the
  /// side columns of the pages get narrower ([_side]).
  bool _compact = false;
  double _side(double w) => _compact ? (w * 0.72).roundToDouble() : w;

  Widget _guildPage() => LayoutBuilder(
    builder: (context, c) {
      _compact = c.maxWidth < UiBreak.compactWidth;
      return _guildPageBody();
    },
  );

  Widget _guildPageBody() => Row(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      SizedBox(
        width: _compact ? 52 : 168,
        child: Padding(
          padding: EdgeInsets.fromLTRB(_compact ? 4 : 12, 12, _compact ? 2 : 6, 0),
          child: _rail(),
        ),
      ),
      vHairline(),
      Expanded(
        child: Padding(
          padding: EdgeInsets.fromLTRB(4, 12, _compact ? 8 : 14, 10),
          // The page under the rail cross-fades instead of cutting.
          child: FxSwap(
            id: _tab,
            child: switch (_tab) {
            _Tab.overview => _overviewTab(),
            _Tab.tower => _towerTab(),
            _Tab.members => _membersTab(),
            _Tab.chat => _chatTab(),
            _Tab.help => _helpTab(),
            _Tab.board => _boardTab(),
            _Tab.boss => _bossTab(),
            _Tab.ranking => _rankingTab(),
            _Tab.requests => _requestsTab(),
            _Tab.manage => _manageTab(),
          },
          ),
        ),
      ),
    ],
  );

  /// The guild's navigation: one row per page, down the left (the old strip of
  /// ten tabs ran off the screen).
  Widget _rail() {
    Widget item(String label, String iconName, _Tab tab, {int badge = 0}) =>
        Padding(
          padding: const EdgeInsets.only(bottom: 2),
          child: RailItem(
            label: label,
            iconName: iconName,
            selected: _tab == tab,
            badge: badge,
            compact: _compact,
            onTap: () {
              setState(() => _tab = tab);
              if (tab == _Tab.chat) _scrollChatDown();
              if (tab == _Tab.boss) unawaited(_loadBoss());
              if (tab == _Tab.tower) unawaited(_loadTower());
              if (tab == _Tab.ranking) unawaited(_loadRanking());
              if (tab == _Tab.members) unawaited(_loadMemberStats());
            },
          ),
        );
    return SingleChildScrollView(
      child: Column(
        children: [
          item('Guild', 'guild', _Tab.overview),
          item('Tower', 'flag', _Tab.tower),
          item('Members', 'groups', _Tab.members),
          item('Chat', 'chat', _Tab.chat),
          item('Help', 'help', _Tab.help, badge: GuildHelp.instance.open.length),
          item('Board', 'scroll', _Tab.board),
          item('Boss', 'skull', _Tab.boss),
          item('Ranking', 'trophy', _Tab.ranking),
          if (_myRole.canModerate)
            item('Requests', 'personAdd', _Tab.requests, badge: _requests.length),
          if (_myRole == GuildRole.leader) item('Manage', 'gear', _Tab.manage),
        ],
      ),
    );
  }

  // Tower ---------------------------------------------------

  TowerState? _tower;
  List<TowerRow> _towerBoard = [];

  Future<void> _loadTower() async {
    final c = await GuildTower.claim();
    if ((c.gold > 0 || c.marks > 0) && mounted) {
      Feel.sfx(Sfx.coinsBig, haptic: FeelHaptic.light);
      context.snack(
        'Tower reward collected: ${c.gold} gold'
        '${c.marks > 0 ? ' and ${c.marks} marks' : ''}.',
      );
    }
    final s = await GuildTower.state();
    final board = await GuildTower.board();
    if (!mounted) return;
    setState(() {
      _tower = s;
      _towerBoard = board;
    });
  }

  Future<void> _fightTower() async {
    final s = _tower;
    if (s == null || _busy) return;
    setState(() => _busy = true);
    final msg = await GuildTower.fight(context, s);
    if (!mounted) return;
    setState(() => _busy = false);
    if (msg != null) context.snack(msg);
    await _loadTower();
    // The marks and the floor may have moved a daily quest.
    final daily = await GuildDailyQuest.current();
    if (mounted) setState(() => _daily = daily);
  }

  String _wait(int secs) {
    final m = (secs / 60).ceil();
    return m >= 60 ? '1 h' : '$m min';
  }

  Widget _towerTab() {
    final s = _tower;
    if (s == null) return Center(child: socialHint('Loading the tower…'));
    final foes = buildTowerFloor(
      s.floor,
      partyCap: SettlementController().partyCap,
    );
    final boss = isTowerBossFloor(s.floor);
    final nextBoss = (s.floor ~/ kTowerBossEvery + 1) * kTowerBossEvery;
    final canFight = s.marks >= kTowerFightMarks && !_busy;
    final xp = (kGuildTowerXpFactor * 100).round();
    return Row(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Expanded(
          child: ListView(
            children: [
              Wrap(
                spacing: 8,
                runSpacing: 4,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  microLabel('Floor'),
                  goldText('${s.floor}', size: 28),
                  gChip('Level ${towerEnemyLevel(s.floor)}'),
                  gChip(boss ? 'Boss floor' : 'Boss on floor $nextBoss'),
                  gt('Best ${s.best}', size: 11, dim: true),
                ],
              ),
              const SizedBox(height: 8),
              SizedBox(
                height: 100,
                child: Row(
                  children: [
                    for (var i = 0; i < foes.length; i++) ...[
                      if (i > 0) const SizedBox(width: 8),
                      Expanded(
                        child: Container(
                          padding: const EdgeInsets.fromLTRB(6, 3, 6, 3),
                          decoration: raisedTile(radius: 9),
                          child: Column(
                            children: [
                              Expanded(
                                child: monsterPicture(foes[i].imageUrl, 62),
                              ),
                              gt(foes[i].name, size: 11.5, lines: 1),
                            ],
                          ),
                        ),
                      ),
                    ],
                  ],
                ),
              ),
              const SizedBox(height: 8),
              Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        microLabel('Marks'),
                        const SizedBox(height: 4),
                        FittedBox(
                          fit: BoxFit.scaleDown,
                          alignment: Alignment.centerLeft,
                          child: pips(s.marks.clamp(0, kMarksCap), kMarksCap, size: 12),
                        ),
                        const SizedBox(height: 4),
                        gt(
                          s.nextMarkSecs > 0
                              ? 'next one in ${_wait(s.nextMarkSecs)}'
                              : (s.marks > 0 ? 'pot is full' : 'out of marks'),
                          size: 10,
                          color: s.marks > 0 ? UiPalette.better : UiPalette.warn,
                          lines: 1,
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 8),
                  GoldButton(
                    canFight || s.marks >= kTowerFightMarks
                        ? 'Climb · floor ${s.floor}'
                        : 'Out of marks',
                    icon: Icons.flag,
                    height: 42,
                    fontSize: 13,
                    onTap: canFight ? _fightTower : null,
                  ),
                ],
              ),
              const SizedBox(height: 8),
              Row(
                children: [
                  microLabel('This week'),
                  const SizedBox(width: 10),
                  Expanded(
                    child: VoxelBar(
                      value: (s.weekFloors / 50).clamp(0.0, 1.0),
                      height: 9,
                      block: 8,
                      color: UiPalette.gold,
                    ),
                  ),
                  const SizedBox(width: 10),
                  goldText('${s.weekFloors} floors', size: 11),
                ],
              ),
              const SizedBox(height: 6),
              Row(
                children: [
                  Expanded(child: rewardTile('coin', 'Gold', '15 / floor', w: double.infinity, h: 56)),
                  const SizedBox(width: 8),
                  Expanded(child: rewardTile('medal', 'Marks ×3', '10 floors', w: double.infinity, h: 56, lit: s.weekFloors >= 10)),
                  const SizedBox(width: 8),
                  Expanded(child: rewardTile('medal', 'Marks ×6', '25 floors', w: double.infinity, h: 56, lit: s.weekFloors >= 25)),
                  const SizedBox(width: 8),
                  Expanded(child: rewardTile('medal', 'Marks ×10', '50 floors', w: double.infinity, h: 56, lit: s.weekFloors >= 50)),
                ],
              ),
              socialHint(
                'Endless: every floor is harder. A fight costs one mark; marks '
                'come back one an hour and from the daily quests. Tower '
                'fights pay $xp% of the usual XP; every 10th floor is a boss. '
                'A finished week pays out.',
              ),
            ],
          ),
        ),
        const SizedBox(width: 14),
        SizedBox(
          width: _side(200),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              socialSection(_compact ? 'Climbers' : 'Climbers this week'),
              Expanded(
                child: _towerBoard.isEmpty
                    ? socialHint('Nobody has climbed yet.')
                    : _paged([
                          for (var i = 0; i < _towerBoard.length; i++)
                            Padding(
                              padding: const EdgeInsets.only(bottom: 4),
                              child: socialRow(
                                height: 34,
                                lit: _towerBoard[i].name == _meName,
                                padding: const EdgeInsets.symmetric(horizontal: 8),
                                child: Row(
                                  children: [
                                    SizedBox(
                                      width: 20,
                                      child: gt('${i + 1}', size: 11.5, dim: true),
                                    ),
                                    SocialAvatar(_towerBoard[i].name, size: 24),
                                    const SizedBox(width: 8),
                                    Expanded(
                                      child: gt(_towerBoard[i].name, size: 12, lines: 1),
                                    ),
                                    goldText('${_towerBoard[i].weekFloors}', size: 11.5),
                                  ],
                                ),
                              ),
                            ),
                        ],
                      ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  /// My own name in the member list (to light my row on a board).
  String get _meName => _members
      .firstWhere(
        (m) => m.userId == _myId,
        orElse: () => GuildMember(
          userId: '',
          name: '',
          role: GuildRole.member,
          joinedAt: DateTime.now(),
        ),
      )
      .name;

  // Boss and ranking ---------------------------------------

  GuildBossState? _boss;
  List<BossDamageRow> _bossBoard = [];
  List<RankedGuild> _ranking = [];

  Future<void> _loadBoss() async {
    final gold = await GuildBoss.claim();
    if (gold > 0 && mounted) {
      Feel.sfx(Sfx.coinsBig, haptic: FeelHaptic.light);
      context.snack('Boss reward collected: $gold gold.');
    }
    final b = await GuildBoss.current();
    final board = await GuildBoss.board();
    if (!mounted) return;
    setState(() {
      _boss = b;
      _bossBoard = board;
    });
  }

  Future<void> _loadRanking() async {
    final r = await GuildBoss.ranking();
    if (mounted) setState(() => _ranking = r);
  }

  Future<void> _fightBoss() async {
    final boss = _boss;
    if (boss == null || _busy) return;
    setState(() => _busy = true);
    final msg = await GuildBoss.fight(context, boss);
    if (!mounted) return;
    setState(() => _busy = false);
    if (msg != null) context.snack(msg);
    await _loadBoss();
  }

  Widget _bossTab() {
    final b = _boss;
    if (b == null) {
      return Center(child: socialHint('Loading the boss…'));
    }
    final left = b.endsAt.difference(DateTime.now());
    final url = kSpeciesDefs[b.speciesId]?.stageAt(2).imageUrl;
    final top = _bossBoard.fold<int>(1, (a, r) => r.damage > a ? r.damage : a);
    final hp = (1 - b.fraction).clamp(0.0, 1.0);
    return Row(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Expanded(
          child: flexTile(
            pad: const EdgeInsets.fromLTRB(14, 10, 14, 12),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Row(
                  children: [
                    Flexible(child: gt(b.name, size: 16, lines: 1)),
                    const SizedBox(width: 8),
                    gChip('Level ${b.level}'),
                    const SizedBox(width: 8),
                    const Spacer(),
                    gt(
                      left.inDays >= 1
                          ? 'resets in ${left.inDays} d'
                          : '${left.inHours.clamp(0, 99)} h left',
                      size: 10.5,
                      dim: true,
                    ),
                  ],
                ),
                Expanded(child: Center(child: monsterPicture(url, 120))),
                Row(
                  children: [
                    microLabel('HP'),
                    const SizedBox(width: 8),
                    Expanded(
                      child: VoxelBar(
                        value: hp,
                        height: 13,
                        block: 8,
                        color: b.defeated ? UiPalette.better : UiPalette.warn,
                      ),
                    ),
                    const SizedBox(width: 8),
                    gt(
                      b.defeated ? 'Defeated!' : '${(hp * 100).round()} %',
                      size: 12,
                      color: b.defeated ? UiPalette.better : UiPalette.warn,
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                Wrap(
                  alignment: WrapAlignment.spaceBetween,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  spacing: 10,
                  runSpacing: 6,
                  children: [
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        microLabel('Tries today'),
                        const SizedBox(height: 4),
                        pips(b.attemptsLeft, kBossAttemptsPerDay, size: 13),
                      ],
                    ),
                    rewardTile('coin', 'Gold', 'per damage', w: 70, h: 62),
                    GoldButton(
                      b.defeated
                          ? 'Boss defeated'
                          : (b.attemptsLeft > 0
                                ? 'Fight · ${b.attemptsLeft}/$kBossAttemptsPerDay left'
                                : 'No tries left'),
                      icon: Icons.sports_martial_arts,
                      height: 42,
                      fontSize: 13,
                      onTap: b.defeated || b.attemptsLeft <= 0 || _busy
                          ? null
                          : _fightBoss,
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
        const SizedBox(width: 14),
        SizedBox(
          width: _side(238),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              socialSection(
                _compact ? 'Damage' : 'Damage this week',
                trailing: gt('you ${b.myDamage}', size: 10, dim: true),
              ),
              Expanded(
                child: _bossBoard.isEmpty
                    ? socialHint('Nobody has hit it yet.')
                    : _paged([
                          for (var i = 0; i < _bossBoard.length; i++)
                            Padding(
                              padding: const EdgeInsets.only(bottom: 4),
                              child: socialRow(
                                height: 40,
                                lit: _bossBoard[i].name == _meName,
                                padding: const EdgeInsets.symmetric(horizontal: 8),
                                child: Row(
                                  children: [
                                    SizedBox(
                                      width: 18,
                                      child: gt('${i + 1}', size: 11.5, dim: true),
                                    ),
                                    SocialAvatar(_bossBoard[i].name, size: 26),
                                    const SizedBox(width: 8),
                                    Expanded(
                                      child: Column(
                                        mainAxisAlignment: MainAxisAlignment.center,
                                        crossAxisAlignment: CrossAxisAlignment.stretch,
                                        children: [
                                          Row(
                                            children: [
                                              Expanded(
                                                child: gt(_bossBoard[i].name, size: 11.5, lines: 1),
                                              ),
                                              goldText('${_bossBoard[i].damage}', size: 11.5),
                                            ],
                                          ),
                                          const SizedBox(height: 3),
                                          VoxelBar(
                                            value: _bossBoard[i].damage / top,
                                            height: 6,
                                            block: 8,
                                            color: UiPalette.warn,
                                          ),
                                        ],
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                        ],
                      ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _rankingTab() => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Row(
        children: [
          microLabel('The 50 guilds with the most points'),
        ],
      ),
      const SizedBox(height: 8),
      Padding(
        padding: const EdgeInsets.fromLTRB(10, 0, 10, 4),
        child: Row(
          children: [
            const SizedBox(width: 72),
            Expanded(child: gt('GUILD', size: 9.5, color: UiPalette.textFaint)),
            SizedBox(width: 70, child: gt('LEVEL', size: 9.5, color: UiPalette.textFaint)),
            SizedBox(width: 70, child: gt('MEMBERS', size: 9.5, color: UiPalette.textFaint)),
            SizedBox(
              width: 70,
              child: gt('POINTS', size: 9.5, color: UiPalette.textFaint, align: TextAlign.right),
            ),
          ],
        ),
      ),
      Expanded(
        child: _ranking.isEmpty
            ? socialHint('Loading the ranking…')
            : _paged([
                  for (final r in _ranking)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 5),
                      child: socialRow(
                        height: 42,
                        lit: r.id == _guild?.id,
                        child: Row(
                          children: [
                            SizedBox(
                              width: 30,
                              child: gt(
                                '${r.rank}',
                                size: 15,
                                color: switch (r.rank) {
                                  1 => UiPalette.gold,
                                  2 => UiPalette.accent,
                                  3 => UiPalette.warn,
                                  _ => UiPalette.textSoft,
                                },
                              ),
                            ),
                            CrestView(r.crest, size: 26),
                            const SizedBox(width: 12),
                            Expanded(
                              child: gt(
                                r.id == _guild?.id ? '${r.name} (yours)' : r.name,
                                size: 13,
                                lines: 1,
                              ),
                            ),
                            SizedBox(width: 70, child: gt('Level ${r.level}', size: 11, dim: true)),
                            SizedBox(
                              width: 70,
                              child: gt('${r.members}/$kGuildMaxMembers', size: 11, dim: true),
                            ),
                            SizedBox(
                              width: 70,
                              child: goldText('${r.points}', size: 12.5),
                            ),
                          ],
                        ),
                      ),
                    ),
                ],
              ),
      ),
    ],
  );

  // Board: monster loans for breeding ----------------------

  String _speciesName(String id) => kSpeciesDefs[id]?.name ?? id;

  /// Asks which of my monsters, from those that pass [ok].
  Future<CreatureInstance?> _pickMonster(
    String title,
    bool Function(CreatureInstance) ok,
  ) async {
    final list = CreaturesController().creatures.where(ok).toList()
      ..sort((a, b) => b.level.compareTo(a.level));
    // A full screen with the shared picker, not an overlay (user 2026-11-18).
    return pushMenu<CreatureInstance>(
      context,
      MonsterPickerScreen(title: title, options: list),
    );
  }

  Future<void> _listMonster() async {
    final c = await _pickMonster(
      'List which monster?',
      (c) => GuildStuds.canList(c) && !GuildStuds.instance.isListed(c.id),
    );
    if (c == null || !mounted) return;
    try {
      await GuildStuds.instance.list(c);
      if (mounted) {
        Feel.success();
        context.snack('${c.displayName} is on the board.');
      }
    } catch (e) {
      if (mounted) context.snack(guildErrorText(e), error: true);
    }
  }

  Future<void> _borrow(StudListing s) async {
    final breeding = BreedingController();
    final mine = await _pickMonster(
      'Breed ${_speciesName(s.speciesId)} ${s.gender.symbol} with…',
      (c) =>
          c.speciesId == s.speciesId &&
          c.gender != s.gender &&
          !c.isKo &&
          !c.isHealing &&
          !CreaturesController().breedingIds.contains(c.id),
    );
    if (mine == null || !mounted) return;
    final ok = await confirmDialog(
      context,
      title: 'Borrow ${s.name}?',
      body:
          '${s.ownerName} keeps ${s.name}; you breed with a copy of its genes '
          'once. It costs ${s.fee} gold, paid to ${s.ownerName}, plus the usual '
          'breeding supplies.',
      confirmLabel: 'Borrow · ${s.fee} gold',
      cancelLabel: 'Cancel',
    );
    if (!ok || !mounted) return;
    setState(() => _busy = true);
    final err = await breeding.startWithLoan(mine, s);
    if (!mounted) return;
    setState(() => _busy = false);
    if (err == null) Feel.sfx(Sfx.breedStart, haptic: FeelHaptic.light);
    context.snack(
      err ?? 'Breeding started with ${s.name}.',
      error: err != null,
    );
    await GuildStuds.instance.refresh();
  }

  String _rest(DateTime end) {
    final d = end.difference(DateTime.now());
    return d.inHours >= 1 ? 'rests ${d.inHours} h' : 'rests ${d.inMinutes.clamp(1, 59)} min';
  }

  Widget _boardTab() {
    final st = GuildStuds.instance;
    final mine = st.mine;
    final others = st.others;
    return Row(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Expanded(
          flex: 3,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              socialSection(
                'Breeding partners',
                trailing: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    gt('loans ', size: 10.5, dim: true),
                    pips(st.used, st.limit, size: 9),
                  ],
                ),
              ),
              Expanded(
                child: others.isEmpty
                    ? socialHint('Nobody has listed a monster yet.')
                    : _paged([
                          for (final s in others)
                            Padding(
                              padding: const EdgeInsets.only(bottom: 6),
                              child: socialRow(
                                height: 64,
                                child: Row(
                                  children: [
                                    Container(
                                      width: _compact ? 40 : 52,
                                      height: _compact ? 40 : 52,
                                      decoration: BoxDecoration(
                                        color: UiPalette.well,
                                        borderRadius: vr(8),
                                      ),
                                      child: monsterPicture(
                                        kSpeciesDefs[s.speciesId]?.stageAt(0).imageUrl,
                                        _compact ? 40 : 52,
                                      ),
                                    ),
                                    SizedBox(width: _compact ? 6 : 10),
                                    Expanded(
                                      child: Column(
                                        mainAxisAlignment: MainAxisAlignment.center,
                                        crossAxisAlignment: CrossAxisAlignment.start,
                                        children: [
                                          gt(
                                            '${s.name} ${s.gender.symbol} · Lv ${s.level}',
                                            size: 13,
                                            lines: 1,
                                          ),
                                          gt(
                                            'from ${s.ownerName} · '
                                            '${s.isResting ? _rest(s.readyAt) : 'ready'}',
                                            size: 10,
                                            dim: true,
                                            lines: 1,
                                          ),
                                          const SizedBox(height: 3),
                                          Row(
                                            children: [
                                              Flexible(
                                                child: gChip(
                                                  '${_speciesName(s.speciesId)} · ${s.rarity.label}',
                                                  size: 9.5,
                                                ),
                                              ),
                                            ],
                                          ),
                                        ],
                                      ),
                                    ),
                                    Column(
                                      mainAxisAlignment: MainAxisAlignment.center,
                                      crossAxisAlignment: CrossAxisAlignment.end,
                                      children: [
                                        Row(
                                          children: [
                                            const GameIcon('coin', size: 14),
                                            const SizedBox(width: 4),
                                            goldText('${s.fee}', size: 13),
                                          ],
                                        ),
                                        const SizedBox(height: 4),
                                        s.isResting
                                            ? const TileButton('Resting', height: 30, onTap: null)
                                            : TileButton(
                                                'Borrow',
                                                height: 30,
                                                onTap: _busy || st.used >= st.limit
                                                    ? null
                                                    : () => _borrow(s),
                                              ),
                                      ],
                                    ),
                                  ],
                                ),
                              ),
                            ),
                        ],
                      ),
              ),
            ],
          ),
        ),
        const SizedBox(width: 14),
        Expanded(
          flex: 2,
          child: flexTile(
            pad: const EdgeInsets.all(12),
            child: KitMinHeight(
              minHeight: 250,
              child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                socialSection(
                  'Yours',
                  trailing: goldText('${mine.length} / $kStudMaxListed', size: 11),
                ),
                for (final s in mine)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 6),
                    child: Row(
                      children: [
                        Container(
                          width: 36,
                          height: 36,
                          decoration: BoxDecoration(
                            color: UiPalette.well,
                            borderRadius: vr(6),
                          ),
                          child: monsterPicture(
                            kSpeciesDefs[s.speciesId]?.stageAt(0).imageUrl,
                            36,
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              gt('${s.name} ${s.gender.symbol} · Lv ${s.level}', size: 12, lines: 1),
                              gt(
                                '${s.isResting ? _rest(s.readyAt) : 'ready'} · ${s.fee} gold',
                                size: 10,
                                dim: true,
                                lines: 1,
                              ),
                            ],
                          ),
                        ),
                        GlyphButton(
                          Icons.delete_outline,
                          size: 30,
                          tooltip: 'Take off',
                          onTap: () => GuildStuds.instance.unlist(s.creatureId),
                        ),
                      ],
                    ),
                  ),
                if (mine.length < kStudMaxListed)
                  Container(
                    height: 40,
                    alignment: Alignment.center,
                    decoration: BoxDecoration(
                      borderRadius: vr(8),
                      border: Border.all(color: UiPalette.tan.withValues(alpha: 0.5)),
                    ),
                    child: gt('free slot', size: 11, color: UiPalette.textFaint),
                  ),
                const Spacer(),
                if (mine.length < kStudMaxListed)
                  GoldButton('List a monster', expand: true, onTap: _listMonster),
                const SizedBox(height: 6),
                gt(
                  'A mate breeds with a copy of the monster’s genes once; it '
                  'stays with you, rests 12 hours, and you earn the fee. '
                  'Legendaries cannot be listed.',
                  size: 9.5,
                  color: UiPalette.textFaint,
                  align: TextAlign.center,
                ),
              ],
            ),
            ),
          ),
        ),
      ],
    );
  }

  // Overview: level, bonuses, weekly quests ----------------

  String _pct(double f) => '+${(f * 100).round()}%';

  Widget _overviewTab() {
    final g = _guild!;
    final lv = g.level.clamp(1, kGuildLevelPoints.length);
    final maxed = lv >= kGuildLevelPoints.length;
    final from = kGuildLevelPoints[lv - 1];
    final to = maxed ? from : kGuildLevelPoints[lv];
    final frac = maxed ? 1.0 : ((g.points - from) / (to - from)).clamp(0.0, 1.0);
    final now = kGuildBonusByLevel[lv - 1];
    final next = maxed ? now : kGuildBonusByLevel[lv];
    final left = _questsEnd?.difference(DateTime.now());
    final marks = _daily.fold<int>(0, (a, q) => q.paid ? a : a + q.reward);

    Widget perk(String iconName, String name) => Expanded(
      child: flexTile(
        pad: const EdgeInsets.fromLTRB(10, 10, 10, 9),
        child: Column(
          children: [
            GameIcon(iconName, size: 28),
            const SizedBox(height: 4),
            goldText(_pct(now), size: 17),
            gt(name, size: 10.5, dim: true, align: TextAlign.center),
            const SizedBox(height: 4),
            gt(
              maxed ? 'top level' : 'next ${_pct(next)}',
              size: 9.5,
              color: UiPalette.textFaint,
            ),
          ],
        ),
      ),
    );

    Widget quest(String title, int p, int goal, String reward, bool done) =>
        Padding(
          padding: const EdgeInsets.only(bottom: 5),
          child: socialRow(
            height: 46,
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Row(
                  children: [
                    Expanded(child: gt(title, size: 12.5, lines: 1)),
                    gt(
                      done ? 'Done · $reward' : '$p / $goal · $reward',
                      size: 10.5,
                      color: done ? UiPalette.better : UiPalette.textSoft,
                    ),
                  ],
                ),
                const SizedBox(height: 5),
                VoxelBar(
                  value: goal <= 0 ? 0 : (p / goal).clamp(0.0, 1.0),
                  height: 8,
                  block: 8,
                  color: done ? UiPalette.better : UiPalette.gold,
                ),
              ],
            ),
          ),
        );

    return Row(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Expanded(
          flex: 5,
          child: ListView(
            children: [
              flexTile(
                pad: const EdgeInsets.all(14),
                child: Row(
                  children: [
                    CrestView(g.crest, size: 74),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              goldText('Level $lv', size: 20),
                              const SizedBox(width: 8),
                              Flexible(
                                child: Align(
                                  alignment: Alignment.centerRight,
                                  child: gChip(g.isOpen ? 'Open to everyone' : 'By request'),
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 8),
                          VoxelBar(value: frac, height: 11, block: 8, color: UiPalette.gold),
                          const SizedBox(height: 5),
                          gt(
                            maxed
                                ? '${g.points} points · top level'
                                : '${g.points} / $to points · ${to - g.points} to Level ${lv + 1}',
                            size: 10.5,
                            dim: true,
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 10),
              socialSection('Every member gets'),
              Row(
                children: [
                  perk('hammer', 'Build speed'),
                  const SizedBox(width: 8),
                  perk('tree', 'Wood & stone'),
                  const SizedBox(width: 8),
                  perk('star', 'Battle XP'),
                ],
              ),
              socialHint(
                'Helping a guild mate earns a point; a finished quest earns '
                '${GuildQuest.reward}. Points raise the guild level.',
              ),
            ],
          ),
        ),
        const SizedBox(width: 14),
        Expanded(
          flex: 6,
          child: ListView(
            children: [
              socialSection(
                'Today’s quests',
                trailing: marks > 0
                    ? Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          const GameIcon('medal', size: 14),
                          const SizedBox(width: 4),
                          goldText('$marks marks to win', size: 10.5),
                        ],
                      )
                    : null,
              ),
              if (_daily.isEmpty)
                socialHint('No daily quests yet — check back soon.'),
              for (final q in _daily)
                quest(q.title, q.progress, q.goal, '+${q.reward} marks', q.paid),
              socialHint(
                'Marks pay for tower fights. They also come back by '
                'themselves, one an hour.',
              ),
              socialSection(
                'This week',
                trailing: left == null
                    ? null
                    : gt(
                        left.inDays >= 1
                            ? 'ends in ${left.inDays} d'
                            : '${left.inHours.clamp(0, 99)} h left',
                        size: 10.5,
                        dim: true,
                      ),
              ),
              if (_quests.isEmpty)
                socialHint('No quests yet — check back soon.'),
              for (final q in _quests)
                quest(q.title, q.progress, q.goal, '+${GuildQuest.reward} points', q.rewarded),
            ],
          ),
        ),
      ],
    );
  }

  // Members ------------------------------------------------

  String? _selMember;
  String _memberFilter = 'a';

  /// What the member detail shows about a player: the week's tower floors and
  /// boss damage, from the two boards (read-only, no rewards are claimed).
  Future<void> _loadMemberStats() async {
    final tower = await GuildTower.board();
    final boss = await GuildBoss.board();
    if (!mounted) return;
    setState(() {
      _towerBoard = tower;
      _bossBoard = boss;
    });
  }

  String _since(DateTime t) {
    final d = DateTime.now().difference(t);
    if (d.inDays >= 60) return '${d.inDays ~/ 30} months ago';
    if (d.inDays >= 1) return '${d.inDays} d ago';
    if (d.inHours >= 1) return '${d.inHours} h ago';
    return 'today';
  }

  Widget _roleChip(GuildRole r) => r == GuildRole.leader
      ? goldChip(r.label)
      : gChip(r.label);

  Widget _membersTab() {
    final officers = _members.where((m) => m.role != GuildRole.member).length;
    final list = _members
        .where(
          (m) => _memberFilter == 'a' || m.role != GuildRole.member,
        )
        .toList();
    final sel = _members.firstWhere(
      (m) => m.userId == _selMember,
      orElse: () => _members.firstWhere(
        (m) => m.userId == _myId,
        orElse: () => _members.first,
      ),
    );
    return Row(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                children: [
                  KitTabs<String>(
                    items: [
                      ('a', 'All ${_members.length}'),
                      ('o', 'Officers $officers'),
                    ],
                    value: _memberFilter,
                    onChanged: (v) => setState(() => _memberFilter = v),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              Expanded(
                child: _paged([
                    for (final m in list)
                      Padding(
                        padding: const EdgeInsets.only(bottom: 5),
                        child: _memberRow(m, on: m.userId == sel.userId),
                      ),
                  ],
                ),
              ),
            ],
          ),
        ),
        const SizedBox(width: 14),
        SizedBox(width: _side(232), child: _memberDetail(sel)),
      ],
    );
  }

  Widget _memberRow(GuildMember m, {required bool on}) {
    final mine = m.userId == _myId;
    return socialRow(
      height: 46,
      lit: on,
      onTap: () => setState(() => _selMember = m.userId),
      child: Row(
        children: [
          SocialAvatar(m.name, size: 32),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Flexible(child: gt(mine ? '${m.name} (you)' : m.name, size: 13, lines: 1)),
                    if (m.role != GuildRole.member) ...[
                      const SizedBox(width: 6),
                      _roleChip(m.role),
                    ],
                  ],
                ),
                gt('joined ${_since(m.joinedAt)}', size: 10, dim: true),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _memberDetail(GuildMember m) {
    final mine = m.userId == _myId;
    final me = _myRole;
    final canKick =
        !mine &&
        m.role != GuildRole.leader &&
        (me == GuildRole.leader ||
            (me == GuildRole.officer && m.role == GuildRole.member));
    final floors = _towerBoard.where((r) => r.name == m.name);
    final dmg = _bossBoard.where((r) => r.name == m.name);
    Widget stat(String iconName, String label, String value) => Padding(
      padding: const EdgeInsets.only(bottom: 6),
      child: Row(
        children: [
          GameIcon(iconName, size: 16),
          const SizedBox(width: 8),
          Expanded(child: gt(label, size: 11, dim: true)),
          gt(value, size: 12),
        ],
      ),
    );
    return flexTile(
      pad: const EdgeInsets.all(12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              SocialAvatar(m.name, size: 48),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    gt(m.name, size: 16, lines: 1),
                    _roleChip(m.role),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          stat('clock', 'Joined', _since(m.joinedAt)),
          stat('flag', 'Tower, this week', floors.isEmpty ? '—' : '${floors.first.weekFloors} floors'),
          stat('skull', 'Boss damage', dmg.isEmpty ? '—' : '${dmg.first.damage}'),
          const Spacer(),
          if (me == GuildRole.leader && !mine)
            GoldButton(
              m.role == GuildRole.officer ? 'Demote' : 'Promote',
              expand: true,
              onTap: _busy
                  ? null
                  : () => _do(
                      () => _svc.setRole(
                        m.userId,
                        m.role == GuildRole.officer
                            ? GuildRole.member
                            : GuildRole.officer,
                      ),
                    ),
            ),
          if (canKick) ...[
            const SizedBox(height: 6),
            TileButton(
              'Remove',
              expand: true,
              onTap: _busy ? null : () => _kick(m),
            ),
          ],
          if (mine) TileButton('Leave guild', expand: true, onTap: _busy ? null : _leave),
        ],
      ),
    );
  }

  Future<void> _kick(GuildMember m) async {
    final ok = await confirmDialog(
      context,
      title: 'Remove ${m.name}?',
      body: 'They leave the guild and can apply again.',
      confirmLabel: 'Remove',
      danger: true,
      cancelLabel: 'Keep',
    );
    if (ok && mounted) await _do(() => _svc.kick(m.userId));
  }

  Future<void> _leave() async {
    final onlyOne = _members.length == 1;
    final ok = await confirmDialog(
      context,
      title: 'Leave ${_guild!.name}?',
      body: onlyOne
          ? 'You are the last member: the guild will be closed.'
          : (_myRole == GuildRole.leader
                ? 'Leadership passes to your longest-standing officer.'
                : 'You can join again later.'),
      confirmLabel: 'Leave',
      danger: true,
      cancelLabel: 'Stay',
    );
    if (ok && mounted) await _do(_svc.leave, done: 'You left the guild.');
  }

  // Chat ---------------------------------------------------

  String _nameOf(String userId) => _members
      .firstWhere(
        (m) => m.userId == userId,
        orElse: () => GuildMember(
          userId: userId,
          name: 'Former member',
          role: GuildRole.member,
          joinedAt: DateTime.now(),
        ),
      )
      .name;

  String _hhmm(DateTime t) =>
      '${t.hour.toString().padLeft(2, '0')}:${t.minute.toString().padLeft(2, '0')}';

  Widget _chatTab() => Row(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Expanded(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Expanded(
              child: _chat.isEmpty
                  ? Center(child: socialHint('No messages yet. Say hello!'))
                  : ListView.builder(
                      controller: _chatScroll,
                      padding: const EdgeInsets.only(bottom: 6),
                      itemCount: _chat.length,
                      itemBuilder: (_, i) {
                        final m = _chat[i];
                        final mine = m.senderId == _myId;
                        final name = _nameOf(m.senderId);
                        final role = _members
                            .where((x) => x.userId == m.senderId)
                            .map((x) => x.role)
                            .firstOrNull;
                        return Padding(
                          padding: const EdgeInsets.only(bottom: 7),
                          child: Align(
                            alignment: mine
                                ? Alignment.centerRight
                                : Alignment.centerLeft,
                            child: Row(
                              mainAxisSize: MainAxisSize.min,
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                if (!mine) ...[
                                  SocialAvatar(name, size: 32),
                                  const SizedBox(width: 8),
                                ],
                                Flexible(
                                  child: Container(
                                    constraints: const BoxConstraints(maxWidth: 340),
                                    padding: const EdgeInsets.fromLTRB(10, 6, 10, 6),
                                    decoration: mine
                                        ? BoxDecoration(
                                            color: UiPalette.gold.withValues(alpha: 0.24),
                                            borderRadius: vr(10),
                                            border: Border.all(color: UiPalette.goldDeep),
                                          )
                                        : raisedTile(radius: 9),
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      mainAxisSize: MainAxisSize.min,
                                      children: [
                                        if (!mine)
                                          Row(
                                            mainAxisSize: MainAxisSize.min,
                                            children: [
                                              Flexible(child: goldText(name, size: 11.5, lines: 1)),
                                              if (role != null &&
                                                  role != GuildRole.member) ...[
                                                const SizedBox(width: 6),
                                                gChip(role.label, size: 9),
                                              ],
                                              const SizedBox(width: 8),
                                              gt(
                                                _hhmm(m.createdAt),
                                                size: 9.5,
                                                color: UiPalette.textFaint,
                                              ),
                                            ],
                                          ),
                                        gt(m.body, size: 12.5),
                                      ],
                                    ),
                                  ),
                                ),
                              ],
                            ),
                          ),
                        );
                      },
                    ),
            ),
            const SizedBox(height: 8),
            Row(
              children: [
                Expanded(
                  child: _field(_chatInput, 'Write to your guild', maxLength: 1000),
                ),
                const SizedBox(width: 8),
                GoldButton('Send', onTap: _sendChat),
              ],
            ),
          ],
        ),
      ),
      const SizedBox(width: 14),
      SizedBox(
        width: _side(168),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            socialSection('Members · ${_members.length}'),
            Expanded(
              child: _paged([
                  for (final m in _members)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 6),
                      child: Row(
                        children: [
                          SocialAvatar(m.name, size: 26),
                          const SizedBox(width: 8),
                          Expanded(child: gt(m.name, size: 12, lines: 1)),
                          if (m.role != GuildRole.member)
                            GameIcon(m.role == GuildRole.leader ? 'crown' : 'star', size: 14),
                        ],
                      ),
                    ),
                ],
              ),
            ),
          ],
        ),
      ),
    ],
  );

  Future<void> _sendChat() async {
    final text = _chatInput.text;
    if (text.trim().isEmpty) return;
    _chatInput.clear();
    try {
      await _svc.sendChat(_guild!.id, text);
    } catch (e) {
      if (mounted) context.snack(guildErrorText(e), error: true);
    }
  }

  // Help ---------------------------------------------------

  String _left(DateTime end) {
    final d = end.difference(DateTime.now());
    if (d.inHours >= 1) return '${d.inHours} h left';
    return '${d.inMinutes.clamp(0, 59)} min left';
  }

  Future<void> _giveHelp(GuildHelpRequest r) async {
    final res = await GuildHelp.instance.give(r);
    if (!mounted) return;
    switch (res) {
      case 'ok':
        Feel.success();
        context.snack('Helped ${r.requesterName}.');
      case 'capped':
        context.snack('That one has all the help it can take.');
      case 'expired':
        context.snack('That one is already done.');
      case 'already':
        context.snack('You already helped with that.');
      default:
        context.snack(res.replaceFirst('!', ''), error: true);
    }
    await GuildHelp.instance.refresh();
  }

  Future<void> _helpAll() async {
    var n = 0;
    for (final r in [...GuildHelp.instance.open]) {
      if (await GuildHelp.instance.give(r) == 'ok') n++;
    }
    if (!mounted) return;
    if (n > 0) Feel.success();
    context.snack(n == 0 ? 'Nothing to help with.' : 'Helped $n.');
    await GuildHelp.instance.refresh();
  }

  Widget _helpTab() {
    final open = GuildHelp.instance.open;
    final cut = (kGuildHelpFraction * 100).round();
    String iconFor(GuildHelpKind k) => switch (k) {
      GuildHelpKind.build => 'menu_build',
      GuildHelpKind.breed => 'menu_breeding',
      GuildHelpKind.heal => 'menu_healing',
    };
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        socialRow(
          height: 56,
          child: Row(
            children: [
              const GameIcon('help', size: 30),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    gt('Each help takes $cut% off the time still to run', size: 12.5, lines: 1),
                    gt(
                      'Building · breeding · healing — ask from the building or the monster',
                      size: 10,
                      dim: true,
                      lines: 1,
                    ),
                  ],
                ),
              ),
              if (open.length > 1)
                GoldButton('Help everyone · ${open.length}', onTap: _helpAll),
            ],
          ),
        ),
        const SizedBox(height: 10),
        Expanded(
          child: open.isEmpty
              ? Center(child: socialHint('Nobody is waiting for help right now.'))
              : KitPagedGrid(
                  columns: 2,
                  spacing: 10,
                  runSpacing: 10,
                  itemHeight: 120,
                  itemCount: open.length,
                  itemBuilder: (_, i) {
                    final r = open[i];
                    return flexTile(
                      pad: const EdgeInsets.fromLTRB(10, 7, 10, 7),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Row(
                            children: [
                              GameIcon(iconFor(r.kind), size: 26),
                              const SizedBox(width: 8),
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    gt(r.label, size: 12.5, lines: 1),
                                    Row(
                                      children: [
                                        SocialAvatar(r.requesterName, size: 16),
                                        const SizedBox(width: 5),
                                        Expanded(
                                          child: gt(r.requesterName, size: 10, dim: true, lines: 1),
                                        ),
                                      ],
                                    ),
                                  ],
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 6),
                          Row(
                            children: [
                              Flexible(child: gt(_left(r.expiresAt), size: 10, dim: true, lines: 1)),
                              const SizedBox(width: 6),
                              const Spacer(),
                              pips(r.helps, kGuildHelpCap, size: 6),
                            ],
                          ),
                          const Spacer(),
                          GoldButton(
                            'Help',
                            height: UiTouch.minLow - 4,
                            fontSize: 11,
                            onTap: () => _giveHelp(r),
                          ),
                        ],
                      ),
                    );
                  },
                ),
        ),
      ],
    );
  }

  // Requests -----------------------------------------------

  Widget _requestsTab() => Row(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Expanded(
        flex: 3,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            socialSection(
              'Waiting to join · ${_requests.length}',
              trailing: _requests.length > 1
                  ? TileButton(
                      'Accept all',
                      height: 28,
                      fontSize: 11,
                      onTap: _busy
                          ? null
                          : () => _do(() async {
                              for (final r in [..._requests]) {
                                await _svc.decideRequest(r.userId, accept: true);
                              }
                            }),
                    )
                  : null,
            ),
            Expanded(
              child: _requests.isEmpty
                  ? Align(
                      alignment: Alignment.topLeft,
                      child: socialHint('No one is waiting to join.'),
                    )
                  : _paged([
                        for (final r in _requests)
                          Padding(
                            padding: const EdgeInsets.only(bottom: 6),
                            child: socialRow(
                              height: 60,
                              child: Row(
                                children: [
                                  SocialAvatar(r.name, size: _compact ? 30 : 40),
                                  SizedBox(width: _compact ? 6 : 10),
                                  Expanded(
                                    child: Column(
                                      mainAxisAlignment: MainAxisAlignment.center,
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        gt(r.name, size: 13.5, lines: 1),
                                        gt('asked ${_since(r.createdAt)}', size: 10.5, dim: true),
                                      ],
                                    ),
                                  ),
                                  TileButton(
                                    'Decline',
                                    height: 34,
                                    onTap: _busy
                                        ? null
                                        : () => _do(
                                            () => _svc.decideRequest(r.userId, accept: false),
                                          ),
                                  ),
                                  const SizedBox(width: 8),
                                  GoldButton(
                                    'Accept',
                                    height: 34,
                                    onTap: _busy
                                        ? null
                                        : () => _do(
                                            () => _svc.decideRequest(r.userId, accept: true),
                                          ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                      ],
                    ),
            ),
          ],
        ),
      ),
      // The same switch lives under Manage: a COMPACT page skips this tile.
      if (!_compact) ...[
      const SizedBox(width: 14),
      Expanded(
        flex: 2,
        child: flexTile(
          pad: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              socialSection('Who can join'),
              KitSegment(
                title: 'Open',
                sub: 'anyone joins at once',
                icon: Icons.groups_2_outlined,
                selected: _guild!.isOpen,
                height: 46,
                onTap: _myRole != GuildRole.leader || _guild!.isOpen || _busy
                    ? () {}
                    : () => _do(() => _svc.update(isOpen: true)),
              ),
              const SizedBox(height: 6),
              KitSegment(
                title: 'By request',
                sub: 'officers decide',
                icon: Icons.lock_outline,
                selected: !_guild!.isOpen,
                height: 46,
                onTap: _myRole != GuildRole.leader || !_guild!.isOpen || _busy
                    ? () {}
                    : () => _do(() => _svc.update(isOpen: false)),
              ),
              const SizedBox(height: 10),
              gt(
                'Officers and the leader can accept, decline and remove plain members.',
                size: 10.5,
                dim: true,
              ),
            ],
          ),
        ),
      ),
      ],
    ],
  );

  // Manage (leader) ---------------------------------------

  late final TextEditingController _editDesc = TextEditingController(
    text: _guild?.description ?? '',
  );

  GuildCrest? _editCrest;

  bool _crestEditing = false;

  Widget _manageTab() {
    final g = _guild!;
    final crest = _editCrest ?? g.crest;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Expanded(
          child: KitMinHeight(
            minHeight: 250,
            child: Row(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              SizedBox(
                width: _side(190),
                child: flexTile(
                  pad: const EdgeInsets.all(12),
                  child: Column(
                    children: [
                      socialSection('Crest'),
                      CrestView(crest, size: 80),
                      const Spacer(),
                      TileButton(
                        _crestEditing ? 'Back' : 'Edit crest',
                        icon: Icons.edit,
                        expand: true,
                        onTap: () => setState(() {
                          _crestEditing = !_crestEditing;
                          if (!_crestEditing) _editCrest = null;
                        }),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(width: 14),
              Expanded(
                child: _crestEditing
                    ? Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Expanded(
                            child: SingleChildScrollView(
                              child: CrestCreator(
                                crest: crest,
                                showPreview: false,
                                onChanged: (c) => setState(() => _editCrest = c),
                              ),
                            ),
                          ),
                          const SizedBox(height: 6),
                          Align(
                            alignment: Alignment.centerRight,
                            child: GoldButton(
                              'Save crest',
                              onTap: _busy || _editCrest == null
                                  ? null
                                  : () async {
                                      final c = _editCrest!;
                                      await _do(
                                        () => _svc.update(crest: c),
                                        done: 'Crest saved.',
                                      );
                                      if (mounted) {
                                        setState(() {
                                          _editCrest = null;
                                          _crestEditing = false;
                                        });
                                      }
                                    },
                            ),
                          ),
                        ],
                      )
                    : Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          socialSection(
                            'Description',
                            trailing: gt(
                              '${_editDesc.text.length} / 280',
                              size: 10,
                              color: UiPalette.textFaint,
                            ),
                          ),
                          _field(
                            _editDesc,
                            'Describe your guild',
                            maxLength: 280,
                            maxLines: 3,
                            onChanged: (_) => setState(() {}),
                          ),
                          const SizedBox(height: 10),
                          Row(
                            children: [
                              Expanded(
                                child: KitSegment(
                                  title: 'Open',
                                  sub: 'anyone joins',
                                  icon: Icons.groups_2_outlined,
                                  selected: g.isOpen,
                                  height: 46,
                                  onTap: g.isOpen || _busy
                                      ? () {}
                                      : () => _do(() => _svc.update(isOpen: true)),
                                ),
                              ),
                              const SizedBox(width: 8),
                              Expanded(
                                child: KitSegment(
                                  title: 'By request',
                                  sub: 'officers decide',
                                  icon: Icons.lock_outline,
                                  selected: !g.isOpen,
                                  height: 46,
                                  onTap: !g.isOpen || _busy
                                      ? () {}
                                      : () => _do(() => _svc.update(isOpen: false)),
                                ),
                              ),
                            ],
                          ),
                          const Spacer(),
                          Align(
                            alignment: Alignment.centerRight,
                            child: GoldButton(
                              'Save description',
                              onTap: _busy
                                  ? null
                                  : () => _do(
                                      () => _svc.update(description: _editDesc.text),
                                      done: 'Saved.',
                                    ),
                            ),
                          ),
                        ],
                      ),
              ),
            ],
          ),
          ),
        ),
        const SizedBox(height: 10),
        socialRow(
          height: 54,
          child: Row(
            children: [
              const GameIcon('warning', size: 22),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    gt(
                      'Leaving hands the guild to your longest-standing officer',
                      size: 12,
                      lines: 1,
                    ),
                    gt(
                      'Promote officers from the Members page first.',
                      size: 10,
                      dim: true,
                    ),
                  ],
                ),
              ),
              GoldButton('Leave guild', danger: true, onTap: _busy ? null : _leave),
            ],
          ),
        ),
      ],
    );
  }
}
