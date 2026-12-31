import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';
import '../../../../common/constants/app_constants.dart';
import '../../../../common/screen/widget/skeleton_loader.dart';

typedef CoreRecord = Map<String, dynamic>;

CoreRecord coreRecord(dynamic value) => value is Map ? CoreRecord.from(value) : <String, dynamic>{};
List<CoreRecord> coreRecords(dynamic value) => value is List ? value.whereType<Map>().map(coreRecord).toList() : const [];

const _level = {'CRITICAL': 'Critique', 'HIGH': 'Élevé', 'MEDIUM': 'À surveiller', 'LOW': 'Stable'};
const _stage = {
  'MQL': 'Besoin identifié', 'SAL': 'Pris en charge', 'SQL': 'Qualifié', 'OPPORTUNITY': 'Opportunité',
  'PROPOSAL': 'Proposition validée', 'WON': 'Gagné', 'LOST': 'Perdu',
};
String coreLevel(dynamic value) => _level[value] ?? 'À établir';
String coreStage(dynamic value) => _stage[value] ?? 'À qualifier';

String _renewal(dynamic days) => days is! num ? 'Non renseignée'
    : days < 0 ? 'Dépassée de ${-days} j' : days == 0 ? 'Aujourd’hui' : 'Dans $days j';
String _date(dynamic value) {
  final date = DateTime.tryParse(value?.toString() ?? '')?.toLocal();
  return date == null ? 'À planifier'
      : '${date.day.toString().padLeft(2, '0')}/${date.month.toString().padLeft(2, '0')}/${date.year}';
}

TextStyle _text(BuildContext context, double size, {bool muted = false, bool strong = false}) => TextStyle(
  fontSize: size, height: 1.618, fontWeight: strong ? FontWeight.w600 : FontWeight.w400,
  color: muted ? Theme.of(context).colorScheme.onSurfaceVariant : null,
);

/// Borderless card shared by the Core AI screens.
class CoreCard extends StatelessWidget {
  final String title;
  final String? hint;
  final List<Widget> children;
  const CoreCard({super.key, required this.title, this.hint, required this.children});
  @override
  Widget build(BuildContext context) => Container(
    width: double.infinity,
    margin: const EdgeInsets.only(bottom: 16),
    padding: const EdgeInsets.all(21),
    decoration: BoxDecoration(
      color: Theme.of(context).brightness == Brightness.dark ? AppConstants.cardDark : AppConstants.cardLight,
      borderRadius: BorderRadius.circular(26),
    ),
    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Text(title, style: _text(context, 21, strong: true)),
      if (hint != null) Text(hint!, style: _text(context, 13, muted: true)),
      const SizedBox(height: 13),
      ...children,
    ]),
  );
}

class CoreLevelBadge extends StatelessWidget {
  final dynamic level;
  const CoreLevelBadge({super.key, required this.level});
  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    final strong = level == 'CRITICAL' || level == 'HIGH';
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 5),
      decoration: BoxDecoration(color: strong ? colors.onSurface : colors.onSurface.withValues(alpha: 0.08), borderRadius: BorderRadius.circular(21)),
      child: Text(coreLevel(level), style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: strong ? colors.surface : colors.onSurface)),
    );
  }
}

class CoreCompleteness extends StatelessWidget {
  final CoreRecord value;
  const CoreCompleteness({super.key, required this.value});
  @override
  Widget build(BuildContext context) {
    final known = (value['known'] as num?)?.toInt() ?? 0, total = (value['total'] as num?)?.toInt() ?? 0;
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      ExcludeSemantics(child: Row(children: [
        for (var index = 0; index < total; index++) Expanded(child: Container(
          height: 8, margin: EdgeInsets.only(right: index == total - 1 ? 0 : 4),
          decoration: BoxDecoration(borderRadius: BorderRadius.circular(8),
            color: index < known ? const Color(0xFF4F6CE8) : Theme.of(context).colorScheme.onSurface.withValues(alpha: 0.1)),
        )),
      ])),
      const SizedBox(height: 8),
      Text('$known informations renseignées sur $total', style: _text(context, 13, muted: true)),
    ]);
  }
}

/// Shared account dossier. `compact` keeps the cards needed just before a visit.
class CoreAccountPanel extends StatefulWidget {
  final Future<dynamic> Function() load;
  final bool compact;
  const CoreAccountPanel({super.key, required this.load, this.compact = false});
  @override
  State<CoreAccountPanel> createState() => _CoreAccountPanelState();
}

class _CoreAccountPanelState extends State<CoreAccountPanel> {
  late Future<dynamic> request;
  @override
  void initState() { super.initState(); request = widget.load(); }

  @override
  Widget build(BuildContext context) => FutureBuilder<dynamic>(future: request, builder: (context, snapshot) {
    if (snapshot.connectionState != ConnectionState.done) return const SkeletonCard();
    if (snapshot.hasError || snapshot.data is! Map) {
      return CoreCard(title: 'Dossier indisponible', children: [
        Text('Vérifiez votre connexion et votre accès au compte, puis réessayez.', style: _text(context, 14)),
        TextButton(onPressed: () => setState(() { request = widget.load(); }), child: const Text('Réessayer le dossier')),
      ]);
    }
    final data = coreRecord(snapshot.data);
    final public = coreRecords(data['public_information']);
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      _tracking(context, data),
      if (public.isNotEmpty) _signals(context, data),
      _information(context, data),
      if (!widget.compact) _services(context, data),
      if (!widget.compact) _decision(context, data),
    ]);
  });

  Widget _tracking(BuildContext context, CoreRecord data) {
    final tracking = coreRecord(data['tracking']);
    final signals = coreRecords(tracking['signals']);
    final idle = tracking['days_without_action'];
    return CoreCard(title: 'Prochaine action', children: [
      CoreLevelBadge(level: tracking['level']),
      const SizedBox(height: 13),
      Text(data['next_action']?.toString() ?? 'Compléter le dossier avec le client.', style: _text(context, 16, strong: true)),
      const SizedBox(height: 13),
      for (final fact in [
        ('Échéance du contrat', _renewal(tracking['renewal_days'])),
        ('Dernier échange', idle is! num ? 'Non renseigné' : idle == 0 ? 'Aujourd’hui' : 'Il y a $idle j'),
        ('Prochain rendez-vous', _date(tracking['next_action_at'])),
      ]) Padding(padding: const EdgeInsets.only(bottom: 5), child: Row(children: [
        Expanded(child: Text(fact.$1, style: _text(context, 13, muted: true))),
        const SizedBox(width: 13),
        Flexible(child: Text(fact.$2, textAlign: TextAlign.end, style: _text(context, 14, strong: true))),
      ])),
      const SizedBox(height: 13),
      Text('Signaux relevés', style: _text(context, 14, strong: true)),
      if (signals.isEmpty) Text('Aucun signal à traiter dans les données du compte.', style: _text(context, 14, muted: true)),
      for (final signal in signals) Padding(padding: const EdgeInsets.only(top: 8), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(signal['label'].toString(), style: _text(context, 14)),
        Text('${signal['source']} · ${signal['basis'] == 'validated' ? 'Validé' : 'Déclaré'}', style: _text(context, 13, muted: true)),
      ])),
    ]);
  }

  Widget _information(BuildContext context, CoreRecord data) {
    final rows = coreRecords(data['information']);
    return CoreCard(title: 'Informations clés', children: [
      CoreCompleteness(value: coreRecord(data['completeness'])),
      for (final group in const [('known', 'Ce que nous savons'), ('to_confirm', 'À confirmer avec le client'), ('missing', 'Ce qu’il reste à trouver')])
        if (rows.any((item) => item['state'] == group.$1)) ...[
          const SizedBox(height: 21),
          Text('${group.$2} (${rows.where((item) => item['state'] == group.$1).length})', style: _text(context, 14, strong: true)),
          for (final item in rows.where((item) => item['state'] == group.$1)) Padding(padding: const EdgeInsets.only(top: 13), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            if (item['value'] == null) Text(item['label'].toString(), style: _text(context, 16, strong: true))
            else ...[
              Text(item['label'].toString(), style: _text(context, 13, muted: true)),
              Text(item['value'].toString(), style: _text(context, 16, strong: true)),
            ],
            if (group.$1 != 'known') Text('À demander : ${item['question']}', style: _text(context, 13, muted: true)),
          ])),
        ],
    ]);
  }

  Widget _services(BuildContext context, CoreRecord data) {
    final services = coreRecords(data['installed_services']);
    return CoreCard(title: 'Services installés', children: [
      if (services.isEmpty) Text('Aucun service vérifié. Relevez les équipements lors de la visite.', style: _text(context, 14, muted: true)),
      for (final service in services) Text(service['name'].toString(), style: _text(context, 14)),
    ]);
  }

  Widget _statement(BuildContext context, CoreRecord row) => Padding(padding: const EdgeInsets.only(top: 8), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
    Text(row['text'].toString(), style: _text(context, 14)),
    for (final source in coreRecords(row['sources'])) TextButton.icon(
      style: TextButton.styleFrom(padding: EdgeInsets.zero, minimumSize: const Size(44, 44), foregroundColor: const Color(0xFF4F6CE8), alignment: Alignment.centerLeft),
      icon: const Icon(Icons.open_in_new, size: 16),
      label: Text(Uri.tryParse(source['url'].toString())?.host.replaceFirst('www.', '') ?? 'Source', style: const TextStyle(fontSize: 13)),
      onPressed: () => _open(source['url'].toString()),
    ),
  ]));

  /// Public statements turned into leads to discuss; the others stay folded.
  Widget _signals(BuildContext context, CoreRecord data) {
    final public = coreRecords(data['public_information']), signals = coreRecords(data['commercial_signals']);
    final used = {for (final signal in signals) ...(signal['statement_ids'] as List? ?? const [])};
    final others = public.where((row) => !used.contains(row['id'])).toList();
    Widget line(String label, String value) => Padding(padding: const EdgeInsets.only(top: 8), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Text(label, style: _text(context, 13, muted: true)), Text(value, style: _text(context, 14)),
    ]));
    return CoreCard(title: 'Signaux et recommandations', hint: 'Pistes tirées des informations publiques, à valider avec le client', children: [
      if (signals.isEmpty) Text('Aucune piste commerciale dans les informations publiques de ce compte.', style: _text(context, 14)),
      for (final signal in signals) Padding(padding: const EdgeInsets.only(bottom: 21), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(signal['label'].toString(), style: _text(context, 16, strong: true)),
        for (final row in public.where((row) => (signal['statement_ids'] as List? ?? const []).contains(row['id']))) _statement(context, row),
        if (signal['to_refresh'] == true) Text('Annonce du ${_date(signal['announced_on'])}. Vérifiez où en est le projet.', style: _text(context, 13, muted: true)),
        line('Ce que cela peut signifier', signal['hypothesis'].toString()),
        line('À demander au client', signal['question'].toString()),
        if (coreRecords(signal['offers']).isEmpty) line('Offres à explorer', 'Aucune offre à ce stade. La réponse du client orientera le choix.')
        else ...[
          const SizedBox(height: 8),
          Text('Offres à explorer si le besoin est confirmé', style: _text(context, 13, muted: true)),
          for (final offer in coreRecords(signal['offers'])) Padding(padding: const EdgeInsets.only(top: 5), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(offer['name'].toString(), style: _text(context, 14, strong: true)),
            Text(offer['reason'].toString(), style: _text(context, 14)),
            if (offer['to_check'] != null) Text('Avant de proposer : ${offer['to_check']}', style: _text(context, 13, muted: true)),
          ])),
        ],
      ])),
      if (others.isNotEmpty) Theme(data: Theme.of(context).copyWith(dividerColor: Colors.transparent), child: Material(type: MaterialType.transparency, child: ExpansionTile(
        tilePadding: EdgeInsets.zero, expandedCrossAxisAlignment: CrossAxisAlignment.start,
        title: Text('Autres informations publiques (${others.length})', style: _text(context, 14, strong: true)),
        children: [for (final row in others) _statement(context, row)],
      ))),
    ]);
  }

  Widget _decision(BuildContext context, CoreRecord data) {
    final account = coreRecord(data['account']);
    final offers = coreRecords(account['recommendations']);
    return CoreCard(title: 'Qualification et offres', hint: coreStage(coreRecord(account['decision'])['effective_stage']), children: [
      if (offers.isEmpty) Text('Aucune offre éligible. Confirmez le besoin du client pour ouvrir l’étude des offres.', style: _text(context, 14)),
      for (final offer in offers) Text(offer['name'].toString(), style: _text(context, 14, strong: true)),
      const SizedBox(height: 8),
      Text('Validation humaine requise avant une proposition.', style: _text(context, 13, muted: true)),
    ]);
  }

  Future<void> _open(String url) async {
    final uri = Uri.tryParse(url);
    var opened = false;
    if (uri != null && const ['http', 'https'].contains(uri.scheme)) {
      try { opened = await launchUrl(uri, mode: LaunchMode.externalApplication); } catch (_) { opened = false; }
    }
    if (!opened && mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Ce lien est indisponible.')));
  }
}
