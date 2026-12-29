"""Independent review cannot be obtained by duplicating labels or filling empty cells."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from django.test import SimpleTestCase
from .review_readiness import inspect_pack,prepare_worksheets


class ReviewReadinessTests(SimpleTestCase):
    def setUp(self):
        self.folder=Path(self.enterContext(TemporaryDirectory()))
        self.source=self.folder/'source.jsonl'
        self.rows=[{'case_id':'case-a','group_id':'group-a','split':'test',
            'result':{'facts':[{'id':'fact-a','statement':'private source text'}]},
            'annotation_a':None,'annotation_b':None,'adjudication':None}]

    def manifest(self):
        self.source.write_text('\n'.join(json.dumps(row) for row in self.rows),encoding='utf-8')
        return {'pack_hash':hashlib.sha256(self.source.read_bytes()).hexdigest(),'cases':len(self.rows)}

    def test_packet_preserves_source_and_creates_no_annotations_or_quotes(self):
        manifest=self.manifest(); before=self.source.read_bytes()
        rows,report=inspect_pack(self.source,manifest)
        target=self.folder/'private/review'
        result=prepare_worksheets(rows,report,target,self.folder/'private')
        self.assertEqual(result['annotations_created'],0); self.assertFalse(result['reviewers_assigned'])
        self.assertEqual(self.source.read_bytes(),before)
        for slot in ('a','b'):
            text=(target/f'annotation_{slot}.template.jsonl').read_text(encoding='utf-8')
            self.assertNotIn('private source text',text)
            value=json.loads(text)
            self.assertIsNone(value['reviewer_id']); self.assertIsNone(value['facts'][0]['verdict'])
            self.assertIsNone(value['missed_facts'])

    def test_changed_pack_cannot_use_old_manifest(self):
        manifest=self.manifest(); self.source.write_text('{}',encoding='utf-8')
        with self.assertRaises(ValueError): inspect_pack(self.source,manifest)

    def test_count_mismatch_is_rejected(self):
        manifest=self.manifest(); manifest['cases']=2
        with self.assertRaises(ValueError): inspect_pack(self.source,manifest)

    def test_duplicate_case_is_rejected(self):
        self.rows.append(dict(self.rows[0]))
        with self.assertRaises(ValueError): inspect_pack(self.source,self.manifest())

    def test_same_account_cannot_leak_between_development_and_test(self):
        self.rows.append({**self.rows[0],'case_id':'case-b','split':'development'})
        with self.assertRaises(ValueError): inspect_pack(self.source,self.manifest())

    def test_duplicate_fact_is_rejected(self):
        self.rows[0]['result']['facts']*=2
        with self.assertRaises(ValueError): inspect_pack(self.source,self.manifest())

    def test_nonempty_annotations_do_not_prove_independence_or_make_blind_pack(self):
        self.rows[0]['annotation_a']={'reviewer':'one'}
        rows,report=inspect_pack(self.source,self.manifest())
        self.assertFalse(report['independent_review_completed']); self.assertFalse(report['production_gate_passed'])
        with self.assertRaises(ValueError): prepare_worksheets(rows,report,self.folder/'private/review',self.folder/'private')

    def test_output_must_be_new_and_private(self):
        rows,report=inspect_pack(self.source,self.manifest())
        private=self.folder/'private'; private.mkdir()
        for target in (private,self.folder/'public'):
            with self.assertRaises(ValueError): prepare_worksheets(rows,report,target,private)
