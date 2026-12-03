import 'package:flutter/material.dart' hide Text;

import '../../../core/theme/ui_kit.dart';
import '../../../core/theme/ui_theme.dart';
import '../../../core/theme/voxel_kit.dart' show VoxelShape, voxelDrop;
import '../../settlement/widgets/voxel_hud.dart' show VoxelHud;
import '../../settlement/widgets/sheet_paper.dart' show kSheetInk, kSheetLight;
import '../../../core/ui/pressable.dart';
import '../../../core/theme/voxel_icons.dart';
import '../../../core/ui/game_text.dart';

/// ONE LOOK FOR EVERY SEARCH / FILTER / SORT CONTROL (user 2026-07-27: "alle
/// filter und sortierfunktionien sollen so aussehen wie bei den eggs").
///
/// Each control is a ROUNDED PILL that states its current value IN WORDS, and
/// an ENGAGED pill wears the accent. That is the whole idea: a row of pills
/// says what it is doing at a glance, where the shapes it replaces — captioned
/// Material dropdowns on one screen, bare icon squares on another — made you
/// open them to find out whether anything was filtered at all.
///
/// The palette is a parameter, not a constant: these sit on parchment pages
/// (the egg picker, breeding) and on the dark ones (Monsters). Same pill, same
/// behaviour, the surface it is standing on.
class PillPalette {
  final Color ink;
  final Color inkFaint;
  final Color accent;
  final Color fill;
  final Color border;

  /// The popup menu's own surface.
  final Color menuSurface;

  const PillPalette({
    required this.ink,
    required this.inkFaint,
    required this.accent,
    required this.fill,
    required this.border,
    required this.menuSurface,
  });

  /// THE pill palette — ink on the page, whatever the page is made of.
  ///
  /// It is built from the page's own tones ([kSheetInk] and friends), so it
  /// followed the app into dark mode on 2026-07-31 without an edit: the "ink" is
  /// what you write on this stock with, and the fill is that ink at 6 % — a wash
  /// of the writing colour over the page, which is a recess on paper and a
  /// raised tint on graphite. Both read as "a control sits here".
  ///
  /// The ACCENT is the one thing that could not be derived: it used to be a
  /// literal burnt amber picked to read on cream, and burnt amber on graphite is
  /// mud. It now points at the theme's own accent.
  static final PillPalette parchment = PillPalette(
    ink: kSheetInk,
    inkFaint: kSheetInk.withValues(alpha: 0.55),
    accent: UiPalette.goldInk,
    fill: kSheetInk.withValues(alpha: 0.06),
    border: kSheetInk.withValues(alpha: 0.22),
    menuSurface: kSheetLight,
  );

  /// The same pill on a CREAM card (the building dialog's template): navy ink,
  /// a light wash for the fill, a tan edge, and a cream menu.
  static final PillPalette cream = PillPalette(
    ink: UiPalette.text,
    inkFaint: UiPalette.textFaint,
    accent: UiPalette.accent,
    fill: Colors.white.withValues(alpha: 0.55),
    border: UiPalette.tan.withValues(alpha: 0.7),
    menuSurface: UiPalette.paperTop,
  );

  /// One pill's surface. ENGAGED — something typed, something filtered, a
  /// non-default order — is the accent; idle is the plain recess.
  ///
  /// The main menu's button look (pixel corners, plate, hard shadow); an
  /// engaged pill keeps the plate and takes the accent as its outline.
  ShapeDecoration skin(bool engaged) => ShapeDecoration(
    gradient: VoxelHud.gradient,
    shape: VoxelShape(
      notch: 2,
      light: VoxelHud.rim,
      shade: true,
      edge: engaged ? accent : null,
    ),
    shadows: voxelDrop(depth: 2),
  );
}

/// The side every icon control shares, so a row of them lines up.
const double kPillHeight = 38;

/// ONE ICON BUTTON for search, filter and sort (user 2026-11-30: "Filter,
/// sortier und Suchfunktion immer nur als Icon, überall vereinheitlichen"). A
/// square plate with a glyph; ENGAGED (something typed, filtered, non-default
/// order) it wears the accent outline and a dot. The current value lives in the
/// tooltip / the menu, not on the button.
class _IconPlate extends StatelessWidget {
  final IconData icon;
  final bool engaged;
  final PillPalette palette;

  const _IconPlate({
    required this.icon,
    required this.engaged,
    required this.palette,
  });

  @override
  Widget build(BuildContext context) => Container(
    width: kPillHeight,
    height: kPillHeight,
    alignment: Alignment.center,
    decoration: palette.skin(engaged),
    child: Stack(
      clipBehavior: Clip.none,
      alignment: Alignment.center,
      children: [
        PixelIcon(
          icon,
          size: 18,
          color: engaged ? palette.accent : palette.ink,
        ),
        if (engaged)
          Positioned(
            right: -10,
            top: -10,
            child: Container(
              width: 7,
              height: 7,
              decoration: BoxDecoration(
                color: palette.accent,
                shape: BoxShape.circle,
              ),
            ),
          ),
      ],
    ),
  );
}

/// A lens. Tapping it opens a small search box; what is typed applies live, and
/// the lens wears the accent while a query is set.
class SearchPill extends StatelessWidget {
  final TextEditingController controller;
  final ValueChanged<String> onChanged;
  final PillPalette palette;
  final String hint;

  const SearchPill({
    super.key,
    required this.controller,
    required this.onChanged,
    required this.palette,
    this.hint = 'Search by name',
  });

  Future<void> _open(BuildContext context) => showDialog<void>(
    context: context,
    barrierColor: Colors.black45,
    builder: (ctx) => Dialog(
      backgroundColor: Colors.transparent,
      elevation: 0,
      alignment: Alignment.topCenter,
      insetPadding: const EdgeInsets.fromLTRB(16, 24, 16, 0),
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 380),
        child: Container(
          height: kPillHeight + 8,
          padding: const EdgeInsets.symmetric(horizontal: 12),
          decoration: palette.skin(controller.text.isNotEmpty),
          child: Row(
            children: [
              PixelIcon(Icons.search, size: 16, color: palette.accent),
              const SizedBox(width: 8),
              Expanded(
                child: TextField(
                  controller: controller,
                  autofocus: true,
                  onChanged: onChanged,
                  onSubmitted: (_) => Navigator.of(ctx).pop(),
                  style: Ui.label(size: 13).copyWith(color: palette.ink),
                  cursorColor: palette.accent,
                  decoration: InputDecoration(
                    isDense: true,
                    filled: false,
                    border: InputBorder.none,
                    enabledBorder: InputBorder.none,
                    focusedBorder: InputBorder.none,
                    disabledBorder: InputBorder.none,
                    errorBorder: InputBorder.none,
                    focusedErrorBorder: InputBorder.none,
                    contentPadding: EdgeInsets.zero,
                    hintText: hint,
                    hintStyle: Ui.dim(
                      size: 13,
                    ).copyWith(color: palette.inkFaint),
                  ),
                ),
              ),
              Pressable(
                onTap: () {
                  controller.clear();
                  onChanged('');
                  Navigator.of(ctx).pop();
                },
                child: PixelIcon(Icons.close, size: 18, color: palette.accent),
              ),
            ],
          ),
        ),
      ),
    ),
  );

  @override
  Widget build(BuildContext context) => Semantics(
    label: 'Search',
    button: true,
    child: Pressable(
      onTap: () => _open(context),
      child: _IconPlate(
        icon: Icons.search,
        engaged: controller.text.isNotEmpty,
        palette: palette,
      ),
    ),
  );
}

/// An icon that opens a menu of [entries] (value → label, in order). Used for
/// both filter and sort; the current choice is marked in the menu.
///
/// A NULL VALUE IS NOT USABLE HERE: PopupMenuButton reads a null result as a
/// dismissed menu, so an "All"/"Total" entry has to carry a sentinel — pass
/// `''` for it and map back in [onSelected].
class MenuPill<T> extends StatelessWidget {
  final IconData icon;

  /// What the control is currently set to, in words — shown as the tooltip.
  final String label;

  final bool engaged;
  final T value;
  final List<MapEntry<T, String>> entries;
  final ValueChanged<T> onSelected;
  final PillPalette palette;

  /// Ignored since the controls became icon-only; kept so call sites compile.
  final Widget? trailing;

  /// Drawn on the CURRENT entry inside the menu instead of a ✓ (the sort
  /// control puts its direction arrow here).
  final String? selectedTrailing;

  const MenuPill({
    super.key,
    required this.icon,
    required this.label,
    required this.engaged,
    required this.value,
    required this.entries,
    required this.onSelected,
    required this.palette,
    this.trailing,
    this.selectedTrailing,
  });

  @override
  Widget build(BuildContext context) => PopupMenuButton<T>(
    tooltip: label,
    color: palette.menuSurface,
    elevation: 10,
    position: PopupMenuPosition.under,
    padding: EdgeInsets.zero,
    shape: Ui.facet(radius: 12, side: BorderSide(color: palette.border)),
    onSelected: onSelected,
    itemBuilder: (_) => [
      for (final e in entries)
        PopupMenuItem<T>(
          value: e.key,
          height: 40,
          child: Row(
            children: [
              Expanded(
                child: Text(
                  e.value,
                  style: Ui.label(size: 12).copyWith(
                    color: e.key == value ? palette.accent : palette.ink,
                  ),
                ),
              ),
              if (e.key == value)
                Text(
                  selectedTrailing ?? '✓',
                  style: Ui.value(size: 13).copyWith(color: palette.accent),
                ),
            ],
          ),
        ),
    ],
    child: _IconPlate(icon: icon, engaged: engaged, palette: palette),
  );
}
