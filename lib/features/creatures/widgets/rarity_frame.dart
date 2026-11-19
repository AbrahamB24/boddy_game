import 'package:flutter/material.dart';

import '../models/creature_enums.dart';

/// THE RARITY FRAME'S COLOURS (user 2026-11-18, the trading card of design 35):
/// the frame of every monster card and tile is lit in these three tones, so the
/// rarity reads the same on the big card, a seat in a building and a place in
/// the turn order. Common steel, Uncommon green, Rare blue, Epic violet,
/// Legendary gold. Light → mid → dark runs from the top left to the bottom right.
(Color light, Color mid, Color dark) rarityFrameColors(CreatureRarity? r) =>
    switch (r) {
      CreatureRarity.uncommon => (
        const Color(0xFF9BE59A),
        const Color(0xFF3F9B52),
        const Color(0xFF1F5A2F),
      ),
      CreatureRarity.rare => (
        const Color(0xFF86C6FF),
        const Color(0xFF2D7FD1),
        const Color(0xFF16467C),
      ),
      CreatureRarity.epic => (
        const Color(0xFFDBA3F5),
        const Color(0xFF8A3FB0),
        const Color(0xFF4A1D63),
      ),
      CreatureRarity.legendary => (
        const Color(0xFFFFF0A8),
        const Color(0xFFD9A13D),
        const Color(0xFF7A5415),
      ),
      _ => (
        const Color(0xFFD3DBDE),
        const Color(0xFF8E9AA0),
        const Color(0xFF4F5A5F),
      ),
    };

/// The frame's own gradient, as every card and tile paints it.
LinearGradient rarityFrameGradient(CreatureRarity? r) {
  final (light, mid, deep) = rarityFrameColors(r);
  return LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [light, mid, deep],
    stops: const [0, 0.46, 1],
  );
}
