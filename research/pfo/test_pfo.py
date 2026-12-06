import copy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from ledger import *
from acquire import save_capture
from forecast import predictions, LABELS, vector
from projection import project, eligible_history, latest
from workflow import assemble, can_issue, fid, issue, reconcile, truth_state, verify
from performance import scores, stats, interval, risk, report

T=datetime(2026,12,8,12,tzinfo=timezone.utc)

def match(i=1,t=T+timedelta(days=2),finished=False,h=1,a=0):
    results=[dict(resultTypeID=2,resultTypeKind="After90Minutes",pointsTeam1=h,pointsTeam2=a)] if finished else []
    return dict(matchID=i,leagueSeason=2026,leagueShortcut="bl1",team1=dict(teamId=1,teamName="Home FC"),
                team2=dict(teamId=2,teamName="Away FC"),matchDateTimeUTC=stamp(t),matchIsFinished=finished,
                matchResults=results,goals=[],group=dict(groupOrderID=1))
def rows():
    return [match(i+10,T-timedelta(days=270-i),True,i%4,i%3) for i in range(269)]+[match()]
def projected(rs,t=T):
    return project(canonical(rs),"bl1",t)
def moving(t):
    while True:
        t+=timedelta(microseconds=10)
        yield t
def add(db,rs,t,mode="live"):
    with patch("acquire.clock",return_value=t+timedelta(microseconds=1)),patch("acquire.anchor",return_value=None):
        return save_capture(db,"bl1",canonical(rs),t,mode)
def issued(db,t=T):
    it=moving(t+timedelta(seconds=1))
    with patch("workflow.clock",side_effect=lambda:next(it)),patch("workflow.anchor",return_value=None):
        return issue(db)

class SourceTests(unittest.TestCase):
    def test_strict_cutoff_includes_commit_clock(self):
        e=dict(at=stamp(T),payload=dict(acquired_utc=stamp(T-timedelta(seconds=1)),league="bl1",mode="live"))
        self.assertIsNone(latest([e],"bl1",T))
        self.assertEqual(latest([e],"bl1",T+timedelta(microseconds=1)),e)
    def test_offsets(self):
        self.assertEqual(instant("2026-12-08T13:00:00+01:00"),T)
        with self.assertRaises(ValueError):instant("2026-12-08T13:00:00")
    def test_duplicate_and_wrong_cohort(self):
        with self.assertRaises(ValueError):projected([match(),match()])
        with self.assertRaises(ValueError):projected([dict(match(),leagueSeason=2025)])
    def test_never_use_pregame_scores(self):
        for r in [match(finished=True),dict(match(),goals=[{}]),dict(match(),matchResults=[{}])]:
            self.assertTrue(projected([r])[1]["issues"]);self.assertFalse(projected([r])[1]["pristine"])
            self.assertFalse(eligible_history(projected([r]),T))
    def test_final_type_and_numeric(self):
        for h in [True,1.7,-1,100,None]:
            self.assertTrue(projected([match(t=T-timedelta(days=1),finished=True,h=h)])[1]["issues"])
        r=match(t=T-timedelta(days=1),finished=True);r["matchResults"][0]["resultTypeKind"]="HalfTime"
        self.assertTrue(projected([r])[1]["issues"])
    def test_missing_data_and_future_revision(self):
        for changes in [dict(matchDateTimeUTC=None),dict(matchIsFinished=None),dict(matchResults=None),
                        dict(group=None),dict(lastUpdateDateTime=stamp(T+timedelta(days=1))),dict(team2=match()["team1"])]:
            self.assertTrue(projected([dict(match(),**changes)])[1]["issues"])
    def test_reordered_result_types(self):
        r=match(t=T-timedelta(days=2),finished=True,h=2,a=1)
        r["matchResults"].insert(0,dict(resultTypeID=1,pointsTeam1=0,pointsTeam2=0))
        self.assertEqual(projected([r])[1]["score"],[2,1])
    def test_exact_ninety_minutes_withheld(self):
        self.assertFalse(eligible_history(projected([match(t=T-timedelta(minutes=90),finished=True)]),T))
    def test_manual_not_primary(self):
        e=dict(at=stamp(T),payload=dict(league="bl1",mode="manual-shadow",acquired_utc=stamp(T)))
        self.assertIsNone(latest([e],"bl1",T+timedelta(days=1)))

class MathTests(unittest.TestCase):
    def test_all_models_and_repeatability(self):
        rr=projected(rows());h=eligible_history(rr,T);v=predictions(h,rr[1],T)
        self.assertEqual(v,predictions(h,rr[1],T));self.assertEqual(set(v["models"]),set(protocol()["models"]))
        for m in v["models"].values():self.assertEqual(set(m["p"]),set(LABELS));self.assertAlmostEqual(sum(m["p"].values()),1.)
    def test_future_result_cannot_change_model_or_seed(self):
        rr=rows();first=projected(rr);rr.append(match(9999,T+timedelta(days=3),True,8,0));second=projected(rr)
        self.assertEqual(predictions(eligible_history(first,T),first[1],T),predictions(eligible_history(second,T),second[1],T))
    def test_history_minimum(self):
        with self.assertRaises(ValueError):predictions([],projected([match()])[1],T)
    def test_bad_labels_or_numerics(self):
        for v in [(0,.5,.5),(.1,.2,float("nan")),(.1,.2,.3),(1.1,-.2,.1)]:
            with self.assertRaises(ValueError):vector(v)
        with self.assertRaises(ValueError):scores(dict(Home=.4,Draw=.3,Unknown=.3),"Home")
    def test_label_scoring_oracle(self):
        p=dict(Away=.2,Home=.5,Draw=.3)
        self.assertAlmostEqual(scores(p,"Away")[0],.98)
        self.assertAlmostEqual(scores(p,"Draw")[1],-__import__("math").log(.3))
        self.assertGreater(scores(dict(Home=.5,Draw=.2,Away=.3),"Draw")[1],scores(p,"Draw")[1])
    def test_empty_is_not_zero_loss(self):
        self.assertIsNone(stats([],"ensemble")["log_loss"]);self.assertIsNone(interval([])["ci975"])
        self.assertEqual(risk([])["entropy_ranked_descriptive"],[])
    def test_cluster_interval_and_calibration(self):
        p={"p":dict(Home=.5,Draw=.3,Away=.2),"entropy_bits":1.48}
        rr=[(dict(fixture=str(i),scheduled_utc=stamp(T+timedelta(days=i)),models={"ensemble":p,"frequency":p},decision="predict"),"Home") for i in range(120)]
        self.assertEqual(interval(rr)["ci975"],[0.,0.]);self.assertEqual(stats(rr,"ensemble")["accuracy"],1)
        self.assertEqual(sum(r["n"] for r in stats(rr,"ensemble")["calibration"]),360)
        self.assertEqual(risk(rr)["gate"]["predict"]["frequency_same_fixtures"]["n"],120)

class LedgerTests(unittest.TestCase):
    def setUp(self):
        scratch=HERE/".tmp";scratch.mkdir(exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=scratch)
        self.db=open_db(Path(self.temp.name)/"test.db",True)
        self.guard=patch("workflow.anchor",return_value=None);self.guard.start()
    def tearDown(self):
        self.guard.stop();self.db.close();self.temp.cleanup()
    def test_idempotent_forecast_and_replay(self):
        add(self.db,rows(),T);self.assertEqual(issued(self.db),1);self.assertEqual(issued(self.db,T+timedelta(minutes=1)),0)
        self.assertEqual(verify(self.db)["model_records"],10)
    def test_stale_data(self):
        add(self.db,rows(),T);self.assertEqual(issued(self.db,T+timedelta(hours=7)),0)
    def test_manual_shadow_only(self):
        add(self.db,rows(),T,"manual-shadow");self.assertEqual(issued(self.db),0)
    def test_issuance_horizon_edges(self):
        r=projected([match()])[1];e=dict(at=stamp(T),payload=dict(mode="live",acquired_utc=stamp(T)))
        g=T+timedelta(seconds=2);cut=T+timedelta(seconds=1)
        for hours,expected in [(1,True),(192,True),(.99,False),(193,False),(0,False)]:
            self.assertEqual(can_issue(dict(r,kickoff=stamp(g+timedelta(hours=hours))),e,cut,g),expected)
        self.assertFalse(can_issue(r,e,g,g))
    def test_resurrected_fixture_blocked(self):
        rr=rows();rr[-1]=match(t=T-timedelta(days=1),finished=True);add(self.db,rr,T)
        add(self.db,rows(),T+timedelta(minutes=1));self.assertEqual(issued(self.db,T+timedelta(minutes=2)),0)
    def test_sql_update_and_delete_denied(self):
        add(self.db,rows(),T)
        for stmt in ["UPDATE events SET at='bad'","DELETE FROM events","UPDATE blobs SET body=X'00'","DELETE FROM blobs"]:
            with self.assertRaises(sqlite3.IntegrityError):self.db.execute(stmt)
    def test_rollback_atomic(self):
        with self.assertRaises(RuntimeError):
            with transaction(self.db):append(self.db,"probe","one",{},T);raise RuntimeError()
        self.assertFalse(events(self.db))
    def test_unbacked_anchor_or_corrupted_blob(self):
        add(self.db,rows(),T)
        with self.assertRaises(ValueError):verify_chain(self.db,{"seq":2,"head":GENESIS})
        self.db.execute("DROP TRIGGER protect_blobs_UPDATE");self.db.execute("UPDATE blobs SET body=X'00'")
        with self.assertRaises(ValueError):verify(self.db)
    def test_revised_result_linked_and_first_issue_stable(self):
        rr=rows();add(self.db,rr,T);issued(self.db);f=events(self.db,"forecast")[0]
        for j,h in enumerate([2,0]):
            rr[-1]=match(t=T+timedelta(days=2),finished=True,h=h,a=1)
            t=T+timedelta(days=3,minutes=j)
            add(self.db,rr,t)
            with patch("workflow.clock",return_value=t+timedelta(seconds=1)):self.assertEqual(reconcile(self.db),1)
        v=events(self.db,"reconciliation");self.assertEqual(v[1]["payload"]["prior_revision"],v[0]["hash"])
        self.assertEqual(v[1]["payload"]["state"]["score"],[0,1]);self.assertEqual(f,events(self.db,"forecast")[0])
        self.assertEqual(verify(self.db)["reconciliations"],2)
        self.assertEqual(report(self.db,T+timedelta(days=4))["cohorts"]["bl1"]["scored"],1)
    def test_void_is_permanent(self):
        f={"scheduled_utc":stamp(T+timedelta(days=2)),"home":1,"away":2};r=projected([match()])[1]
        for bad in [None,dict(r,home=2),dict(r,kickoff=stamp(T+timedelta(days=3)))]:
            v=truth_state(f,bad);self.assertEqual(v["status"],"void");self.assertEqual(truth_state(f,r,v),v)
    def test_future_capture_and_lock(self):
        rr=rows();add(self.db,rr,T);issued(self.db)
        rr[-1]=match(t=T+timedelta(days=2),finished=True);add(self.db,rr,instant(protocol()["outcome_lock_utc"])+timedelta(days=1))
        self.assertFalse(reconcile(self.db));self.assertEqual(verify(self.db)["reconciliations"],0)
    def test_observation_arrival_reordering_is_rejected(self):
        add(self.db,rows(),T)
        with self.assertRaises(ValueError):add(self.db,rows(),T-timedelta(seconds=1))
        self.assertEqual(len(events(self.db)),1)
    def test_incomplete_live_snapshot_is_atomic(self):
        with self.assertRaises(ValueError):add(self.db,[match()],T)
        self.assertEqual(len(events(self.db)),0)
    def test_pending_reconciliation_never_reuses_old_truth(self):
        rr=rows();add(self.db,rr,T);issued(self.db)
        t=T+timedelta(days=3);rr[-1]=match(t=T+timedelta(days=2),finished=True,h=3,a=0)
        add(self.db,rr,t)
        with patch("workflow.clock",return_value=t+timedelta(seconds=1)):reconcile(self.db)
        rr[-1]=match();add(self.db,rr,t+timedelta(minutes=1))
        v=report(self.db,t+timedelta(minutes=2))
        self.assertEqual(v["scored"],0);self.assertEqual(v["outcomes"]["bl1/2026/1"]["status"],"unresolved")
    def test_local_checkpoint_exposes_truncated_tail(self):
        import anchors
        root=Path(self.temp.name);db_path=root/"test.db"
        add(self.db,rows(),T)
        tip=verify_chain(self.db)
        with patch.object(anchors,"DB",db_path),patch.object(anchors,"first",return_value=tip):
            issued(self.db);anchors.checkpoint(self.db);self.assertEqual(anchors.validate(self.db),2)
            self.db.execute("DROP TRIGGER protect_events_DELETE")
            self.db.execute("DELETE FROM events WHERE seq=2")
            with self.assertRaises(ValueError):anchors.validate(self.db)
    def test_source_published_is_unknown_for_manual_import(self):
        add(self.db,[match()],T,"manual-shadow");v=report(self.db,T+timedelta(days=1))
        self.assertEqual(v["manual_shadow"][0]["pristine_schedules"],1)
        self.assertIsNone(events(self.db)[0]["payload"]["published_utc"])
    def test_outcome_join_uses_exact_fixture_id(self):
        rr=rows();add(self.db,rr,T);issued(self.db)
        rr[-1]=match(777,t=T+timedelta(days=2),finished=True)
        t=T+timedelta(days=3);add(self.db,rr,t)
        with patch("workflow.clock",return_value=t+timedelta(seconds=1)):reconcile(self.db)
        self.assertEqual(report(self.db,t+timedelta(seconds=2))["outcomes"]["bl1/2026/1"]["status"],"void")
    def test_retraction(self):
        r=projected([match()])[1];f={"scheduled_utc":r["kickoff"],"home":1,"away":2}
        self.assertEqual(truth_state(f,r,{"status":"final","score":[1,0]})["status"],"pending")

if __name__=="__main__":unittest.main(verbosity=2)
