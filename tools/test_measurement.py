"""Synthetic/offline measurement tests, independent of MVP acceptance tests."""
import csv
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from attempt_metrics import summarize_attempts
from record_checkpoint import initialize, record


class MeasurementTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.root = Path(self.tmp.name)
        self.cid = '00000000-0000-4000-8000-000000000001'
        self.proof = {'verified': True, 'milestone': 'PLAN', 'conversation_id': self.cid}
        self.journal = self.root/'attempts.jsonl'
        self.events = []
        for i in range(2):
            self.events.extend([{'kind':'request_start', 'conversation_id':self.cid, 'request_id':str(i)}, {'kind':'request_end', 'conversation_id':self.cid, 'request_id':str(i), 'http_status':200, 'usage_metadata':{'promptTokenCount':100, 'cachedContentTokenCount':80, 'candidatesTokenCount':10, 'thoughtsTokenCount':5}}])
        self.write_journal()
        self.export = self.root/'export.zip'
        state = {'id':self.cid, 'execution_status':'finished', 'agent':{'tools':[], 'llm':{'base_url':'http://127.0.0.1:8108/v1alpha'}}, 'stats':{}}
        events = [{'id':'sys','kind':'SystemPromptEvent','tools':[], 'timestamp':'2026-12-01T10:00:00'}, {'id':'start','kind':'ConversationStateUpdateEvent','key':'execution_status','value':'running', 'timestamp':'2026-12-01T10:00:00'}, {'id':'end','kind':'ConversationStateUpdateEvent','key':'execution_status','value':'finished','timestamp':'2026-12-01T10:01:00'}]
        with zipfile.ZipFile(self.export,'w') as archive:
            archive.writestr('c/base_state.json',json.dumps(state))
            archive.writestr('c/meta.json','{}')
            for i,event in enumerate(events):
                archive.writestr(f'c/events/event-{i:05}.json',json.dumps(event))
    def tearDown(self):
        self.tmp.cleanup()
    def write_journal(self):
        self.journal.write_text('\n'.join(json.dumps(e) for e in self.events)+'\n',encoding='utf-8')
    def test_native_tokens_cache_and_reasoning(self):
        report = summarize_attempts(self.journal,self.cid)
        self.assertEqual((report['model_api_attempts'], report['tokens_in'],report['tokens_out']), (2,200,30))
        self.assertEqual(report['reasoning_tokens_known'],10)
    def test_unknown_usage_not_zero(self):
        self.events[1]['http_status']=503
        self.events[1]['usage_metadata']=None
        self.write_journal()
        report = summarize_attempts(self.journal,self.cid)
        self.assertIsNone(report['tokens_in'])
        self.assertIsNone(report['tokens_out'])
        self.assertEqual(report['model_api_attempts'],2)
    def test_delta_and_idempotent_diary(self):
        directory=initialize(self.root/'logs')
        record(directory,self.proof,'MILESTONE_START','Start')
        kwargs={'directory':directory,'proof':self.proof,'event':'MILESTONE_APPROVED','description':'Approved','export':self.export,'journal':self.journal}
        first=record(**kwargs)
        repeated=record(**kwargs)
        self.assertEqual(first['row']['cas_behu_min'],1)
        self.assertTrue(repeated['duplicate_ignored'])
        record(directory,self.proof,'INTERVENTION_NUDGE','Another human action',export=self.export,journal=self.journal)
        with (directory/'intervention-log.csv').open(encoding='utf-8',newline='') as file:
            rows=list(csv.DictReader(file))
        self.assertEqual(len(rows),3)
        self.assertEqual(sum(int(row['volani_llm']) for row in rows),2)
        self.assertEqual(sum(float(row['cas_behu_min']) for row in rows),1)
        self.assertEqual(sum(int(row['pocita_se_m20']) for row in rows),1)
    def test_truncated_journal_is_rejected(self):
        self.events=self.events[1:]
        self.write_journal()
        with self.assertRaises(ValueError):
            summarize_attempts(self.journal,self.cid)
    def test_existing_manual_diary_is_not_overwritten(self):
        directory=initialize(self.root/'manual-log')
        path=directory/'intervention-log.csv'
        with path.open('a',encoding='utf-8') as file:
            file.write('manual-entry\n')
        before=path.read_bytes()
        with self.assertRaises(ValueError):
            initialize(directory)
        self.assertEqual(path.read_bytes(),before)


if __name__ == '__main__':
    unittest.main(verbosity=2)
