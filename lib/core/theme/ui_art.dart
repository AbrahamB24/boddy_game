// Where the HUD's small pixel glyphs live. Everything else that used to be in
// this file (rendered boards, medals, the iron/steel painters, the timber
// colours) belonged to earlier looks and was removed in the 2026-11-19
// consolidation; the one palette is UiPalette (ui_kit.dart).

abstract final class UiArt {
  /// Where the pixelated copy of a HUD glyph lives (see tool/pixel/pixelate.js).
  static String px(String name) {
    if (name.startsWith('menu_')) return 'assets/images/icons/$name.webp';
    final icon = _pxAsIcon[name];
    return icon == null
        ? 'assets/images/ui_px/$name.png'
        : 'assets/images/icons/$icon.webp';
  }

  /// HUD glyphs that are pixel-for-pixel the menu icon of the same thing: they
  /// load from assets/images/icons/ so there is one picture of each, not two.
  static const Map<String, String> _pxAsIcon = {
    'hud_coin': 'coin',
    'hud_fish': 'fish',
    'hud_house': 'house',
    'hud_clock': 'clock',
    'hud_log': 'wood',
    'hud_stone': 'stone',
    'icon_bag': 'backpack',
    'icon_bell': 'bell',
    'icon_hammer': 'hammer',
    'icon_map': 'map',
    'icon_paw': 'paw',
    'icon_people': 'groups',
    'icon_person': 'person',
    'icon_tasks': 'tasks',
    'globe': 'globe',
  };

  /// The pixel glyph a header cell wears for a resource's emoji, by file name
  /// (no extension), or null where none has been drawn.
  static String? hudGlyphPx(String emoji) => switch (emoji) {
    '🪵' => 'hud_log',
    '🪨' => 'hud_stone',
    '🐟' => 'hud_fish',
    '🪙' => 'hud_coin',
    '🏠' => 'hud_house',
    '⏰' => 'hud_clock',
    '🔨' => 'icon_hammer',
    _ => null,
  };

  /// The pixel glyph of a quick button, by its label; null where there is none.
  static String? iconPxFor(String label) => switch (label) {
    'Build' => 'menu_build',
    'Monsters' => 'menu_monsters',
    'Map' => 'menu_map',
    'Social' => 'menu_social',
    'Profile' => 'menu_profile',
    'Bag' => 'menu_bag',
    'Crafting' => 'menu_crafting',
    'Guild' => 'menu_guild',
    'Healing' => 'menu_healing',
    'Breeding' => 'menu_breeding',
    'Hatchery' => 'menu_hatchery',
    'Combat School' => 'menu_school',
    'Training' => 'menu_training',
    'Market' => 'menu_market',
    'Expedition' => 'menu_expedition',
    'Daily tasks' => 'icon_tasks',
    'Resources' => 'chest_s',
    _ => null,
  };
}
