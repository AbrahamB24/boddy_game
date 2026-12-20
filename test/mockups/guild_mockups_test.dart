import 'package:flutter/material.dart' hide Text;
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/core/theme/kit_buttons.dart';
import 'package:boddygame/core/theme/kit_inputs.dart';
import 'package:boddygame/core/theme/ui_kit.dart';
import 'package:boddygame/core/theme/voxel_kit.dart' show vr;
import 'package:boddygame/features/guild/guild_crest.dart';

import 'mk.dart';
import 'shot.dart';

// ── 0a · No guild yet ───────────────────────────────────────────────────────

Widget guildRow(int shape, int pat, int sym, int c1, int c2, String name, String sub, String desc, Widget action, {int members = 30}) => tile(
  height: 58,
  child: Row(
    children: [
      crest(shape, pat, sym, c1, c2, 34),
      gapw(12),
      Expanded(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            t(name, size: 13.5),
            t(desc, size: 10.5, dim: true, lines: 1),
          ],
        ),
      ),
      SizedBox(
        width: 120,
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            t(sub, size: 10.5, dim: true),
            gap(4),
            bar(members / 50, h: 7),
          ],
        ),
      ),
      gapw(12),
      action,
    ],
  ),
);

Widget noGuildPage() => MenuScaffold(
  title: 'Guilds',
  trailing: KitReadout('No guild yet'),
  child: Padding(
    padding: const EdgeInsets.fromLTRB(14, 12, 14, 12),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SizedBox(
          width: 268,
          child: flexTile(
            pad: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Center(child: crest(0, 4, 1, 5, 2, 62, c3: 2)),
                gap(8),
                t('Found your own guild', size: 15, align: TextAlign.center),
                gap(10),
                for (final b in const [
                  ('help', 'Shorten every build, breed and heal'),
                  ('flag', 'Climb the endless tower'),
                  ('skull', 'Beat the weekly boss together'),
                  ('paw', 'Borrow breeding partners'),
                ])
                  Padding(
                    padding: const EdgeInsets.only(bottom: 7),
                    child: Row(children: [icon(b.$1, size: 18), gapw(8), Expanded(child: t(b.$2, size: 11, dim: true))]),
                  ),
                const Spacer(),
                GoldButton('Found a guild', expand: true, onTap: () {}),
              ],
            ),
          ),
        ),
        gapw(16),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(children: [
                Expanded(child: input('Search by name', leading: Icons.travel_explore)),
                gapw(10),
                KitTabs<String>(
                  items: const [('a', 'All'), ('o', 'Open'), ('r', 'By request')],
                  value: 'a',
                  onChanged: (_) {},
                ),
              ]),
              gap(10),
              Expanded(
                child: noScroll([
                  guildRow(0, 4, 1, 5, 2, 'Nightowls', 'Level 4 · 37/50', 'Calm evenings, tower runs at 9pm', TileButton('Join', height: 34, onTap: () {}), members: 37),
                  guildRow(2, 5, 5, 0, 2, 'Red Hearth', 'Level 7 · 50/50', 'Breeders. Top 3 for six weeks', chip('Full'), members: 50),
                  guildRow(1, 7, 3, 3, 9, 'Moss & Stone', 'Level 2 · 12/50', 'New and friendly — all welcome', TileButton('Request', height: 34, onTap: () {}), members: 12),
                  guildRow(3, 2, 7, 6, 8, 'Tidecallers', 'Level 5 · 28/50', 'Boss hunters, daily helpers', TileButton('Join', height: 34, onTap: () {}), members: 28),
                ], gapH: 6),
              ),
            ],
          ),
        ),
      ],
    ),
  ),
);

// ── 0b · Found a guild ──────────────────────────────────────────────────────

Widget swatch(int c, {bool on = false}) => Container(
  width: 24,
  height: 24,
  margin: const EdgeInsets.only(right: 4),
  decoration: BoxDecoration(
    color: kCrestColors[c],
    border: Border.all(color: on ? UiPalette.gold : UiPalette.tanShadow, width: on ? 3 : 1.5),
  ),
);

Widget pick(Widget child, {bool on = false, double s = 38}) => Container(
  width: s,
  height: s,
  margin: const EdgeInsets.only(right: 5),
  alignment: Alignment.center,
  decoration: on ? selectedTab() : raisedTile(radius: 9),
  child: child,
);

Widget pickRow(String label, List<Widget> kids) => Padding(
  padding: const EdgeInsets.only(bottom: 8),
  child: Row(
    crossAxisAlignment: CrossAxisAlignment.center,
    children: [
      SizedBox(width: 64, child: t(label.toUpperCase(), size: 10, c: UiPalette.accent)),
      Expanded(child: Wrap(runSpacing: 5, children: kids)),
    ],
  ),
);

Widget foundPage() => MenuScaffold(
  title: 'Found a guild',
  child: Padding(
    padding: const EdgeInsets.fromLTRB(14, 12, 14, 12),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SizedBox(
          width: 300,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              flexTile(
                pad: const EdgeInsets.all(12),
                child: Row(children: [
                  crest(0, 4, 1, 5, 2, 70),
                  gapw(14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        t('Nightowls', size: 19),
                        t('Level 1 · 1/50 members', size: 10.5, dim: true),
                        gap(6),
                        goodChip('name is free'),
                      ],
                    ),
                  ),
                ]),
              ),
              gap(10),
              input('Guild name (3–24 characters)', text: 'Nightowls'),
              gap(8),
              Container(
                height: 66,
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(color: UiPalette.well, borderRadius: vr(8)),
                child: t('Calm evenings, tower runs at 9pm', size: 12.5),
              ),
              const Spacer(),
              Row(children: [
                Expanded(child: KitSegment(title: 'Open', sub: 'anyone joins', icon: Icons.groups_2_outlined, selected: true, onTap: () {}, height: 44)),
                gapw(8),
                Expanded(child: KitSegment(title: 'By request', sub: 'you decide', icon: Icons.lock_outline, selected: false, onTap: () {}, height: 44)),
              ]),
            ],
          ),
        ),
        gapw(16),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              section('Crest', trailing: TileButton('Surprise me', icon: Icons.restart_alt, height: 30, onTap: () {})),
              Expanded(
                child: noScroll([
                  pickRow('Shape', [for (var i = 0; i < 4; i++) pick(crest(i, 4, 1, 5, 2, 26), on: i == 0, s: 44)]),
                  pickRow('Pattern', [for (var i = 0; i < 8; i++) pick(crest(0, i, 1, 5, 2, 22), on: i == 4, s: 36)]),
                  pickRow('Symbol', [for (var i = 0; i < 12; i++) pick(crest(0, 1, i, 5, 2, 20), on: i == 1, s: 32)]),
                  pickRow('Colours', [
                    KitTabs<String>(
                      items: const [('f', 'Field'), ('p', 'Pattern'), ('s', 'Symbol')],
                      value: 'f',
                      onChanged: (_) {},
                      height: 30,
                    ),
                  ]),
                  Padding(
                    padding: const EdgeInsets.only(left: 64),
                    child: Wrap(runSpacing: 4, children: [for (var i = 0; i < 12; i++) swatch(i, on: i == 5)]),
                  ),
                ], gapH: 0),
              ),
              Row(children: [
                const Spacer(),
                TileButton('Cancel', onTap: () {}),
                gapw(8),
                GoldButton('Found it', onTap: () {}),
              ]),
            ],
          ),
        ),
      ],
    ),
  ),
);

// ── 1 · Guild overview ──────────────────────────────────────────────────────

Widget perk(String ic, String name, String now, String next) => Expanded(
  child: flexTile(
    pad: const EdgeInsets.fromLTRB(10, 10, 10, 9),
    child: Column(
      children: [
        icon(ic, size: 28),
        gap(4),
        t(now, size: 17, c: UiPalette.goldInk),
        t(name, size: 10.5, dim: true, align: TextAlign.center),
        gap(4),
        t('next $next', size: 9.5, c: UiPalette.textFaint),
      ],
    ),
  ),
);

Widget quest(String title, int p, int g, String reward, {bool done = false}) => tile(
  height: 46,
  child: Column(
    mainAxisAlignment: MainAxisAlignment.center,
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Row(children: [
        Expanded(child: t(title, size: 12.5)),
        t(done ? 'Done · $reward' : '$p / $g · $reward', size: 10.5, c: done ? UiPalette.better : UiPalette.textSoft),
      ]),
      gap(5),
      bar(p / g, color: done ? UiPalette.better : UiPalette.gold, h: 8),
    ],
  ),
);

Widget overviewPage() => guildShell(
  'overview',
  Row(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Expanded(
        flex: 5,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            flexTile(
              pad: const EdgeInsets.all(14),
              child: Row(children: [
                crest(0, 4, 1, 5, 2, 74),
                gapw(14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(children: [
                        t('Level 4', size: 20, c: UiPalette.goldInk),
                        const Spacer(),
                        chip('Open to everyone'),
                      ]),
                      gap(8),
                      bar(0.74, h: 11),
                      gap(5),
                      t('620 / 700 points · 80 to Level 5', size: 10.5, dim: true),
                    ],
                  ),
                ),
              ]),
            ),
            gap(10),
            section('Every member gets'),
            Row(children: [
              perk('hammer', 'Build speed', '+4%', '+5%'),
              gapw(8),
              perk('tree', 'Wood & stone', '+4%', '+5%'),
              gapw(8),
              perk('star', 'Battle XP', '+4%', '+5%'),
            ]),
            const Spacer(),
            Row(children: [
              Expanded(child: t('Points come from helping, quests and the boss.', size: 10.5, dim: true)),
            ]),
          ],
        ),
      ),
      gapw(14),
      Expanded(
        flex: 6,
        child: noScroll([
          section('Today’s quests', trailing: Row(mainAxisSize: MainAxisSize.min, children: [icon('medal', size: 14), gapw(4), t('7 marks', size: 10.5, c: UiPalette.goldInk)])),
          quest('Help 3 guild mates', 2, 3, '+2 marks'),
          quest('Win 2 battles', 2, 2, '+2 marks', done: true),
          quest('Climb the tower once', 0, 1, '+1 mark'),
          gap(4),
          section('This week', trailing: t('ends in 3 d 4 h', size: 10.5, dim: true)),
          quest('Together: 40 helps', 27, 40, '+10 points'),
          quest('Together: 5 boss fights', 5, 5, '+10 points', done: true),
        ], gapH: 5),
      ),
    ],
  ),
);

// ── 2 · Tower ───────────────────────────────────────────────────────────────

Widget foe(String sp, int st, String name, String elem) => Expanded(
  child: Container(
    height: 100,
    padding: const EdgeInsets.fromLTRB(6, 3, 6, 3),
    decoration: raisedTile(radius: 9),
    child: Column(
      children: [
        Expanded(child: mon(sp, st, 62)),
        t(name, size: 11.5),
      ],
    ),
  ),
);

Widget towerRow(int n, String name, String sp, int st, String floors, {bool me = false}) => tile(
  height: 34,
  lit: me,
  pad: const EdgeInsets.symmetric(horizontal: 8),
  child: Row(children: [
    SizedBox(width: 20, child: t('$n', size: 11.5, dim: true)),
    face(sp, st, size: 24),
    gapw(8),
    Expanded(child: t(name, size: 12)),
    t(floors, size: 11.5, c: UiPalette.goldInk),
  ]),
);

Widget towerPage() => guildShell(
  'tower',
  Row(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Expanded(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(children: [
              t('FLOOR', size: 10, c: UiPalette.accent),
              gapw(8),
              t('14', size: 28, c: UiPalette.goldInk),
              gapw(14),
              chip('Level 12'),
              gapw(6),
              chip('Boss on floor 20'),
              const Spacer(),
              t('Best 17', size: 11, dim: true),
            ]),
            gap(8),
            SizedBox(
              height: 100,
              child: Row(children: [
                foe('turtle', 1, 'Tidewhisker', 'water'),
                gapw(8),
                foe('cat', 2, 'Nightblade', 'shadow'),
                gapw(8),
                foe('leaf', 1, 'Mossgator', 'plant'),
              ]),
            ),
            gap(8),
            Row(children: [
                Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    t('MARKS', size: 10, c: UiPalette.accent),
                    pips(7, 12, size: 12),
                    gap(4),
                    t('next one in 34 min', size: 10, c: UiPalette.better),
                  ],
                ),
                const Spacer(),
                GoldButton('Climb · floor 14', icon: Icons.flag, height: 42, fontSize: 13, onTap: () {}),
            ]),
            gap(8),
            Row(children: [
              t('THIS WEEK', size: 10, c: UiPalette.accent),
              gapw(10),
              Expanded(child: bar(14 / 25, h: 9)),
              gapw(10),
              t('14 floors', size: 11, c: UiPalette.goldInk),
            ]),
            gap(6),
            Row(children: [
              itemTile('coin', 'Gold 500', '10 · done', h: 56, lit: true),
              gapw(8),
              itemTile('medal', 'Marks', '25 floors', h: 56),
              gapw(8),
              itemTile('stone', 'Stone 100', '50 floors', h: 56),
              gapw(8),
              itemTile('fish', 'Fish 10', '50 floors', h: 56),
            ]),
          ],
        ),
      ),
      gapw(14),
      SizedBox(
        width: 200,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            section('Climbers this week'),
            Expanded(
              child: noScroll([
                towerRow(1, 'Mira', 'owl', 2, '31'),
                towerRow(2, 'Tobi', 'dragon', 1, '26'),
                towerRow(3, 'Kasimir', 'turtle', 2, '19'),
                towerRow(4, 'You', 'phoenix', 1, '14', me: true),
                towerRow(5, 'Fenja', 'phoenix', 0, '9'),
                towerRow(6, 'Lorin', 'penguin', 1, '6'),
              ], gapH: 4),
            ),
          ],
        ),
      ),
    ],
  ),
);

// ── 3 · Members ─────────────────────────────────────────────────────────────

Widget memberRow(String name, String sp, int st, String role, String sub, String week, {bool on = false, bool online = false}) => tile(
  height: 46,
  lit: on,
  child: Row(children: [
    Stack(clipBehavior: Clip.none, children: [
      face(sp, st, size: 32),
      if (online)
        Positioned(
          right: -3,
          bottom: -3,
          child: Container(
            width: 10,
            height: 10,
            decoration: BoxDecoration(color: UiPalette.better, border: Border.all(color: UiPalette.tanShadow, width: 2)),
          ),
        ),
    ]),
    gapw(10),
    Expanded(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(children: [
            t(name, size: 13),
            if (role.isNotEmpty) ...[gapw(6), role == 'Leader' ? goldChip(role) : chip(role)],
          ]),
          t(sub, size: 10, dim: true),
        ],
      ),
    ),
    t(week, size: 11.5, c: UiPalette.goldInk),
  ]),
);

Widget stat(String ic, String label, String value) => Padding(
  padding: const EdgeInsets.only(bottom: 6),
  child: Row(children: [
    icon(ic, size: 16),
    gapw(8),
    Expanded(child: t(label, size: 11, dim: true)),
    t(value, size: 12),
  ]),
);

Widget membersPage() => guildShell(
  'members',
  Row(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Expanded(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(children: [
              KitTabs<String>(
                items: const [('a', 'All 37'), ('o', 'Officers 3'), ('n', 'Online 9')],
                value: 'a',
                onChanged: (_) {},
              ),
              const Spacer(),
              t('points this week', size: 10, c: UiPalette.textFaint),
            ]),
            gap(8),
            Expanded(
              child: noScroll([
                memberRow('Edda', 'penguin', 2, 'Leader', 'online', '412', online: true),
                memberRow('Mira', 'owl', 2, 'Officer', 'online', '388', on: true, online: true),
                memberRow('Tobi', 'dragon', 1, 'Officer', '2 h ago', '301'),
                memberRow('Kasimir', 'turtle', 2, '', 'online', '256', online: true),
                memberRow('You', 'phoenix', 1, '', 'online', '190', online: true),
                memberRow('Fenja', 'phoenix', 0, '', 'Yesterday', '64'),
              ], gapH: 5),
            ),
          ],
        ),
      ),
      gapw(14),
      SizedBox(
        width: 232,
        child: flexTile(
          pad: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(children: [
                face('owl', 2, size: 48),
                gapw(10),
                Expanded(
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    t('Mira', size: 16),
                    chip('Officer'),
                  ]),
                ),
              ]),
              gap(10),
              stat('flag', 'Tower best', 'Floor 17'),
              stat('skull', 'Boss damage', '14.2k'),
              stat('help', 'Helps given', '41'),
              stat('clock', 'Joined', '3 months ago'),
              const Spacer(),
              Row(children: [
                Expanded(child: TileButton('Message', onTap: () {})),
                gapw(6),
                Expanded(child: TileButton('Visit', onTap: () {})),
              ]),
              gap(6),
              Row(children: [
                Expanded(child: GoldButton('Promote', onTap: () {})),
                gapw(6),
                Expanded(child: TileButton('Remove', onTap: () {})),
              ]),
            ],
          ),
        ),
      ),
    ],
  ),
);

// ── 4 · Chat ────────────────────────────────────────────────────────────────

Widget msg(String name, String sp, int st, String role, String text, String time, {bool mine = false}) => Align(
  alignment: mine ? Alignment.centerRight : Alignment.centerLeft,
  child: Row(
    mainAxisSize: MainAxisSize.min,
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      if (!mine) ...[face(sp, st, size: 32), gapw(8)],
      ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 320),
        child: Container(
          padding: const EdgeInsets.fromLTRB(10, 6, 10, 6),
          decoration: mine
              ? BoxDecoration(color: UiPalette.gold.withValues(alpha: 0.24), borderRadius: vr(10), border: Border.all(color: UiPalette.goldDeep))
              : raisedTile(radius: 9),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              if (!mine)
                Row(mainAxisSize: MainAxisSize.min, children: [
                  t(name, size: 11.5, c: UiPalette.goldInk),
                  if (role.isNotEmpty) ...[gapw(6), chip(role, size: 9)],
                  gapw(8),
                  t(time, size: 9.5, c: UiPalette.textFaint),
                ]),
              t(text, size: 12.5),
            ],
          ),
        ),
      ),
    ],
  ),
);

Widget chatPage() => guildShell(
  'chat',
  Row(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Expanded(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Expanded(
              child: noScroll([
                Center(child: t('— Fenja joined the guild —', size: 10, c: UiPalette.textFaint)),
                msg('Edda', 'penguin', 2, 'Leader', 'Boss resets tonight, three tries each!', '19:02'),
                msg('Tobi', 'dragon', 1, 'Officer', 'On it. Anyone want a quick tower run?', '19:04'),
                tile(
                  height: 48,
                  warm: true,
                  child: Row(children: [
                    icon('menu_build', size: 26),
                    gapw(10),
                    Expanded(child: Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.start, children: [
                      t('Kasimir asks for help', size: 12.5),
                      t('Quarry to Level 3 · 2 h 10 min left', size: 10, dim: true),
                    ])),
                    GoldButton('Help', height: 32, onTap: () {}),
                  ]),
                ),
                msg('You', '', 0, '', 'Count me in, give me 5 minutes', '19:05', mine: true),
              ], gapH: 7),
            ),
            gap(8),
            Row(children: [
              Expanded(child: input('Write to your guild')),
              gapw(8),
              GoldButton('Send', onTap: () {}),
            ]),
          ],
        ),
      ),
      gapw(14),
      SizedBox(
        width: 168,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            section('Online · 9'),
            Expanded(
              child: noScroll([
                for (final m in const [
                  ('Edda', 'penguin', 2),
                  ('Mira', 'owl', 2),
                  ('Tobi', 'dragon', 1),
                  ('Kasimir', 'turtle', 2),
                  ('Fenja', 'phoenix', 0),
                  ('Lorin', 'penguin', 1),
                ])
                  Row(children: [
                    face(m.$2, m.$3, size: 26),
                    gapw(8),
                    Expanded(child: t(m.$1, size: 12)),
                    Container(width: 8, height: 8, color: UiPalette.better),
                  ]),
              ], gapH: 6),
            ),
          ],
        ),
      ),
    ],
  ),
);

// ── 5 · Help ────────────────────────────────────────────────────────────────

Widget helpCard(String ic, String what, String who, String sp, int st, double frac, String left, String after, int helped, {bool mine = false}) => Expanded(
  child: flexTile(
    pad: const EdgeInsets.fromLTRB(10, 7, 10, 7),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(children: [
          icon(ic, size: 26),
          gapw(8),
          Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            t(what, size: 12.5, lines: 1),
            Row(children: [face(sp, st, size: 16), gapw(5), t(who, size: 10, dim: true)]),
          ])),
          pips(helped, 5, size: 8),
        ]),
        gap(5),
        bar(frac, h: 8, color: UiPalette.tan),
        gap(4),
        Row(children: [
          t(left, size: 10, dim: true),
          const Spacer(),
          t('then $after', size: 10, c: UiPalette.better),
        ]),
        gap(6),
        mine
            ? TileButton('Already helped', height: 28, fontSize: 11, onTap: null)
            : GoldButton('Help', height: 28, fontSize: 11, onTap: () {}),
      ],
    ),
  ),
);

Widget helpPage() => guildShell(
  'help',
  Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      tile(
        height: 56,
        child: Row(children: [
          icon('help', size: 30),
          gapw(10),
          Expanded(child: Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.start, children: [
            t('Each help takes 5% off the time still to run', size: 12.5),
            t('Building · breeding · hatching · healing', size: 10, dim: true),
          ])),
          GoldButton('Help everyone · 4', onTap: () {}),
        ]),
      ),
      gap(10),
      Expanded(
        child: Column(children: [
          Expanded(
            child: Row(children: [
              helpCard('menu_build', 'Quarry to Level 3', 'Kasimir', 'turtle', 2, 0.55, '2 h 10 min', '2 h 03 min', 2),
              gapw(10),
              helpCard('menu_breeding', 'Breeding · Flare + Gale', 'Tobi', 'dragon', 1, 0.3, '5 h 40 min', '5 h 22 min', 4),
            ]),
          ),
          gap(10),
          Expanded(
            child: Row(children: [
              helpCard('menu_hatchery', 'Hatching a legendary egg', 'Mira', 'owl', 2, 0.8, '48 min', '46 min', 1),
              gapw(10),
              helpCard('menu_healing', 'Healing Hut · 3 monsters', 'Fenja', 'phoenix', 0, 0.2, '12 min', '11 min', 5, mine: true),
            ]),
          ),
        ]),
      ),
    ],
  ),
);

// ── 6 · Board (stud market) ─────────────────────────────────────────────────

Widget studRow(String sp, int st, String name, String owner, String power, String ready, String fee, Widget action) => tile(
  height: 64,
  child: Row(children: [
    Container(
      width: 52,
      height: 52,
      decoration: BoxDecoration(color: UiPalette.well, borderRadius: vr(8)),
      child: mon(sp, st, 52),
    ),
    gapw(10),
    Expanded(
      child: Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.start, children: [
        t(name, size: 13),
        t('from $owner · $ready', size: 10, dim: true),
        gap(3),
        Row(children: [chip('Gene power $power', size: 9.5)]),
      ]),
    ),
    Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.end, children: [
      Row(children: [icon('coin', size: 14), gapw(4), t(fee, size: 13, c: UiPalette.goldInk)]),
      gap(4),
      action,
    ]),
  ]),
);

Widget boardPage() => guildShell(
  'board',
  Row(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Expanded(
        flex: 3,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            section('Breeding partners', trailing: Row(mainAxisSize: MainAxisSize.min, children: [t('loans today ', size: 10.5, dim: true), pips(1, 3, size: 9)])),
            Expanded(
              child: noScroll([
                studRow('dragon', 2, 'Cinder · Lv 22', 'Tobi', '812', 'ready', '120', TileButton('Borrow', height: 30, onTap: () {})),
                studRow('turtle', 2, 'Tidy · Lv 19', 'Kasimir', '774', 'rests 2 h', '90', TileButton('Resting', height: 30, onTap: null)),
                studRow('owl', 1, 'Sol · Lv 15', 'Mira', '690', 'ready', '60', TileButton('Borrow', height: 30, onTap: () {})),
              ], gapH: 6),
            ),
          ],
        ),
      ),
      gapw(14),
      Expanded(
        flex: 2,
        child: flexTile(
          pad: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              section('Yours', trailing: t('2 / 3', size: 11, c: UiPalette.goldInk)),
              for (final m in const [('phoenix', 1, 'Flare · Lv 14', '120 gold'), ('penguin', 1, 'Frost · Lv 11', 'on loan')])
                Padding(
                  padding: const EdgeInsets.only(bottom: 6),
                  child: Row(children: [
                    face(m.$1, m.$2, size: 36),
                    gapw(8),
                    Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [t(m.$3, size: 12), t(m.$4, size: 10, dim: true)])),
                    GlyphButton(Icons.delete_outline, size: 30, onTap: () {}),
                  ]),
                ),
              Container(
                height: 40,
                alignment: Alignment.center,
                decoration: BoxDecoration(borderRadius: vr(8), border: Border.all(color: UiPalette.tan.withValues(alpha: 0.5))),
                child: t('free slot', size: 11, c: UiPalette.textFaint),
              ),
              const Spacer(),
              GoldButton('List a monster', expand: true, onTap: () {}),
              gap(6),
              t('Your monster stays with you — a mate breeds with a copy of its genes.', size: 9.5, c: UiPalette.textFaint, align: TextAlign.center),
            ],
          ),
        ),
      ),
    ],
  ),
);

// ── 7 · Boss ────────────────────────────────────────────────────────────────

Widget dmgRow(int n, String name, String sp, int st, String dmg, double frac, {bool me = false}) => tile(
  height: 40,
  lit: me,
  pad: const EdgeInsets.symmetric(horizontal: 8),
  child: Row(children: [
    SizedBox(width: 18, child: t('$n', size: 11.5, dim: true)),
    face(sp, st, size: 26),
    gapw(8),
    Expanded(
      child: Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Row(children: [Expanded(child: t(name, size: 11.5)), t(dmg, size: 11.5, c: UiPalette.goldInk)]),
        gap(3),
        bar(frac, h: 6, color: UiPalette.warn),
      ]),
    ),
  ]),
);

Widget bossPage() => guildShell(
  'boss',
  Row(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Expanded(
        child: flexTile(
          pad: const EdgeInsets.fromLTRB(14, 10, 14, 12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(children: [
                t('Ashen Cinderwing', size: 16),
                gapw(8),
                chip('Level 18'),
                const Spacer(),
                t('resets in 3 d 4 h', size: 10.5, dim: true),
              ]),
              Expanded(child: Center(child: mon('dragon', 2, 110))),
              Row(children: [
                t('HP', size: 10, c: UiPalette.accent),
                gapw(8),
                Expanded(child: bar(0.62, color: UiPalette.warn, h: 13)),
                gapw(8),
                t('62 %', size: 12, c: UiPalette.warn),
              ]),
              gap(8),
              Row(children: [
                Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  t('TRIES TODAY', size: 10, c: UiPalette.accent),
                  gap(4),
                  pips(2, 3, size: 13),
                ]),
                const Spacer(),
                itemTile('coin', 'Gold', 'per damage', w: 70, h: 62),
                gapw(6),
                itemTile('medal', 'Marks', 'on defeat', w: 70, h: 62),
                gapw(10),
                GoldButton('Fight · 2/3 left', icon: Icons.sports_martial_arts, height: 42, fontSize: 13, onTap: () {}),
              ]),
            ],
          ),
        ),
      ),
      gapw(14),
      SizedBox(
        width: 238,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            section('Damage this week', trailing: t('1.9M total', size: 10, dim: true)),
            Expanded(
              child: noScroll([
                dmgRow(1, 'Mira', 'owl', 2, '212k', 1),
                dmgRow(2, 'Tobi', 'dragon', 1, '188k', 0.88),
                dmgRow(3, 'Edda', 'penguin', 2, '140k', 0.66),
                dmgRow(4, 'You', 'phoenix', 1, '96k', 0.45, me: true),
                dmgRow(5, 'Kasimir', 'turtle', 2, '71k', 0.33),
                dmgRow(6, 'Lorin', 'penguin', 1, '40k', 0.19),
              ], gapH: 4),
            ),
          ],
        ),
      ),
    ],
  ),
);

// ── 8 · Guild ranking ───────────────────────────────────────────────────────

Widget rankG(int n, int sh, int pt, int sy, int c1, int c2, String name, String lv, String mem, String pts, {bool me = false}) => tile(
  height: 42,
  lit: me,
  child: Row(children: [
    SizedBox(width: 30, child: t('$n', size: 15, c: n == 1 ? UiPalette.gold : n == 2 ? UiPalette.accent : n == 3 ? UiPalette.warn : UiPalette.textSoft)),
    crest(sh, pt, sy, c1, c2, 26),
    gapw(12),
    Expanded(child: t(me ? '$name (yours)' : name, size: 13)),
    SizedBox(width: 70, child: t(lv, size: 11, dim: true)),
    SizedBox(width: 70, child: t(mem, size: 11, dim: true)),
    SizedBox(width: 70, child: t(pts, size: 12.5, c: UiPalette.goldInk, align: TextAlign.right)),
  ]),
);

Widget guildRankingPage() => guildShell(
  'ranking',
  Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Row(children: [
        KitTabs<String>(
          items: const [('p', 'Points'), ('t', 'Tower'), ('b', 'Boss')],
          value: 'p',
          onChanged: (_) {},
        ),
        const Spacer(),
        t('Top 50 guilds', size: 10.5, dim: true),
      ]),
      gap(8),
      Padding(
        padding: const EdgeInsets.fromLTRB(10, 0, 10, 4),
        child: Row(children: [
          const SizedBox(width: 72),
          Expanded(child: t('GUILD', size: 9.5, c: UiPalette.textFaint)),
          SizedBox(width: 70, child: t('LEVEL', size: 9.5, c: UiPalette.textFaint)),
          SizedBox(width: 70, child: t('MEMBERS', size: 9.5, c: UiPalette.textFaint)),
          SizedBox(width: 70, child: t('POINTS', size: 9.5, c: UiPalette.textFaint, align: TextAlign.right)),
        ]),
      ),
      Expanded(
        child: noScroll([
          rankG(1, 2, 5, 5, 0, 2, 'Red Hearth', 'Level 7', '50/50', '4 410'),
          rankG(2, 3, 2, 7, 6, 8, 'Tidecallers', 'Level 6', '44/50', '3 980'),
          rankG(3, 1, 7, 3, 3, 9, 'Moss & Stone', 'Level 6', '31/50', '3 120'),
          rankG(4, 0, 1, 9, 5, 10, 'Iron Quills', 'Level 5', '39/50', '2 760'),
          rankG(7, 0, 4, 1, 5, 2, 'Nightowls', 'Level 4', '37/50', '1 620', me: true),
        ], gapH: 5),
      ),
    ],
  ),
);

// ── 9 · Requests ────────────────────────────────────────────────────────────

Widget reqRow(String name, String sp, int st, String sub) => tile(
  height: 60,
  child: Row(children: [
    face(sp, st, size: 40),
    gapw(10),
    Expanded(child: Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.start, children: [t(name, size: 13.5), t(sub, size: 10.5, dim: true)])),
    TileButton('Decline', height: 34, onTap: () {}),
    gapw(8),
    GoldButton('Accept', height: 34, onTap: () {}),
  ]),
);

Widget requestsPage() => guildShell(
  'requests',
  Row(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Expanded(
        flex: 3,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            section('Waiting to join · 3', trailing: TileButton('Accept all', height: 28, fontSize: 11, onTap: () {})),
            reqRow('Bex', 'jelly', 1, 'Level 14 · Era II · asked 2 h ago'),
            gap(6),
            reqRow('Anouk', 'deer', 0, 'Level 6 · Era I · asked yesterday'),
            gap(6),
            reqRow('Juno', 'cat', 1, 'Level 11 · Era II · asked 2 days ago'),
          ],
        ),
      ),
      gapw(14),
      Expanded(
        flex: 2,
        child: flexTile(
          pad: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              section('Who can join'),
              KitSegment(title: 'Open', sub: 'anyone joins at once', icon: Icons.groups_2_outlined, selected: false, onTap: () {}, height: 46),
              gap(6),
              KitSegment(title: 'By request', sub: 'officers decide', icon: Icons.lock_outline, selected: true, onTap: () {}, height: 46),
              gap(10),
              t('Officers and the leader can accept, decline and remove plain members.', size: 10.5, dim: true),
            ],
          ),
        ),
      ),
    ],
  ),
);

// ── 10 · Manage ─────────────────────────────────────────────────────────────

Widget managePage() => guildShell(
  'manage',
  Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Expanded(
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            SizedBox(
              width: 190,
              child: flexTile(
                pad: const EdgeInsets.all(12),
                child: Column(
                  children: [
                    section('Crest'),
                    crest(0, 4, 1, 5, 2, 80),
                    const Spacer(),
                    TileButton('Edit crest', icon: Icons.edit, expand: true, onTap: () {}),
                  ],
                ),
              ),
            ),
            gapw(14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  section('Description', trailing: t('34 / 280', size: 10, c: UiPalette.textFaint)),
                  Container(
                    height: 74,
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(color: UiPalette.well, borderRadius: vr(8)),
                    child: t('Calm evenings, tower runs at 9pm', size: 12.5),
                  ),
                  gap(10),
                  Row(children: [
                    Expanded(child: KitSegment(title: 'Open', sub: 'anyone joins', icon: Icons.groups_2_outlined, selected: false, onTap: () {}, height: 46)),
                    gapw(8),
                    Expanded(child: KitSegment(title: 'By request', sub: 'officers decide', icon: Icons.lock_outline, selected: true, onTap: () {}, height: 46)),
                  ]),
                  const Spacer(),
                  Align(alignment: Alignment.centerRight, child: SizedBox(width: 190, child: GoldButton('Save changes', expand: true, onTap: () {}))),
                ],
              ),
            ),
          ],
        ),
      ),
      gap(10),
      tile(
        height: 54,
        child: Row(children: [
          icon('warning', size: 22),
          gapw(10),
          Expanded(child: Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.start, children: [
            t('Leaving hands the guild to your longest-standing officer', size: 12),
            t('Promote officers from the Members tab first.', size: 10, dim: true),
          ])),
          GoldButton('Leave guild', danger: true, onTap: () {}),
        ]),
      ),
    ],
  ),
);

void main() {
  testWidgets('guild mockups', (t) async {
    await shoot(t, 'g0_no_guild', noGuildPage());
    await shoot(t, 'g0_found', foundPage());
    await shoot(t, 'g1_overview', overviewPage());
    await shoot(t, 'g2_tower', towerPage());
    await shoot(t, 'g3_members', membersPage());
    await shoot(t, 'g4_chat', chatPage());
    await shoot(t, 'g5_help', helpPage());
    await shoot(t, 'g6_board', boardPage());
    await shoot(t, 'g7_boss', bossPage());
    await shoot(t, 'g8_ranking', guildRankingPage());
    await shoot(t, 'g9_requests', requestsPage());
    await shoot(t, 'g10_manage', managePage());
  });
}
