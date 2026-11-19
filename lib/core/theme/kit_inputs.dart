import 'package:flutter/material.dart' hide Text;

import '../theme/foe_theme.dart';
import '../ui/pressable.dart';
import 'cream_kit.dart';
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
      color: CreamPalette.tan.withValues(alpha: 0.18),
      borderRadius: vr(12),
    ),
    child: Row(
      children: [
        if (leading != null) ...[
          PixelIcon(leading, size: 16, color: CreamPalette.textFaint),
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
            style: FoE.label(size: fontSize).copyWith(color: CreamPalette.text),
            cursorColor: CreamPalette.accent,
            decoration: InputDecoration(
              isDense: true,
              filled: false,
              counterText: '',
              border: InputBorder.none,
              enabledBorder: InputBorder.none,
              focusedBorder: InputBorder.none,
              contentPadding: const EdgeInsets.symmetric(vertical: 10),
              hintText: hint,
              hintStyle: FoE.label(size: fontSize).copyWith(color: CreamPalette.textFaint),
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
      color: CreamPalette.gold,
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
      color: CreamPalette.tan.withValues(alpha: 0.18),
      borderRadius: vr(9),
    ),
    child: Text(
      text,
      maxLines: 1,
      style: FoE.value(size: 11).copyWith(color: CreamPalette.text),
    ),
  );
}

/// The one tab switch of the app: a recessed row of labels, the chosen one lit
/// gold. [badges] puts a red count on a tab.
class KitTabs<T> extends StatelessWidget {
  final List<(T, String)> items;
  final T value;
  final ValueChanged<T> onChanged;
  final Map<T, int> badges;

  const KitTabs({
    super.key,
    required this.items,
    required this.value,
    required this.onChanged,
    this.badges = const {},
  });

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(3),
    decoration: BoxDecoration(
      color: CreamPalette.tan.withValues(alpha: 0.18),
      borderRadius: vr(12),
    ),
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        for (final (v, label) in items)
          Pressable(
            onTap: () => onChanged(v),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
              decoration: v == value
                  ? BoxDecoration(
                      color: CreamPalette.gold,
                      borderRadius: vr(9),
                      boxShadow: const [
                        BoxShadow(
                          color: CreamPalette.tanShadow,
                          offset: Offset(0, 2),
                        ),
                      ],
                    )
                  : null,
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    label,
                    maxLines: 1,
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w400,
                      color: v == value
                          ? CreamPalette.ink
                          : CreamPalette.textSoft,
                    ),
                  ),
                  if ((badges[v] ?? 0) > 0) ...[
                    const SizedBox(width: 6),
                    CountBadge(badges[v]!),
                  ],
                ],
              ),
            ),
          ),
      ],
    ),
  );
}
