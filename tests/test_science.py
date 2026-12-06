import itertools
import math
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import instruments as M
import kernel as K
import observatory as O
from experiment import run
from zipfile import ZipFile

L=['Home','Draw','Away']
R=[['Home','54.8'],['Draw','25.5'],['Away','19.6']]
def status(candidate, source=R):
    return K.compare(source,candidate,L)['status']

class LabelTests(unittest.TestCase):
    def test_correct_labels(self):
        self.assertEqual(status(R),'REPRODUCED')
    def test_all_row_permutations(self):
        for rows in itertools.permutations(R):
            self.assertEqual(status(rows),'REPRODUCED')
    def test_all_wrong_permutations_preserve_total(self):
        for vals in itertools.permutations(x[1] for x in R):
            if list(vals)==[x[1] for x in R]:
                continue
            r=K.compare(R,list(zip(L,vals)),L)
            self.assertEqual(r['status'],'CONTRADICTED')
            self.assertEqual(r['reference_total_pct'],r['claim_total_pct'])
    def test_exact_transposition(self):
        r=K.compare(R,[R[0],['Draw','19.6'],['Away','25.5']],L)
        self.assertEqual(r['claim_total_pct'],'99.9')
        self.assertEqual(set(r['differences_pct']),{'Draw','Away'})
    def test_duplicate_label(self):
        self.assertEqual(status([R[0],R[1],R[1]]),'CONTRADICTED')
    def test_missing_label(self):
        self.assertEqual(status(R[1:]),'CONTRADICTED')
    def test_extra_label(self):
        self.assertEqual(status(R+[['Other',0]]),'CONTRADICTED')
    def test_unknown_label(self):
        self.assertEqual(status([R[0],R[1],['Visitor','19.6']]),'CONTRADICTED')
    def test_invalid_numerics(self):
        for v in ['NaN','-Infinity','Infinity',None,True,'unknown','105','-1']:
            self.assertEqual(status([['Home',v],*R[1:]]),'CONTRADICTED')
    def test_bad_total(self):
        self.assertEqual(status([['Home',50],*R[1:]]),'CONTRADICTED')
    def test_missing_evidence(self):
        self.assertEqual(status(None),'ABSTAINED')
        self.assertEqual(status(R,None),'ABSTAINED')
    def test_invalid_source_abstains(self):
        self.assertEqual(status(R,R[:1]),'ABSTAINED')
    def test_rounding_tolerance_boundary(self):
        self.assertEqual(status([['Home','54.85'],['Draw','25.45'],R[2]]),'REPRODUCED')
        self.assertEqual(status([['Home','54.851'],['Draw','25.449'],R[2]]),'CONTRADICTED')
    def test_nonfootball_labels(self):
        self.assertEqual(K.compare([['wet',20],['dry',80]],[['dry',80],['wet',20]],['wet','dry'])['status'],'REPRODUCED')
    def test_duplicate_json_key(self):
        with self.assertRaises(ValueError):
            K.decode('{"Away":19.6,"Away":25.5}')
    def test_nonstandard_json_number(self):
        with self.assertRaises(ValueError):
            K.decode('[NaN]')

def rev(day,obs):
    return dict(id='sample',source_published_at=f'2020-01-{day:02d}T12:00:00Z',
                observed_at=f'2020-01-{obs:02d}T12:00:00Z',revision=day)
class TimeTests(unittest.TestCase):
    def setUp(self):
        self.chain=K.ledger([rev(1,3),rev(4,5)])
    def test_prepublication(self):
        self.assertIsNone(K.as_of(self.chain,'2019-12-31T23:59:59Z','reconstructed-publication'))
    def test_late_capture_hidden(self):
        self.assertIsNone(K.as_of(self.chain,'2020-01-02T00:00:00Z'))
    def test_explicit_reconstruction(self):
        self.assertEqual(K.as_of(self.chain,'2020-01-02T00:00:00Z','reconstructed-publication')['evidence']['revision'],1)
    def test_revision_before_observation(self):
        self.assertEqual(K.as_of(self.chain,'2020-01-04T20:00:00Z')['evidence']['revision'],1)
    def test_exact_instant_and_zone(self):
        self.assertEqual(K.as_of(self.chain,'2020-01-05T13:00:00+01:00')['evidence']['revision'],4)
    def test_future_publication_hidden_after_capture(self):
        self.assertIsNone(K.as_of(K.ledger([rev(5,1)]),'2020-01-03T00:00:00Z'))
    def test_reconstructed_order(self):
        chain=K.ledger([rev(3,3),rev(1,5)])
        self.assertEqual(K.as_of(chain,'2020-01-06T00:00:00Z','reconstructed-publication')['evidence']['revision'],3)
    def test_tampered_revision(self):
        self.chain[0]['evidence']['revision']=99
        with self.assertRaises(ValueError):
            K.as_of(self.chain,'2020-02-01T00:00:00Z')
    def test_wrong_predecessor(self):
        self.chain[1]['previous']=None
        with self.assertRaises(ValueError):
            K.as_of(self.chain,'2020-02-01T00:00:00Z')
    def test_backwards_capture(self):
        with self.assertRaises(ValueError):
            K.ledger([rev(1,4),rev(2,3)])
    def test_mixed_identities(self):
        with self.assertRaises(ValueError):
            K.ledger([rev(1,1),dict(rev(2,2),id='other')])
    def test_source_mutation_isolated(self):
        row=rev(1,1)
        chain=K.ledger([row])
        row['revision']=5
        self.assertEqual(chain[0]['evidence']['revision'],1)
    def test_naive_timestamp(self):
        with self.assertRaises(ValueError):
            K.instant('2020-01-01')
    def test_unknown_clock(self):
        with self.assertRaises(ValueError):
            K.as_of(self.chain,'2020-02-01T00:00:00Z','auto')

class MathTests(unittest.TestCase):
    def test_bayes(self):
        self.assertAlmostEqual(M.bayes(.1,.8,.2),4/13)
    def test_impossible_evidence(self):
        with self.assertRaises(ValueError): M.bayes(.1,0,0)
    def test_conditional(self):
        self.assertAlmostEqual(M.conditional(.12,.3),.4)
        with self.assertRaises(ValueError): M.conditional(.3,.1)
    def test_poisson(self):
        self.assertAlmostEqual(M.poisson(2,2),2*math.exp(-2))
        self.assertEqual((M.poisson(0,0),M.poisson(1,0)),(1,0))
    def test_poisson_invalid(self):
        for k,r in [(True,1),(-1,1),(2,-2),(2,float('nan'))]:
            with self.assertRaises(ValueError): M.poisson(k,r)
    def test_dc_closed_form_change(self):
        p=M.score_model(1,1)
        q=M.score_model(1,1,-.1)
        self.assertAlmostEqual(q[1]-p[1],.2*math.exp(-2),places=11)
        self.assertAlmostEqual(q[0],q[2])
    def test_dc_negative_cell(self):
        with self.assertRaises(ValueError): M.score_model(2,2,1)
    def test_score_grid_tail(self):
        with self.assertRaises(ValueError): M.score_model(6,5,max_goals=2)
    def test_elo(self):
        self.assertAlmostEqual(M.elo_expected(1400,1000),10/11)
        self.assertEqual(M.elo_update(1000,1000,1),(1010,990))
    def test_mc_seed_and_distribution(self):
        a=M.monte_carlo([.2,.3,.5],10000,42)
        self.assertEqual(a,M.monte_carlo([.2,.3,.5],10000,42))
        for x,y in zip(a,(.2,.3,.5)): self.assertLess(abs(x-y),.02)
    def test_regression(self):
        self.assertEqual(M.linear_fit([0,1,2],[4,7,10]),(4,3))
        with self.assertRaises(ValueError): M.linear_fit([1,1],[2,3])
    def test_entropy(self):
        self.assertAlmostEqual(M.entropy([.5,.5]),1)
        self.assertEqual(M.entropy([0,1]),0)
    def test_brier_log_loss(self):
        b,l=M.scores([.2,.3,.5],2)
        self.assertAlmostEqual(b,.38)
        self.assertAlmostEqual(l,math.log(2))
    def test_zero_probability_loss(self):
        self.assertEqual(M.scores([1,0],1),(2,math.inf))
    def test_unknown_truth(self):
        with self.assertRaises(ValueError): M.scores([.5,.5],-1)
    def test_odds(self):
        p,over=M.odds_market([2,2,4])
        self.assertEqual(p,(.4,.4,.2))
        self.assertAlmostEqual(over,.25)
    def test_ensemble(self):
        self.assertEqual(M.ensemble([[1,0],[0,1]],[.25,.75]),(.25,.75))
        with self.assertRaises(ValueError): M.ensemble([[1,0],[1]],[.5,.5])
    def test_calibration(self):
        cells,e=M.calibration([(.25,0),(.25,1),(1,1)],4)
        self.assertAlmostEqual(e,1/6)
        self.assertEqual([x['n'] for x in cells],[2,1])
    def test_wilson(self):
        lo,hi=M.wilson(5,10)
        self.assertAlmostEqual(lo,.236593,places=6)
        self.assertAlmostEqual(hi,.763407,places=6)
    def test_scheduler_reference(self):
        from scheduler import select_backend
        self.assertEqual(select_backend(),'python-cpu')
        with self.assertRaises(ValueError): select_backend('cuda')
    def test_probability_scale(self):
        for p in ([.3,.3],[float('nan'),0],[False,1]):
            with self.assertRaises(ValueError): M.vector(p)

class ExperimentTests(unittest.TestCase):
    def setUp(self): self.f=O.read('fixtures/season.json')
    def test_disjoint_phases(self):
        r=run(self.f)
        groups=[r[k] for k in ('train','calibration','holdout')]
        self.assertEqual(list(map(len,groups)),[12,8,10])
        self.assertEqual(len(set(sum(groups,[]))),30)
    def test_holdout_perturbation(self):
        a=run(self.f)
        self.f['matches'][-1]['goals']=[9,0]
        b=run(self.f)
        for k in a['models']:
            self.assertEqual(a['models'][k]['probabilities'],b['models'][k]['probabilities'])
        self.assertEqual(a['calibrated_dc_weight'],b['calibrated_dc_weight'])
        self.assertNotEqual(a['models']['poisson']['brier'],b['models']['poisson']['brier'])
    def test_late_training_result(self):
        self.f['matches'][0]['result_observed_at']=self.f['holdout_at']
        self.assertNotIn('S01',run(self.f)['train'])
    def test_published_after_cutoff(self):
        self.f['matches'][0]['result_published_at']=self.f['score_as_of']
        self.assertNotIn('S01',run(self.f)['train'])
    def test_late_calibration_result(self):
        self.f['matches'][13]['result_observed_at']=self.f['score_as_of']
        self.assertNotIn('S14',run(self.f)['calibration'])
    def test_future_outcome_withheld_from_scoring(self):
        self.f['matches'][-1]['result_observed_at']='2021-01-01T00:00:00Z'
        self.assertNotIn('S30',run(self.f)['holdout'])
    def test_result_predates_event(self):
        self.f['matches'][0]['result_published_at']='2018-01-01T00:00:00Z'
        with self.assertRaises(ValueError): run(self.f)
    def test_capture_predates_event(self):
        self.f['matches'][0]['result_observed_at']='2018-01-01T00:00:00Z'
        with self.assertRaises(ValueError): run(self.f)
    def test_duplicate_id(self):
        self.f['matches'].append(self.f['matches'][0])
        with self.assertRaises(ValueError): run(self.f)
    def test_adapted_labels(self):
        self.f['labels'].reverse()
        with self.assertRaises(ValueError): run(self.f)
    def test_cutoff_order(self):
        self.f['holdout_at']=self.f['calibration_at']
        with self.assertRaises(ValueError): run(self.f)
    def test_reference_hash_mismatch(self):
        with self.assertRaises(ValueError): O.verify_files(O.ROOT,{'fixtures/season.json':'0'*64})

class FrozenRecoveryTests(unittest.TestCase):
    def test_archives(self):
        entries=O.read('RECOVERY-MANIFEST.json')['release_archives']
        self.assertEqual(len(entries),2)
        for e in entries:
            self.assertEqual(e['expected_sha256'],e['observed_sha256'])
            self.assertEqual(len(e['observed_sha256']),64)
    def test_local_archive(self):
        dragon=next(x for x in O.read('DONOR-REGISTRY.json')['repositories'] if x['name']=='DRAGON')
        retained=dragon['retained']
        with ZipFile(O.ROOT/retained['path']) as z:
            self.assertEqual(K.sha(z.read(retained['member'])),retained['sha256'])
    def test_replay_and_expectations(self):
        self.assertEqual(O.check(O.replay()),K.sha((O.ROOT/'results/observed.json').read_bytes()))
    def test_cohort_hash_and_counts(self):
        c=O.read('evidence/cohort-audit.json')
        self.assertEqual(len(set(c['instrument_ids'])),25)
        self.assertEqual(len(c['league_sources']),50)
        self.assertEqual(sum(r['unique_scored'] for r in c['league_sources']),17991)
        self.assertEqual(c['tournament']['distinct_match_ids'],52)
        self.assertEqual(c['total_across_distinct_competitions'],18043)
        self.assertEqual(c['retained_season']['sha256'],K.sha((O.ROOT/'evidence/openfootball-2018-19-de.1.json').read_bytes()))
    def test_survivor_scope_accounting(self):
        s=O.read('evidence/survivor-summary.json')
        self.assertEqual(sum(s['dispositions'].values()),s['files'])
        self.assertEqual(sum(s['working_vs_index'].values()),s['tracked'])
        self.assertEqual(s['reachable_shared']+len(s['local_only']),s['reachable_local'])
        self.assertEqual(s['quarantine_files'],s['dispositions']['unique'])
    def test_historical_dates_distinct(self):
        d=O.read('evidence/historical.json')
        self.assertLess(K.instant(d['source_published_at']),K.instant(d['observed_at']))
        self.assertEqual(d['expected_pct'],R)
    def test_visible_fixture_after_kickoff(self):
        screen=O.read('evidence/screenshot.json')
        self.assertGreater(K.instant(screen['source_displayed_fixture_observed_at']),K.instant(screen['listed_kickoff']))
        r=next(r for r in O.replay()['receipts'] if r['id']=='at-listed-kickoff')
        self.assertEqual((r['status'],r['reference_pct'],r['candidate_pct']),('ABSTAINED',None,None))
    def test_receipt_identity(self):
        report=O.replay()
        for row in report['receipts']:
            body=dict(row)
            self.assertEqual(body.pop('receipt_sha256'),K.sha(K.canonical(body)))
    def test_negative_oracle_rejected(self):
        r=O.replay()
        r['receipts'][0]['status']='CONTRADICTED'
        with self.assertRaises(ValueError): O.check(r)
if __name__=='__main__': unittest.main()
