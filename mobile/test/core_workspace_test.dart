import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:onbora_sales/app/core/api/api_client.dart';
import 'package:onbora_sales/app/modules/kam/screen/core_portfolio_screen.dart';
import 'package:onbora_sales/app/modules/kam/screen/widget/core_account_panel.dart';

const tracking = {
  'level': 'CRITICAL', 'basis': 'declared', 'renewal_days': -49, 'days_without_action': 66, 'next_action_at': null,
  'signals': [{'code': 'INCIDENT', 'label': '3 incident(s) non résolu(s)', 'source': 'Fiche compte', 'major': true, 'basis': 'declared'}],
};
const detail = {
  'next_action': 'Traiter les incidents.', 'tracking': tracking, 'completeness': {'known': 4, 'total': 8, 'missing': ['Budget']},
  'qualification': [
    {'label': 'Budget', 'question': 'Quel budget est prévu ?', 'documented': false},
    {'label': 'Besoin', 'question': 'Quel problème ?', 'documented': true},
  ],
  'profile': [{'label': 'Ville', 'value': 'Kinshasa', 'status': 'declared'}], 'installed_services': [],
  'public_information': [{'text': 'Siège à Limete.', 'identity_confirmed': true, 'sources': [{'title': 'Site officiel', 'url': 'https://example.test'}]}],
  'account': {'decision': {'effective_stage': 'LEAD'}, 'recommendations': []},
};

class CoreApi extends ApiClient {
  final reads = <Map<String, dynamic>?>[];
  @override
  Future<dynamic> get(String path, {Map<String, dynamic>? queryParams, bool includeAuth = true}) async {
    reads.add(queryParams);
    return {
      'focus_counts': {'risk': 9, 'renewal': 13, 'review': 2, 'incomplete': 29}, 'total': 1, 'next_offset': null,
      'accounts': [{'id': 7, 'name': 'Bracongo', 'sector': 'Brasserie', 'city': 'Kinshasa', 'stage': 'LEAD', 'to_review': 2,
        'tracking': tracking, 'completeness': {'known': 4, 'total': 8, 'missing': []}}],
    };
  }
}

void main() {
  void narrow(WidgetTester tester) {
    tester.view.physicalSize = const Size(360, 800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
  }

  testWidgets('dossier shows signals, open questions and unvalidated public information', (tester) async {
    narrow(tester);
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: SingleChildScrollView(child: CoreAccountPanel(load: () async => detail)))));
    await tester.pumpAndSettle();
    expect(find.text('Critique'), findsOneWidget);
    expect(find.text('Fiche compte · Déclaré'), findsOneWidget);
    expect(find.text('Dépassée de 49 j'), findsOneWidget);
    expect(find.text('Quel budget est prévu ?'), findsOneWidget);
    expect(find.text('Quel problème ?'), findsNothing);
    expect(find.text('Informations publiques à valider'), findsOneWidget);
    expect(find.textContaining('Aucune offre éligible'), findsOneWidget);
    expect(find.textContaining('/100'), findsNothing);
    expect(tester.takeException(), isNull);
  });

  testWidgets('unavailable dossier can be retried', (tester) async {
    var calls = 0;
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: SingleChildScrollView(child: CoreAccountPanel(compact: true, load: () async {
      if (calls++ == 0) throw ApiException('Indisponible');
      return detail;
    })))));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Réessayer le dossier'));
    await tester.pumpAndSettle();
    expect(find.text('Traiter les incidents.'), findsOneWidget);
  });

  testWidgets('portfolio count opens the matching accounts', (tester) async {
    narrow(tester);
    final api = CoreApi();
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: SingleChildScrollView(child: CorePortfolioCard(api: api)))));
    await tester.pumpAndSettle();
    await tester.tap(find.text('À risque'));
    await tester.pumpAndSettle();
    expect(api.reads.last?['focus'], 'risk');
    expect(find.text('Bracongo'), findsOneWidget);
    expect(find.text('2 information(s) publique(s) à valider'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
