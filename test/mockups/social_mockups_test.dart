import 'package:flutter/material.dart' hide Text;
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/core/theme/kit_buttons.dart';
import 'package:boddygame/core/theme/kit_inputs.dart';
import 'package:boddygame/core/theme/ui_kit.dart';
import 'package:boddygame/core/theme/voxel_kit.dart' show vr;

import 'mk.dart';
import 'shot.dart';

// ── 1 · Chats ───────────────────────────────────────────────────────────────

Widget bubble(String s, {bool mine = false, String time = ''}) => Align(
  alignment: mine ? Alignment.centerRight : Alignment.centerLeft,
  child: ConstrainedBox(
    constraints: const BoxConstraints(maxWidth: 330),
    child: Container(
      padding: const EdgeInsets.fromLTRB(11, 7, 11, 6),
      decoration: mine
          ? BoxDecoration(
              color: UiPalette.gold.withValues(alpha: 0.24),
              borderRadius: vr(10),
              border: Border.all(color: UiPalette.goldDeep),
            )
          : raisedTile(radius: 9),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.end,
        mainAxisSize: MainAxisSize.min,
        children: [
          Align(alignment: Alignment.centerLeft, child: t(s, size: 12.5)),
          t(time, size: 9.5, c: UiPalette.textFaint),
        ],
      ),
    ),
  ),
);

Widget chatPage() => socialShell(
  pane: 'chat',
  right: Padding(
    padding: const EdgeInsets.fromLTRB(14, 12, 14, 0),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            face('owl', 2, size: 44),
            gapw(10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  t('Mira', size: 16),
                  Row(children: [
                    goodChip('online'),
                    gapw(6),
                    t('Rating 1201 · 12W 5L', size: 10.5, dim: true),
                  ]),
                ],
              ),
            ),
            TileButton('Visit city', icon: Icons.home_outlined, height: 36, onTap: () {}),
            gapw(8),
            GoldButton('Challenge', icon: Icons.sports_martial_arts, height: 36, onTap: () {}),
          ],
        ),
        hairline(gap: 8),
        Expanded(
          child: noScroll([
            bubble('Rematch tonight? I trained the owl.', time: '14:02'),
            bubble('Sure — 3 vs 3?', mine: true, time: '14:05'),
            tile(
              warm: true,
              height: 56,
              child: Row(
                children: [
                  icon('swords', size: 24),
                  gapw(10),
                  Expanded(
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        t('Mira challenged you', size: 13),
                        t('3 vs 3 · rated · 23 h left', size: 10.5, dim: true),
                      ],
                    ),
                  ),
                  TileButton('Decline', height: 34, onTap: () {}),
                  gapw(8),
                  GoldButton('Accept', height: 34, onTap: () {}),
                ],
              ),
            ),
          ]),
        ),
        gap(8),
        Row(
          children: [
            Expanded(child: input('Write to Mira')),
            gapw(8),
            GoldButton('Send', onTap: () {}),
          ],
        ),
      ],
    ),
  ),
);

// ── 2 · Friends ─────────────────────────────────────────────────────────────

Widget friendRow(String name, String sp, int st, String sub, {bool online = false, int rank = 0}) => tile(
  height: 48,
  child: Row(
    children: [
      Stack(
        clipBehavior: Clip.none,
        children: [
          face(sp, st, size: 34),
          if (online)
            Positioned(
              right: -3,
              bottom: -3,
              child: Container(
                width: 11,
                height: 11,
                decoration: BoxDecoration(
                  color: UiPalette.better,
                  border: Border.all(color: UiPalette.tanShadow, width: 2),
                ),
              ),
            ),
        ],
      ),
      gapw(10),
      Expanded(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [t(name, size: 13), t(sub, size: 10.5, dim: true, lines: 1)],
        ),
      ),
      GlyphButton(Icons.chat_bubble_outline, size: 32, onTap: () {}),
      gapw(5),
      GlyphButton(Icons.sports_martial_arts, size: 32, onTap: () {}),
      gapw(5),
      GlyphButton(Icons.home_outlined, size: 32, onTap: () {}),
    ],
  ),
);

Widget feed(String ic, String text, String when) => Padding(
  padding: const EdgeInsets.only(bottom: 9),
  child: Row(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      icon(ic, size: 18),
      gapw(8),
      Expanded(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [t(text, size: 11.5, lines: 2), t(when, size: 9.5, c: UiPalette.textFaint)],
        ),
      ),
    ],
  ),
);

Widget friendsPage() => socialShell(
  pane: 'friends',
  right: Padding(
    padding: const EdgeInsets.fromLTRB(14, 12, 14, 0),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Expanded(
          flex: 3,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(children: [
                Expanded(child: input('Find a player by name', leading: Icons.person_add_alt)),
                gapw(8),
                GoldButton('Add', onTap: () {}),
              ]),
              gap(10),
              Expanded(
                child: noScroll([
                  section('Requests · 2'),
                  tile(
                    height: 46,
                    warm: true,
                    child: Row(children: [
                      face('jelly', 1),
                      gapw(4),
                      face('deer', 0),
                      gapw(10),
                      Expanded(child: t('Bex and Anouk want to be friends', size: 12.5, lines: 1)),
                      GlyphButton(Icons.check_circle_outline, gold: true, size: 32, onTap: () {}),
                      gapw(5),
                      GlyphButton(Icons.delete_outline, size: 32, onTap: () {}),
                    ]),
                  ),
                  gap(4),
                  section('Friends · 5', trailing: t('2 online', size: 10.5, c: UiPalette.better)),
                  friendRow('Mira', 'owl', 2, 'Rating 1201 · playing now', online: true),
                  friendRow('Tobi', 'dragon', 1, 'Rating 1088 · online', online: true),
                  friendRow('Kasimir', 'turtle', 2, 'Rating 1156 · 3 h ago'),
                ], gapH: 5),
              ),
            ],
          ),
        ),
        gapw(14),
        Expanded(
          flex: 2,
          child: Container(
            padding: const EdgeInsets.all(12),
            decoration: raisedTile(radius: 9),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                section('Activity'),
                Expanded(
                  child: noScroll([
                    feed('trophy', 'Mira won against Kasimir', '12 min ago'),
                    feed('star', 'Tobi reached level 20', '1 h ago'),
                    feed('personAdd', 'Fenja is now your friend', 'Yesterday'),
                    feed('egg', 'Kasimir hatched a legendary', 'Mon'),
                  ], gapH: 0),
                ),
              ],
            ),
          ),
        ),
      ],
    ),
  ),
);

// ── 3 · PvP ─────────────────────────────────────────────────────────────────

Widget matchRow(bool win, String sp, int st, String name, String score, String delta, String when) => tile(
  height: 44,
  child: Row(
    children: [
      SizedBox(width: 52, child: win ? goodChip('WIN') : warnChip('LOSS')),
      gapw(8),
      face(sp, st, size: 30),
      gapw(10),
      Expanded(child: t(name, size: 12.5)),
      t(score, size: 11.5, dim: true),
      gapw(14),
      SizedBox(
        width: 40,
        child: t(delta, size: 13, c: win ? UiPalette.better : UiPalette.warn, align: TextAlign.right),
      ),
      gapw(12),
      SizedBox(width: 56, child: t(when, size: 10, c: UiPalette.textFaint, align: TextAlign.right)),
    ],
  ),
);

Widget pvpPage() => socialShell(
  pane: 'pvp',
  right: Padding(
    padding: const EdgeInsets.fromLTRB(14, 12, 14, 0),
    child: noScroll([
      flexTile(
        pad: const EdgeInsets.fromLTRB(14, 10, 12, 10),
        child: Row(
          children: [
            icon('trophy', size: 48),
            gapw(12),
            Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                t('RATING', size: 10, c: UiPalette.accent),
                t('1184', size: 30, c: UiPalette.goldInk),
              ],
            ),
            gapw(18),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Row(children: [
                    goldChip('Silver league'),
                    gapw(6),
                    chip('#14 of 212'),
                    const Spacer(),
                    t('12W · 5L', size: 12),
                  ]),
                  gap(8),
                  bar(12 / 17, color: UiPalette.better),
                  gap(4),
                  t('71 % wins · 3 in a row', size: 10.5, dim: true),
                ],
              ),
            ),
            gapw(14),
            GoldButton('Find opponent', icon: Icons.sports_martial_arts, onTap: () {}),
          ],
        ),
      ),
      gap(2),
      section('Incoming challenge · 1'),
      tile(
        warm: true,
        height: 54,
        child: Row(children: [
          face('owl', 2, size: 38),
          gapw(10),
          Expanded(
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [t('Mira · 1201', size: 13), t('3 vs 3 · rated · 23 h left', size: 10.5, dim: true)],
            ),
          ),
          goldChip('Waiting in the lobby'),
          gapw(10),
          TileButton('Decline', height: 34, onTap: () {}),
          gapw(8),
          GoldButton('Accept', height: 34, onTap: () {}),
        ]),
      ),
      gap(2),
      section('Last matches', trailing: t('Rating +11 this week', size: 10.5, c: UiPalette.better)),
      matchRow(true, 'turtle', 2, 'Kasimir', '3 – 1', '+14', '12 min'),
      matchRow(false, 'dragon', 1, 'Tobi', '1 – 3', '−9', 'Yesterday'),
    ], gapH: 6),
  ),
);

// ── 4 · Ranking ─────────────────────────────────────────────────────────────

Widget podium(int place, String name, String sp, int st, String rating) {
  final h = {1: 38.0, 2: 28.0, 3: 20.0}[place]!;
  final col = {1: UiPalette.gold, 2: UiPalette.accent, 3: UiPalette.warn}[place]!;
  return Expanded(
    child: Column(
      mainAxisAlignment: MainAxisAlignment.end,
      children: [
        if (place == 1) icon('crown', size: 20),
        face(sp, st, size: place == 1 ? 48 : 40),
        gap(4),
        t(name, size: 12.5),
        t(rating, size: 11, c: UiPalette.goldInk),
        gap(4),
        Container(
          height: h,
          alignment: Alignment.center,
          decoration: raisedTile(lit: place == 1),
          child: t('$place', size: 22, c: col),
        ),
      ],
    ),
  );
}

Widget rankRow(int n, String name, String sp, int st, String rating, {bool me = false}) => tile(
  height: 40,
  lit: me,
  child: Row(children: [
    SizedBox(width: 28, child: t('$n', size: 13, dim: true)),
    face(sp, st, size: 28),
    gapw(10),
    Expanded(child: t(me ? '$name (you)' : name, size: 12.5)),
    t(rating, size: 12.5, c: UiPalette.goldInk),
  ]),
);

Widget rankingPage() => socialShell(
  pane: 'rank',
  right: Padding(
    padding: const EdgeInsets.fromLTRB(14, 12, 14, 0),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(children: [
          KitTabs<String>(
            items: const [('f', 'Friends'), ('g', 'Guild'), ('w', 'World')],
            value: 'f',
            onChanged: (_) {},
          ),
          const Spacer(),
          t('Season ends in 12 days', size: 10.5, dim: true),
        ]),
        gap(8),
        SizedBox(
          height: 166,
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              podium(2, 'Tobi', 'dragon', 1, '1230'),
              gapw(10),
              podium(1, 'Mira', 'owl', 2, '1301'),
              gapw(10),
              podium(3, 'Kasimir', 'turtle', 2, '1156'),
            ],
          ),
        ),
        gap(8),
        Expanded(
          child: noScroll([
            rankRow(4, 'You', 'phoenix', 1, '1184', me: true),
            rankRow(5, 'Fenja', 'phoenix', 0, '1102'),
            rankRow(6, 'Lorin', 'penguin', 1, '1040'),
          ], gapH: 5),
        ),
      ],
    ),
  ),
);

void main() {
  testWidgets('social mockups', (t) async {
    await shoot(t, 's1_chats', chatPage());
    await shoot(t, 's2_friends', friendsPage());
    await shoot(t, 's3_pvp', pvpPage());
    await shoot(t, 's4_ranking', rankingPage());
  });
}
