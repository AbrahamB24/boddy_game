import 'package:flutter/material.dart' hide Text;
import 'package:flutter/services.dart' show TextInputFormatter;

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

  /// A control at the right (a show-password eye, a clear button).
  final Widget? trailing;

  /// Number fields, passwords, a field that keeps its own focus.
  final TextInputType? keyboardType;
  final List<TextInputFormatter>? inputFormatters;
  final FocusNode? focusNode;
  final bool obscureText;
  final bool enabled;
  final Iterable<String>? autofillHints;

  /// A number field (a stepper's amount): the value face instead of the label
  /// face, so the digits match every other figure.
  final bool numeric;

  /// Side room inside the well; a stepper's narrow slot uses less.
  final double padX;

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
    this.trailing,
    this.keyboardType,
    this.inputFormatters,
    this.focusNode,
    this.obscureText = false,
    this.enabled = true,
    this.autofillHints,
    this.numeric = false,
    this.padX = 12,
  });

  @override
  Widget build(BuildContext context) => Container(
    height: height,
    padding: EdgeInsets.symmetric(horizontal: padX),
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
            focusNode: focusNode,
            autofocus: autofocus,
            enabled: enabled,
            keyboardType: keyboardType,
            inputFormatters: inputFormatters,
            obscureText: obscureText,
            autofillHints: autofillHints,
            maxLength: maxLength,
            maxLines: obscureText ? 1 : maxLines,
            textAlign: center ? TextAlign.center : TextAlign.start,
            textInputAction: textInputAction,
            onChanged: onChanged,
            onSubmitted: onSubmitted,
            style: (numeric ? Ui.value(size: fontSize) : Ui.label(size: fontSize))
                .copyWith(color: UiPalette.text),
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
        if (trailing != null) ...[const SizedBox(width: 6), trailing!],
      ],
    ),
  );
}

/// THE slider (UI pass 2026-12-24): a gold track and a square gold thumb with
/// a dark rim — the pixel look of every other control — in a box at least
/// [UiTouch.minLow] tall, since a slider's gesture area IS its render box.
/// Null [onChanged] = dead (greyed track, same height).
class KitSlider extends StatelessWidget {
  final double value;
  final double min;
  final double max;
  final ValueChanged<double>? onChanged;
  final ValueChanged<double>? onChangeEnd;
  final double height;

  const KitSlider({
    super.key,
    required this.value,
    this.min = 0,
    this.max = 1,
    required this.onChanged,
    this.onChangeEnd,
    this.height = UiTouch.minLow,
  });

  @override
  Widget build(BuildContext context) => SizedBox(
    height: height,
    child: SliderTheme(
      data: SliderThemeData(
        trackHeight: 5,
        activeTrackColor: UiPalette.gold,
        inactiveTrackColor: UiPalette.tan.withValues(alpha: 0.28),
        disabledActiveTrackColor: UiPalette.tan.withValues(alpha: 0.28),
        disabledInactiveTrackColor: UiPalette.tan.withValues(alpha: 0.28),
        thumbColor: UiPalette.gold,
        disabledThumbColor: UiPalette.tan,
        overlayShape: SliderComponentShape.noOverlay,
        thumbShape: const _KitThumb(),
        trackShape: const RectangularSliderTrackShape(),
      ),
      child: Slider(
        value: value.clamp(min, max),
        min: min,
        max: max,
        onChanged: onChanged,
        onChangeEnd: onChangeEnd,
      ),
    ),
  );
}

/// A square thumb with a dark rim and a lit top edge.
class _KitThumb extends SliderComponentShape {
  const _KitThumb();

  static const double _s = 16;

  @override
  Size getPreferredSize(bool isEnabled, bool isDiscrete) =>
      const Size(_s, _s);

  @override
  void paint(
    PaintingContext context,
    Offset center, {
    required Animation<double> activationAnimation,
    required Animation<double> enableAnimation,
    required bool isDiscrete,
    required TextPainter labelPainter,
    required RenderBox parentBox,
    required SliderThemeData sliderTheme,
    required TextDirection textDirection,
    required double value,
    required double textScaleFactor,
    required Size sizeWithOverflow,
  }) {
    final c = context.canvas;
    final r = Rect.fromCenter(center: center, width: _s, height: _s);
    c.drawRect(r.inflate(2), Paint()..color = UiPalette.tanShadow);
    final fill = ColorTween(
      begin: sliderTheme.disabledThumbColor,
      end: sliderTheme.thumbColor,
    ).evaluate(enableAnimation)!;
    c.drawRect(r, Paint()..color = fill);
    c.drawRect(
      Rect.fromLTWH(r.left, r.top, r.width, 3),
      Paint()..color = const Color(0x55FFFFFF),
    );
  }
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
        // [height] is a floor: larger text grows the tile instead of
        // overflowing it (UI pass 2026-12-24).
        child: Container(
          constraints: height == null
              ? null
              : BoxConstraints(minHeight: height!),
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
