import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:boddygame/core/ui/kit_pager.dart';

void main() {
  Widget host(Widget child) => MaterialApp(
    home: Scaffold(body: Center(child: SizedBox(width: 400, height: 200, child: child))),
  );

  testWidgets('shows whole cells only and pages with the arrows', (t) async {
    await t.pumpWidget(host(KitPagedGrid(
      itemCount: 30,
      columns: 2,
      itemHeight: 90,
      itemBuilder: (_, i) => Text('item $i'),
    )));
    // 200 px high, 90 + 8 per row: two whole rows, four items.
    expect(find.text('item 3'), findsOneWidget);
    expect(find.text('item 4'), findsNothing);
    expect(find.text('1/8'), findsOneWidget);
    await t.tap(find.byTooltip('Next page'));
    await t.pumpAndSettle();
    expect(find.text('item 4'), findsOneWidget);
    expect(find.text('2/8'), findsOneWidget);
  });

  testWidgets('no arrows when everything fits; row height is measured', (t) async {
    await t.pumpWidget(host(KitPagedGrid.rows(
      itemCount: 3,
      itemBuilder: (_, i) => SizedBox(height: 40, child: Text('row $i')),
    )));
    await t.pumpAndSettle();
    expect(find.text('row 2'), findsOneWidget);
    expect(find.byTooltip('Next page'), findsNothing);
    expect(t.takeException(), isNull);
  });
}
