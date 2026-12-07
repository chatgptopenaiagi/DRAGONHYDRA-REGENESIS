"""Simulated-only acceptance. No database or production-vault writes."""
import asyncio
import copy
import itertools
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock,patch,MagicMock
from urllib.parse import urlparse,parse_qs
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sportmonks_evidence as upstream
import sportmonks_window as window
from sportmonks_prices import CATEGORIES,restriction,window_rows,market_values,sealed_comparison
from sportsdb_capture import packed,digest
from sportmonks_window_client import call

BASE=Path(__file__).resolve().parent
SAMPLE=json.loads((BASE/"fixtures/sportmonks-liverpool-simulated.json").read_bytes())["data"][0]
CHOICES=list(CATEGORIES)
OPTS={"start":"2040-01-03","days":14,"page":1,"categories":CHOICES}


class LiverpoolTests(unittest.TestCase):
    def test_all_32_include_subsets(self):
        for size in range(6):
            for subset in itertools.combinations(CHOICES,size):
                url=upstream.route("team-window",{**OPTS,"categories":list(subset)})
                parsed=urlparse(url);q=parse_qs(parsed.query)
                self.assertEqual(parsed.netloc,"api.sportmonks.com")
                self.assertEqual(parsed.path,"/v3/football/fixtures/between/2040-01-03/2040-01-16/8")
                self.assertEqual(q.get("include",[]),[";".join(CATEGORIES[c] for c in subset)] if subset else [])
                self.assertEqual(set(q)-{"include"},{"timezone","per_page","page"})
    def test_invalid_window_or_options(self):
        for field,value in [("categories",["api_token"]),("categories",["scores","scores"]),("categories","odds"),
                            ("days",True),("days",0),("days",32),("page",-1),("host","localhost")]:
            with self.assertRaises(ValueError):upstream.route("team-window",{**OPTS,field:value})
    def test_prices_predictions_and_keys(self):
        m=market_values(SAMPLE);self.assertEqual(m["best"]["home"]["decimal"],"2.15")
        self.assertEqual(m["best"]["home"]["bookmaker_id"],12);self.assertEqual(m["provider_percent"]["draw"],27)
        self.assertEqual(len(m["prices"]),4)
    def test_invalid_prices_unrelated_predictions_and_ambiguous_values(self):
        for change in ({"market_id":2},{"fixture_id":999},{"stopped":True},{"suspended":True},{"value":"NaN"},{"label":"Liverpool"}):
            r=copy.deepcopy(SAMPLE);r["odds"]=[{**r["odds"][0],**change}]
            self.assertEqual(market_values(r)["prices"],[])
        for val in ({"away":11,"draw":21,"home":23},{"away":0,"draw":False,"home":100}):
            r=copy.deepcopy(SAMPLE);r["predictions"][0]["predictions"]=val
            self.assertIsNone(market_values(r)["provider_percent"])
        r=copy.deepcopy(SAMPLE);r["predictions"]*=2
        self.assertIsNone(market_values(r)["provider_percent"])
    def test_missing_participants_does_not_infer_sides(self):
        items,held=window_rows([SAMPLE],{**OPTS,"categories":[]});self.assertFalse(items)
        row=held[0]["preview"];self.assertIsNone(row["home"]);self.assertFalse(row["market"]["prices"])
        self.assertIsNone(row["market"]["provider_percent"])
    def test_scores_xg_without_participant_include(self):
        r=copy.deepcopy(SAMPLE);r["scores"]=[{"description":"CURRENT","score":{"participant":side,"goals":v}} for side,v in (("home",2),("away",0))]
        r["expected"]=[{"type":{"code":"expected-goals"},"fixture_id":r["id"],"location":"away","data":{"value":0.65}}]
        _,held=window_rows([r],{**OPTS,"categories":["scores","xg"]})
        row=held[0]["preview"];self.assertEqual((row["home_goals"],row["away_goals"]),(2,0));self.assertEqual(row["expected_goals"],{"away":.65})
        self.assertFalse(row["market"]["prices"])
    def test_outside_team_dates_duplicate_ids_and_bad_clocks(self):
        r=copy.deepcopy(SAMPLE);r["participants"][1]["id"]=200
        for rows in ([r],[{**SAMPLE,"starting_at":"2040-01-01 15:00:00"}],[SAMPLE,SAMPLE],[{**SAMPLE,"starting_at_timestamp":99}]):
            items,held=window_rows(rows,OPTS);self.assertFalse(items);self.assertEqual(len(held),len(rows))
    def test_403_naming_and_ambiguity(self):
        self.assertEqual(restriction({"error":{"resource":"xGFixture"}},CHOICES)["candidates"],["xg"])
        unknown=restriction({"message":"Access denied"},CHOICES);self.assertIn("did not identify",unknown["basis"])
        self.assertEqual(set(unknown["candidates"]),{"odds","xg","predictions"})
        self.assertEqual(restriction({"resource":"predictions"},[])["candidates"],[])
    def test_403_binds_payload_hash_and_never_issues_second_request(self):
        body=packed({"message":"Predictions subscription required","rate_limit":{"remaining":7,"requested_entity":"Fixture"}}).encode()
        send=Mock(return_value=(403,{"content-type":"application/json"},body,True))
        def fake_store(db,meta,raw,new):
            self.assertIsNone(raw);self.assertFalse(new)
            return {**meta,"receipt":digest(packed(meta).encode())}
        with patch.object(upstream,"journal",return_value=MagicMock()),patch.object(upstream,"remaining_wait",return_value=None),patch.object(upstream,"store_event",side_effect=fake_store):
            r=upstream.collect("team-window",OPTS,"fake-window-test-key",True,send=send)
        self.assertEqual(send.call_count,1);self.assertEqual(r["status"],"access_forbidden")
        self.assertEqual(r["restriction"]["candidates"],["predictions"]);self.assertEqual(r["raw_sha256"],digest(body))
        self.assertEqual(r["imported"],0);self.assertEqual(r["remaining"],7)
    def test_hash_only_failure_requires_explicit_review_in_each_store(self):
        from sportsdb_store import append
        m={"source":"sportmonks","status":"access_forbidden","raw_sha256":"a"*64,"raw_retained":False,"imported":0}
        h=digest(packed(m).encode());writer=Mock(return_value={"receipt_sha256":h})
        with patch("sportsdb_store.read_capture",return_value=(m,None)):
            with self.assertRaises(ValueError):append(h,"",write=writer)
            writer.assert_not_called()
            self.assertEqual(append(h,"append/"+h,write=writer)["ms"]["receipt_sha256"],h)
        self.assertEqual([x.args for x in writer.call_args_list],[("pg",h,m,None),("ms",h,m,None)])

    def test_machine_cannot_select_consent_or_host_via_mcp_schema(self):
        from mcp import ClientSession
        from mcp.client.stdio import stdio_client,StdioServerParameters
        async def verify():
            params=StdioServerParameters(command=sys.executable,args=["-I","-B",str(BASE/"sportmonks_mcp.py")])
            async with stdio_client(params) as (r,w),ClientSession(r,w) as c:
                await c.initialize()
                tools={t.name:t for t in (await c.list_tools()).tools}
                self.assertEqual(set(tools),{"request_liverpool_window","simulated_liverpool_window","last_liverpool_window"})
                t=tools["request_liverpool_window"]
                schema=t.input_schema
                self.assertEqual(set(schema["properties"]),{"start","categories","days","page"})
                res=await c.call_tool("request_liverpool_window",{"start":"2040-01-03","categories":["unregistered"]})
                self.assertTrue(res.is_error)
        asyncio.run(verify())

    def test_gate_cancel_cooldown_and_missing_key(self):
        key=Mock(return_value=None);capture=Mock();ask=Mock(return_value=False)
        with patch.object(window,"cooldown",return_value="2040-01-10T00:00:00Z"):
            self.assertEqual(window.request_page(OPTS["start"],[],ask=ask,key_from_vault=key,capture=capture)["status"],"cooldown")
        ask.assert_not_called()
        with patch.object(window,"cooldown",return_value=None):
            self.assertEqual(window.request_page(OPTS["start"],[],ask=ask,key_from_vault=key,capture=capture)["status"],"declined")
            key.assert_not_called();ask.return_value=True
            self.assertEqual(window.request_page(OPTS["start"],[],ask=ask,key_from_vault=key,capture=capture)["status"],"missing_key")
        capture.assert_not_called()
    def test_one_consent_and_header_only_transport(self):
        wire=Mock();secret="synthetic-window-key"
        def send(op,opts,key,consent,base):
            self.assertTrue(consent);self.assertEqual(key,secret)
            upstream.wire(upstream.route(op,opts),key);return {"status":"test"}
        ask=Mock(return_value=True)
        with patch.object(upstream,"bounded_get",wire),patch.object(window,"cooldown",return_value=None):
            window.request_page(OPTS["start"],["odds"],ask=ask,key_from_vault=lambda:secret,capture=send)
        self.assertEqual((ask.call_count,wire.call_count),(1,1))
        host,path,headers=wire.call_args.args;self.assertEqual(host,"api.sportmonks.com")
        self.assertNotIn(secret,path);self.assertEqual(headers["Authorization"],secret)
        self.assertNotIn("api_token",path)
    def test_vault_target_and_no_environment_fallback(self):
        with patch("win32cred.CredRead",return_value={"CredentialBlob":b"synthetic-token"}) as read:
            self.assertEqual(window.credential(),"synthetic-token")
        self.assertEqual(read.call_args.args,("DragonHydraRegenesis/ProviderCenter/v1/credential/sportmonks",1))
    def test_independent_comparison_is_identity_and_time_scoped(self):
        ev=window.forecasts()[0];p=ev["payload"];row=window_rows([SAMPLE],OPTS)[0][0]
        self.assertNotIn("models",sealed_comparison(row,[ev]))
        row.update(home=p["names"][0],away=p["names"][1])
        from sportmonks_prices import utc_instant
        row["kickoff_utc"]=utc_instant(p["scheduled_utc"])
        result=sealed_comparison(row,[ev]);self.assertEqual(result["receipt"],ev["hash"])
        self.assertTrue(all(v["passed"] for v in result["scipy"].values()));self.assertEqual(len(result["models"]),10)
        self.assertNotIn("models",sealed_comparison(row,[ev,ev]))
    def test_real_mcp_offline_transport(self):
        a=asyncio.run(call({"action":"sample"}));b=window.sample()
        self.assertEqual(a,b);self.assertEqual(a["source_mode"],"Synthetic demonstration")
        self.assertEqual(len(a["rows"]),2)
    def test_projection_is_read_only(self):
        ledger=BASE.parents[1]/"research/pfo/live/observatory.sqlite3"
        h=digest(ledger.read_bytes());window.sample();window.latest()
        self.assertEqual(digest(ledger.read_bytes()),h)

if __name__=="__main__":unittest.main(verbosity=2)
