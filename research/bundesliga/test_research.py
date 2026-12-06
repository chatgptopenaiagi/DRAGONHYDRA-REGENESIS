import math
import sqlite3
import sys
import unittest
from contextlib import closing
from dataclasses import replace
from datetime import date,timedelta
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run as runner
from evaluation import contrasts,contributions,evaluate,partition,percentile,resample_blocks
from instruments import scores
from kernel import canonical,compare,sha
from models import LABELS,Match,Revision,TeamState,archive_matches,davidson,distance,forecast,history_on,validate
from storage import encode,export,read_index,validate_index,validate_receipt

P=runner.protocol()
def game(day,h,a,goals):
    d=date.fromisoformat(day)
    return Match(d,h,a,(Revision(d+timedelta(days=1),goals),))
def fixture():
    return [game('2018-12-30','A','B',(2,1)),game('2018-12-30','C','D',(0,0)),
            game('2019-01-03','A','C',(1,2)),game('2019-01-03','B','D',(0,0)),
            game('2019-01-08','D','A',(3,1)),game('2019-01-15','A','B',(0,0))]
class Algebra(unittest.TestCase):
    def test_equal_teams_draw_mass(self):
        c=dict(P['models']['elo'],home_advantage=0)
        h,d,a=davidson(1500,1500,c)
        self.assertAlmostEqual(d,.68/2.68);self.assertEqual(h,a)
    def test_rating_ratio(self):
        c=dict(P['models']['elo'],home_advantage=0)
        h,d,a=davidson(1900,1500,c)
        self.assertAlmostEqual(h/a,10);self.assertAlmostEqual(d/math.sqrt(h*a),.68)
    def test_cold_start(self):
        s=TeamState([],P['models'])
        self.assertEqual(s.rates('A','B'),(1.5,1.2))
        self.assertEqual(s.predict('A','B')['frequency'],dict.fromkeys(LABELS,1/3))
    def test_shrinkage_oracle(self):
        history=history_on(fixture()[:1],date(2019,1,1))
        s=TeamState(history,P['models'])
        league_h=14/9; league_a=10.6/9
        expected_h=((2+6*league_h)/7)**2/league_h
        expected_a=((1+6*league_a)/7)**2/league_a
        h,a=s.rates('A','B')
        self.assertAlmostEqual(h,expected_h);self.assertAlmostEqual(a,expected_a)
    def test_rating_conservation(self):
        s=TeamState(history_on(fixture(),date(2019,2,1)),P['models'])
        self.assertAlmostEqual(sum(s.ratings.values()),1500*len(s.ratings))
    def test_label_direction(self):
        p={'Home':.6,'Draw':.3,'Away':.1};q={'Home':.6,'Away':.3,'Draw':.1}
        self.assertAlmostEqual(distance(p,q),.2)
        self.assertEqual(compare([[k,100*v] for k,v in p.items()],[[k,100*v] for k,v in q.items()],LABELS)['status'],'CONTRADICTED')
    def test_threshold_equality(self):
        p,q=partition([{'total_variation':.1},{'total_variation':.1000001}],.1)
        self.assertEqual((len(p),len(q)),(1,1)); self.assertEqual(p[0]['total_variation'],.1)
    def test_uniform_score_oracle(self):
        b,l=scores([1/3]*3,1)
        self.assertAlmostEqual(b,2/3);self.assertAlmostEqual(l,math.log(3))
class Clocks(unittest.TestCase):
    def test_input_order_invariant(self):
        self.assertEqual(forecast(fixture(),P),forecast(list(reversed(fixture())),P))
    def test_same_day_isolation(self):
        a=fixture(); baseline=forecast(a,P)
        a[2]=game('2019-01-03','A','C',(0,8))
        altered=forecast(a,P)
        for i in (0,1):self.assertEqual(baseline[i]['forecast_sha256'],altered[i]['forecast_sha256'])
        self.assertNotEqual(baseline[2]['forecast_sha256'],altered[2]['forecast_sha256'])
    def test_later_game_cannot_change_earlier_forecasts(self):
        a=fixture(); baseline=forecast(a,P)
        a[-1]=game('2019-01-15','A','B',(9,0))
        changed=forecast(a,P)
        self.assertEqual([r['forecast_sha256'] for r in baseline],[r['forecast_sha256'] for r in changed])
        self.assertNotEqual(baseline[-1]['receipt_sha256'],changed[-1]['receipt_sha256'])
    def test_late_revision_applies_only_after_availability(self):
        a=fixture(); baseline=forecast(a,P)
        a[0]=replace(a[0],versions=a[0].versions+(Revision(date(2019,1,10),(0,5)),))
        changed=forecast(a,P)
        self.assertEqual(baseline[:3],changed[:3])
        self.assertNotEqual(baseline[-1]['forecast_sha256'],changed[-1]['forecast_sha256'])
    def test_future_revision_withheld_from_scoring(self):
        a=fixture(); baseline=forecast(a,P)
        a[-1]=replace(a[-1],versions=a[-1].versions+(Revision(date(2019,6,3),(8,0)),))
        self.assertEqual(baseline,forecast(a,P))
    def test_missing_result_scheduled_and_unscored(self):
        a=fixture();a[3]=replace(a[3],versions=())
        rows=forecast(a,P); summary=evaluate(rows,dict(P,uncertainty=dict(P['uncertainty'],replicates=25)))
        self.assertEqual((summary['scheduled'],summary['scored'],summary['missing']),(4,3,1))
        self.assertFalse(summary['gates']['complete'])
    def test_duplicate_identity(self):
        with self.assertRaises(ValueError):validate([fixture()[0]]*2)
    def test_invalid_revision(self):
        m=fixture()[0]
        for v in [(Revision(m.day,(1,1)),),m.versions*2,(Revision(m.day+timedelta(days=1),(True,1)),)]:
            with self.assertRaises(ValueError):validate([replace(m,versions=v)])
    def test_scoring_cutoff_inclusive(self):
        a=fixture();a[-1]=replace(a[-1],versions=(Revision(date(2019,6,2),(4,0)),))
        self.assertEqual(forecast(a,P)[-1]['truth'],'Home')
class Statistics(unittest.TestCase):
    def test_closed_form_contrasts(self):
        x=contrasts([4,2,2,4,.8,1.6,1.2,2,1.0,1.8])
        self.assertAlmostEqual(x['uniform_brier'],-.2);self.assertAlmostEqual(x['selection_brier'],-.1)
        self.assertAlmostEqual(x['coverage'],.5)
    def test_empty_retained_mask(self):
        x=contrasts([3,0,2,3,0,0,0,0,0,0])
        self.assertIsNone(x['selection_log_loss']);self.assertEqual(x['coverage'],0)
    def test_bootstrap_seed(self):
        rows=forecast(fixture(),P);cfg=dict(P['uncertainty'],replicates=40)
        a=resample_blocks(rows,cfg)
        self.assertEqual(a,resample_blocks(rows,cfg));self.assertEqual(a['weeks'],3)
        self.assertEqual(a['intervals']['coverage']['defined'],40)
    def test_linear_percentile(self):
        self.assertAlmostEqual(percentile([0,2,4,8],.75),5)
    def test_identical_forecast_shared_fixture(self):
        rows=forecast(fixture(),P);meta=dict(P,uncertainty=dict(P['uncertainty'],replicates=12))
        s=evaluate(rows,meta); kept,_=partition(rows,P['gate']['primary'])
        self.assertEqual(s['populations']['retained']['fixture_set_sha256'],sha(canonical(sorted(r['id'] for r in kept))))
        self.assertEqual(s['scored'],s['retained']+s['rejected'])
class Persistence(unittest.TestCase):
    def sample(self):
        rows=forecast(fixture(),P)
        summary=evaluate(rows,dict(P,uncertainty=dict(P['uncertainty'],replicates=15)))
        return {'schema':1,'experiment':{'id':'synthetic'},'forecasts':rows,'summary':summary}
    def test_sql_loss_and_json_equivalence(self):
        v=self.sample()
        with closing(sqlite3.connect(':memory:')) as db:
            encode(db,v['experiment'],v['summary'],v['forecasts'])
            validate_index(db,v)
    def test_swapped_stored_labels_detected(self):
        v=self.sample()
        with closing(sqlite3.connect(':memory:')) as db:
            encode(db,v['experiment'],v['summary'],v['forecasts'])
            fid=v['forecasts'][0]['id'];p=v['forecasts'][0]['probabilities']['poisson']
            for key,other in [('Draw','Away'),('Away','Draw')]:
                db.execute("UPDATE probability SET p=? WHERE model='poisson' AND label=? AND fixture=?",(p[other],key,fid))
            with self.assertRaises(ValueError):export(db)
    def test_missing_stored_label(self):
        v=self.sample()
        with closing(sqlite3.connect(':memory:')) as db:
            encode(db,v['experiment'],v['summary'],v['forecasts'])
            db.execute("DELETE FROM probability WHERE label='Draw'")
            with self.assertRaises(ValueError):export(db)
    def test_outcome_truth_tamper(self):
        r=dict(forecast(fixture(),P)[0]);r['truth']='Draw'
        with self.assertRaises(ValueError):validate_receipt(r)
    def test_original_checksums(self):
        runner.verify_checkpoint()
if __name__=='__main__':unittest.main()
