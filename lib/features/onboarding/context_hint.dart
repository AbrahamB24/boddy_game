import 'package:flutter/material.dart' hide Text;
import 'package:shared_preferences/shared_preferences.dart';

import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../../core/ui/game_text.dart';
import '../../core/ui/pressable.dart';
import '../settlement/settlement_controller.dart';
import 'intro_companion.dart';

/// One-time, in-context explanations for the systems the guided start does
/// NOT teach (redesign 2026-12-11). The tutorial stays at five short chapters;
/// everything else — breeding, the guild, the combat school … — is explained
/// by Wick the first time the player opens that screen, once, and never again.
///
/// Call [showOnce] from a screen's first frame. It does nothing while the
/// guided start is still running (that has its own voice and its own dimmed
/// screen) and nothing the second time (the "seen" flag is stored per hint id
/// in shared preferences).
class ContextHints {
  ContextHints._();

  /// Off under the widget-test binding, so the hundreds of screen tests do not
  /// find a tip dialog laid over the screen they are checking. The hint's own
  /// test sets this to true.
  static bool enabled = !WidgetsBinding.instance.runtimeType
      .toString()
      .contains('Test');

  static String _key(String id) => 'context_hint_seen_$id';

  /// Whether [id] was already shown on this device.
  static Future<bool> seen(String id) async =>
      (await SharedPreferences.getInstance()).getBool(_key(id)) ?? false;

  /// Forgets every shown hint (settings → "Show tips again").
  static Future<void> resetAll() async {
    final p = await SharedPreferences.getInstance();
    for (final k in p.getKeys().where(
      (k) => k.startsWith('context_hint_seen_'),
    )) {
      await p.remove(k);
    }
  }

  static Future<void> showOnce(
    BuildContext context, {
    required String id,
    required String title,
    required String body,
  }) async {
    if (!enabled) return;
    if (SettlementController().introStep.isActive) return;
    try {
      if (await seen(id)) return;
      final p = await SharedPreferences.getInstance();
      await p.setBool(_key(id), true);
    } catch (e) {
      // No storage (or a test without it): a tip is never worth an error.
      return;
    }
    if (!context.mounted) return;
    await showDialog<void>(
      context: context,
      barrierColor: const Color(0x66000000),
      builder: (ctx) => Dialog(
        backgroundColor: Colors.transparent,
        elevation: 0,
        insetPadding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 460),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                const Padding(
                  padding: EdgeInsets.only(right: 4),
                  child: WickCompanion(size: 100),
                ),
                Expanded(
                  child: uiCard(
                    padding: const EdgeInsets.fromLTRB(14, 12, 16, 14),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                'WICK\'S TIP',
                                style: TextStyle(
                                  fontSize: 10,
                                  letterSpacing: 1.1,
                                  color: UiPalette.accent,
                                ),
                              ),
                              const SizedBox(height: 4),
                              Text(
                                title,
                                style: Ui.title(
                                  size: 16,
                                ).copyWith(color: UiPalette.text),
                              ),
                              const SizedBox(height: 6),
                              TypewriterText(
                                text: body,
                                style: Ui.label(size: 12).copyWith(
                                  color: UiPalette.textSoft,
                                  height: 1.3,
                                ),
                              ),
                              const SizedBox(height: 12),
                              Pressable(
                                onTap: () => Navigator.pop(ctx),
                                child: Container(
                                  width: double.infinity,
                                  constraints: const BoxConstraints(
                                    minHeight: Ui.tapTarget,
                                  ),
                                  alignment: Alignment.center,
                                  decoration: goldButton(),
                                  child: Text(
                                    'Got it',
                                    style: Ui.title(
                                      size: 13,
                                    ).copyWith(color: goldButtonInk()),
                                  ),
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
