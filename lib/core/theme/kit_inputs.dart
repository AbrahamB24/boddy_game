import 'package:flutter/material.dart' hide Text;

import '../theme/ui_theme.dart';
import '../ui/feel.dart';
import '../ui/pressable.dart';
import 'ui_kit.dart';
import 'kit_buttons.dart' show CountBadge;
import '../ui/game_text.dart';
import 'voxel_icons.dart';
import 'voxel_kit.dart' show vr;

// The input look of the whole app: one recessed field, one spinner.

/// A one-line (or multi-line) text field in a recessed pill. Every plain text
/// input in the app uses this, so they all look and behave the same.
class KitField extends StatelessWidget {
  final TextEditingController controller;
  final String? hint;
  final ValueChanged<String>? onChanged;
  final ValueChanged<String>? onSubmitted;
  final int? maxLength;
  final int? maxLines;
  final double? height;
  final double fontSize;
  final bool autofocus;
  final bool center;
  final TextInputAction? textInputAction;

  /// A glyph at the left (a magnifier for a search box).
  final IconData? leading;

  const KitField({
    super.key,
    required this.controller,
    this.hint,
    this.onChanged,
    this.onSubmitted,
    this.maxLength,
    this.maxLines = 1,
    this.height,
    this.fontSize = 12.5,
    this.autofocus = false,
    this.center = false,
    this.textInputAction,
    this.leading,
  });

  @override
  Widget build(BuildContext context) => Container(
    height: height,
    padding: const EdgeInsets.symmetric(horizontal: 12),
    decoration: BoxDecoration(
      color: UiPalette.tan.withValues(alpha: 0.18),
      borderRadius: vr(12),
    ),
    child: Row(
      children: [
        if (leading != null) ...[
          PixelIcon(leading, size: 16, color: UiPalette.textFaint),
          const SizedBox(width: 8),
        ],
        Expanded(
          child: TextField(
            controller: controller,
            autofocus: autofocus,
            maxLength: maxLength,
            maxLines: maxLines,
            textAlign: center ? TextAlign.center : TextAlign.start,
            textInputAction: textInputAction,
            onChanged: onChanged,
            onSubmitted: onSubmitted,
            style: Ui.label(size: fontSize).copyWith(color: UiPalette.text),
            cursorColor: UiPalette.accent,
            decoration: InputDecoration(
              isDense: true,
              filled: false,
              counterText: '',
              border: InputBorder.none,
              enabledBorder: InputBorder.none,
              focusedBorder: InputBorder.none,
              contentPadding: const EdgeInsets.symmetric(vertical: 10),
              hintText: hint,
              hintStyle: Ui.label(size: fontSize).copyWith(color: UiPalette.textFaint),
            ),
          ),
        ),
      ],
    ),
  );
}

/// The one loading spinner: gold, thin.
class KitSpinner extends StatelessWidget {
  final double size;
  const KitSpinner({super.key, this.size = 24});

  @override
  Widget build(BuildContext context) => SizedBox(
    width: size,
    height: size,
    child: CircularProgressIndicator(
      strokeWidth: size > 28 ? 3 : 2.5,
      color: UiPalette.gold,
    ),
  );
}

/// The small count or status chip at the right of a screen's title ("3 friends",
/// "4 of 6 chosen"). One look for every title readout.
class KitReadout extends StatelessWidget {
  final String text;
  const KitReadout(this.text, {super.key});

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
    decoration: BoxDecoration(
      color: UiPalette.tan.withValues(alpha: 0.18),
      borderRadius: vr(9),
    ),
    child: Text(
      text,
      maxLines: 1,
      style: Ui.value(size: 11).copyWith(color: UiPalette.text),
    ),
  );
}

/// A BIG tab — one of a screen's two or three main areas (Work / Housing,
/// Breeding Farm / Hatchery, Sell / Exchange / Shop): a raised tile with a title
/// and a status line, on a [selectedTab] plate when chosen. Lay several out in a Row or Column
/// with `Expanded`. (UX pass 2026-11-25: the three screens built this by hand,
/// each writing white on the lit gold.)
class KitSegment extends StatelessWidget {
  final String title;
  final String? sub;

  /// A glyph: an [IconData] drawn as a pixel icon, or an emoji string.
  final IconData? icon;
  final String? emoji;
  final bool selected;
  final VoidCallback onTap;

  /// Fixed height; null fills what the parent gives (a stretched column).
  final double? height;

  /// Icon above the text (a tall tile) instead of beside it.
  final bool stacked;

  /// Paints [sub] in the warning colour while not selected (a full house).
  final bool subWarn;
  final int badge;

  const KitSegment({
    super.key,
    required this.title,
    required this.selected,
    required this.onTap,
    this.sub,
    this.icon,
    this.emoji,
    this.height = 46,
    this.stacked = false,
    this.subWarn = false,
    this.badge = 0,
  });

  @override
  Widget build(BuildContext context) {
    final ink = selected ? selectedTabInk : UiPalette.text;
    final subInk = selected
        ? UiPalette.textSoft
        : subWarn
        ? UiPalette.warn
        : UiPalette.textSoft;
    final glyph = icon != null
        ? PixelIcon(icon, size: stacked ? 22 : 20, color: ink)
        : emoji != null
        ? Text(emoji!, style: TextStyle(fontSize: stacked ? 22 : 24))
        : null;
    final texts = Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: stacked
          ? CrossAxisAlignment.center
          : CrossAxisAlignment.start,
      children: [
        Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Flexible(
              child: Text(
                title,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.w400,
                  color: ink,
                ),
              ),
            ),
            if (badge > 0) ...[const SizedBox(width: 6), CountBadge(badge)],
          ],
        ),
        if (sub != null)
          Text(
            sub!,
            maxLines: stacked ? 2 : 1,
            textAlign: stacked ? TextAlign.center : TextAlign.start,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(
              fontSize: 11,
              height: 1.15,
              fontWeight: FontWeight.w400,
              color: subInk,
            ),
          ),
      ],
    );
    return Semantics(
      button: true,
      selected: selected,
      child: Pressable(
        behavior: HitTestBehavior.opaque,
        sound: false,
        onTap: () {
          // Like KitTabs: only a real change of page clicks.
          if (!selected) Feel.sfx(Sfx.uiTab);
          onTap();
        },
        child: Container(
          height: height,
          alignment: Alignment.center,
          padding: EdgeInsets.symmetric(horizontal: stacked ? 4 : 12),
          decoration: selected ? selectedTab() : menuButton(),
          child: stacked
              ? Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    if (glyph != null) ...[glyph, const SizedBox(height: 3)],
                    texts,
                  ],
                )
              : Row(
                  mainAxisAlignment: glyph == null
                      ? MainAxisAlignment.center
                      : MainAxisAlignment.start,
                  children: [
                    if (glyph != null) ...[glyph, const SizedBox(width: 10)],
                    Flexible(child: texts),
                  ],
                ),
        ),
      ),
    );
  }
}

/// The one tab switch of the app: a recessed row of labels, the chosen one on a
/// [selectedTab] plate (gold rim, not gold fill). [badges] puts a red count on a tab.
class KitTabs<T> extends StatelessWidget {
  final List<(T, String)> items;
  final T value;
  final ValueChanged<T> onChanged;
  final Map<T, int> badges;

  /// Every tab takes an equal share of the width (a two-way switch such as
  /// Sign in / Register) instead of hugging its label.
  final bool expand;

  /// Height of one tab — the tap target. 36 keeps a row of tabs a comfortable
  /// thumb target in the 430-px-high landscape frame (was ~25).
  final double height;

  final double fontSize;

  const KitTabs({
    super.key,
    required this.items,
    required this.value,
    required this.onChanged,
    this.badges = const {},
    this.expand = false,
    this.height = 36,
    this.fontSize = 13,
  });

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(3),
    decoration: BoxDecoration(
      color: UiPalette.tan.withValues(alpha: 0.18),
      borderRadius: vr(12),
    ),
    child: Row(
      mainAxisSize: expand ? MainAxisSize.max : MainAxisSize.min,
      children: [
        for (final (v, label) in items)
          _wrap(Pressable(
            sound: false,
            onTap: () {
              if (v != value) Feel.sfx(Sfx.uiTab);
              onChanged(v);
            },
            child: Container(
              height: height,
              alignment: Alignment.center,
              padding: const EdgeInsets.symmetric(horizontal: 12),
              decoration: v == value
                  ? selectedTab()
                  : null,
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    label,
                    maxLines: 1,
                    style: TextStyle(
                      fontSize: fontSize,
                      fontWeight: FontWeight.w400,
                      color: v == value
                          ? selectedTabInk
                          : UiPalette.textSoft,
                    ),
                  ),
                  if ((badges[v] ?? 0) > 0) ...[
                    const SizedBox(width: 6),
                    CountBadge(badges[v]!),
                  ],
                ],
              ),
            ),
          )),
      ],
    ),
  );

  Widget _wrap(Widget tab) => expand ? Expanded(child: tab) : tab;
}
