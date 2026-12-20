import 'package:flutter/material.dart' hide Text;

import '../../core/theme/kit_inputs.dart';
import '../../core/theme/ui_kit.dart';
import '../../core/theme/ui_theme.dart';
import '../../core/ui/game_text.dart';
import '../../core/ui/pressable.dart';
import '../social/services/friends_service.dart';

/// Asks a freshly graduated player for a username (pro pass 2026-11-26).
/// Nothing in the guided start ever mentioned one, so the profile said "No
/// username yet" and friends could not find the player. One field, one gold
/// button, and a plain "Later" — never a wall.
///
/// Returns quietly when the account already has a name or the lookup fails.
Future<void> showUsernamePromptIfNeeded(BuildContext context) async {
  final svc = FriendsService();
  String? existing;
  try {
    existing = await svc.loadMyUsername();
  } catch (_) {
    return;
  }
  if (existing != null && existing.trim().isNotEmpty) return;
  if (!context.mounted) return;
  await showDialog<void>(
    context: context,
    barrierColor: UiPalette.dim,
    barrierDismissible: false,
    builder: (ctx) => Dialog(
      backgroundColor: Colors.transparent,
      elevation: 0,
      insetPadding: const EdgeInsets.symmetric(horizontal: 24, vertical: 8),
      child: UsernamePromptCard(
        save: svc.setUsername,
        onDone: () => Navigator.pop(ctx),
      ),
    ),
  );
}

class UsernamePromptCard extends StatefulWidget {
  /// Saves the name; throws when it is taken or the write fails.
  final Future<void> Function(String name) save;
  final VoidCallback onDone;

  const UsernamePromptCard({
    super.key,
    required this.save,
    required this.onDone,
  });

  @override
  State<UsernamePromptCard> createState() => _UsernamePromptCardState();
}

class _UsernamePromptCardState extends State<UsernamePromptCard> {
  final _ctrl = TextEditingController();
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final name = _ctrl.text.trim();
    if (name.length < 2) {
      setState(() => _error = 'At least 2 characters.');
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await widget.save(name);
      if (mounted) widget.onDone();
    } catch (e) {
      final taken =
          e.toString().toLowerCase().contains('duplicate') ||
          e.toString().contains('23505');
      if (!mounted) return;
      setState(() {
        _busy = false;
        _error = taken
            ? 'That name is taken — try another.'
            : 'Could not save, try later.';
      });
    }
  }

  @override
  Widget build(BuildContext context) => Center(
    child: ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 380),
      child: uiCard(
        padding: const EdgeInsets.all(16),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'WHAT SHOULD WE CALL YOU?',
              style: TextStyle(
                fontSize: 10,
                letterSpacing: 1.1,
                color: UiPalette.accent,
              ),
            ),
            const SizedBox(height: 6),
            Text(
              'Pick a username',
              style: Ui.title(size: 17).copyWith(color: UiPalette.text),
            ),
            const SizedBox(height: 4),
            Text(
              'Friends find you by it. You can change it any time in Profile.',
              style: Ui.label(
                size: 11,
              ).copyWith(color: UiPalette.textSoft, height: 1.3),
            ),
            const SizedBox(height: 10),
            KitField(
              controller: _ctrl,
              autofocus: false,
              maxLength: 24,
              fontSize: 13,
              height: 38,
              onChanged: (_) => setState(() => _error = null),
              onSubmitted: (_) => _submit(),
            ),
            if (_error != null)
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text(
                  _error!,
                  style: Ui.label(size: 11).copyWith(color: UiPalette.warn),
                ),
              ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: Pressable(
                    onTap: _busy ? null : widget.onDone,
                    child: Container(
                      height: 38,
                      alignment: Alignment.center,
                      decoration: menuButton(),
                      child: Text(
                        'Later',
                        style: Ui.label(
                          size: 13,
                        ).copyWith(color: UiPalette.text),
                      ),
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Pressable(
                    onTap: _busy ? null : _submit,
                    child: Container(
                      height: 38,
                      alignment: Alignment.center,
                      decoration: goldButton(active: !_busy),
                      child: Text(
                        _busy ? 'Saving…' : 'Save',
                        style: Ui.title(
                          size: 13,
                        ).copyWith(color: goldButtonInk(active: !_busy)),
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    ),
  );
}
