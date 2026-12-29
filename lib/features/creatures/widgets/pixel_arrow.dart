import 'package:flutter/material.dart';

/// The pixel-art arrows of the fight: square cells on a small grid, the same
/// look as the voxel monsters they sit over (user 2026-12-28).
const List<String> kPixelArrowDown = [
  '..XXX..',
  '..XXX..',
  'XXXXXXX',
  '.XXXXX.',
  '..XXX..',
  '...X...',
];

const List<String> kPixelTriangleUp = [
  '...X...',
  '..XXX..',
  '.XXXXX.',
  'XXXXXXX',
];

const List<String> kPixelChevronUp = ['..X..', '.X.X.', 'X...X'];

/// Draws [rows] ('X' = a filled cell) centred in [area], in whole square cells.
/// [outline] rims the whole shape; [flipY] turns it upside down.
void paintPixelArrow(
  Canvas canvas,
  Rect area,
  List<String> rows,
  Color color, {
  Color? outline,
  bool flipY = false,
}) {
  final cols = rows.first.length;
  final cell = (area.width / cols < area.height / rows.length)
      ? area.width / cols
      : area.height / rows.length;
  final left = area.center.dx - cell * cols / 2;
  final top = area.center.dy - cell * rows.length / 2;
  final cells = <Rect>[
    for (var y = 0; y < rows.length; y++)
      for (var x = 0; x < cols; x++)
        if (rows[flipY ? rows.length - 1 - y : y][x] == 'X')
          // A hair of overlap, or the anti-aliased seams show between cells.
          Rect.fromLTWH(left + x * cell, top + y * cell, cell + .3, cell + .3),
  ];
  final paint = Paint()..isAntiAlias = false;
  if (outline != null) {
    paint.color = outline.withValues(alpha: color.a);
    for (final r in cells) {
      canvas.drawRect(r.inflate(cell * .55), paint);
    }
  }
  paint.color = color;
  for (final r in cells) {
    canvas.drawRect(r, paint);
  }
}
