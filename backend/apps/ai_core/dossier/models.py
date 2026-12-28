import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class AppendOnly(models.Model):
    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError('immutable_revision')
        self.full_clean()
        return super().save(*args, **kwargs)


class DossierHead(models.Model):
    enterprise = models.OneToOneField('sales.Enterprise', on_delete=models.CASCADE, primary_key=True)
    canonical_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    version = models.PositiveIntegerField(default=0)
    generation = models.PositiveIntegerField(default=0)
    privacy_generation = models.PositiveIntegerField(default=0)


class DossierDocument(AppendOnly):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enterprise = models.ForeignKey('sales.Enterprise', on_delete=models.CASCADE)
    source_key = models.CharField(max_length=160)
    version = models.PositiveIntegerField()
    uri = models.CharField(max_length=500, blank=True)
    content = models.TextField(max_length=200000, blank=True)
    content_hash = models.CharField(max_length=64)
    source_group = models.CharField(max_length=160, default='unestablished')
    origin = models.CharField(max_length=20, choices=[(s, s) for s in ('public', 'client', 'crm', 'legacy')])
    access_status = models.CharField(max_length=24, choices=[(s, s) for s in ('read', 'declared', 'legacy_excerpt')])
    captured_at = models.DateTimeField(default=timezone.now)
    published_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField()
    erased = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['enterprise', 'source_key', 'version'], name='unique_dossier_document_version')]

    def clean(self):
        from .validation import digest, require
        require(self.content_hash == digest(self.content), 'document_hash_mismatch')
        require(self.expires_at > self.captured_at, 'invalid_document_retention')
        require(not self.erased and bool(self.content), 'empty_document')
        if self.uri:
            from urllib.parse import urlsplit
            uri = urlsplit(self.uri)
            require(uri.scheme == 'https' and bool(uri.hostname) and not uri.username and not uri.password,
                    'invalid_source_uri')


class DossierPassage(AppendOnly):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    document = models.ForeignKey(DossierDocument, on_delete=models.CASCADE)
    start = models.PositiveIntegerField()
    end = models.PositiveIntegerField()
    quote = models.TextField(max_length=20000, blank=True)
    page = models.PositiveIntegerField(null=True, blank=True)

    def clean(self):
        from .validation import require
        doc = self.document
        require(not doc.erased and 0 <= self.start < self.end <= len(doc.content), 'invalid_passage_bounds')
        require(doc.content[self.start:self.end] == self.quote, 'passage_not_exact')
        require(self.page is None or self.page > 0, 'invalid_page')


class DossierRecord(AppendOnly):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enterprise = models.ForeignKey('sales.Enterprise', on_delete=models.CASCADE)
    key = models.CharField(max_length=160)
    revision = models.PositiveIntegerField()
    kind = models.CharField(max_length=24, choices=[(s, s) for s in ('observation', 'need', 'installed_service')])
    data = models.JSONField()
    source_kind = models.CharField(max_length=16, choices=[(s, s) for s in ('human', 'legacy', 'research')])
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    legacy_ref = models.CharField(max_length=160, blank=True)
    valid_from = models.DateTimeField(default=timezone.now)
    valid_until = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['enterprise', 'key', 'revision'], name='unique_dossier_record_revision')]

    def clean(self):
        from .validation import validate_record, require
        require(not self.valid_until or self.valid_until > self.valid_from, 'invalid_effective_interval')
        validate_record(self)


class DossierSnapshot(AppendOnly):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enterprise = models.ForeignKey('sales.Enterprise', on_delete=models.CASCADE)
    version = models.PositiveIntegerField()
    generation = models.PositiveIntegerField()
    content_hash = models.CharField(max_length=64)
    data = models.JSONField()
    redacted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['enterprise', 'version'], name='unique_dossier_snapshot_version')]

    def clean(self):
        from .contracts import SnapshotPayload
        from .validation import digest, require
        try:
            SnapshotPayload.model_validate(self.data)
        except (ValueError, TypeError):
            raise ValidationError('invalid_snapshot_contract') from None
        require(self.content_hash == digest(self.data), 'snapshot_hash_mismatch')
        identity = self.data['identity']
        require(identity['enterprise_id'] == self.enterprise_id, 'cross_account_identity')
        require(DossierHead.objects.filter(pk=self.enterprise_id, canonical_id=identity['id']).exists(),
                'invalid_canonical_identity')
        require(self.data['scope_id'] == settings.ONBORA_CORE_INSTANCE_ID, 'snapshot_scope_mismatch')
        ids = [record['id'] for record in self.data['records']]
        require(len(ids) == len(set(ids)), 'duplicate_snapshot_record')
        records = {str(r.pk): r for r in DossierRecord.objects.filter(pk__in=ids, enterprise_id=self.enterprise_id)}
        require(len(records) == len(ids), 'cross_account_snapshot_record')
        for entry in self.data['records']:
            record = records[entry['id']]
            require((entry['key'], entry['kind'], entry['revision'], entry['data']) ==
                    (record.key, record.kind, record.revision, record.data), 'snapshot_record_mismatch')


class DossierOfferVersion(AppendOnly):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    service = models.ForeignKey('catalog.ServiceCatalog', on_delete=models.PROTECT)
    version = models.CharField(max_length=64)
    data = models.JSONField()
    content_hash = models.CharField(max_length=64)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['service', 'version'], name='unique_dossier_offer_version')]

    def clean(self):
        from .validation import digest, require
        require(self.content_hash == digest(self.data), 'offer_hash_mismatch')


class DossierOfferAlias(models.Model):
    alias = models.CharField(max_length=200, unique=True)
    offer_version = models.ForeignKey(DossierOfferVersion, on_delete=models.PROTECT)

    def save(self, *args, **kwargs):
        self.alias = self.alias.strip().casefold()
        self.full_clean()
        return super().save(*args, **kwargs)


class DossierDecision(AppendOnly):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enterprise = models.ForeignKey('sales.Enterprise', on_delete=models.CASCADE)
    snapshot = models.ForeignKey(DossierSnapshot, on_delete=models.CASCADE)
    need = models.ForeignKey(DossierRecord, on_delete=models.PROTECT)
    offer_version = models.ForeignKey(DossierOfferVersion, on_delete=models.PROTECT)
    data = models.JSONField()
    policy_version = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        from .validation import validate_decision
        validate_decision(self)
