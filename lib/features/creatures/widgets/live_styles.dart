import 'package:flutter/painting.dart';

import 'fire_overlay.dart';

/// The fantastic live element of every monster line baked to the fire tiger
/// standard (docs/monster_standard.md section 1): one [FireStyle] per line and
/// stage over the same nine anchors (fire.json, written by
/// tool/blender/live_anchors.py). The element grows with the stage
/// (intensity .45 / .7 / 1.0, like the tiger's fire).
class LiveStyles {
  LiveStyles._();

  static const List<double> _k = [.45, .7, 1.0];

  /// Ice penguin: frost breath - cold mist and glittering ice dust rising
  /// slowly from the back, more from the crown.
  static FireStyle penguin(int s) => FireStyle(
    intensity: _k[s],
    headRadius: .2,
    ramp: const [
      Color.fromRGBO(235, 250, 255, .55),
      Color.fromRGBO(170, 220, 255, .45),
      Color.fromRGBO(90, 150, 230, .35),
    ],
    glow: const Color.fromRGBO(150, 210, 255, .32),
    spark: const Color.fromRGBO(235, 252, 255, .95),
    rise: .45,
    size: 1.2,
    life: 1.6,
    sway: 1.4,
    rate: .55,
    tail: .3,
    headEmit: s == 0 ? .4 : 1.2,
    sparks: 1.6,
    pulse: .25,
  );

  /// Turtle (water): spray - fine droplets and mist lifting off the shell,
  /// white glints, a wet sheen.
  static FireStyle turtle(int s) => FireStyle(
    intensity: _k[s],
    headRadius: .25,
    ramp: const [
      Color.fromRGBO(220, 250, 255, .55),
      Color.fromRGBO(110, 200, 235, .45),
      Color.fromRGBO(40, 120, 190, .35),
    ],
    glow: const Color.fromRGBO(90, 190, 235, .28),
    spark: const Color.fromRGBO(240, 255, 255, .95),
    rise: .55,
    size: 1.0,
    life: 1.3,
    sway: 1.2,
    rate: .5,
    tail: .4,
    sparks: 1.2,
    pulse: .2,
  );

  /// Blossom deer: pollen and petals drifting off the antlers and the back,
  /// a soft pink shimmer.
  static FireStyle deer(int s) => FireStyle(
    intensity: _k[s],
    headRadius: .15,
    ramp: const [
      Color.fromRGBO(255, 235, 250, .6),
      Color.fromRGBO(255, 170, 215, .5),
      Color.fromRGBO(200, 110, 170, .35),
    ],
    glow: const Color.fromRGBO(255, 190, 230, .2),
    spark: const Color.fromRGBO(255, 240, 150, .95),
    rise: .30,
    size: 1.3,
    life: 2.0,
    sway: 2.2,
    rate: .35,
    tail: .2,
    headEmit: s == 0 ? .5 : 1.6,
    sparks: 1.0,
    pulse: .2,
  );

  /// Ice jellyfish: a breathing polar-light glow in the bell and snow dust
  /// that sinks from it.
  static FireStyle jelly(int s) => FireStyle(
    intensity: _k[s],
    headRadius: .12,
    ramp: const [
      Color.fromRGBO(230, 255, 255, .6),
      Color.fromRGBO(150, 235, 255, .5),
      Color.fromRGBO(120, 140, 255, .35),
    ],
    glow: const Color.fromRGBO(140, 230, 255, .45),
    spark: const Color.fromRGBO(245, 255, 255, .95),
    rise: -.35,
    size: .9,
    life: 1.8,
    sway: 1.6,
    rate: .45,
    tail: 0,
    headEmit: .8,
    sparks: 1.4,
    pulse: .5,
    glowK: 1.3,
  );

  /// Shadow cat: violet shadow fire licking up from the back, the tail
  /// flame and (lion) the mane.
  static FireStyle shadowcat(int s) => FireStyle(
    intensity: _k[s],
    headRadius: .3,
    ramp: const [
      Color.fromRGBO(205, 150, 255, .55),
      Color.fromRGBO(140, 70, 230, .45),
      Color.fromRGBO(60, 20, 120, .35),
    ],
    glow: const Color.fromRGBO(160, 80, 255, .38),
    spark: const Color.fromRGBO(225, 190, 255, .95),
    rise: .8,
    size: 1.1,
    life: 1.2,
    sway: 1.2,
    rate: .7,
    tail: 1.2,
    sparks: .8,
  );

  /// Light goat: a live halo (kid: small ring over the head, then a ring and
  /// a sun disc behind the neck), light motes rising from the fur.
  static FireStyle goat(int s) => FireStyle(
    intensity: _k[s],
    headRadius: .25,
    ramp: const [
      Color.fromRGBO(255, 250, 220, .65),
      Color.fromRGBO(255, 225, 130, .5),
      Color.fromRGBO(240, 180, 60, .35),
    ],
    glow: const Color.fromRGBO(255, 225, 140, .32),
    spark: const Color.fromRGBO(255, 255, 230, 1),
    rise: .35,
    size: .9,
    life: 1.8,
    sway: 1.3,
    rate: .4,
    tail: .2,
    headEmit: .9,
    pulse: .3,
    halo: const [.10, .20, .30][s],
    haloLift: const [.24, .08, .05][s],
    haloColor: const Color(0xFFFFE9A8),
  );

  /// Plant frog: glowing spores drifting up from the moss, pollen at the
  /// antler flowers.
  static FireStyle frog(int s) => FireStyle(
    intensity: _k[s],
    headRadius: .2,
    ramp: const [
      Color.fromRGBO(230, 255, 170, .6),
      Color.fromRGBO(160, 230, 90, .5),
      Color.fromRGBO(80, 150, 50, .35),
    ],
    glow: const Color.fromRGBO(170, 240, 110, .2),
    spark: const Color.fromRGBO(255, 250, 170, .95),
    rise: .25,
    size: 1.1,
    life: 2.2,
    sway: 2.0,
    rate: .35,
    tail: .3,
    headEmit: s == 0 ? 0 : .8,
    pulse: .25,
  );

  /// Grove owl: falling leaves and green firefly lights drifting off the
  /// fern wings and the leaf crest.
  static FireStyle owlplant(int s) => FireStyle(
    intensity: _k[s],
    headRadius: .2,
    ramp: const [
      Color.fromRGBO(220, 255, 180, .6),
      Color.fromRGBO(120, 200, 80, .5),
      Color.fromRGBO(60, 120, 40, .35),
    ],
    glow: const Color.fromRGBO(150, 235, 120, .22),
    spark: const Color.fromRGBO(230, 255, 140, 1),
    rise: -.2,
    size: 1.2,
    life: 2.2,
    sway: 2.4,
    rate: .35,
    tail: .5,
    headEmit: s == 0 ? .3 : 1.0,
    sparks: 1.4,
    pulse: .3,
  );
}
