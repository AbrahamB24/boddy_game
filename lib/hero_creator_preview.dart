// Dev entry: opens only the hero creator, no login needed.
//   flutter run -d windows -t lib/hero_creator_preview.dart
import 'package:flutter/material.dart';

import 'core/theme/app_theme.dart';
import 'core/theme/voxel_kit.dart';
import 'features/avatar/hero_creator_screen.dart';

void main() => runApp(
  MaterialApp(
    debugShowCheckedModeBanner: false,
    theme: buildParchmentTheme(),
    builder: (context, child) => MediaQuery(
      data: MediaQuery.of(context).copyWith(textScaler: const VoxelTextScaler()),
      child: child!,
    ),
    home: const HeroCreatorScreen(),
  ),
);
