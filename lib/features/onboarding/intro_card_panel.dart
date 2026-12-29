import 'dart:async';

import 'package:flutter/material.dart' hide Text;

import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../../core/analytics/game_analytics.dart';
import '../../core/ui/feel.dart';
import '../../core/ui/pressable.dart';
import '../creatures/models/expedition.dart';
import '../creatures/services/expedition_controller.dart';
import '../settlement/settlement_controller.dart';
import '../social/social_actions.dart' show confirmDialog;
import 'intro_companion.dart';
import 'intro_flow.dart';
import '../../core/ui/game_text.dart';
import '../../core/theme/voxel_kit.dart';

/// The new-player guidance card, shown over the settlement map for as long as
/// the intro chain runs. Deliberately a card the player can ignore rather than
/// a modal tour: it names the next move and gets out of the way.
///
/// REDESIGNED 2026-12-11: the card is now Wick's speech — the guide
/// ([WickCompanion]) sits beside the words, the words arrive typewriter-style
/// (a tap shows them at once), the header says which CHAPTER of five this is
/// with a segmented bar that fills as the chapter's steps are done, and the
/// opening beat is a two-page story before any instruction. The skip cross
/// only exists from chapter 2 on ([IntroChapter.allowsSkip]).
///
/// In the cream kit like the rest of the app: [uiCard] for the body,
/// [goldButton] for the call-to-action, [KitCloseButton] for the skip, and the
/// shared cream [confirmDialog] behind it.
///
/// Sizing is the caller's job — the settlement screen centres this over the
/// map and caps it at 520 px (see SettlementScreen._introCard).
class IntroCardPanel extends StatefulWidget {
  final SettlementController ctrl;

  /// Opens the screen a step's call-to-action points at. The card owns no
  /// navigation of its own — the settlement screen already has these routes.
  final void Function(IntroDestination) onNavigate;

  const IntroCardPanel({
    super.key,
    required this.ctrl,
    required this.onNavigate,
  });

  @override
  State<IntroCardPanel> createState() => _IntroCardPanelState();
}

class _IntroCardPanelState extends State<IntroCardPanel> {
  /// Which story page the welcome card is on (index into IntroCard.story;
  /// == story.length means "the body page").
  int _page = 0;

  /// Set by a tap on the card: the current text is shown whole at once.
  bool _revealAll = false;
  String? _revealFor;

  /// True while the typewriter is still putting words on the card — Wick
  /// talks exactly that long.
  bool _talking = false;

  /// Bumped when the step changes, so Wick hops once for the finished step.
  int _hop = 0;
  IntroStep? _lastStep;

  SettlementController get ctrl => widget.ctrl;

  @override
  Widget build(BuildContext context) {
    // Rebuild on expedition changes too: the capture step's CTA flips from
    // "Open the map" to "Open Trips" the moment the hunt is dispatched, and
    // waiting for the settlement's 5s tick to notice would leave the lit
    // button pointing at the wrong place.
    return AnimatedBuilder(
      animation: ExpeditionController(),
      builder: (context, _) => _card(context),
    );
  }

  Widget _card(BuildContext context) {
    final step = ctrl.introStep;
    final card = introCardFor(step);
    final chapter = IntroChapter.of(step);
    if (card == null || chapter == null) return const SizedBox.shrink();

    // The catch step spans a trip: once the hunt is out, the job is playing
    // it from the Trips list, not sending another one — the CTA follows.
    final capturePending =
        step == IntroStep.firstCapture &&
        ExpeditionController().expeditions.any(
          (e) => e.type == ExpeditionType.capture,
        );

    // Story pages (welcome only): "Next" until the last page, whose button is
    // the card's own CTA.
    final inStory = _page < card.story.length;
    final text = inStory ? card.story[_page] : card.body;
    final ctaLabel = inStory
        ? 'Next'
        : (capturePending ? 'Open Trips' : card.ctaLabel);
    final destination = capturePending
        ? IntroDestination.trips
        : card.destination;

    if (_revealFor != text) {
      _revealFor = text;
      _revealAll = false;
    }

    final waitingForTap = ctaLabel == null;
    if (_lastStep != null && _lastStep != step) _hop++;
    _lastStep = step;

    final guide = Padding(
      padding: const EdgeInsets.only(right: 4),
      child: WickCompanion(
        mood: _talking
            ? WickMood.talk
            : (waitingForTap ? WickMood.point : WickMood.calm),
        hopTick: _hop,
        size: 100,
      ),
    );
    // The wizard stands BESIDE the card, not inside it (user 2026-12-12).
    final cardBox = uiCard(
      padding: const EdgeInsets.fromLTRB(14, 12, 16, 14),
      // The skip cross rides the card's own corner, like every other cream
      // surface's leaving button — only from chapter 2 on.
      corner: chapter.allowsSkip ? _skipButton(context) : null,
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            child: GestureDetector(
              behavior: HitTestBehavior.translucent,
              // A tap anywhere on the words finishes the typing.
              onTap: () => setState(() => _revealAll = true),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  _chapterTrail(
                    step,
                    chapter,
                    reserveCorner: chapter.allowsSkip,
                  ),
                  const SizedBox(height: 8),
                  // FLAT heading, never a gold pill — in this kit a pill means
                  // "pressable", and the title is not (see ui_kit.dart).
                  Text(
                    card.title,
                    style: Ui.title(size: 16).copyWith(color: UiPalette.text),
                  ),
                  const SizedBox(height: 6),
                  TypewriterText(
                    text: text,
                    instant: _revealAll,
                    onTalking: (on) {
                      if (mounted && _talking != on) {
                        setState(() => _talking = on);
                      }
                    },
                    style: Ui.label(
                      size: 12,
                    ).copyWith(color: UiPalette.textSoft, height: 1.3),
                  ),
                  if (ctaLabel != null && destination != null) ...[
                    const SizedBox(height: 12),
                    _ctaButton(ctaLabel, destination, step, inStory: inStory),
                  ],
                ],
              ),
            ),
          ),
        ],
      ),
    );
    return Row(
      crossAxisAlignment: CrossAxisAlignment.end,
      children: [
        guide,
        Expanded(child: cardBox),
      ],
    );
  }

  /// "CHAPTER 2 · FIRST BATTLE" and, under it, five segments — one per
  /// chapter — done ones solid, the current one filling with the progress of
  /// its own steps. A new player has no idea how long a tutorial is; this
  /// answers "how much more of this?" at a glance.
  Widget _chapterTrail(
    IntroStep step,
    IntroChapter chapter, {
    required bool reserveCorner,
  }) {
    final progress = introChapterProgress(step);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: EdgeInsets.only(
            right: reserveCorner ? KitCloseButton.size - 8 : 0,
          ),
          child: Text(
            'CHAPTER ${chapter.number} · ${chapter.title.toUpperCase()}',
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(
              fontSize: 10,
              fontWeight: FontWeight.w400,
              letterSpacing: 1.1,
              color: UiPalette.accent,
            ),
          ),
        ),
        const SizedBox(height: 5),
        Padding(
          padding: EdgeInsets.only(
            right: reserveCorner ? KitCloseButton.size - 8 : 0,
          ),
          child: Row(
            children: [
              for (var i = 0; i < IntroChapter.count; i++) ...[
                if (i > 0) const SizedBox(width: 3),
                Expanded(
                  child: _Segment(
                    fill: i < chapter.index
                        ? 1
                        : i == chapter.index
                        ? 0.18 + progress * 0.82
                        : 0,
                    current: i == chapter.index,
                  ),
                ),
              ],
            ],
          ),
        ),
      ],
    );
  }

  Widget _ctaButton(
    String label,
    IntroDestination destination,
    IntroStep step, {
    required bool inStory,
  }) => Pressable(
    onTap: () {
      if (inStory) {
        Feel.tap();
        setState(() => _page++);
        return;
      }
      // welcome has no milestone of its own to advance from elsewhere, so
      // its CTA just advances the chain — the player stays on the
      // settlement map and sees the pickStarter step next, which (like
      // every other narration-only step) hands straight off to the quick
      // menu's own Monsters tile with no card button of its own to press
      // (user 2026-09-02: "Wenn ich auf lets go klicke, soll ich noch auf
      // der Karte bleiben"; 2026-09-30: pickStarter itself dropped its own
      // CTA the same way firstNode/firstCapture already had).
      if (step == IntroStep.welcome) {
        unawaited(ctrl.advanceIntro(step));
        return;
      }
      widget.onNavigate(destination);
    },
    child: Container(
      width: double.infinity,
      constraints: const BoxConstraints(minHeight: Ui.tapTarget),
      alignment: Alignment.center,
      decoration: goldButton(),
      child: Text(
        label,
        textAlign: TextAlign.center,
        style: Ui.title(size: 13).copyWith(color: goldButtonInk()),
      ),
    ),
  );

  Widget _skipButton(BuildContext context) => KitCloseButton(
    onTap: () async {
      final ok = await confirmDialog(
        context,
        title: 'Skip the intro?',
        body:
            'You will lose the head start that comes with it: faster '
            'expeditions and building, and weakened enemies. This cannot be '
            'undone.',
        confirmLabel: 'Skip',
        danger: true,
        cancelLabel: 'Keep it',
      );
      if (ok) {
        GameAnalytics.log('tutorial_skip', {'step': ctrl.introStep.name});
        await ctrl.skipIntro();
      }
    },
  );
}

/// One chapter's segment in the trail: solid when done, partly filled gold for
/// the current chapter, hollow for what is still to come.
class _Segment extends StatelessWidget {
  final double fill;
  final bool current;

  const _Segment({required this.fill, required this.current});

  @override
  Widget build(BuildContext context) => Container(
    height: 6,
    decoration: blockBox(
      border: Border.all(color: UiPalette.tan.withValues(alpha: 0.55)),
    ),
    child: Align(
      alignment: Alignment.centerLeft,
      child: FractionallySizedBox(
        widthFactor: fill.clamp(0.0, 1.0),
        heightFactor: 1,
        child: ColoredBox(color: current ? UiPalette.gold : UiPalette.tan),
      ),
    ),
  );
}
