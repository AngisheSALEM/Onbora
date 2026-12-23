"""Apply personal ordering after visibility/filtering and before pagination."""
from django.db.models import IntegerField, OuterRef, Subquery, Value
from django.db.models.functions import Coalesce

from kam.models import KamDisplayPriority


def display_priorities(user):
    if not user or not user.is_authenticated:
        return {}
    return dict(KamDisplayPriority.objects.filter(user=user).values_list('enterprise_id', 'position'))


def prioritize_queryset(queryset, user, enterprise_field='pk'):
    if not user or not user.is_authenticated or queryset.query.is_sliced:
        return queryset
    preferences = KamDisplayPriority.objects.filter(
        user=user, enterprise_id=OuterRef(enterprise_field)).values('position')[:1]
    rank = Coalesce(Subquery(preferences), Value(2147483647), output_field=IntegerField())
    return queryset.alias(_kam_display_rank=rank).order_by(
        '_kam_display_rank', *queryset.query.order_by, 'pk')


def prioritize_rows(rows, priorities, key='id'):
    if not priorities:
        return rows
    def rank(row):
        value = str(row.get(key, '')).removeprefix('account-')
        return priorities.get(int(value), float('inf')) if value.isdigit() else float('inf')
    return sorted(rows, key=rank)


def prioritize_sectors(sectors, user):
    priorities = display_priorities(user)
    if not priorities:
        return sectors
    result = [{**sector, 'enterprises': prioritize_rows(sector['enterprises'], priorities)}
              for sector in sectors]
    return sorted(result, key=lambda sector: min(
        (priorities.get(row['id'], float('inf')) for row in sector['enterprises']), default=float('inf')))
