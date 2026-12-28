import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:onbora_sales/app/modules/kam/screen/widget/kam_workspace_widgets.dart';

void main() {
  testWidgets('canonical dossier keeps statuses, source date, version and limits visible', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: Scaffold(body: SingleChildScrollView(child: KamDocument(data: {
      'canonical': {
        'schema_version': 'render.g6.v1', 'dossier_version': 3, 'decision_id': 'decision-3',
        'as_of': '2026-12-28T10:00:00Z', 'status': 'degraded',
        'decision': {'effective_stage': 'LEAD', 'qualification_status': 'blocked', 'can_prepare_proposal': false},
        'claims': [{'id': 'n', 'text': 'Accès de secours demandé', 'status': 'confirmed'}],
        'evidence': [{'id': 'p', 'quote': 'Nous demandons un accès de secours.', 'captured_at': '2026-12-27T10:00:00Z'}],
        'limitations': [{'label': 'Budget à confirmer'}],
      },
      'predicted_needs': ['Legacy prediction that must not override the dossier'],
    })))));
    expect(find.text('Dossier de référence'), findsOneWidget);
    expect(find.text('Confirmé'), findsOneWidget);
    expect(find.text('LEAD · À revoir'), findsOneWidget);
    expect(find.textContaining('Version 3'), findsOneWidget);
    expect(find.textContaining('27/12/2026'), findsOneWidget);
    expect(find.text('1 point(s) à vérifier ou à compléter.'), findsOneWidget);
    expect(find.textContaining('Legacy prediction'), findsNothing);
    expect(tester.takeException(), isNull);
  });

  testWidgets('empty dossier cannot display an invented recommendation', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: Scaffold(body: KamDocument(data: {
      'schema_version': 'render.g6.v1', 'dossier_version': 1, 'decision_id': 'd',
      'as_of': '2026-12-28', 'claims': [], 'evidence': [], 'limitations': [],
      'decision': {'effective_stage': 'LEAD', 'qualification_status': 'waiting'},
    }))));
    expect(find.text('Informations insuffisantes ; complétez le dossier.'), findsOneWidget);
    expect(find.text('Validation humaine requise avant une proposition.'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('offer amount keeps its currency without default conversion', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: Scaffold(body: SingleChildScrollView(child: KamDocument(data: {
      'schema_version': 'render.g6.v1', 'dossier_version': 1, 'decision_id': 'd',
      'as_of': '2026-12-28', 'claims': [], 'evidence': [], 'limitations': [],
      'decision': {'effective_stage': 'MQL', 'qualification_status': 'active'},
      'recommendations': [{'name': 'Secours', 'can_prepare_proposal': false,
        'financials': {'mrr': '20.00', 'currency': 'EUR'}}],
    })))));
    expect(find.text('Revenu mensuel récurrent : 20.00 EUR / mois'), findsOneWidget);
    expect(find.textContaining('USD'), findsNothing);
    expect(tester.takeException(), isNull);
  });
}
