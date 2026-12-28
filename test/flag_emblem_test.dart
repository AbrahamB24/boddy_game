import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/features/guild/guild_crest.dart';
import 'package:boddygame/features/settlement/widgets/flag_emblem.dart';

void main() {
  testWidgets('the host captures the guild crest as the flag picture', (
    tester,
  ) async {
    FlagEmblem.instance.set(null);
    await tester.pumpWidget(
      Directionality(
        textDirection: TextDirection.ltr,
        child: Stack(
          children: [
            Positioned(
              left: -400,
              top: 0,
              child: FlagEmblemHost(
                sourceKey: 'c',
                child: CrestView(const GuildCrest(), size: 80),
              ),
            ),
          ],
        ),
      ),
    );
    await tester.pump(const Duration(milliseconds: 500)); // the host's first capture timer
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 500)));
    await tester.pump();
    expect(FlagEmblem.instance.image.value, isNotNull);
    expect(FlagEmblem.instance.image.value!.width, 96);
  });

  testWidgets('without a source the picture is cleared', (tester) async {
    await tester.pumpWidget(
      const Directionality(
        textDirection: TextDirection.ltr,
        child: FlagEmblemHost(child: null),
      ),
    );
    expect(FlagEmblem.instance.image.value, isNull);
  });
}
