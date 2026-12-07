"""UI bridge regressions without live provider requests or database mutations."""
import asyncio
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import science_workspace as w
import workspace_qwen as q

class Workbench(unittest.TestCase):
    def test_cpu_exact_oracle(self):
        ref=w.reference_cpu()["measurement"]["observation"]
        self.assertEqual(ref["status"],"verified")
        self.assertEqual(ref["values"],{"brier":.2,"ols_slope":5/6})

    def test_unavailable_cuda_routes_to_cpu(self):
        with patch.object(w,"instrument",return_value={"measurement":{"observation":{"status":"skipped"}}}):
            r=w.execute({"operation":"instrument","engine":"cuda"})
        self.assertEqual(r["cpu_fallback"]["measurement"]["observation"]["values"]["brier"],.2)
        self.assertEqual(r["measurement"]["observation"]["status"],"skipped")

    def test_missing_endpoint_never_redirects_or_launches(self):
        with patch.object(q,"identity",side_effect=OSError),patch.object(q,"api") as wire:
            self.assertEqual(q.ask("4B","compute",False,"")["status"],"Not served")
            wire.assert_not_called()

    def test_idle_only_and_model_pinning(self):
        with patch.object(q,"identity",return_value={"model":"30B","busy":True}),patch.object(q,"api") as wire:
            for model,state in [("4B","Not served"),("30B","Busy")]:
                self.assertEqual(q.ask(model,"hello",False,"")["status"],state)
            wire.assert_not_called()

    def test_local_query_budget(self):
        with patch.object(q,"identity",return_value={"model":"30B","busy":False,"context":1024}),patch.object(q,"api") as wire:
            self.assertIn("context",q.ask("30B","x"*600,False,"")["status"])
            wire.assert_not_called()

    def test_sql_loss_replays_gate_and_rejects_stale_publication(self):
        import cognitive
        edition=json.loads((w.STATE/"active-publication.json").read_bytes())["publication"]
        k=w.forecasts()["fixtures"][0]["receipt"]
        expected=cognitive.gate_context(k,edition)
        with patch.object(cognitive,"published",side_effect=RuntimeError):
            self.assertEqual(cognitive.gate_context(k,edition),expected)
            with self.assertRaises(ValueError):cognitive.gate_context(k,"0"*64)

    def test_kernel_without_scipy_returns_verified_cpu_receipt(self):
        from diagnostics import diagnostic
        with patch("diagnostics.diagnostic",side_effect=ImportError):
            k=w.forecasts()["fixtures"][0]["receipt"]
            result=w.kernel(k)
        self.assertIn("CPU replay matched",result["witness"])
        self.assertEqual(result["receipt"],k)
        self.assertEqual(result["synthetic_calibration"]["binary_brier"],.2)

    def test_refused_append_touches_neither_database(self):
        with patch.object(w,"dbcall") as db:
            with self.assertRaises(ValueError):w.append("0"*64,"append/"+"1"*64)
            db.assert_not_called()

    def test_withheld_sql_still_returns_local_receipt(self):
        ref="46bf7556e109b91b7268177775b4917d7bcd54c94b2abb37b17cc32564bd61f7"
        with patch.object(w,"dbcall",side_effect=RuntimeError):
            k=w.knowledge(ref)
        self.assertEqual(k["pg"],{"status":"unavailable"})
        self.assertEqual(k["local"]["items"][0]["id"],ref)

    def test_no_arbitrary_instrument_or_action(self):
        for req in ({"operation":"shell"},{"operation":"instrument","engine":"user-defined"}):
            with self.assertRaises(ValueError):w.execute(req)

    def test_qwen_brier_contradiction_and_missing_fields(self):
        async def measured(_):
            return {"engine":"scipy","input_sha256":"a"*64,"protocol_sha256":"b"*64,"reference_receipt_sha256":"c"*64,"mcp_protocol":"fixture",
                    "observation":{"status":"verified","observed_utc":"2026-12-07T00:00:00Z","values":{"brier":.2,"ols_slope":5/6}}}
        with patch.object(w,"measurement",measured),patch.object(w,"local_receipt",side_effect=lambda f:{"finding":f}):
            rejected=w.instrument("scipy",{"brier":.3875,"ols_slope":.83333333333})
            self.assertEqual(rejected["proposal_status"],"rejected_hypothesis")
            self.assertAlmostEqual(rejected["receipt"]["finding"]["delta"]["brier"],.1875)
            for claim in ({"brier":True,"ols_slope":.8},{"brier":.2},{"brier":float("nan"),"ols_slope":1}):
                self.assertIn("Unverified",w.instrument("scipy",claim)["proposal_status"])

    def test_stale_or_invalid_hash_rejected_before_io(self):
        with patch.object(w,"dbcall") as db:
            with self.assertRaises(ValueError):w.knowledge("../other")
            db.assert_not_called()

if __name__=="__main__":unittest.main()
