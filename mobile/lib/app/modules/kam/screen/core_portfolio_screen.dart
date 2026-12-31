import 'package:flutter/material.dart';
import '../../../common/constants/app_constants.dart';
import '../../../common/screen/widget/skeleton_loader.dart';
import '../../../core/api/api_client.dart';
import 'kam_account_workspace_screen.dart';
import 'widget/core_account_panel.dart';
import 'widget/kam_workspace_widgets.dart';

const coreFilters = {
  '': 'Tous', 'risk': 'À risque', 'renewal': 'Échéance à traiter', 'review': 'À valider', 'incomplete': 'À compléter',
};

/// Counts that call for an action, linked to the matching accounts.
class CorePortfolioCard extends StatefulWidget {
  final ApiClient api;
  const CorePortfolioCard({super.key, required this.api});
  @override
  State<CorePortfolioCard> createState() => _CorePortfolioCardState();
}

class _CorePortfolioCardState extends State<CorePortfolioCard> {
  late Future<dynamic> request = widget.api.get('/api/ai/workspace/');

  void _open(String focus) => Navigator.of(context).push(
    MaterialPageRoute(builder: (_) => CorePortfolioScreen(api: widget.api, initialFocus: focus)));

  @override
  Widget build(BuildContext context) => FutureBuilder<dynamic>(future: request, builder: (context, snapshot) {
    if (snapshot.connectionState != ConnectionState.done) return const SkeletonCard();
    final counts = coreRecord(coreRecord(snapshot.data)['focus_counts']);
    return CoreCard(title: 'Intelligence commerciale', hint: 'Suivi, preuves et points à compléter', children: [
      if (snapshot.hasError) TextButton(
        onPressed: () => setState(() { request = widget.api.get('/api/ai/workspace/'); }),
        child: const Text('Réessayer le chargement du suivi'))
      else LayoutBuilder(builder: (context, box) => Wrap(children: [
        for (final entry in coreFilters.entries.where((entry) => entry.key.isNotEmpty)) SizedBox(width: box.maxWidth / 2, child: InkWell(
          borderRadius: BorderRadius.circular(13),
          onTap: () => _open(entry.key),
          child: ConstrainedBox(constraints: const BoxConstraints(minHeight: 44), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text('${counts[entry.key] ?? '—'}', style: const TextStyle(fontSize: 21, fontWeight: FontWeight.w600)),
            Text(entry.value, style: const TextStyle(fontSize: 13)),
            const SizedBox(height: 8),
          ])),
        )),
      ])),
    ]);
  });
}

class CorePortfolioScreen extends StatefulWidget {
  final ApiClient api;
  final String initialFocus;
  const CorePortfolioScreen({super.key, required this.api, this.initialFocus = ''});
  @override
  State<CorePortfolioScreen> createState() => _CorePortfolioScreenState();
}

class _CorePortfolioScreenState extends State<CorePortfolioScreen> {
  static const _pageSize = 25;
  final _view = GlobalKey<KamAsyncViewState>();
  late String _focus = widget.initialFocus;
  String _query = '';
  int _offset = 0;

  void _change(VoidCallback update) {
    setState(update);
    _view.currentState?.reload();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    backgroundColor: Theme.of(context).brightness == Brightness.dark ? AppConstants.backgroundDark : AppConstants.backgroundLight,
    appBar: AppBar(title: const Text('Intelligence commerciale')),
    body: SafeArea(child: Column(children: [
      Padding(padding: const EdgeInsets.fromLTRB(16, 8, 16, 8), child: TextField(
        textInputAction: TextInputAction.search,
        onSubmitted: (value) => _change(() { _query = value.trim(); _offset = 0; }),
        decoration: InputDecoration(
          hintText: 'Entreprise, ville ou secteur', prefixIcon: const Icon(Icons.search), filled: true,
          fillColor: Theme.of(context).colorScheme.surfaceContainerHighest,
          border: OutlineInputBorder(borderRadius: BorderRadius.circular(34), borderSide: BorderSide.none)),
      )),
      SingleChildScrollView(scrollDirection: Axis.horizontal, padding: const EdgeInsets.symmetric(horizontal: 16), child: Row(children: [
        for (final entry in coreFilters.entries) Padding(padding: const EdgeInsets.only(right: 8), child: ChoiceChip(
          label: Text(entry.value), selected: _focus == entry.key, side: BorderSide.none, showCheckmark: false,
          selectedColor: const Color(0xFF4F6CE8),
          labelStyle: TextStyle(fontSize: 13, color: _focus == entry.key ? Colors.white : Theme.of(context).colorScheme.onSurface),
          onSelected: (_) => _change(() { _focus = entry.key; _offset = 0; }),
        )),
      ])),
      Expanded(child: KamAsyncView(
        key: _view,
        load: () => widget.api.get('/api/ai/workspace/', queryParams: {'q': _query, 'focus': _focus, 'offset': _offset}),
        builder: _content,
      )),
    ])),
  );

  Widget _content(dynamic value) {
    final data = coreRecord(value), rows = coreRecords(data['accounts']);
    if (rows.isEmpty) {
      return KamEmpty(text: 'Aucun compte ne correspond à cette sélection.', action: 'Afficher tous les comptes',
        onAction: () => _change(() { _focus = ''; _query = ''; _offset = 0; }));
    }
    final next = data['next_offset'];
    return ListView(padding: const EdgeInsets.all(16), children: [
      for (final row in rows) _row(row),
      Row(mainAxisAlignment: MainAxisAlignment.center, children: [
        IconButton(tooltip: 'Page précédente', icon: const Icon(Icons.chevron_left),
          onPressed: _offset == 0 ? null : () => _change(() => _offset = (_offset - _pageSize).clamp(0, _offset))),
        Text('${_offset + 1} à ${_offset + rows.length} sur ${data['total']}'),
        IconButton(tooltip: 'Page suivante', icon: const Icon(Icons.chevron_right),
          onPressed: next is num ? () => _change(() => _offset = next.toInt()) : null),
      ]),
    ]);
  }

  Widget _row(CoreRecord row) {
    final tracking = coreRecord(row['tracking']), signals = coreRecords(tracking['signals']);
    final review = (row['to_review'] as num?)?.toInt() ?? 0;
    return InkWell(
      borderRadius: BorderRadius.circular(26),
      onTap: () => Navigator.of(context).push(MaterialPageRoute(
        builder: (_) => KamAccountWorkspaceScreen(account: row, accountId: (row['id'] as num).toInt()))),
      child: CoreCard(
        title: row['name'].toString(),
        hint: [coreStage(row['stage']), row['sector'], row['city']].where((v) => v != null && v != '').join(' · '),
        children: [
          CoreLevelBadge(level: tracking['level']),
          if (signals.isNotEmpty) Padding(padding: const EdgeInsets.only(top: 8), child: Text(signals.first['label'].toString(), style: const TextStyle(fontSize: 14, height: 1.618))),
          const SizedBox(height: 13),
          CoreCompleteness(value: coreRecord(row['completeness'])),
          if (review > 0) Text('$review information(s) publique(s) à valider', style: const TextStyle(fontSize: 13, height: 1.618)),
        ],
      ),
    );
  }
}
