import 'package:flutter/material.dart' hide Text;

import 'package:boddygame/core/theme/kit_buttons.dart';
import 'package:boddygame/core/theme/kit_inputs.dart';
import 'package:boddygame/core/theme/ui_kit.dart';
import 'package:boddygame/core/theme/ui_theme.dart';
import 'package:boddygame/core/theme/voxel_icons.dart';
import 'package:boddygame/core/theme/voxel_kit.dart' show vr, VoxelBar;
import 'package:boddygame/core/ui/game_text.dart';
import 'package:boddygame/features/creatures/widgets/monster_sheet.dart';
import 'package:boddygame/features/guild/guild_crest.dart';
import 'package:boddygame/features/social/widgets/social_kit.dart';

/// Shared bricks for the Social / Guild mock-ups. Everything here is the real
/// kit (cards, tiles, buttons, tabs, bars, crest, monster sheets) — only the
/// data is made up.

const _ids = {
  'phoenix': 'blazeling',
  'dragon': 'cinderhawk',
  'duck': 'droplet',
  'owl': 'solarion',
  'griffin': 'cragmole',
  'turtle': 'tidewhisker',
  'cat': 'nightblade',
  'leaf': 'mossgator',
  'penguin': 'glacielle',
  'deer': 'sprout',
  'jelly': 'snowmote',
};

/// A monster picture — the real baked sheet, first frame.
Widget mon(String sp, int stage, double size) {
  final s = MonsterSheets.forUrl('creature-images/${_ids[sp]}_$stage.png');
  if (s == null) return SizedBox(width: size, height: size);
  return SizedBox(
    width: size,
    height: size,
    child: MonsterSheetPlayer(set: s.set, height: size, animate: false, tight: true),
  );
}

/// A player's picture: a monster portrait in the square frame the app uses.
Widget face(String sp, int stage, {double size = 34}) => Container(
  width: size,
  height: size,
  padding: const EdgeInsets.all(1.5),
  decoration: BoxDecoration(
    color: UiPalette.tan.withValues(alpha: 0.35),
    border: Border.all(color: UiPalette.tan, width: 1.5),
  ),
  child: mon(sp, stage, size - 3),
);

Widget t(String s, {double size = 12.5, Color? c, bool dim = false, TextAlign? align, int? lines}) =>
    Text(
      s,
      textAlign: align,
      maxLines: lines,
      overflow: lines == null ? null : TextOverflow.ellipsis,
      style: (dim ? Ui.dim(size: size) : Ui.label(size: size)).copyWith(
        color: c ?? (dim ? UiPalette.textSoft : UiPalette.text),
      ),
    );

Widget gold(String s, {double size = 12}) => t(s, size: size, c: UiPalette.goldInk);

Widget gap(double h) => SizedBox(height: h);
Widget gapw(double w) => SizedBox(width: w);

Widget chip(String text, {Color? ink, Color? edge, Color? fill, double size = 10}) => Container(
  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
  decoration: BoxDecoration(
    color: fill,
    borderRadius: vr(8),
    border: Border.all(color: edge ?? UiPalette.tan.withValues(alpha: 0.55)),
  ),
  child: Text(text, style: Ui.dim(size: size).copyWith(color: ink ?? UiPalette.textSoft)),
);

Widget goodChip(String text) => chip(
  text,
  ink: UiPalette.better,
  edge: UiPalette.better,
  fill: UiPalette.better.withValues(alpha: 0.16),
);

Widget goldChip(String text) => chip(
  text,
  ink: UiPalette.accent,
  edge: UiPalette.goldDeep,
  fill: UiPalette.gold.withValues(alpha: 0.4),
);

Widget warnChip(String text) => chip(
  text,
  ink: UiPalette.warn,
  edge: UiPalette.warn,
  fill: UiPalette.warn.withValues(alpha: 0.14),
);

Widget bar(double v, {Color? color, double h = 9}) =>
    VoxelBar(value: v, height: h, block: 8, color: color ?? UiPalette.gold);

Widget tile({required Widget child, double? height, bool lit = false, bool warm = false, EdgeInsetsGeometry pad = const EdgeInsets.symmetric(horizontal: 10)}) =>
    socialRow(child: child, height: height ?? 46, lit: lit, warm: warm, padding: pad);

/// A tile whose height follows its content.
Widget flexTile({required Widget child, bool lit = false, EdgeInsetsGeometry pad = const EdgeInsets.all(10)}) =>
    Container(padding: pad, decoration: raisedTile(lit: lit), child: child);

Widget section(String s, {Widget? trailing}) => socialSection(s, trailing: trailing);

Widget icon(String name, {double size = 20}) => GameIcon(name, size: size);

Widget stack(List<Widget> kids, {double gapH = 6}) => Column(
  crossAxisAlignment: CrossAxisAlignment.stretch,
  children: [
    for (var i = 0; i < kids.length; i++) ...[if (i > 0) SizedBox(height: gapH), kids[i]],
  ],
);

Widget noScroll(List<Widget> kids, {EdgeInsets pad = EdgeInsets.zero, double gapH = 6}) => ClipRect(
  child: SingleChildScrollView(
    physics: const NeverScrollableScrollPhysics(),
    padding: pad,
    child: stack(kids, gapH: gapH),
  ),
);

Widget crest(int shape, int pattern, int symbol, int c1, int c2, double size, {int c3 = 2}) => CrestView(
  GuildCrest(shape: shape, pattern: pattern, symbol: symbol, c1: c1, c2: c2, c3: c3),
  size: size,
);

// ── Social shell ────────────────────────────────────────────────────────────

const _threads = [
  ('Mira', 'owl', 2, 'Rematch tonight? I trained the owl.', '14:02', 2),
  ('Tobi', 'dragon', 1, 'Gift sent — the egg is in your bag', '13:40', 0),
  ('Kasimir', 'turtle', 2, 'gg, that was close!', 'Yesterday', 0),
  ('Fenja', 'phoenix', 0, 'Which hut do you breed in?', 'Mon', 0),
  ('Lorin', 'penguin', 1, 'No messages yet', '', 0),
];

Widget socialShell({required String pane, required Widget right, String readout = '2 unread · 1 challenge', bool friendsSel = false, int selThread = 0}) {
  final left = Padding(
    padding: const EdgeInsets.fromLTRB(12, 12, 12, 0),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            Expanded(
              child: Align(
                alignment: Alignment.centerLeft,
                child: FittedBox(
                  fit: BoxFit.scaleDown,
                  child: KitTabs<String>(
                    items: const [('chat', 'Chats'), ('pvp', 'PvP'), ('rank', 'Ranking')],
                    value: pane == 'friends' ? '' : pane,
                    onChanged: (_) {},
                    badges: const {'pvp': 1},
                  ),
                ),
              ),
            ),
            gapw(8),
            GlyphButton(Icons.shield, tooltip: 'Guild', onTap: () {}),
            gapw(8),
            GlyphButton(Icons.people_alt_outlined, selected: pane == 'friends', badge: 2, tooltip: 'Friends', onTap: () {}),
          ],
        ),
        gap(10),
        Expanded(
          child: noScroll([
            for (var i = 0; i < _threads.length; i++)
              socialRow(
                lit: pane == 'chat' && i == selThread,
                height: 52,
                onTap: () {},
                child: Row(
                  children: [
                    face(_threads[i].$2, _threads[i].$3),
                    gapw(10),
                    Expanded(
                      child: Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(children: [
                            Expanded(child: t(_threads[i].$1, size: 13)),
                            t(_threads[i].$5, size: 10, c: UiPalette.textFaint),
                          ]),
                          t(_threads[i].$4, size: 11, dim: true, lines: 1),
                        ],
                      ),
                    ),
                    if (_threads[i].$6 > 0) ...[gapw(8), CountBadge(_threads[i].$6)],
                  ],
                ),
              ),
          ]),
        ),
      ],
    ),
  );
  return MenuScaffold(
    title: 'Social',
    trailing: KitReadout(readout),
    child: Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          SizedBox(width: 320, child: left),
          vHairline(),
          Expanded(child: right),
        ],
      ),
    ),
  );
}

// ── Guild shell ─────────────────────────────────────────────────────────────

const _nav = [
  ('overview', 'Guild', 'guild'),
  ('tower', 'Tower', 'flag'),
  ('members', 'Members', 'groups'),
  ('chat', 'Chat', 'chat'),
  ('help', 'Help', 'help'),
  ('board', 'Board', 'scroll'),
  ('boss', 'Boss', 'skull'),
  ('ranking', 'Ranking', 'trophy'),
  ('requests', 'Requests', 'personAdd'),
  ('manage', 'Manage', 'gear'),
];

Widget guildShell(String tab, Widget body, {Map<String, int> badges = const {'help': 3, 'requests': 2}}) {
  final rail = Padding(
    padding: const EdgeInsets.fromLTRB(12, 12, 6, 0),
    child: noScroll([
      for (final n in _nav)
        Pressable0(
          child: Container(
            height: 30,
            padding: const EdgeInsets.symmetric(horizontal: 9),
            decoration: tab == n.$1 ? selectedTab() : null,
            child: Row(
              children: [
                icon(n.$3, size: 18),
                gapw(8),
                Expanded(
                  child: t(n.$2, size: 12.5, c: tab == n.$1 ? selectedTabInk : UiPalette.textSoft),
                ),
                if ((badges[n.$1] ?? 0) > 0) CountBadge(badges[n.$1]!),
              ],
            ),
          ),
        ),
    ], gapH: 2),
  );
  return MenuScaffold(
    title: 'Nightowls',
    trailing: Row(
      mainAxisSize: MainAxisSize.min,
      children: [KitReadout('Level 4'), gapw(6), KitReadout('37/50 members')],
    ),
    child: Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          SizedBox(width: 168, child: rail),
          vHairline(),
          Expanded(child: Padding(padding: const EdgeInsets.fromLTRB(4, 12, 14, 0), child: body)),
        ],
      ),
    ),
  );
}

class Pressable0 extends StatelessWidget {
  final Widget child;
  const Pressable0({super.key, required this.child});
  @override
  Widget build(BuildContext context) => child;
}

/// A little pixel-style pips row (marks, attempts).
Widget pips(int on, int total, {double size = 11, Color? color}) => Row(
  mainAxisSize: MainAxisSize.min,
  children: [
    for (var i = 0; i < total; i++)
      Container(
        width: size,
        height: size,
        margin: const EdgeInsets.only(right: 3),
        decoration: BoxDecoration(
          color: i < on ? (color ?? UiPalette.gold) : UiPalette.well,
          border: Border.all(color: i < on ? UiPalette.goldDeep : UiPalette.tan.withValues(alpha: 0.5)),
        ),
      ),
  ],
);

Widget input(String hint, {String? text, IconData? leading, double? width}) => Container(
  height: 38,
  width: width,
  padding: const EdgeInsets.symmetric(horizontal: 12),
  decoration: BoxDecoration(color: UiPalette.well, borderRadius: vr(8)),
  child: Row(
    children: [
      if (leading != null) ...[PixelIcon(leading, size: 16), gapw(8)],
      Expanded(
        child: t(text ?? hint, size: 12.5, c: text == null ? UiPalette.textFaint : UiPalette.text),
      ),
    ],
  ),
);

/// A reward / cost tile in the look of the bag: picture, name, count.
Widget itemTile(String ic, String name, String count, {double w = 78, double h = 66, bool lit = false}) => Container(
  width: w,
  height: h,
  padding: const EdgeInsets.fromLTRB(4, 4, 4, 3),
  decoration: raisedTile(lit: lit, radius: 9),
  child: FittedBox(fit: BoxFit.scaleDown, child: Column(
    mainAxisAlignment: MainAxisAlignment.center,
    children: [
      icon(ic, size: h < 62 ? 22 : 26),
      gap(1),
      t(name, size: 10.5),
      t(count, size: 10, c: UiPalette.textFaint),
    ],
  )),
);
