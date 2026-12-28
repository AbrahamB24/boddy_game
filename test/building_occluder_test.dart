import 'dart:typed_data';

import 'package:boddygame/features/settlement/widgets/building_occluder.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('only what stands in front of the feet is cut away', () {
    // A 4 x 4 depth map whose right half is far forward.
    final grid = DepthGrid(
      Uint8List.fromList([for (var i = 0; i < 16; i++) i % 4 >= 2 ? 200 : 10]),
      4,
      4,
    );
    const area = Rect.fromLTWH(0, 0, 40, 40);
    final path = grid.visiblePath(area, area, 100);
    expect(path.contains(const Offset(5, 20)), isTrue);
    expect(path.contains(const Offset(35, 20)), isFalse);
    // Outside the picture nothing is cut.
    expect(path.contains(const Offset(60, 20)), isTrue);
  });
}
