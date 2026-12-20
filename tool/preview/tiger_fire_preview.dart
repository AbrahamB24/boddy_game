import 'package:flutter/material.dart';
import 'package:boddygame/features/creatures/widgets/monster_sheet.dart';

/// Throwaway preview: the fire tiger line with live fire. ?s=0..2&b=1&a=calm
void main() {
  final q = Uri.base.queryParameters;
  final s = int.tryParse(q['s'] ?? '2') ?? 2;
  final back = q['b'] == '1';
  final anim = q['a'] ?? 'calm';
  runApp(MaterialApp(
    debugShowCheckedModeBanner: false,
    home: Scaffold(
      backgroundColor: const Color(0xFF2A3A2A),
      body: Center(
        child: MonsterSheetPlayer(
          set: MonsterSheets.fireTiger(s, back: back),
          anim: anim,
          height: 520,
        ),
      ),
    ),
  ));
}
