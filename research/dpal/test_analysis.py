import json,sys,tempfile,unittest
from datetime import date
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import source as S,issuance as I,models as M,analysis as A,scoring as C
from test_lab import game,P

class Controls(unittest.TestCase):
    def test_reported_score_is_not_explicit_ft(self):
        self.assertIsNone(S.explicit_ft([2,0]))
        self.assertIsNone(S.explicit_ft({'ht':[2,0]}))
    def test_explicit_ft_over_other_fields(self):
        self.assertEqual(S.explicit_ft({'ft':[0,0],'et':[2,0]}),[0,0])
    def test_invalid_nonmissing_score_stops(self):
        for v in ([False,2],{'ft':[2,-1]},'2-0'):
            with self.assertRaises(ValueError):S.explicit_ft(v)
    def test_test_state_fixed_across_season(self):
        state=M.State([game('2024-01-01')],date(2025,7,1),P)
        opts=M.config_grid(P)
        a=state.predict(game('2025-08-03').fixture,opts)
        b=state.predict(game('2026-03-05').fixture,opts)
        self.assertEqual(a,b)
    def test_issuance_rejects_labeled_fixture(self):
        with self.assertRaises(ValueError):I.issue(P,[],[],[game('2025-08-03')],{})
    def test_cohort_mismatch(self):
        with self.assertRaises(ValueError):A.evaluate([], [{'id':'new','truth':'Home'}],{},P)
    def test_missing_issue_seal_before_truth(self):
        from unittest.mock import patch
        with patch.object(C,'sealed',side_effect=ValueError('bad seal')),patch.object(C,'read_role',side_effect=AssertionError('read truth')) as truth:
            with self.assertRaises(ValueError):C.calculate()
            truth.assert_not_called()
    def test_matched_no_skill_control(self):
        a=[dict(signals={'tv':i/10},tie_sha256=str(9-i)) for i in range(8)]
        _,_,tv=I.pick_boundary(a,'tv',.5);_,_,ctrl=I.pick_boundary(a,'hash',.5)
        self.assertEqual(len(tv),len(ctrl));self.assertNotEqual(tv,ctrl)
    def test_empty_strata(self):
        self.assertIsNone(A.sample_metrics([],'mixture')['draw_ece'])
    def test_identical_policy_effect(self):
        vals=[1.]+[0.]*(2*len(A.PAIRS))+[1.,.51,1.,.51]
        self.assertEqual(A.effects(vals)['adaptive_vs_entropy_brier'],0)
    def test_undefined_conditional_effect(self):
        vals=[1.]+[0.]*(2*len(A.PAIRS))+[0.,0.,1.,.51]
        self.assertIsNone(A.effects(vals)['adaptive_vs_entropy_brier'])
    def test_adjusted_interval_percentile(self):
        self.assertAlmostEqual(A.quantile([0.,1.],.05/6),.05/6);self.assertIsNone(A.quantile([],.5))
    def test_operating_decision_independent_of_outcome(self):
        row=dict(signals={'entropy':.51},tie_sha256='1')
        self.assertEqual(I.rank_key(row,'entropy'),I.rank_key(dict(row,truth='Away'),'entropy'))
    def test_sealed_forecasts_have_no_truth(self):
        _,rows=C.sealed()
        self.assertTrue(all('truth' not in r and 'ft' not in r for r in rows))
        self.assertEqual(len({r['id'] for r in rows}),len(rows))
    def test_js_and_gap_agree_on_issued(self):
        _,rows=C.sealed()
        self.assertLess(max(abs(r['signals']['js']-r['signals']['entropy_gap']) for r in rows),1e-12)
    def test_separate_league_state(self):
        a=game('2024-01-01',league='pt')
        r=game('2024-02-01',league='nl')
        *_,state=next(I.forecasts([r],[a],P,M.config_grid(P)))
        self.assertEqual(state.n,0)
if __name__=='__main__':unittest.main()
