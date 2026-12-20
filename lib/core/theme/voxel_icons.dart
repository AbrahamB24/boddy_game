import 'package:flutter/material.dart';

import 'game_icon_data.dart';

// ─────────────────────────────────────────────────────────────────────────────
// ICONS FOR THE WHOLE APP
//
// [PixelIcon] (the name is historical) is a drop-in for Flutter's [Icon]: hand
// it a Material [IconData] and, when we drew a coloured icon for it, it shows
// that picture (assets/images/icons/<key>.webp, smooth, with outline and
// light/shade); otherwise it is the ordinary Material glyph, tinted as usual.
//
// The pictures come from tool/icons (icons_base.js, icons_extra.js,
// gen_icons.js). [GameIcon] shows one by key — the resources, rewards, status
// effects ... that used to be emoji (see kEmojiToIcon and core/ui/game_text.dart).
// ─────────────────────────────────────────────────────────────────────────────

/// Material icon code point -> the key of its pixel drawing.
final Map<int, String> _iconKeys = {
  Icons.close.codePoint: 'x',
  Icons.check.codePoint: 'check',
  Icons.check_rounded.codePoint: 'check',
  Icons.pause.codePoint: 'pause',
  Icons.play_arrow.codePoint: 'play',
  Icons.play_arrow_rounded.codePoint: 'play',
  Icons.fast_forward.codePoint: 'forward',
  Icons.upgrade.codePoint: 'arrowUp',
  Icons.trending_up.codePoint: 'chartBars',
  Icons.logout.codePoint: 'power',
  Icons.sell_outlined.codePoint: 'coin',
  Icons.save_outlined.codePoint: 'check',
  Icons.drag_handle.codePoint: 'sort',
  Icons.balance.codePoint: 'exchange',
  Icons.castle.codePoint: 'house',
  Icons.bookmark_border.codePoint: 'flag',
  Icons.close_rounded.codePoint: 'x',
  Icons.cancel.codePoint: 'x',
  Icons.pets.codePoint: 'paw',
  Icons.add.codePoint: 'plus',
  Icons.add_circle_outline.codePoint: 'plus',
  Icons.remove.codePoint: 'minus',
  Icons.remove_circle_outline.codePoint: 'minus',
  Icons.swap_vert.codePoint: 'sort',
  Icons.unfold_more.codePoint: 'sort',
  Icons.swap_horiz.codePoint: 'swapH',
  Icons.filter_alt_outlined.codePoint: 'filter',
  Icons.filter_alt.codePoint: 'filter',
  Icons.tune.codePoint: 'filter',
  Icons.star_rounded.codePoint: 'star',
  Icons.star.codePoint: 'star',
  Icons.star_border_rounded.codePoint: 'starO',
  Icons.search.codePoint: 'search',
  Icons.search_off.codePoint: 'search',
  Icons.arrow_downward.codePoint: 'arrowDown',
  Icons.arrow_upward.codePoint: 'arrowUp',
  Icons.arrow_upward_rounded.codePoint: 'arrowUp',
  Icons.expand_more.codePoint: 'down',
  Icons.expand_less_rounded.codePoint: 'up',
  Icons.arrow_drop_down.codePoint: 'caretDown',
  Icons.arrow_drop_up.codePoint: 'caretUp',
  Icons.check_circle.codePoint: 'checkCircle',
  Icons.check_circle_outline.codePoint: 'checkCircle',
  Icons.delete_outline.codePoint: 'trash',
  Icons.delete_outline_rounded.codePoint: 'trash',
  Icons.delete.codePoint: 'trash',
  Icons.chevron_right.codePoint: 'right',
  Icons.chevron_right_rounded.codePoint: 'right',
  Icons.arrow_forward.codePoint: 'arrowRight',
  Icons.arrow_forward_rounded.codePoint: 'arrowRight',
  Icons.chevron_left.codePoint: 'left',
  Icons.chevron_left_rounded.codePoint: 'left',
  Icons.arrow_back.codePoint: 'arrowLeft',
  Icons.arrow_back_rounded.codePoint: 'arrowLeft',
  Icons.arrow_back_ios_new.codePoint: 'left',
  Icons.bolt.codePoint: 'bolt',
  Icons.flash_on.codePoint: 'bolt',
  Icons.shield.codePoint: 'shield',
  Icons.fitness_center.codePoint: 'statTrainer', // Training (the gold whistle, as in the stats)
  Icons.schedule.codePoint: 'clock',
  Icons.hourglass_bottom.codePoint: 'hourglass',
  Icons.hourglass_top.codePoint: 'hourglass',
  Icons.info_outline.codePoint: 'info',
  Icons.error_outline.codePoint: 'error',
  Icons.help_outline.codePoint: 'help',
  Icons.lock_outline.codePoint: 'lock',
  Icons.lock.codePoint: 'lock',
  Icons.favorite.codePoint: 'heart',
  Icons.flag.codePoint: 'flag',
  Icons.checklist.codePoint: 'tasks',
  Icons.travel_explore.codePoint: 'compass',
  Icons.notifications_none_rounded.codePoint: 'bell',
  Icons.notifications_active_rounded.codePoint: 'bell',
  Icons.notifications_active_outlined.codePoint: 'bell',
  Icons.circle_notifications_outlined.codePoint: 'bell',
  Icons.notifications.codePoint: 'bell',
  Icons.backpack.codePoint: 'backpack',
  Icons.inventory_2_outlined.codePoint: 'crate',
  Icons.inventory_2.codePoint: 'crate',
  Icons.groups.codePoint: 'groups',
  Icons.groups_2_outlined.codePoint: 'groups',
  Icons.group.codePoint: 'groups',
  Icons.people_alt_outlined.codePoint: 'groups',
  Icons.person.codePoint: 'person',
  Icons.directions_walk.codePoint: 'person',
  Icons.person_add_alt.codePoint: 'personAdd',
  Icons.home_work.codePoint: 'house',
  Icons.home_work_outlined.codePoint: 'house',
  Icons.home_outlined.codePoint: 'house',
  Icons.home.codePoint: 'house',
  Icons.check_box.codePoint: 'boxOn',
  Icons.check_box_outline_blank.codePoint: 'box',
  Icons.crop_square.codePoint: 'box',
  Icons.radio_button_unchecked.codePoint: 'ring',
  Icons.sports_martial_arts.codePoint: 'sword',
  Icons.open_with.codePoint: 'move',
  Icons.edit.codePoint: 'pencil',
  Icons.bar_chart.codePoint: 'chart',
  Icons.query_stats.codePoint: 'chart',
  Icons.construction.codePoint: 'hammer',
  Icons.build_outlined.codePoint: 'hammer',
  Icons.engineering.codePoint: 'worker',
  Icons.visibility_off.codePoint: 'eyeOff',
  Icons.visibility_off_outlined.codePoint: 'eyeOff',
  Icons.visibility.codePoint: 'eye',
  Icons.visibility_outlined.codePoint: 'eye',
  Icons.wifi_off.codePoint: 'wifiOff',
  Icons.cloud_off_rounded.codePoint: 'wifiOff',
  Icons.sensors_off.codePoint: 'wifiOff',
  Icons.volume_up_outlined.codePoint: 'volume',
  Icons.route.codePoint: 'road',
  Icons.add_road.codePoint: 'road',
  Icons.remove_road.codePoint: 'roadOff',
  Icons.map.codePoint: 'map',
  Icons.menu_book.codePoint: 'book',
  Icons.workspace_premium_rounded.codePoint: 'medal',
  Icons.military_tech.codePoint: 'medal',
  Icons.emoji_events_outlined.codePoint: 'trophy',
  Icons.whatshot_rounded.codePoint: 'flame',
  Icons.local_fire_department.codePoint: 'flame',
  Icons.egg.codePoint: 'egg',
  Icons.egg_alt.codePoint: 'egg',
  Icons.catching_pokemon.codePoint: 'ball',
  Icons.chat_bubble_outline.codePoint: 'chat',
  Icons.restore.codePoint: 'refresh',
  Icons.restart_alt.codePoint: 'refresh',
  Icons.replay_rounded.codePoint: 'refresh',
  Icons.screen_rotation.codePoint: 'refresh',
  Icons.rotate_90_degrees_cw_rounded.codePoint: 'refresh',
  Icons.grid_on.codePoint: 'grid',
  Icons.apps_rounded.codePoint: 'grid',
  Icons.hexagon_outlined.codePoint: 'hex',
  Icons.hub.codePoint: 'hex',
  Icons.forest.codePoint: 'tree',
  Icons.grass.codePoint: 'grass',
  Icons.auto_awesome.codePoint: 'sparkles',
  Icons.healing.codePoint: 'medical',
  Icons.medical_services.codePoint: 'medical',
  Icons.vibration.codePoint: 'vibration',
  Icons.travel_explore.codePoint: 'globe',
  Icons.account_balance.codePoint: 'bank',
  Icons.broken_image.codePoint: 'picture',
  Icons.image_not_supported_outlined.codePoint: 'picture',
};


/// Asset path of the icon for [key].
String gameIconAsset(String key) =>
    'assets/images/icons/${key == 'egg' ? kVoxelEggIcon : key}.webp';

/// The generic egg icon (🥚, Icons.egg) is the voxel egg of the hatchery, not
/// the old 24 px pixel egg (user 2026-12-05). It is a 320 px render, so it is
/// scaled smoothly and decoded small, unlike the 24 px pixel icons.
const String kVoxelEggIcon = 'egg_base';

/// How much larger than its layout box a picture is painted. The sprites keep
/// a little margin (outline, shadow, extrusion), and at 16-24 dp they read
/// small; painting them bigger gives the figure its room WITHOUT moving
/// anything around it (Transform only affects painting).
const double kGameIconGrow = 1.4;

/// A coloured icon by key (e.g. 'coin', 'wood'). Layout box [size] square, the
/// picture itself painted [grow] times larger around the same centre.
class GameIcon extends StatelessWidget {
  final String name;
  final double size;
  final double grow;
  final String? semanticLabel;
  const GameIcon(this.name,
      {super.key, this.size = 24, this.grow = kGameIconGrow, this.semanticLabel});

  /// What the picture really occupies. The art is 24x24 pixels:
  ///  * asked for under 20 px (a glyph inside a line of text) it is shrunk
  ///    smoothly to exactly that, so it never pushes the words around;
  ///  * otherwise it is drawn at a WHOLE multiple of 24 (24, 48 ...), the only
  ///    scales at which every pixel is the same width.
  /// The layout box is always this size, so an icon never overlaps its
  /// neighbours (it used to be painted bigger than its box).
  static double boxSize(double size) {
    if (size < 20) return size;
    final k = (size / 24).round();
    return (k < 1 ? 1 : k) * 24.0;
  }

  @override
  Widget build(BuildContext context) {
    final box = boxSize(size);
    final isEgg = name == 'egg';
    final crisp = size >= 20 && !isEgg;
    return SizedBox(
      width: box,
      height: box,
      child: Image.asset(
        gameIconAsset(name),
        width: box,
        height: box,
        // 320 px source: decode near display size (x3 for sharp scaling).
        cacheWidth: isEgg ? (box * 3).round() : null,
        filterQuality: crisp ? FilterQuality.none : FilterQuality.medium,
        isAntiAlias: !crisp,
        semanticLabel: semanticLabel,
        gaplessPlayback: true,
        errorBuilder: (_, __, ___) => SizedBox(width: box, height: box),
      ),
    );
  }
}

/// Drop-in for [Icon]: our coloured picture where one exists, else the
/// Material glyph.
class PixelIcon extends Icon {
  const PixelIcon(
    super.icon, {
    super.key,
    super.size,
    super.fill,
    super.weight,
    super.grade,
    super.opticalSize,
    super.color,
    super.shadows,
    super.semanticLabel,
    super.textDirection,
    super.applyTextScaling,
    super.blendMode,
  });

  @override
  Widget build(BuildContext context) {
    final key = icon == null ? null : _iconKeys[icon!.codePoint];
    if (key == null || !kGameIconKeys.contains(key)) {
      return super.build(context);
    }
    final theme = IconTheme.of(context);
    final s = size ?? theme.size ?? 24.0;
    final op = (color?.a ?? 1) * (theme.opacity ?? 1);
    Widget w = GameIcon(key, size: s, semanticLabel: semanticLabel);
    if (op < 1) w = Opacity(opacity: op, child: w);
    return w;
  }
}
