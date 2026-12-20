import '../common/widgets/recess_bar.dart';
import '../common/widgets/pop_tile.dart';
import 'package:flutter/material.dart' hide Text;

import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../../core/ui/number_format.dart';
import '../../core/ui/pressable.dart';
import 'data/goods_definitions.dart';
import 'data/resource_icons.dart';
import 'resource_detail_screen.dart';
import 'settlement_controller.dart';
import '../../core/ui/game_text.dart';

/// ALL RESOURCES AT ONE GLANCE — "Epochen-Regale" (user 2026-09-22): one shelf per
/// era, its resources on it as tiles (glyph, stock, rate per hour, a bar of how
/// full the store is). It replaces the eras drop-down under the header, which
/// listed every era's resources as chips; this is the same idea, big enough to
/// carry twenty resources and more without a scroll on a phone.
///
/// GOLD BELONGS TO NO ERA (user 2026-09-22: "Gold ist aber keiner Epoche
/// zugeordnet"), so it stands on a shelf of its own at the top, not on era I's.
///
/// A shelf shows for every era the settlement has reached, and for any later one
/// it already holds something of (a refinery's first output can come early). A
/// tile is the door into that resource's [ResourceDetailScreen].
class ResourcesScreen extends StatefulWidget {
  const ResourcesScreen({super.key});

  @override
  State<ResourcesScreen> createState() => _ResourcesScreenState();
}

/// The eras that get a shelf, each with its resources' ids: Gold first (it
/// belongs to no era — user 2026-09-22), then every era the settlement has
/// reached, plus any later one it already holds something of (a refinery's
/// first output can come early). Shared by [ResourcesScreen] and the
/// header's own resources dropdown (settlement_screen.dart), so "what's
/// currently unlocked" can never drift between the two.
List<({int? era, List<String> ids})> unlockedResourceShelves(
  SettlementController ctrl,
) {
  double amount(String id) => ctrl.resources?.amountOf(id) ?? 0;
  final current = ctrl.dungeonMaxStage;
  return [
    (era: null, ids: const ['gold']),
    for (var r = 1; r <= kMaxRegionOrder; r++)
      if (r <= current || resourceIdsOfRegion(r).any((id) => amount(id) > 0))
        (era: r, ids: resourceIdsOfRegion(r)),
  ];
}

/// "I", "II", … — the eras' own numerals.
String romanNumeral(int n) {
  const numerals = [
    'I',
    'II',
    'III',
    'IV',
    'V',
    'VI',
    'VII',
    'VIII',
    'IX',
    'X',
  ];
  return n >= 1 && n <= numerals.length ? numerals[n - 1] : '$n';
}

class _ResourcesScreenState extends State<ResourcesScreen> {
  @override
  Widget build(BuildContext context) =>
      MenuScaffold(title: 'Resources', child: const ResourceShelves());
}

/// The shelves themselves — the stand-alone screen wraps them, and the Bag
/// shows them as its "Resources" tab (user 2026-11-30). The chrome is built
/// once and only the numbers listen: the controller ticks every few seconds,
/// and rebuilding a whole route on it while a pop transition plays once hung
/// the app on a black screen.
class ResourceShelves extends StatelessWidget {
  const ResourceShelves({super.key});

  @override
  Widget build(BuildContext context) {
    final ctrl = SettlementController();
    return AnimatedBuilder(
      animation: ctrl,
      builder: (context, _) {
        final shelves = unlockedResourceShelves(ctrl);
        final current = ctrl.dungeonMaxStage;
        final rates = ctrl.hourlyRates;
        // Two shelves side by side (user 2026-11-30: smaller tiles, two eras
        // next to each other).
        return LayoutBuilder(
          builder: (context, c) {
            const gap = 14.0;
            // ALWAYS EVERYTHING VISIBLE (user 2026-12-03: "Kacheln so
            // verkleinern, dass alle Ressourcen sichtbar sind immer"): the
            // content's height is known from the tile counts (three tiles a
            // row, two shelves a row), so the layout is made wider by
            // 1/scale and scaled down to fit — no scrolling, nothing hidden.
            // FittedBox corrects any misestimate of the tile height.
            var scale = 1.0;
            if (c.hasBoundedHeight && c.maxHeight > 0) {
              const tileH = 84.0, labelH = 30.0, rowGap = 5.0, shelfGap = 14.0;
              double shelfH(int n) =>
                  labelH + ((n + 2) ~/ 3) * (tileH + rowGap) + shelfGap;
              var total = 0.0;
              for (var i = 0; i < shelves.length; i += 2) {
                final a = shelfH(shelves[i].ids.length);
                final b = i + 1 < shelves.length
                    ? shelfH(shelves[i + 1].ids.length)
                    : 0.0;
                total += a > b ? a : b;
              }
              if (total > c.maxHeight) scale = c.maxHeight / total;
            }
            final layoutW = (c.maxWidth / scale).floorToDouble();
            final w = ((layoutW - gap) / 2).floorToDouble();
            final content = SizedBox(
              width: layoutW,
              child: Wrap(
                spacing: gap,
                children: [
                  for (final s in shelves)
                    SizedBox(
                      width: w,
                      child: _shelf(s.era, s.ids, current, rates),
                    ),
                ],
              ),
            );
            if (!c.hasBoundedHeight) {
              return SingleChildScrollView(child: content);
            }
            return FittedBox(
              fit: BoxFit.scaleDown,
              alignment: Alignment.topCenter,
              child: content,
            );
          },
        );
      },
    );
  }

  /// One shelf (user 2026-11-30: the same boxes the production page uses): the
  /// era's name as a section label, its resources as tiles, four across.
  Widget _shelf(
    int? era,
    List<String> ids,
    int current,
    Map<String, double> rates,
  ) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          // No "Gold" / "Era N" captions (user 2026-12-06).
          LayoutBuilder(
            builder: (context, c) {
              const gap = 5.0;
              final w = ((c.maxWidth - gap * 2) / 3).floorToDouble();
              return Wrap(
                spacing: gap,
                runSpacing: gap,
                children: [
                  for (final id in ids)
                    SizedBox(
                      width: w,
                      child: ResourceBoxTile(id: id, rate: rates[id] ?? 0),
                    ),
                ],
              );
            },
          ),
        ],
      ),
    );
  }
}

/// One resource, as a pressable tile — a glyph, its stock, its hourly rate,
/// and (when it has a ceiling) a bar of how full the store is. A full store
/// has a red rim; one with nothing in it and nothing coming is dimmed. Tap
/// opens its [ResourceDetailScreen]. Pulled out of [ResourcesScreen]'s own
/// shelf (2026-09-30) so the header's resources dropdown can show the exact
/// same tile instead of a copy that could drift out of sync with it.
class ResourceTile extends StatelessWidget {
  final String id;
  final double rate;

  const ResourceTile({super.key, required this.id, required this.rate});

  @override
  Widget build(BuildContext context) {
    final ctrl = SettlementController();
    final amount = ctrl.resources?.amountOf(id) ?? 0;
    final cap = ctrl.storageCapacity(id);
    final full = cap > 0 && amount >= cap;
    final empty = amount < 1 && rate <= 0;
    final frac = cap > 0 ? (amount / cap).clamp(0.0, 1.0) : 0.0;
    final rateColor = rate < 0
        ? UiPalette.warn
        : rate > 0
        ? UiPalette.better
        : UiPalette.textFaint;
    return Opacity(
      opacity: empty ? 0.55 : 1,
      child: Pressable(
        behavior: HitTestBehavior.opaque,
        onTap: () => Navigator.push(
          context,
          MaterialPageRoute(
            builder: (_) => ResourceDetailScreen(
              resourceId: id,
              emoji: resourceEmoji(id),
              title: resourceName(id),
            ),
          ),
        ),
        child: Container(
          padding: const EdgeInsets.fromLTRB(8, 3, 8, 3),
          // The same box as everywhere, no red rim when full (user 2026-11-30).
          decoration: raisedTile(radius: 10),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Row(
                children: [
                  Text(resourceEmoji(id), style: const TextStyle(fontSize: 14)),
                  const SizedBox(width: 5),
                  Text(
                    shortNumber(amount),
                    style: Ui.value(size: 12.5).copyWith(color: UiPalette.text),
                  ),
                  const Spacer(),
                  Text(
                    _rateText(rate),
                    style: Ui.dim(
                      size: 10.5,
                    ).copyWith(color: rateColor, fontWeight: FontWeight.w400),
                  ),
                ],
              ),
              if (cap > 0) ...[
                const SizedBox(height: 4),
                RecessBar(
                  value: frac,
                  color: full ? UiPalette.warn : UiPalette.gold,
                  height: 6,
                  onDark: true,
                  animationDuration: Duration.zero,
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }

  /// "+39.8", "−6", "–" — the hourly rate without its unit (the tile is small).
  static String _rateText(double r) => r == 0
      ? '–'
      : '${r > 0 ? '+' : '−'}${r.abs().toStringAsFixed(r.abs() >= 10 ? 0 : 1)}';
}

/// One resource as a production-page style box: the glyph big on top, the
/// stock, the rate, and (with a ceiling) the store's bar. Tap opens its
/// [ResourceDetailScreen].
class ResourceBoxTile extends StatelessWidget {
  final String id;
  final double rate;

  const ResourceBoxTile({super.key, required this.id, required this.rate});

  @override
  Widget build(BuildContext context) {
    final ctrl = SettlementController();
    final amount = ctrl.resources?.amountOf(id) ?? 0;
    final cap = ctrl.storageCapacity(id);
    final empty = amount < 1 && rate <= 0;
    final frac = cap > 0 ? (amount / cap).clamp(0.0, 1.0) : 0.0;
    final rateColor = rate < 0
        ? UiPalette.warn
        : rate > 0
        ? UiPalette.better
        : UiPalette.textFaint;
    return Opacity(
      opacity: empty ? 0.55 : 1,
      child: Pressable(
        behavior: HitTestBehavior.opaque,
        onTap: () => Navigator.push(
          context,
          MaterialPageRoute(
            builder: (_) => ResourceDetailScreen(
              resourceId: id,
              emoji: resourceEmoji(id),
              title: resourceName(id),
            ),
          ),
        ),
        child: PopTile(
          art: Center(
            child: Text(resourceEmoji(id), style: const TextStyle(fontSize: 38)),
          ),
          name: resourceName(id),
          line: shortNumber(amount),
          // Stock and hourly rate side by side (user 2026-12-06).
          lineWidget: Row(
            mainAxisAlignment: MainAxisAlignment.center,
            crossAxisAlignment: CrossAxisAlignment.baseline,
            textBaseline: TextBaseline.alphabetic,
            children: [
              Flexible(
                child: Text(
                  shortNumber(amount),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: Ui.value(size: 12).copyWith(color: UiPalette.textSoft),
                ),
              ),
              const SizedBox(width: 6),
              Text(
                ResourceTile._rateText(rate) == '–'
                    ? '–'
                    : '${ResourceTile._rateText(rate)}/h',
                maxLines: 1,
                style: Ui.dim(
                  size: 10,
                ).copyWith(color: rateColor, fontWeight: FontWeight.w400),
              ),
            ],
          ),
          footer: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              if (cap > 0) ...[
                const SizedBox(height: 3),
                RecessBar(
                  value: frac,
                  color: UiPalette.gold,
                  height: 6,
                  onDark: true,
                  animationDuration: Duration.zero,
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
