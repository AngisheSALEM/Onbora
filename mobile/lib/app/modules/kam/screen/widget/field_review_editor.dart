import 'package:flutter/material.dart';
import '../../data/kam_repository.dart';

/// Fields kept as normalised values: label, then unit when there is one.
const structuredFields = {
  'current_provider': ('Fournisseur actuel', ''),
  'contract_end_date': ('Fin du contrat en cours', 'année-mois-jour'),
  'site_count': ('Nombre de sites', ''),
  'required_bandwidth': ('Débit nécessaire', 'Mbps'),
  'telecom_budget_monthly': ('Budget mensuel', 'USD par mois'),
  'loss_reason': ('Motif de refus', ''),
};
const lossReasons = {
  'prix': 'Prix', 'couverture': 'Couverture ou raccordement', 'qualite_service': 'Qualité de service',
  'delai': 'Délai', 'concurrent': 'Engagé avec un concurrent', 'budget': 'Budget indisponible',
  'pas_de_besoin': 'Pas de besoin', 'autre': 'Autre motif',
};

KamRecord reviewSelection(KamRecord review) => {
  'revision': review['revision'], 'expected_version': review['base_version'],
  'proposed': KamRepository.records(review['changes']), 'reviewed_events': <KamRecord>[], 'authorize_exchange': false,
};

class FieldReviewEditor extends StatelessWidget {
  final KamRecord review;
  final KamRecord selection;
  final ValueChanged<KamRecord> onChanged;
  final VoidCallback onReload;
  const FieldReviewEditor({super.key, required this.review, required this.selection, required this.onChanged, required this.onReload});

  void update(String key, KamRecord patch) => onChanged({...selection, 'proposed': [
    for (final row in KamRepository.records(selection['proposed'])) row['key'] == key ? {...row, ...patch} : row,
  ]});

  void updateEvent(KamRecord selected, KamRecord patch) => onChanged({...selection, 'reviewed_events': [
    for (final e in KamRepository.records(selection['reviewed_events']))
      e['start'] == selected['start'] && e['event_type'] == selected['event_type'] ? {...e, ...patch} : e,
  ]});

  Widget choice(String label, String value, Map<String, String> items, ValueChanged<String> change) =>
    InputDecorator(decoration: InputDecoration(labelText: label,border: InputBorder.none),child:
      DropdownButtonHideUnderline(child: DropdownButton<String>(isExpanded: true,
        value: items.containsKey(value) ? value : items.keys.first,
        items: [for (final item in items.entries) DropdownMenuItem(value: item.key,child: Text(item.value))],
        onChanged: (value) { if (value != null) change(value); })));

  Widget structuredValue(KamRecord row) {
    final (label, unit) = structuredFields[row['field']]!;
    if (row['field'] == 'loss_reason') {
      return choice(label, row['value'].toString(), lossReasons, (value) => update(row['key'], {'value': value}));
    }
    final whole = row['field'] == 'site_count';
    final number = whole || unit == 'Mbps' || unit == 'USD par mois';
    return TextFormField(key: ValueKey('${row['key']}-value'), initialValue: row['value'].toString(),
      keyboardType: number ? TextInputType.numberWithOptions(decimal: !whole) : TextInputType.text,
      decoration: InputDecoration(labelText: unit.isEmpty ? label : '$label ($unit)', border: InputBorder.none),
      onChanged: (value) => update(row['key'], {'value': !number ? value.trim() :
        whole ? int.tryParse(value.trim()) : num.tryParse(value.trim().replaceAll(',', '.'))}));
  }

  @override
  Widget build(BuildContext context) {
    final rows = KamRepository.records(selection['proposed']);
    final events = KamRepository.records(selection['reviewed_events']);
    const names = {'proposal': 'Proposition', 'refusal': 'Refus client', 'no_response': 'Absence de réponse',
      'renewal': 'Renouvellement', 'termination': 'Résiliation', 'incident_opened': 'Incident ouvert', 'incident_resolved': 'Incident résolu'};
    final found = {for (final row in KamRepository.records(review['changes'])) row['field']};
    final absent = [for (final item in structuredFields.entries)
      if (item.key != 'loss_reason' && !found.contains(item.key)) item.value.$1.toLowerCase()];
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      const Text('Modifications du dossier', style: TextStyle(fontSize: 21, height: 1.618, fontWeight: FontWeight.w600)),
      Text('Version relue : ${review['base_version']}. Attribuez les extraits avant confirmation.'),
      if (review['is_current'] == false) const Text('Le dossier a changé. Actualisez le diff puis validez de nouveau.'),
      TextButton(onPressed: onReload, child: const Text('Actualiser le diff et conserver mes corrections')),
      if (rows.isEmpty) const Text('Aucune modification sélectionnée. Aucun besoin ne sera confirmé.'),
      if (absent.isNotEmpty) Text('Non relevé dans vos notes : ${absent.join(', ')}.'),
      for (final row in rows) ...[
        const SizedBox(height: 16),
        SelectableText(row['quote'].toString(), style: const TextStyle(fontSize: 16, height: 1.618)),
        choice('Attribution de l’extrait', row['speaker'].toString(), const {
          'unknown': 'Locuteur non confirmé', 'customer': 'Déclaration client', 'seller': 'Propos du vendeur', 'interpretation': 'Interprétation',
        }, (value) => update(row['key'], {'speaker': value, 'status': 'declared'})),
        if (row['kind'] == 'need') ...[
          TextFormField(key: ValueKey('${row['key']}-statement'), initialValue: row['statement'], maxLines: 3,
            decoration: const InputDecoration(labelText: 'Extrait retenu', border: InputBorder.none),
            onChanged: (value) => update(row['key'], {'statement': value})),
          choice('Domaine', row['taxonomy'], const {'other': 'À préciser', 'connectivity': 'Connectivité', 'cloud': 'Cloud',
            'security': 'Sécurité', 'collaboration': 'Collaboration', 'payment': 'Paiement'},
            (value) => update(row['key'], {'taxonomy': value})),
        ],
        if (row['kind'] == 'observation' && row['value'] is bool)
          choice('Valeur retenue', row['value'].toString(), const {'true': 'Oui', 'false': 'Non'},
            (value) => update(row['key'], {'value': value == 'true'})),
        if (row['kind'] == 'observation' && row['field'] == 'commercial_outcome')
          choice('Issue retenue',row['value'],const {'won':'Gagné','lost':'Perdu'},(value) => update(row['key'],{'value':value})),
        if (row['kind'] == 'observation' && structuredFields.containsKey(row['field'])) structuredValue(row)
        else if (row['kind'] == 'observation' && row['field'] != 'commercial_outcome' && row['value'] is String)
          TextFormField(key: ValueKey('${row['key']}-value'),initialValue: row['value'],
            decoration: const InputDecoration(labelText: 'Valeur retenue',border: InputBorder.none),
            onChanged: (value) => update(row['key'],{'value':value})),
        choice('Statut retenu', row['status'], {
          'declared': 'Déclaré, à qualifier',
          if (row['kind'] == 'need') 'hypothesis': 'Hypothèse',
          if (row['kind'] == 'need' && row['speaker'] == 'customer') 'confirmed': 'Confirmé par le client',
          if (row['kind'] == 'need') 'rejected': 'Contredit',
          if (row['kind'] == 'observation' && (row['speaker'] == 'customer' ||
            (row['speaker'] == 'seller' && ['sales_accepted', 'opportunity_opened'].contains(row['field'])))) 'supported': 'Étayé par la source',
        }, (value) => update(row['key'], {'status': value})),
        TextButton(onPressed: () => onChanged({...selection, 'proposed': rows.where((r) => r['key'] != row['key']).toList()}),
          child: const Text('Écarter cette modification')),
      ],
      for (final event in KamRepository.records(review['suggested_events'])) ...[
        CheckboxListTile(contentPadding: EdgeInsets.zero, title: Text('Consigner : ${names[event['event_type']] ?? event['event_type']}'),
          value: events.any((e) => e['start'] == event['start'] && e['event_type'] == event['event_type']),
          onChanged: (selected) => onChanged({...selection, 'reviewed_events': selected == true ? [...events, event] :
            events.where((e) => !(e['start'] == event['start'] && e['event_type'] == event['event_type'])).toList()})),
        for (final selected in events.where((e) => e['start'] == event['start'] && e['event_type'] == event['event_type'])) ...[
          Text(event['quote']),
          if (selected['event_type'].toString().startsWith('incident_')) ...[
            TextFormField(key: ValueKey('${event['start']}-${event['event_type']}-root'),initialValue: selected['root_incident_id'],
              maxLength: 128, decoration: const InputDecoration(labelText: 'Identifiant racine cité dans l’extrait',border: InputBorder.none),
              onChanged: (value) => updateEvent(selected,{'root_incident_id':value.isEmpty ? null : value})),
            choice('Criticité déclarée',selected['severity']?.toString() ?? '', const {'':'Non établie','normal':'Normale','critical':'Critique, explicitement citée'},
              (value) => updateEvent(selected,{'severity':value.isEmpty ? null : value})),
          ],
          choice('Attribution de l’événement', selected['speaker'], const {'unknown': 'Locuteur non confirmé', 'customer': 'Client', 'seller': 'Vendeur / suivi'},
            (value) => onChanged({...selection, 'reviewed_events': [for (final e in events) identical(e, selected) ? {...e, 'speaker': value} :
              (e['start'] == selected['start'] && e['event_type'] == selected['event_type']) ? {...e, 'speaker': value} : e]})),
        ],
      ],
      CheckboxListTile(contentPadding: EdgeInsets.zero, title: const Text('Autoriser l’échange des informations validées avec le CRM'),
        value: selection['authorize_exchange'] == true, onChanged: (value) => onChanged({...selection, 'authorize_exchange': value == true})),
      const Text('Seules les modifications conservées seront validées. Aucun e-mail n’est envoyé.', style: TextStyle(fontSize: 13, height: 1.618)),
      const SizedBox(height: 24),
    ]);
  }
}
