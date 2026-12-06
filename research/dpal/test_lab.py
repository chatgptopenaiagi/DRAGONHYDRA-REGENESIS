import json,math,sys,unittest
from datetime import date,timedelta
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import source as S
import models as M
import issuance as I
P=S.frozen()[0];CFG=P['model']['scores']
def game(day,h='A',a='B',goals=(1,0),league='nl'):
    d=date.fromisoformat(day);f=S.Fixture(league,'synthetic',d,h,a)
    return S.Record(f,() if goals is None else (S.Revision(d+timedelta(days=1),goals),))
class MathTests(unittest.TestCase):
    def test_equal_strength(self):
        for kind in ('davidson','constant'):
            a=M.draw_model(1,.26,kind);self.assertAlmostEqual(a[1],.26);self.assertEqual(a[0],a[2])
    def test_swap_symmetry(self):
        for k in ('davidson','constant'):
            a=M.draw_model(3,.22,k);b=M.draw_model(1/3,.22,k);self.assertAlmostEqual(a[0],b[2]);self.assertAlmostEqual(a[1],b[1])
    def test_shared_decisive_share(self):
        for k in ('constant','davidson'):
            h,d,a=M.draw_model(8,.3,k);self.assertAlmostEqual(h/(h+a),8/9)
    def test_draw_limiting_behavior(self):
        self.assertLess(M.draw_model(1e14,.25,'davidson')[1],1e-6);self.assertEqual(M.draw_model(1e14,.25,'constant')[1],.25)
    def test_equal_grid_budgets(self):
        g=M.config_grid(P);self.assertEqual(g['davidson'],g['constant']);self.assertEqual(len(g['davidson']),5)
    def test_independent_score_grid_oracle(self):
        h,a=1.7,.85;rho=-.08;v=[0.]*3
        for i in range(24):
            for j in range(24):
                cell=math.exp(-h-a)*h**i*a**j/(math.factorial(i)*math.factorial(j))
                adj={(0,0):1-h*a*rho,(0,1):1+h*rho,(1,0):1+a*rho,(1,1):1-rho}
                v[M.outcome((i,j))]+=cell*adj.get((i,j),1)
        w=M.correct(h,a,rho,M.independent_grid(h,a,CFG))
        for x,y in zip(v,w):self.assertAlmostEqual(x,y,places=12)
    def test_zero_rates(self):
        self.assertEqual(M.correct(0,0,0,M.independent_grid(0,0,CFG)),(0,1,0))
    def test_dc_zero_and_score_symmetry(self):
        p=M.correct(1,2,0,M.independent_grid(1,2,CFG));q=M.correct(2,1,0,M.independent_grid(2,1,CFG))
        for x,y in zip(p,reversed(q)):self.assertAlmostEqual(x,y)
    def test_tail_and_invalid_correction(self):
        with self.assertRaises(ValueError):M.independent_grid(15,9,dict(CFG,max_goals=3))
        with self.assertRaises(ValueError):M.correct(2,2,1,M.independent_grid(2,2,CFG))
    def test_js_limit_and_identity(self):
        _,s=M.signals((1,0,0),(0,0,1));self.assertEqual(s['tv'],1);self.assertAlmostEqual(s['js'],1);self.assertAlmostEqual(s['entropy_gap'],1)
        _,s=M.signals((.6,.2,.2),(.6,.2,.2));self.assertEqual(s['js'],0)
    def test_malformed_probability(self):
        with self.assertRaises(ValueError):M.signals((1,0,-.2),(1,0,0))
    def test_cold_start(self):
        p=M.RateState([],date(2025,1,1),90,CFG)
        home,away=p.rates(game('2025-01-01').fixture)
        self.assertAlmostEqual(home,1.5,places=14);self.assertAlmostEqual(away,1.2,places=14)
    def test_half_life(self):
        rec=game('2024-01-01');h=[(rec.fixture,rec.revisions[0])]
        state=M.RateState(h,rec.fixture.day+timedelta(days=90),90,CFG)
        self.assertAlmostEqual(state.n,.5);self.assertAlmostEqual(state.hg,.5)
    def test_draw_has_no_rating_update(self):
        r=game('2024-01-01',goals=(3,3));self.assertEqual(dict(M.elo([(r.fixture,r.revisions[0])],P['model']['rating'])),{})
class ClockTests(unittest.TestCase):
    def test_exact_availability_withheld(self):
        r=game('2024-01-01');self.assertEqual(S.available([r],date(2024,1,2)),[])
        self.assertEqual(len(S.available([r],date(2024,1,3))),1)
    def test_later_revision(self):
        r=game('2024-01-01');r=S.Record(r.fixture,r.revisions+(S.Revision(date(2024,2,1),(0,4)),))
        self.assertEqual(S.available([r],date(2024,2,1))[0][1].goals,(1,0))
        self.assertEqual(S.available([r],date(2024,2,2))[0][1].goals,(0,4))
    def test_same_day_isolation(self):
        a,b=game('2024-01-01'),game('2024-01-01','C','D',(3,3))
        x=M.State([a,b],a.fixture.day,P);y=M.State([],a.fixture.day,P)
        self.assertEqual(x.predict(a.fixture,M.config_grid(P)),y.predict(a.fixture,M.config_grid(P)))
    def test_later_game_cannot_change_forecast(self):
        a=game('2024-02-01');h=[game('2024-01-01')];extra=game('2024-02-02',goals=(9,0))
        x=M.State(h,a.fixture.day,P);y=M.State(h+[extra],a.fixture.day,P)
        self.assertEqual(x.evidence,y.evidence);self.assertEqual(x.predict(a.fixture,M.config_grid(P)),y.predict(a.fixture,M.config_grid(P)))
    def test_projection_blind_to_score(self):
        make=lambda v:json.dumps({'matches':[{'date':'2024-01-03','team1':'A','team2':'B','score':v,'events':[{'secret_test_sentinel':'x'}]}]}).encode()
        self.assertEqual(list(S.schedule_projection(make({'ft':[9,2]}))),list(S.schedule_projection(make({'nonlabel':'} escaped " [ '}))))
        self.assertEqual(set(next(S.schedule_projection(make(None)))),{'date','team1','team2'})
    def test_projection_no_decode_of_heldout_value(self):
        from unittest.mock import patch
        b=b'{"matches":[{"score":{"ft":[7,9]},"date":"2024-01-01","team1":"A","team2":"B"}]}'
        original=json.loads
        def spy(s,*a,**k):
            if '7' in s or '9' in s:raise AssertionError('outcome decoded')
            return original(s,*a,**k)
        with patch.object(S.json,'loads',spy):self.assertEqual(len(list(S.schedule_projection(b))),1)
    def test_revisions_wrong_or_duplicate_date(self):
        r=game('2024-01-01')
        for versions in [(S.Revision(r.fixture.day,(0,0)),),r.revisions*2]:
            with self.assertRaises(ValueError):S.available([S.Record(r.fixture,versions)],date(2024,2,1))
    def test_unknown_truth_stays_missing(self):
        self.assertIsNone(I.scored(game('2024-01-01',goals=None),date(2025,1,1)))
    def test_outcome_key_swap(self):
        self.assertAlmostEqual(I.score((.45,.35,.2),1)[1],-math.log(.35))
        self.assertNotEqual(I.score((.45,.35,.2),1),I.score((.45,.2,.35),1))
    def test_frozen_earlier_artifacts(self):self.assertEqual(S.previous_hashes(P),P['before'])
    def test_tie_breaks_without_labels(self):
        rows=[dict(signals={'tv':.1},tie_sha256=str(i),truth=i%3) for i in reversed(range(5))]
        k,t,kept=I.pick_boundary(rows,'tv',.6)
        self.assertEqual((k,t),(3,(.1,'2')))
if __name__=='__main__':unittest.main()
