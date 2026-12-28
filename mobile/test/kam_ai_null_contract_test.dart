import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:onbora_sales/app/modules/kam/screen/widget/kam_workspace_widgets.dart';

void main() {
  testWidgets('unknown AI values never render as zero or a probability', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: KamDocument(
            data: {
              'lead_score': null,
              'conversion_probability': null,
              'estimated_mrr_usd': null,
            },
          ),
        ),
      ),
    );
    expect(tester.takeException(), isNull);
    expect(find.text('0'), findsNothing);
    expect(find.text('null'), findsNothing);
    expect(find.text('Probabilité de conversion'), findsNothing);
    expect(find.text('Score commercial'), findsNothing);
  });

  testWidgets('a scalar unknown has an explicit business label', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(home: Scaffold(body: KamDocument(data: null))),
    );
    expect(find.text('Non renseigné'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
