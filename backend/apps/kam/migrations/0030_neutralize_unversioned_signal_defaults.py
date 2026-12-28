from django.db import migrations


def neutralize(apps, schema_editor):
    Item = apps.get_model('kam', 'B2BNewsFeedItem')
    for item in Item.objects.all().iterator(chunk_size=200):
        metadata = dict(item.lead_offer_analysis or {})
        if metadata.get('core_ai_news', {}).get('policy_version') == 'signal.p0.v1':
            continue
        if '_legacy_signal_p0' in metadata:
            continue
        metadata['_legacy_signal_p0'] = {'category': item.category, 'signal_score': item.signal_score,
            'signal_strength': item.signal_strength, 'priority': item.priority}
        Item.objects.filter(pk=item.pk).update(category='UNKNOWN', signal_score=0,
            signal_strength='WEAK', priority='NORMAL', lead_offer_analysis=metadata)


def restore_untouched(apps, schema_editor):
    Item = apps.get_model('kam', 'B2BNewsFeedItem')
    for item in Item.objects.filter(category='UNKNOWN', signal_score=0, signal_strength='WEAK',
                                    priority='NORMAL').iterator(chunk_size=200):
        metadata = dict(item.lead_offer_analysis or {})
        archived = metadata.get('_legacy_signal_p0')
        if not isinstance(archived, dict):
            continue
        if metadata.get('core_ai_news', {}).get('policy_version') == 'signal.p0.v1':
            continue
        metadata.pop('_legacy_signal_p0')
        Item.objects.filter(pk=item.pk).update(lead_offer_analysis=metadata, **archived)


class Migration(migrations.Migration):
    dependencies = [('kam', '0029_alter_churnradarassessment_churn_risk_score_and_more')]
    operations = [migrations.RunPython(neutralize, restore_untouched)]
