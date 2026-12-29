import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart' hide Text;
import 'package:flutter/scheduler.dart';
import 'package:flutter/services.dart';

import '../theme/ui_theme.dart';
import '../theme/voxel_kit.dart' show vr;
import 'feel.dart';
import 'game_text.dart';

/// The game's own on-screen keyboard. It takes the place of the system keyboard
/// for EVERY text field of the app (Flutter's [TextInputControl]), so no field
/// has to know about it.
///
/// In landscape a keyboard covers most of the screen, so the panel carries its
/// own line showing what is being typed: nothing on the screen has to move.
class GameKeyboard extends ChangeNotifier
    with TextInputControl, WidgetsBindingObserver {
  GameKeyboard._();

  static final GameKeyboard instance = GameKeyboard._();

  TextInputClient? _client;
  TextInputConfiguration _config = const TextInputConfiguration();
  TextEditingValue _value = TextEditingValue.empty;
  bool _shown = false;

  bool get visible => _shown && _client != null;
  TextInputConfiguration get config => _config;
  TextEditingValue get value => _value;

  /// Phones only: with a hardware keyboard the fields keep the normal input.
  /// In a desktop browser `?keyboard=1` turns it on for testing.
  static bool get wanted {
    if (kIsWeb && Uri.base.queryParameters['keyboard'] == '1') return true;
    return defaultTargetPlatform == TargetPlatform.android ||
        defaultTargetPlatform == TargetPlatform.iOS;
  }

  /// Call once before runApp (the back button has to reach the keyboard before
  /// the app's navigator).
  static void install() {
    TextInput.setInputControl(instance);
    WidgetsBinding.instance.addObserver(instance);
  }

  @visibleForTesting
  static void uninstall() {
    TextInput.restorePlatformInputControl();
    WidgetsBinding.instance.removeObserver(instance);
    instance._client = null;
    instance._shown = false;
  }

  // ── What the framework tells us ────────────────────────────────────────

  @override
  void attach(TextInputClient client, TextInputConfiguration configuration) {
    _client = client;
    _config = configuration;
    _value = client.currentTextEditingValue ?? TextEditingValue.empty;
    _changed();
  }

  @override
  void detach(TextInputClient client) {
    if (_client != client) return;
    _client = null;
    _changed();
  }

  @override
  void updateConfig(TextInputConfiguration configuration) {
    _config = configuration;
    _changed();
  }

  @override
  void setEditingState(TextEditingValue value) {
    _value = value;
    _changed();
  }

  @override
  void show() {
    _shown = true;
    _changed();
  }

  @override
  void hide() {
    _shown = false;
    _changed();
  }

  /// The framework may call in while widgets are being built (autofocus).
  void _changed() {
    if (SchedulerBinding.instance.schedulerPhase ==
        SchedulerPhase.persistentCallbacks) {
      SchedulerBinding.instance.addPostFrameCallback((_) => notifyListeners());
    } else {
      notifyListeners();
    }
  }

  @override
  Future<bool> didPopRoute() async {
    if (!visible) return false;
    close();
    return true;
  }

  // ── What the player does ───────────────────────────────────────────────

  TextSelection get _selection => _value.selection.isValid
      ? _value.selection
      : TextSelection.collapsed(offset: _value.text.length);

  void _edit(String text, int cursor) {
    _value = TextEditingValue(
      text: text,
      selection: TextSelection.collapsed(offset: cursor),
    );
    // Runs the field's formatters and its onChanged; a formatter that refuses
    // the change answers through [setEditingState].
    TextInput.updateEditingValue(_value);
    notifyListeners();
  }

  void insert(String s) {
    final sel = _selection;
    _edit(
      sel.textBefore(_value.text) + s + sel.textAfter(_value.text),
      sel.start + s.length,
    );
  }

  void backspace() {
    final sel = _selection;
    var before = sel.textBefore(_value.text);
    if (sel.isCollapsed) {
      if (before.isEmpty) return;
      // By character, so an emoji goes in one piece.
      before = before.characters.skipLast(1).toString();
    }
    _edit(before + sel.textAfter(_value.text), before.length);
  }

  Future<void> paste() async {
    final data = await Clipboard.getData(Clipboard.kTextPlain);
    var text = data?.text ?? '';
    if (_config.inputAction != TextInputAction.newline) {
      text = text.replaceAll(RegExp(r'[\r\n]+'), ' ');
    }
    if (text.isNotEmpty && visible) insert(text);
  }

  /// The enter key: send, next field, done - whatever the field asked for.
  void submit() {
    if (_config.inputAction == TextInputAction.newline) {
      insert('\n');
    } else {
      _client?.performAction(_config.inputAction);
    }
  }

  void close() => FocusManager.instance.primaryFocus?.unfocus();
}

// ── The panel ─────────────────────────────────────────────────────────────

/// Sits over the whole app, at the bottom, while a field has the keyboard.
class GameKeyboardHost extends StatelessWidget {
  const GameKeyboardHost({super.key});

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: GameKeyboard.instance,
    builder: (context, _) => GameKeyboard.instance.visible
        ? const Align(
            alignment: Alignment.bottomCenter,
            // A tap on a key is not a tap "outside" the field.
            child: TextFieldTapRegion(child: _Panel()),
          )
        : const SizedBox.shrink(),
  );
}

enum _Shift { off, once, locked }

class _Panel extends StatefulWidget {
  const _Panel();

  @override
  State<_Panel> createState() => _PanelState();
}

class _PanelState extends State<_Panel> {
  _Shift _shift = _Shift.off;
  bool _symbols = false;

  GameKeyboard get _kb => GameKeyboard.instance;

  @override
  void initState() {
    super.initState();
    _kb.addListener(_refresh);
  }

  @override
  void dispose() {
    _kb.removeListener(_refresh);
    super.dispose();
  }

  void _refresh() => setState(() {});

  bool get _isNumber =>
      _kb.config.inputType.index == TextInputType.number.index ||
      _kb.config.inputType.index == TextInputType.phone.index;

  bool get _isEmail =>
      _kb.config.inputType.index == TextInputType.emailAddress.index;

  /// Capital at the start, where the field asks for it.
  bool get _autoCapital {
    final before = _kb.value.selection.isValid
        ? _kb.value.selection.textBefore(_kb.value.text)
        : _kb.value.text;
    return switch (_kb.config.textCapitalization) {
      TextCapitalization.characters => true,
      TextCapitalization.words => before.isEmpty || before.endsWith(' '),
      TextCapitalization.sentences =>
        before.trimRight().isEmpty || RegExp(r'[.!?]\s+$').hasMatch(before),
      TextCapitalization.none => false,
    };
  }

  bool get _upper => _shift != _Shift.off || _autoCapital;

  void _type(String c) {
    _kb.insert(c);
    if (_shift == _Shift.once) setState(() => _shift = _Shift.off);
  }

  Widget _char(String c, {int flex = 2}) {
    final shown = !_symbols && _upper && c != 'ß' ? c.toUpperCase() : c;
    return _Key(flex: flex, label: shown, onPress: () => _type(shown));
  }

  Widget _backspace({int flex = 3}) => _Key(
    key: const ValueKey('kb-backspace'),
    flex: flex,
    icon: Icons.backspace_outlined,
    special: true,
    repeat: true,
    onPress: _kb.backspace,
  );

  Widget _enter({int flex = 4}) {
    final label = switch (_kb.config.inputAction) {
      TextInputAction.send => 'Send',
      TextInputAction.search => 'Search',
      TextInputAction.next => 'Next',
      TextInputAction.go => 'Go',
      TextInputAction.newline => 'New line',
      _ => 'Done',
    };
    return _Key(
      key: const ValueKey('kb-enter'),
      flex: flex,
      label: label,
      accent: true,
      onPress: _kb.submit,
    );
  }

  List<List<Widget>> _rows() {
    if (_isNumber) {
      return [
        for (final r in const ['123', '456', '789'])
          [for (final c in r.split('')) _char(c)],
        [_backspace(flex: 2), _char('0'), _enter(flex: 2)],
      ];
    }
    final rows = _symbols
        ? [
            '1234567890'.split(''),
            ['@', '#', '&', '%', '+', '-', '*', '/', '=', '_'],
            ['(', ')', '"', "'", ':', ';', '!', '?'],
          ]
        : [
            'qwertzuiopü'.split(''),
            'asdfghjklöä'.split(''),
            'yxcvbnm'.split(''),
          ];
    return [
      [for (final c in rows[0]) _char(c)],
      [for (final c in rows[1]) _char(c)],
      [
        if (!_symbols)
          _Key(
            key: const ValueKey('kb-shift'),
            flex: 3,
            icon: _shift == _Shift.locked
                ? Icons.keyboard_capslock
                : Icons.arrow_upward,
            special: true,
            accent: _upper,
            // off -> one capital -> all capitals -> off
            onPress: () => setState(
              () => _shift = _Shift.values[(_shift.index + 1) % 3],
            ),
          ),
        for (final c in rows[2]) _char(c),
        _backspace(),
      ],
      [
        _Key(
          key: const ValueKey('kb-symbols'),
          flex: 3,
          label: _symbols ? 'ABC' : '123',
          special: true,
          onPress: () => setState(() => _symbols = !_symbols),
        ),
        _char(_isEmail ? '@' : ','),
        _Key(
          key: const ValueKey('kb-space'),
          flex: 9,
          label: '',
          onPress: () => _type(' '),
        ),
        _char('.'),
        if (_isEmail) _char('_') else _char('ß'),
        _enter(),
      ],
    ];
  }

  @override
  Widget build(BuildContext context) {
    final height = MediaQuery.sizeOf(context).height;
    final rowHeight = (height * 0.108).clamp(30.0, 44.0);
    final safe = MediaQuery.paddingOf(context);
    return Material(
      color: UiPalettePanel.back,
      child: Padding(
        padding: EdgeInsets.fromLTRB(
          4 + safe.left,
          4,
          4 + safe.right,
          4 + safe.bottom,
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            SizedBox(
              height: rowHeight,
              child: Row(
                children: [
                  Expanded(
                    child: _Preview(
                      value: _kb.value,
                      obscure: _kb.config.obscureText,
                    ),
                  ),
                  _Key(
                    fixed: 64,
                    label: 'Paste',
                    special: true,
                    onPress: _kb.paste,
                  ),
                  _Key(
                    key: const ValueKey('kb-close'),
                    fixed: 48,
                    icon: Icons.expand_more,
                    special: true,
                    onPress: _kb.close,
                  ),
                ],
              ),
            ),
            for (final row in _rows())
              SizedBox(
                height: rowHeight,
                child: ConstrainedBox(
                  // A number pad as wide as the screen would be absurd.
                  constraints: BoxConstraints(
                    maxWidth: _isNumber ? 280 : double.infinity,
                  ),
                  child: Row(children: row),
                ),
              ),
          ],
        ),
      ),
    );
  }
}

/// The two tones of the panel, taken from the app's palette.
abstract final class UiPalettePanel {
  static const back = Ui.bg;
  static const key = Ui.panelLight;
  static const special = Ui.panelDark;
}

/// What is being typed, with a cursor. Passwords stay dots.
class _Preview extends StatelessWidget {
  final TextEditingValue value;
  final bool obscure;

  const _Preview({required this.value, required this.obscure});

  @override
  Widget build(BuildContext context) {
    final cursor = value.selection.isValid
        ? value.selection.end.clamp(0, value.text.length)
        : value.text.length;
    String shown(String s) => obscure
        ? '•' * s.characters.length
        : s.replaceAll('\n', ' ');
    final style = Ui.label(size: 13);
    return Container(
      key: const ValueKey('kb-preview'),
      margin: const EdgeInsets.all(2),
      padding: const EdgeInsets.symmetric(horizontal: 10),
      alignment: Alignment.centerLeft,
      decoration: BoxDecoration(
        color: UiPalettePanel.special,
        borderRadius: vr(8),
      ),
      // Scrolled to the end: the newest letters are always in view.
      child: SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        reverse: true,
        child: Text.rich(
          TextSpan(
            children: [
              TextSpan(text: shown(value.text.substring(0, cursor))),
              TextSpan(
                text: '|',
                style: style.copyWith(color: Ui.gold),
              ),
              TextSpan(text: shown(value.text.substring(cursor))),
            ],
          ),
          style: style,
          maxLines: 1,
          softWrap: false,
        ),
      ),
    );
  }
}

/// One key. Fires when the finger lands, not when it lifts: fast typing has
/// several fingers down at once.
class _Key extends StatefulWidget {
  final String? label;
  final IconData? icon;
  final VoidCallback onPress;
  final int flex;

  /// A fixed width instead of a share of the row.
  final double? fixed;
  final bool special;
  final bool accent;

  /// Keeps firing while held (backspace).
  final bool repeat;

  const _Key({
    super.key,
    this.label,
    this.icon,
    required this.onPress,
    this.flex = 2,
    this.fixed,
    this.special = false,
    this.accent = false,
    this.repeat = false,
  });

  @override
  State<_Key> createState() => _KeyState();
}

class _KeyState extends State<_Key> {
  bool _down = false;
  Timer? _delay;
  Timer? _repeater;

  void _press(PointerDownEvent _) {
    Feel.tick();
    Feel.click();
    setState(() => _down = true);
    widget.onPress();
    if (widget.repeat) {
      _delay = Timer(const Duration(milliseconds: 400), () {
        _repeater = Timer.periodic(
          const Duration(milliseconds: 70),
          (_) => widget.onPress(),
        );
      });
    }
  }

  void _stop() {
    _delay?.cancel();
    _repeater?.cancel();
    if (mounted && _down) setState(() => _down = false);
  }

  @override
  void dispose() {
    _delay?.cancel();
    _repeater?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final face = widget.accent
        ? Ui.gold
        : widget.special
        ? UiPalettePanel.special
        : UiPalettePanel.key;
    final ink = widget.accent ? Ui.bg : Ui.parchment;
    final key = Listener(
      behavior: HitTestBehavior.opaque,
      onPointerDown: _press,
      onPointerUp: (_) => _stop(),
      onPointerCancel: (_) => _stop(),
      child: Padding(
        padding: const EdgeInsets.all(2),
        child: DecoratedBox(
          decoration: ShapeDecoration(
            color: _down ? Ui.shade(face) : face,
            shape: Ui.facet(radius: 8),
          ),
          child: Center(
            child: widget.icon != null
                ? Icon(widget.icon, size: 18, color: ink)
                : Text(
                    widget.label ?? '',
                    maxLines: 1,
                    style: Ui.value(size: 14).copyWith(color: ink),
                  ),
          ),
        ),
      ),
    );
    final fixed = widget.fixed;
    return fixed != null
        ? SizedBox(width: fixed, height: double.infinity, child: key)
        : Expanded(flex: widget.flex, child: SizedBox.expand(child: key));
  }
}
