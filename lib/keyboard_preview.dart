// Try the in-game keyboard on its own:
// flutter run -d web-server -t lib/keyboard_preview.dart
import 'package:flutter/material.dart';

import 'core/theme/app_theme.dart';
import 'core/theme/kit_inputs.dart';
import 'core/theme/ui_theme.dart';
import 'core/theme/voxel_kit.dart';
import 'core/ui/game_keyboard.dart';
import 'core/ui/phone_frame.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  GameKeyboard.install();
  runApp(const _Preview());
}

class _Preview extends StatefulWidget {
  const _Preview();

  @override
  State<_Preview> createState() => _PreviewState();
}

class _PreviewState extends State<_Preview> {
  final _chat = TextEditingController();
  final _mail = TextEditingController();
  final _number = TextEditingController();
  final _sent = <String>[];

  void _send(String text) {
    if (text.isEmpty) return;
    setState(() => _sent.add(text));
    _chat.clear();
  }

  @override
  Widget build(BuildContext context) => MaterialApp(
    debugShowCheckedModeBanner: false,
    theme: buildParchmentTheme(),
    builder: (context, child) => MediaQuery(
      data: MediaQuery.of(context).copyWith(textScaler: const VoxelTextScaler()),
      child: PhoneFrame(
        child: Stack(
          fit: StackFit.expand,
          children: [child!, const GameKeyboardHost()],
        ),
      ),
    ),
    home: Scaffold(
      backgroundColor: Ui.panelMid,
      resizeToAvoidBottomInset: false,
      body: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          spacing: 8,
          children: [
            KitField(
              controller: _chat,
              hint: 'Chat message',
              textInputAction: TextInputAction.send,
              onSubmitted: _send,
            ),
            KitField(
              controller: _mail,
              hint: 'E-mail',
              keyboardType: TextInputType.emailAddress,
            ),
            KitField(
              controller: _number,
              hint: 'Amount',
              keyboardType: TextInputType.number,
              numeric: true,
            ),
            for (final line in _sent.reversed.take(3))
              Text(line, style: Ui.label(size: 13)),
          ],
        ),
      ),
    ),
  );
}
