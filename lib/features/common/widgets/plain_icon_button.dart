import 'package:flutter/material.dart';
import '../../../core/theme/ui_kit.dart';

import '../../../core/theme/ui_theme.dart';
import 'tap_button.dart';
import '../../../core/theme/voxel_icons.dart';

// Chrome-less icon button — just the icon with the shared hover/press
// feedback, no floating circle. Used for header/toolbar icons and, via
// AppBackButton, the back chevron.
class PlainIconButton extends StatelessWidget {
  final IconData icon;
  final VoidCallback onTap;
  final Color color;
  final double size;

  /// Cut into a raised surface rather than printed flat on one — the
  /// [KitHeader] band's own icons all carry this. Null everywhere
  /// else, which is a plain flat icon.
  final List<Shadow>? shadows;

  const PlainIconButton({
    super.key,
    required this.icon,
    required this.onTap,
    this.color = UiPalette.text,
    this.size = 26,
    this.shadows,
  });

  @override
  Widget build(BuildContext context) => TapButton(
    onTap: onTap,
    background: Colors.transparent,
    radius: Ui.radiusSmall,
    padding: const EdgeInsets.all(6),
    child: PixelIcon(icon, color: color, size: size, shadows: shadows),
  );
}
