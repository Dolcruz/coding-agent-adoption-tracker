import json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import tracker
from common import SourceError

class AdoptionTests(unittest.TestCase):
    def test_root_markers(self):
        for p in ('AGENTS.md','CLAUDE.md','GEMINI.md','.cursorrules','.github/copilot-instructions.md'):
            self.assertIsNotNone(tracker.marker(p))
    def test_nested_instruction_marker(self):
        self.assertEqual(tracker.marker('src/engine/AGENTS.md'),'agents')
    def test_fixture_false_positive_excluded(self):
        for p in ('tests/AGENTS.md','vendor/pkg/CLAUDE.md','examples/AGENTS.md','src/__fixtures__/AGENTS.md'):
            self.assertIsNone(tracker.marker(p))
    def test_regular_docs_not_marker(self):
        self.assertIsNone(tracker.marker('docs/coding-agents.md'))
    def test_named_false_positive_excluded(self):
        self.assertIsNone(tracker.marker('src/agents.py'))
    def test_cursor_rule(self):
        self.assertEqual(tracker.marker('.cursor/rules/python.mdc'),'cursor')
    def test_claude_config(self):
        self.assertEqual(tracker.marker('.claude/settings.json'),'claude')
    def test_claude_arbitrary_file_not_marker(self):
        self.assertIsNone(tracker.marker('.claude/image.png'))
    def test_truncated_not_absent(self):
        with self.assertRaises(SourceError):tracker.analyze_tree({'sha':'a','tree':[],'truncated':True})
    def test_valid_absence(self):
        self.assertEqual(tracker.analyze_tree({'sha':'a','tree':[],'truncated':False}),[])
    def test_missing_truncated_flag_not_complete(self):
        with self.assertRaises(SourceError):tracker.analyze_tree({'sha':'a','tree':[]})
    def test_sha_and_symlink_preserved(self):
        r=tracker.analyze_tree({'sha':'root','truncated':False,'tree':[{'path':'AGENTS.md','type':'blob','sha':'abc','mode':'120000'}]})
        self.assertEqual(r[0]['sha'],'abc');self.assertTrue(r[0]['symlink'])
    def test_real_collection_shape_and_error_denominator(self):
        class Fake:
            def json(self,url,**kw):
                if '/missing' in url:raise SourceError('404')
                if '/git/trees/' in url:return {'sha':'a','tree':[],'truncated':False}
                return {'private':False,'id':1,'default_branch':'main'}
        cfg={'panel':[{'repo':'org/ok','category':'geo'},{'repo':'org/missing','category':'geo'}]}
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{},clear=True):
            self.assertEqual(tracker.collect(Path(d),cfg,Fake()),2)
            r=json.loads((Path(d)/'reports/latest.json').read_text())
            self.assertIsNone(r['metrics']['marker_prevalence_percent'])
    def test_duplicate_panel_rejected(self):
        cfg={'panel':[{'repo':'o/r','category':'x'}]*2}
        with self.assertRaises(ValueError):tracker.collect(Path('none'),cfg)
