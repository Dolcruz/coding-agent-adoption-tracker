import csv,gzip,json,os,subprocess,tempfile,unittest
from datetime import datetime,timezone
from pathlib import Path
from unittest.mock import patch
import common
import state

class CommonTests(unittest.TestCase):
    def test_number_rejects_unknown(self):
        for value in (None,True,'NaN','Infinity',-1,{},'oops'):
            self.assertIsNone(common.number(value))
    def test_number_keeps_real_zero(self):
        self.assertEqual(common.number('0'),0)
    def test_digest_order_stable(self):
        self.assertEqual(common.digest({'a':1,'b':2}),common.digest({'b':2,'a':1}))
    def test_retry_not_shortened(self):
        self.assertEqual(common.retry_after('3600',429,0),3600)
    def test_retry_defaults(self):
        self.assertEqual(common.retry_after(None,429,0),60)
        self.assertEqual(common.retry_after('bad',500,1),4)
    def test_unsafe_origin_blocked(self):
        c=common.Client({'api.github.com'},interval=0)
        for u in ('http://api.github.com/x','https://attacker.test/x','https://a:b@api.github.com/x','https://api.github.com:444/x'):
            with self.assertRaises(common.SourceError):c.json(u)
    def test_csv_formula_escaped(self):
        self.assertEqual(common.csv_value('=cmd()'),"'=cmd()")
        self.assertEqual(common.csv_value('  @a'),"'  @a")
        self.assertEqual(common.csv_value(-1),-1)
    def test_timezone(self):
        self.assertEqual(common.local_day('2026-09-17T23:30:00+00:00'),'2026-09-18')
    def test_immutable_observation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'obs.json.gz'
            common.write_gzip(p,{'x':1});common.write_gzip(p,{'x':1})
            with self.assertRaises(ValueError):common.write_gzip(p,{'x':2})
    def test_failed_retry_not_daily_winner(self):
        good={'day':'2026-09-17','protocol_id':'a','status':'complete','observed_at':'1'}
        bad={**good,'status':'partial','observed_at':'2'}
        self.assertEqual(common.daily_best([good,bad]),[good])
    def test_no_synthetic_in_live_history(self):
        with tempfile.TemporaryDirectory() as d:
            common.write_gzip(Path(d)/'observations'/'2026-09-17'/'1.json.gz',{'schema_version':1,'synthetic':True})
            with self.assertRaises(ValueError):common.histories(Path(d))
    def test_series_changes_block_comparison(self):
        a={'day':'2026-09-10','protocol_id':'a','status':'complete','metrics':{'x':2}}
        b={'day':'2026-09-17','protocol_id':'b','status':'complete','metrics':{'x':3}}
        self.assertEqual(common.comparison([a,b],b)['changes'],{})
    def test_only_exact_week_endpoints(self):
        a={'day':'2026-09-11','protocol_id':'a','status':'complete','metrics':{'x':2}}
        b={'day':'2026-09-17','protocol_id':'a','status':'complete','metrics':{'x':3}}
        self.assertEqual(common.comparison([a,b],b)['changes'],{})
    def test_week_change_with_observations(self):
        a={'day':'2026-09-10','protocol_id':'a','status':'complete','metrics':{'x':2}}
        b={'day':'2026-09-17','protocol_id':'a','status':'complete','metrics':{'x':3}}
        self.assertEqual(common.comparison([a,b],b)['changes']['x']['absolute_change'],1)
    def test_missing_not_zero(self):
        a={'day':'2026-09-10','protocol_id':'a','status':'complete','metrics':{'x':None}}
        b={'day':'2026-09-17','protocol_id':'a','status':'complete','metrics':{'x':3}}
        self.assertEqual(common.comparison([a,b],b)['changes'],{})

class PersistenceTests(unittest.TestCase):
    def test_actual_git_save_and_restore(self):
        old=Path.cwd()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);remote=root/'remote.git';work=root/'work'
            def g(*args,cwd=None):
                subprocess.run(['git',*args],cwd=cwd,check=True,capture_output=True)
            g('init','--bare',str(remote));g('init','-b','main',str(work))
            (work/'README.md').write_text('test')
            g('add','.',cwd=work)
            g('-c','user.name=Test','-c','user.email=test@example.invalid','commit','-m','initial',cwd=work)
            g('remote','add','origin',str(remote),cwd=work);g('push','-u','origin','main',cwd=work)
            try:
                os.chdir(work);state.prepare()
                common.write_gzip(Path('.data/observations/2026-09-17/a.json.gz'),{'schema_version':1,'synthetic':False})
                common.write_json(Path('.data/protocols/a.json'),{})
                common.write_json(Path('.data/reports/latest.json'),{'ok':True})
                Path('.data/README.md').write_text('one observation')
                state.save();g('worktree','remove','--force','.data',cwd=work)
                state.prepare()
                self.assertTrue(Path('.data/observations/2026-09-17/a.json.gz').exists())
                self.assertEqual(json.loads(Path('.data/reports/latest.json').read_text()),{'ok':True})
            finally:os.chdir(old)
