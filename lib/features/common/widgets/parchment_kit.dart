import '../../../core/theme/kit_buttons.dart';
import '../../../core/theme/kit_inputs.dart';
import 'package:flutter/material.dart' hide Text;

import '../../../core/theme/foe_theme.dart';
import '../../settlement/widgets/parchment_sheet.dart';
import '../../../core/theme/cream_kit.dart';
import '../../settlement/widgets/scroll_paper.dart' show kActionGreen;
import 'parchment_page.dart';
import '../../../core/ui/pressable.dart';
import '../../../core/ui/game_text.dart';

// ── The pieces a parchment SCREEN is made of ───────────────────────────────
//
// ParchmentPage gave every screen the same sheet of paper and the same running
// head; ParchmentSheet did it for the bottom sheets. What neither covered is
// what goes ON the paper — the section rules, the cards, the buttons — so each
// screen grew its own, and several never converted at all: the expeditions hub
// was still printing DARK panels and dark buttons onto a light page, which is
// two materials in one frame.
//
// These are those pieces, once. Nothing here is novel: every value is lifted
// from the screens that were already right (the building dialog, the healing
// hut, the market), so adopting the kit changes nothing visually on them and
// fixes the ones that drifted.

/// Ink at its three strengths — the same trio every parchment surface uses.
/// Re-exported from [ParchmentSheet] so a screen needs one import, not two.
const Color kInk = ParchmentSheet.ink;
Color get kInkSoft => ParchmentSheet.inkSoft;
Color get kInkFaint => ParchmentSheet.inkFaint;

/// The warm accent that marks a value worth looking at.
const Color kAccent = ParchmentSheet.accent;

/// A heading with its one-line status, and a rule running to the edge.
///
/// The rule is what makes a long scroll readable: without it the sections run
/// together and the eye has nothing to catch on the way down.
class ParchmentSectionHeader extends StatelessWidget {
  final String title;

  /// What this section is currently worth reading for — "2 on the road".
  final String? hint;

  /// A control at the far right — usually an [ParchmentInfoButton] holding the
  /// reference material the section itself is better off without.
  final Widget? trailing;

  const ParchmentSectionHeader({
    super.key,
    required this.title,
    this.hint,
    this.trailing,
  });

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: 4, bottom: 8),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.center,
      children: [
        Text(
          title.toUpperCase(),
          style: FoE.label(
            size: 11,
          ).copyWith(color: kAccent, letterSpacing: 1.2),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: Container(
            height: 1,
            color: CreamPalette.tan.withValues(alpha: 0.55),
          ),
        ),
        if (hint != null) ...[
          const SizedBox(width: 10),
          Text(hint!, style: FoE.dim(size: 10).copyWith(color: kInkFaint)),
        ],
        if (trailing != null) ...[const SizedBox(width: 6), trailing!],
      ],
    ),
  );
}

/// A small ⓘ that opens reference material.
///
/// The point is what it lets a screen NOT show (user 2026-07-30, on the hunt
/// sheet: "Seltenheit kann in ein kleines 'i' gepackt werden"). Odds tables and
/// timing tables never change with the choice being made, so on the page they
/// are a wall between the player and the decision; behind an ⓘ they are still
/// one tap away for whoever wants them.
class ParchmentInfoButton extends StatelessWidget {
  final String title;

  /// Built when opened, so a table that depends on the current selection is
  /// computed fresh rather than captured stale.
  final List<Widget> Function(BuildContext context) content;

  const ParchmentInfoButton({
    super.key,
    required this.title,
    required this.content,
  });

  @override
  Widget build(BuildContext context) => Pressable(
    onTap: () => showDialog<void>(
      context: context,
      // The same shell every settlement popup converged on (user 2026-09-11:
      // "den find odds screen genau so gestalten wie der Gebäude
      // Detailscreen") — [ParchmentDialog] already IS that shape (gradient
      // card, meander bands, title band, Close button), so this stopped
      // needing its own flat, hand-rolled Dialog.
      builder: (dctx) => ParchmentDialog(
        title: title,
        // Horizontal 32 (2026-09-11) — the dialog's own meander bands sit at
        // x∈[14,30] from each edge (see ParchmentDialog), and this content
        // used to start at 0, running straight under them.
        child: SingleChildScrollView(
          padding: const EdgeInsets.symmetric(horizontal: 32, vertical: 4),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: content(dctx),
          ),
        ),
      ),
    ),
    child: Container(
      width: 20,
      height: 20,
      alignment: Alignment.center,
      decoration: BoxDecoration(
        shape: BoxShape.rectangle,
        border: Border.all(color: kAccent.withValues(alpha: 0.6)),
      ),
      child: Text('i', style: FoE.label(size: 11).copyWith(color: kAccent)),
    ),
  );
}

/// A card on the paper: the light raised tile of the building-dialog template,
/// with a gold rim for the one that wants attention.
class ParchmentCard extends StatelessWidget {
  final Widget child;
  final EdgeInsets padding;

  /// Marks the card as the one to act on — a landed trip, a ready egg.
  final bool highlight;

  /// Dims the whole card: a target that can't be sent right now.
  final bool muted;

  final VoidCallback? onTap;

  const ParchmentCard({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(12),
    this.highlight = false,
    this.muted = false,
    this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final card = AnimatedOpacity(
      duration: const Duration(milliseconds: 150),
      opacity: muted ? 0.55 : 1,
      child: Container(
        width: double.infinity,
        padding: padding,
        decoration: raisedTile(lit: highlight),
        child: child,
      ),
    );
    if (onTap == null) return card;
    return Pressable(
      behavior: HitTestBehavior.opaque,
      onTap: onTap,
      child: card,
    );
  }
}

/// The app's own confirm box, on paper.
///
/// [showDialog] with Material's AlertDialog was the last dark surface the
/// expeditions hub put on screen: a near-black panel over a parchment page,
/// for the one moment the player is being asked to be sure.
Future<bool> parchmentConfirm(
  BuildContext context, {
  required String title,
  required String message,
  String? confirmLabel,
  String cancelLabel = 'Keep',
  bool danger = false,
}) async {
  final ok = await showDialog<bool>(
    context: context,
    builder: (dctx) => Dialog(
      backgroundColor: Colors.transparent,
      elevation: 0,
      child: SizedBox(
        width: 320,
        // The template's card, with a flat heading (user 2026-09-18).
        child: creamCard(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 16),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              CreamHeading(title: title),
              const SizedBox(height: 10),
              Text(
                message,
                style: FoE.label(size: 12).copyWith(color: kInkSoft),
              ),
              const SizedBox(height: 16),
              Row(
                children: [
                  Expanded(
                    child: TileButton(cancelLabel, expand: true, onTap: () => Navigator.pop(dctx, false)),
                  ),
                  if (confirmLabel != null) const SizedBox(width: 10),
                  if (confirmLabel != null)
                    Expanded(
                    child: GoldButton(confirmLabel, expand: true, danger: danger, onTap: () => Navigator.pop(dctx, true)),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    ),
  );
  return ok ?? false;
}

/// A one-line text prompt in the same card as [parchmentConfirm]. Returns the
/// typed text, or null when cancelled.
Future<String?> parchmentPrompt(
  BuildContext context, {
  required String title,
  String? hint,
  String initial = '',
  String confirmLabel = 'Save',
  String cancelLabel = 'Cancel',
  int? maxLength,
}) {
  final controller = TextEditingController(text: initial);
  return showDialog<String>(
    context: context,
    builder: (dctx) => Dialog(
      backgroundColor: Colors.transparent,
      elevation: 0,
      child: SizedBox(
        width: 320,
        child: creamCard(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 16),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              CreamHeading(title: title),
              const SizedBox(height: 10),
              KitField(
                controller: controller,
                autofocus: true,
                maxLength: maxLength,
                hint: hint,
                height: 40,
                fontSize: 14,
                onSubmitted: (v) => Navigator.pop(dctx, v),
              ),
              const SizedBox(height: 16),
              Row(
                children: [
                  Expanded(
                    child: TileButton(cancelLabel, expand: true, onTap: () => Navigator.pop(dctx)),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: GoldButton(confirmLabel, expand: true, onTap: () => Navigator.pop(dctx, controller.text)),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    ),
  );
}

/// Pick one of [options] in the same card as [parchmentConfirm].
Future<T?> parchmentChoose<T>(
  BuildContext context, {
  required String title,
  required List<(T, String)> options,
}) => showDialog<T>(
  context: context,
  builder: (dctx) => Dialog(
    backgroundColor: Colors.transparent,
    elevation: 0,
    child: SizedBox(
      width: 340,
      child: creamCard(
        padding: const EdgeInsets.fromLTRB(16, 12, 16, 16),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            CreamHeading(title: title),
            const SizedBox(height: 10),
            Flexible(
              child: SingleChildScrollView(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    for (final o in options) ...[
                      TileButton(o.$2, expand: true, onTap: () => Navigator.pop(dctx, o.$1)),
                      const SizedBox(height: 6),
                    ],
                  ],
                ),
              ),
            ),
            const SizedBox(height: 6),
            TileButton('Cancel', expand: true, onTap: () => Navigator.pop(dctx)),
          ],
        ),
      ),
    ),
  ),
);

/// The colour a positive/"go" state is drawn in on paper — the action green
/// the parchment buttons already use, so a progress bar and the button that
/// starts it agree.
const Color kParchmentGo = kActionGreen;
