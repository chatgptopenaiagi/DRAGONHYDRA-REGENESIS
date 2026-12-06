"""Reference, reproducibility and operator-boundary checks for the local Observatory."""
from pathlib import Path
import base64
import copy
import csv
import io
import math
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
import backend
import diagnostics
import operations
from projection import eligible_history,latest
from store import dbcall,rows_for

class MathTests(unittest.TestCase):
    config={"max_goals":26,"tail_tolerance":1e-10}

    def test_low_cells(self):
        h,a,rho=1.4,1.05,-.06
        g,w,t,err=diagnostics.score_grid(h,a,rho,self.config)
        self.assertEqual(t,[1-h*a*rho,1+h*rho,1+a*rho,1-rho])
        for i in range(2):
            for j in range(2):
                self.assertAlmostEqual(g[i][j],math.exp(-h-a)*h**i*a**j*t[2*i+j],places=13)
        self.assertAlmostEqual(sum(map(sum,g)),1)
        self.assertAlmostEqual(sum(w),1)
        self.assertLess(err,1e-12)

    def test_outcome_orientations(self):
        _,p,_,_=diagnostics.score_grid(.7,2.1,0,self.config)
        _,q,_,_=diagnostics.score_grid(2.1,.7,0,self.config)
        for v,u in zip(p,reversed(q)):self.assertAlmostEqual(v,u)
        self.assertGreater(p[2],p[0])

    def test_zero_rate_limits(self):
        for h,a in [(0,0),(0,1.1),(1.1,0)]:
            _,p,_,_=diagnostics.score_grid(h,a,0,self.config)
            self.assertAlmostEqual(sum(p),1)
            self.assertAlmostEqual(p[1],math.exp(-h-a))

    def test_invalid_grids(self):
        for args in [(-1,1,0),(float("nan"),1,0),(1,float("inf"),0),(1,1,float("nan")),(1,2,2),(80,50,0)]:
            with self.subTest(args=args),self.assertRaises(ValueError):diagnostics.score_grid(*args,self.config)

    def test_labels_keep_semantics(self):
        p={"Away":.196,"Home":.549,"Draw":.255}
        self.assertEqual(diagnostics.residuals(p,[.549,.255,.196]),dict.fromkeys(LABELS,0.0))
        with self.assertRaises(ValueError):diagnostics.residuals(p,[.549,.196,.255])

    def test_missing_labels_and_nan(self):
        for p,w in [({"Home":.5,"A":.3,"Draw":.2},[.5,.2,.3]),
                    (dict.fromkeys(LABELS,.3),[.3,float("nan"),.3])]:
            with self.assertRaises(ValueError):diagnostics.residuals(p,w)

    def test_global_ranking_outside_viewport(self):
        grid=[[0]*9 for _ in range(9)];grid[8][7]=.6;grid[2][1]=grid[3][0]=.2
        self.assertEqual([(r["home"],r["away"]) for r in diagnostics.ranking(grid)],[(8,7),(2,1),(3,0)])

    def test_gate_boundaries(self):
        def f(ent,tv,d):
            return {"models":{"ensemble":{"entropy_bits":ent*math.log2(3)}},"disagreement":{"tv":tv,"js_bits":0},"decision":d}
        self.assertTrue(backend.gate(f(.965,.12,"predict"))["retained"])
        for ent,tv in [(.966,0),(0,.1201)]:
            self.assertFalse(backend.gate(f(ent,tv,"abstain"))["retained"])
            with self.assertRaises(ValueError):backend.gate(f(ent,tv,"predict"))
        for a,b in [(float("nan"),.1),(.5,float("inf"))]:
            with self.assertRaises(ValueError):backend.gate(f(a,b,"predict"))

    def test_result_cutoff(self):
        base={"home":1,"away":2,"issues":[],"score":[1,0]}
        rows={i:dict(base,id=i,kickoff=t) for i,t in enumerate(["2026-01-01T08:59:59Z","2026-01-01T09:00:00Z","2026-01-02T00:00:00Z"])}
        rows[3]=dict(rows[0],id=3,issues=["future revision"])
        self.assertEqual([p[1] for p in eligible_history(rows,instant("2026-01-01T10:30:00Z"))],[0])

    def test_capture_and_observation_both_precede_cutoff(self):
        cut="2026-01-01T12:00:00Z";before="2026-01-01T11:00:00Z"
        def e(c,o):return {"at":o,"payload":{"league":"bl1","mode":"live","acquired_utc":c}}
        a=e(before,before)
        self.assertIs(latest([a,e(before,cut),e(cut,before)],"bl1",instant(cut)),a)

class SealedStoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub,cls.view=operations.published()
        cls.f=next(f for f in cls.view["rows"] if f["names"]==["Hamburger SV","FC Schalke 04"])
        cls.h=cls.f["receipt"]

    def test_reconstructed_publication(self):
        from store import capture_view,ascii_json
        self.assertEqual(digest(ascii_json(capture_view()).encode()),self.pub)

    def test_edition_in_both_stores(self):
        for e in ("pg","ms"):
            stored=dbcall(e,"publication",id=self.pub)
            self.assertEqual(digest(base64.b64decode(stored["bytes"],validate=True)),self.pub)
            self.assertEqual(stored["head"],self.view["ledger"]["head"])

    def test_authorized_receipt_both_stores(self):
        pg,ms=[dbcall(e,"latest_audit",receipt=self.h) for e in ("pg","ms")]
        self.assertEqual(pg,ms)
        self.assertEqual(ms["audit"]["receipt"],self.h)
        self.assertEqual(len(ms["audit"]["models"]),3)
        for model,checks in ms["audit"]["models"].items():
            self.assertEqual(set(checks),{"R","Octave","SciPy"})
            for check in checks.values():
                self.assertEqual(check["status"],"pass")
                self.assertEqual(set(check["diff"]),set(LABELS))

    def test_seals_seeds_and_clocks(self):
        for f in self.view["rows"]:
            s=load_supp(f["receipt"])
            self.assertEqual(f["supplement"]["sha256"],s["sha256"])
            self.assertLess(instant(f["source_acquired_utc"]),instant(f["cutoff_utc"]))
            self.assertLess(instant(f["cutoff_utc"]),instant(f["generated_utc"]))
            self.assertLess(instant(f["generated_utc"]),instant(f["scheduled_utc"]))
            self.assertEqual(f["seed_exact"],str(f["mc_seed"]))
            self.assertEqual(f["configuration_sha256"],s["config"])

    def test_lossless_csv(self):
        for f in self.view["rows"]:
            data=list(csv.DictReader(io.StringIO(f["comparison_csv"])))
            self.assertEqual(len(data),len(f["models"]))
            for r in data:
                self.assertEqual(list(r),backend.CSV_FIELDS)
                self.assertEqual({k:float(r[k]) for k in LABELS},f["models"][r["model"]]["p"])
                self.assertEqual(r["receipt"],f["receipt"])

    def test_deviant_csv_rejected_before_write(self):
        with patch.object(operations,"published",return_value=(self.pub,self.view)),patch.object(operations,"dbcall") as call:
            with self.assertRaises(ValueError):operations.csv_import(self.h,self.f["comparison_csv"]+"x",self.pub)
            call.assert_not_called()

    def test_stale_publication_rejected(self):
        with patch.object(operations,"dbcall") as call,self.assertRaises(ValueError):
            operations.published("0"*64)
        call.assert_not_called()

    def test_export_sql_bytes(self):
        a=operations.export_published(self.h,self.pub);b=operations.export_published(self.h,self.pub)
        self.assertEqual(a,b)
        receipt=Path(a["receipt"]).read_bytes()
        self.assertEqual(digest(receipt),a["sha256"])
        v=json.loads(receipt);self.assertEqual(v["publication"],self.pub)
        self.assertEqual(v["forecast_event"]["hash"],self.h)
        self.assertEqual(Path(a["csv"]).read_bytes(),self.f["comparison_csv"].encode())
        self.assertEqual(v["csv_sha256"],digest(Path(a["csv"]).read_bytes()))

    def test_missing_truth_has_no_scores(self):
        for f in self.view["rows"]:
            if f["phase"]!="Scored":
                self.assertTrue(all(m["brier"] is None and m["log_loss"] is None for m in f["models"].values()))
            self.assertIsNone(f["models"]["elo"].get("diagnostic",{}).get("grid"))
        self.assertEqual(self.view["history"]["n"],153)

    def test_temporal_replay_rejects_late_acquisition(self):
        with ledger() as (db,_):
            raw=fixture(db,self.h)
            with patch.object(diagnostics,"fixture",return_value=dict(raw,source_acquired_utc=raw["cutoff_utc"])),self.assertRaisesRegex(ValueError,"temporal"):
                diagnostics.diagnostic(db,self.h)

    def test_independent_score_replay(self):
        with ledger() as (db,_):
            d=diagnostics.diagnostic(db,self.h)
        stored=load_supp(self.h)
        for k in ("elo","davidson","static_poisson","dynamic_poisson","dynamic_dc","monte_carlo"):
            self.assertEqual(d["models"][k],stored["models"][k])

    def test_commander_queue_scoped_and_idempotent(self):
        with tempfile.TemporaryDirectory(dir=mkdir(STATE/"temp")) as tmp,patch.object(backend,"QUEUE_DIR",Path(tmp)):
            a=backend.queue(self.h,"Numerical stability","elo")
            self.assertEqual(a,backend.queue(self.h,"Numerical stability","elo"))
            self.assertEqual(len(backend.requests()),1)
            with self.assertRaises(ValueError):backend.queue(self.h,"Other command","elo")
            with self.assertRaises(ValueError):backend.queue("../file","Numerical stability","elo")

    def test_import_model_labels_are_verified(self):
        f=copy.copy(self.f);lines=list(csv.DictReader(io.StringIO(f["comparison_csv"])))
        r=next(r for r in lines if r["Draw"]!=r["Away"]);r["Draw"],r["Away"]=r["Away"],r["Draw"]
        out=io.StringIO();w=csv.DictWriter(out,fieldnames=backend.CSV_FIELDS,lineterminator="\n");w.writeheader();w.writerows(lines)
        f["comparison_csv"]=out.getvalue()
        with self.assertRaisesRegex(ValueError,"CSV receipt differs"):rows_for(dict(self.view,rows=[f]))

if __name__=="__main__":
    suite=unittest.defaultTestLoader.discover(str(HERE),pattern="test_*.py")
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
