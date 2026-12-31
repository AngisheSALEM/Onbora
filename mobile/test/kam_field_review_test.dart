import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:onbora_sales/app/modules/kam/screen/widget/field_review_editor.dart';
import 'package:onbora_sales/app/modules/kam/data/kam_repository.dart';

void main() {
  KamRecord draft() => {'base_version': 2,'is_current': true,'changes': [{
    'key': 'need:1','kind': 'need','field': '', 'value': null, 'statement': 'Le client demande un secours.',
    'taxonomy': 'other','status': 'declared','quote': 'Le client demande un secours.', 'speaker': 'unknown',
  }], 'suggested_events': [], 'revision': 1};

  testWidgets('unknown speaker cannot confirm and explicit customer attribution stays reviewable', (tester) async {
    final review=draft(); var selected=reviewSelection(review);
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: SingleChildScrollView(child: StatefulBuilder(builder: (context,setState) =>
      FieldReviewEditor(review: review,selection: selected,onChanged: (value) => setState(() => selected=value),onReload: () {}))))));
    expect(selected['authorize_exchange'],false);
    expect(find.text('Le client demande un secours.'),findsWidgets);
    expect(find.text('Confirmé par le client'),findsNothing);
    await tester.tap(find.byType(DropdownButton<String>).first);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Déclaration client').last);
    await tester.pumpAndSettle();
    expect(KamRepository.records(selected['proposed']).first['speaker'],'customer');
    expect(KamRepository.records(selected['proposed']).first['status'],'declared');
    expect(tester.takeException(),isNull);
  });

  testWidgets('structured fields keep a number and a coded reason', (tester) async {
    final review=draft()..['changes']=[
      {'key': 'v:sites','kind': 'observation','field': 'site_count','value': 4,'unit': 'count','statement': '','taxonomy': 'other','status': 'declared','quote': 'Il faut relier 4 sites.','speaker': 'unknown'},
      {'key': 'v:loss','kind': 'observation','field': 'loss_reason','value': 'prix','unit': 'text','statement': '','taxonomy': 'other','status': 'declared','quote': 'Le client refuse, trop cher.','speaker': 'unknown'},
    ];
    var selected=reviewSelection(review);
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: SingleChildScrollView(child: StatefulBuilder(builder: (context,setState) =>
      FieldReviewEditor(review: review,selection: selected,onChanged: (value) => setState(() => selected=value),onReload: () {}))))));
    expect(find.textContaining('Non relevé dans vos notes : fournisseur actuel'),findsOneWidget);
    await tester.enterText(find.widgetWithText(TextFormField,'Nombre de sites'),'6');
    expect(KamRepository.records(selected['proposed']).first['value'],6);
    await tester.ensureVisible(find.text('Prix'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Prix'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Délai').last);
    await tester.pumpAndSettle();
    expect(KamRepository.records(selected['proposed']).last['value'],'delai');
    expect(tester.takeException(),isNull);
  });

  testWidgets('stale diff explains second validation without discarding input', (tester) async {
    final review=draft()..['is_current']=false; final selected=reviewSelection(review);
    var reloaded=false;
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: SingleChildScrollView(child:
      FieldReviewEditor(review: review,selection: selected,onChanged: (_) {},onReload: () => reloaded=true)))));
    expect(find.textContaining('Le dossier a changé'),findsOneWidget);
    await tester.tap(find.text('Actualiser le diff et conserver mes corrections'));
    expect(reloaded,true);
    expect(KamRepository.records(selected['proposed']).length,1);
    expect(tester.takeException(),isNull);
  });

  testWidgets('empty diff retains explicit authorization and no inferred need', (tester) async {
    final review=draft()..['changes']=[];
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: SingleChildScrollView(child:
      FieldReviewEditor(review: review,selection: reviewSelection(review),onChanged: (_) {},onReload: () {})))));
    expect(find.textContaining('Aucun besoin ne sera confirmé'),findsOneWidget);
    expect(tester.takeException(),isNull);
  });

  testWidgets('incident root and severity require explicit review', (tester) async {
    final review=draft()..['changes']=[]..['suggested_events']=[{
      'event_type':'incident_opened','quote':'Incident INC-1 critique confirmé.','start':0,'end':34,'speaker':'unknown',
    }];
    var selected=reviewSelection(review);
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: SingleChildScrollView(child: StatefulBuilder(builder: (context,setState) =>
      FieldReviewEditor(review: review,selection: selected,onChanged: (value) => setState(() => selected=value),onReload: () {}))))));
    await tester.tap(find.text('Consigner : Incident ouvert')); await tester.pumpAndSettle();
    expect(find.text('Identifiant racine cité dans l’extrait'),findsOneWidget);
    await tester.enterText(find.byType(TextFormField),'INC-1'); await tester.pump();
    final event=KamRepository.records(selected['reviewed_events']).single;
    expect(event['root_incident_id'],'INC-1');
    expect(event['speaker'],'unknown'); expect(event['severity'],isNull);
    expect(tester.takeException(),isNull);
  });
}
