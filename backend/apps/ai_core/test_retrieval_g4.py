from pathlib import Path
from tempfile import TemporaryDirectory
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from datetime import timedelta
from rest_framework.exceptions import NotFound
from .dossier.service import register_document, register_passage, append_record, publish_dossier, DossierUnavailable
from .dossier.retention import retire_document
from .vector_search.canonical import build_index, search_account
from .vector_search.bm25 import rank
from .models import RetrievalIndexRevision
from sales.models import Enterprise


class RetrievalTests(TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.enterContext(override_settings(ONBORA_DOSSIER_WITHDRAWAL_LEDGER=str(Path(directory)/'ledger')))
        self.user = get_user_model().objects.create_user(username='bm25', role='KAM')
        self.other = get_user_model().objects.create_user(username='other-bm25', role='KAM')
        self.account = Enterprise.objects.create(name='Compte', assigned_kam=self.user)
        self.documents = []
        for index in range(9):
            text = 'Réseau fibre secours connectivity backup ' + str(index)
            doc = register_document(self.account.pk, self.user, expected_version=0, source_key=str(index),
                content=text, origin='client', access_status='declared')
            span = register_passage(doc.pk, self.user, expected_version=0, start=0,end=len(text),quote=text)
            append_record(self.account.pk,self.user,expected_version=0,key=str(index),kind='observation',
                data={'field':'network','value':text,'unit':'text','status':'declared','evidence_ids':[str(span.pk)]})
            self.documents.append(doc)
        publish_dossier(self.account.pk,self.user,expected_version=0)

    def test_more_than_six_facts_fit_the_context_budget(self):
        result=search_account(self.account.pk,'fibre',self.user)
        self.assertEqual(len(result['matches']),9)
        self.assertFalse(result['truncated'])

    def test_parallel_index_rebuild_is_idempotent(self):
        self.assertEqual(build_index(self.account.pk,self.user).pk,build_index(self.account.pk,self.user).pk)

    def test_other_portfolio_cannot_search(self):
        with self.assertRaises(NotFound): search_account(self.account.pk,'fibre',self.other)

    def test_reassignment_invalidates_prior_access(self):
        build_index(self.account.pk,self.user)
        Enterprise.objects.filter(pk=self.account.pk).update(assigned_kam=self.other)
        with self.assertRaises(NotFound): search_account(self.account.pk,'fibre',self.user)

    def test_withdrawal_removes_the_parallel_index(self):
        build_index(self.account.pk,self.user)
        retire_document(self.documents[0].pk,self.user,expected_version=1)
        self.assertFalse(RetrievalIndexRevision.objects.exists())
        result=search_account(self.account.pk,'fibre',self.user)
        self.assertEqual(len(result['matches']),8)

    def test_expired_source_is_not_returned_from_index(self):
        from .dossier.models import DossierDocument
        build_index(self.account.pk,self.user)
        DossierDocument.objects.filter(pk=self.documents[0].pk).update(expires_at=timezone.now()-timedelta(seconds=1))
        with self.assertRaises(DossierUnavailable): search_account(self.account.pk,'fibre',self.user)

    def test_budget_never_splits_exact_evidence(self):
        result=search_account(self.account.pk,'fibre',self.user,budget=256)
        self.assertTrue(result['truncated'])
        self.assertLessEqual(result['context_characters'],256)

    def test_accents_and_english_terms_remain_searchable(self):
        self.assertEqual(len(search_account(self.account.pk,'reseau',self.user)['matches']),9)
        self.assertEqual(len(search_account(self.account.pk,'backup',self.user)['matches']),9)

    def test_empty_query_does_not_create_arbitrary_results(self):
        self.assertEqual(rank('unknownterm',[{'id':'a','text':'fibre'}]),[])
        self.assertEqual(search_account(self.account.pk,'unknownterm',self.user)['matches'],[])

    def test_index_cannot_forge_document_references(self):
        from rest_framework.exceptions import ValidationError
        index=build_index(self.account.pk,self.user)
        chunks=index.chunks
        chunks[0]['start']=999
        RetrievalIndexRevision.objects.filter(pk=index.pk).update(chunks=chunks)
        with self.assertRaises(ValidationError): search_account(self.account.pk,'fibre',self.user)

    def test_opposing_passage_survives_without_query_terms(self):
        text='Pas de liaison installée.'
        doc=register_document(self.account.pk,self.user,expected_version=1,source_key='opposition',
            content=text,origin='client',access_status='declared')
        span=register_passage(doc.pk,self.user,expected_version=1,start=0,end=len(text),quote=text)
        append_record(self.account.pk,self.user,expected_version=1,key='opposition',kind='observation',
            data={'field':'network','value':text,'unit':'text','status':'contradicted','evidence_ids':[str(span.pk)]})
        publish_dossier(self.account.pk,self.user,expected_version=1)
        result=search_account(self.account.pk,'fibre',self.user)
        self.assertIn(str(span.pk),[match['id'] for match in result['matches']])
        self.assertTrue(result['counter_evidence_complete'])
