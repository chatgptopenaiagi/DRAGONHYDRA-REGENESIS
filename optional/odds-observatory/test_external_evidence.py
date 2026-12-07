"""Offline captures, provenance, date/label matching, cooldown and immutable import contracts."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from common import STATE,mkdir
import sportsdb_capture as s
import sportmonks_evidence as m
from sportsdb_http import destination,expiry
from sportsdb_store import append
from sportsdb_normalize import match
from sportmonks_smoke_worker import fixture

NOW=datetime(2039,1,1,tzinfo=timezone.utc)
def http(obj,code=200,**headers):return code,{"content-type":"application/json",**headers},s.packed(obj).encode(),True
TEAM={"idTeam":"42","strTeam":"Example","strSport":"Soccer"}
GAME={"strSport":"Soccer","idEvent":"100","idLeague":"8","dateEvent":"2040-01-03","strHomeTeam":"Northern City","strAwayTeam":"Southern United","strEvent":"North v South"}
def empty(_):return [],[]
class Inlets(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=mkdir(STATE/"external-test"));self.base=Path(self.temp.name);self.time=NOW;self.calls=0
    def tearDown(self):self.temp.cleanup()
    def sports(self,response=None,op="team-name",q="Example",refs=empty,**kw):
        def wire(url,key):
            self.calls+=1
            if isinstance(response,Exception):raise response
            return response or http({"teams":[TEAM]})
        return s.capture(kw.pop("tier","V1"),op,q,base=self.base,wire=wire,clock=lambda:self.time,refs=refs,**kw)
    def monks(self,data=None,code=200,remaining=23,reset=9,op="detail",**kw):
        def wire(url,key):
            self.calls+=1
            return http({"data":fixture() if data is None else data,"rate_limit":{"remaining":remaining,"resets_in_seconds":reset,"requested_entity":m.ENTITIES[op]}},code)
        return m.collect(op,{"fixture":"99120001"},kw.pop("key","fixture-token"),kw.pop("confirmed",True),self.base,wire,lambda:self.time,empty,**kw)
    def test_opening_offline_view_creates_no_journal(self):
        self.assertEqual(s.snapshot(self.base)["events"],[]);self.assertEqual(m.view(self.base)["quotas"],{});self.assertFalse((self.base/"evidence.sqlite3").exists())
    def test_raw_receipt_hash_cutoff_and_idempotent_observations(self):
        a=self.sports();b=self.sports();self.assertNotEqual(a["receipt"],b["receipt"]);self.assertEqual([a["imported"],b["imported"]],[1,0])
        meta,body=s.read_capture(a["receipt"],self.base)
        self.assertEqual(s.digest(body),meta["raw_sha256"]);self.assertEqual(meta["acquired_utc"],meta["evidence_cutoff_utc"]);self.assertIsNone(meta["source_published_utc"])
        self.assertEqual(s.digest(s.packed(meta).encode()),a["receipt"])
    def test_updated_team_appends_revision(self):
        self.sports();r=self.sports(http({"teams":[dict(TEAM,strLeague="New league")]}))
        self.assertEqual(r["decisions"][0]["action"],"updated");self.assertEqual(s.snapshot(self.base)["total_rows"],2)
    def test_wrong_sport_missing_time_and_mislabeled_id(self):
        for row in (dict(GAME,strSport="Tennis"),dict(GAME,dateEvent=None),dict(GAME,idEvent="999"),dict(GAME,intHomeScore="bad")):
            r=self.sports(http({"events":[row]}),op="event-id",q="100");self.assertEqual(r["imported"],0);self.assertTrue(r["held"])
    def test_duplicate_keys_do_not_change_labels(self):
        r=self.sports((200,{"content-type":"application/json"},b'{"teams":[],"teams":[{}]}',True));self.assertEqual(r["status"],"invalid_payload")
    def test_sealed_fixture_and_historical_conflicts(self):
        for refs,want in [(lambda _:([("2040-01-03","Northern City","Southern United","anchor")],[]),"protected sealed fixture"),
                             (lambda _:([],[("2040-01-03","Northern City","Southern United","historical",2,1)]),"already historical")]:
            r=self.sports(http({"events":[GAME]}),op="event-id",q="100",refs=refs)
            self.assertEqual(r["imported"],0);self.assertEqual(r["decisions"][0]["action"],want)
    def test_unavailable_reference_abstains(self):
        def failed(_):raise OSError()
        r=self.sports(http({"events":[GAME]}),op="event-id",q="100",refs=failed)
        self.assertEqual(r["status"],"reference_unavailable");self.assertEqual(r["imported"],0);self.assertTrue(r["raw_retained"])
    def test_429_restart_recovery_and_no_tier_switch_bypass(self):
        response=http({"error":"quota"},429,**{"retry-after":"6"})
        r=self.sports(response);self.assertEqual(r["raw_sha256"],s.digest(response[2]));self.assertEqual(r["imported"],0)
        self.assertEqual(self.sports(tier="V2",key="secretfixture",confirmed=True)["status"],"cooldown");self.assertEqual(self.calls,1)
        self.time+=timedelta(seconds=7);self.assertIsNone(s.snapshot(self.base,lambda:self.time)["cooldown"]);self.assertEqual(self.calls,1)
        self.assertEqual(self.sports()["status"],"captured")
    def test_rate_signal_body_and_default_wait(self):
        r=self.sports(http({"error":"rate limit exceeded"}));self.assertEqual(r["status"],"rate_limited")
        self.assertEqual(datetime.fromisoformat(r["wait_until"])-NOW,timedelta(seconds=60))
    def test_http_date_and_reset_headers(self):
        until,label=expiry({"retry-after":"Sat, 01 Jan 2039 00:01:00 GMT","x-ratelimit-reset":str(int(NOW.timestamp())+120)},NOW)
        self.assertEqual(datetime.fromisoformat(until)-NOW,timedelta(seconds=120));self.assertIsNotNone(label)
    def test_last_permitted_page_pauses_subsequent_requests(self):
        r=self.sports(http({"teams":[TEAM]},**{"x-ratelimit-remaining":"0"}));self.assertEqual(r["imported"],1);self.assertEqual(self.sports()["status"],"cooldown")
    def test_separate_auth_network_and_redirect_failures(self):
        for response,kind in [(http({},401),"authentication_denied"),(OSError(),"network_unavailable"),(http({},302),"redirect_blocked")]:
            r=self.sports(response);self.assertEqual(r["status"],kind);self.assertEqual(r["imported"],0)
    def test_sports_credentials_and_url_validation(self):
        self.assertEqual(self.sports(tier="V2")["status"],"missing_key");self.assertEqual(self.sports(tier="V2",key="fixture-token")["status"],"confirmation_required")
        self.assertEqual(self.calls,0)
        with self.assertRaises(ValueError):destination("V2","team-name","https://example.invalid/")
        r=self.sports(http({"search":[dict(TEAM,strOther="fixture-token")]}),tier="V2",key="fixture-token",confirmed=True)
        self.assertEqual(r["status"],"credential_echo_withheld");self.assertIsNone(s.read_capture(r["receipt"],self.base)[1])
    def test_immutable_capture_and_unconfirmed_import(self):
        r=self.sports()
        with s.journal(self.base) as db:
            with self.assertRaises(sqlite3.IntegrityError):db.execute("DELETE FROM captures")
        with self.assertRaises(ValueError):append(r["receipt"],"wrong",self.base)
    def test_sportmonks_population_and_pagination_are_explicit(self):
        opts={"start":"2039-01-01","end":"2039-02-01","populate":True,"page":2}
        url=m.route("range",opts);self.assertIn("filters=populate",url);self.assertIn("per_page=1000",url);self.assertNotIn("include",url);self.assertIn("page=2",url)
        with self.assertRaises(ValueError):m.route("range",dict(opts,end="2040-01-01"))
    def test_monks_home_away_from_roles_and_quota(self):
        r=self.monks();v=r["decisions"][0]["observation"];self.assertEqual(v["home"],"Synthetic North");self.assertEqual(v["away"],"Synthetic South");self.assertIsNone(v["home_goals"])
        self.assertEqual(r["remaining"],23);self.assertEqual(r["entity_type"],"Fixture")
    def test_monks_incorrect_score_participant_is_held(self):
        f=fixture();f["scores"]=[{"description":"CURRENT","participant_id":99101,"score":{"participant":"home","goals":1}}]
        r=self.monks(f);self.assertEqual(r["imported"],0);self.assertTrue(r["held"])
    def test_monks_exhaustion_is_per_entity_and_survives_reopen(self):
        r=self.monks(code=429,remaining=0);self.assertTrue(r["quota_exhausted"]);self.assertEqual(r["imported"],0)
        self.assertEqual(self.monks()["status"],"cooldown");self.assertEqual(self.calls,1)
        self.assertEqual(self.monks([],op="leagues")["status"],"captured")
        self.time+=timedelta(seconds=10);self.assertEqual(self.calls,2);self.assertEqual(self.monks()["status"],"captured")
    def test_monks_zero_remaining_valid_page_retained(self):
        r=self.monks(remaining=0);self.assertTrue(r["quota_exhausted"]);self.assertEqual(r["imported"],1);self.assertEqual(self.monks()["status"],"cooldown")
    def test_monks_missing_or_declined_token_never_contacts_provider(self):
        self.assertEqual(self.monks(key=None)["status"],"missing_key");self.assertEqual(self.monks(confirmed=False)["status"],"confirmation_required");self.assertEqual(self.calls,0)
    def test_monks_empty_and_untrusted_pagination(self):
        def wire(url,key):return http({"data":[],"pagination":{"next_page":"https://example.invalid/","has_more":True}})
        r=m.collect("leagues",{},"fixture-token",True,self.base,wire,lambda:NOW,empty)
        self.assertEqual(r["status"],"captured");self.assertTrue(r["has_more"]);self.assertEqual(r["imported"],0);self.assertNotIn("example.invalid",s.packed(r))
    def test_partial_dual_store_retry_uses_the_same_immutable_bytes(self):
        r=self.monks();seen={};fail=[True]
        def writer(e,h,meta,b):
            if e=="ms" and fail:
                fail.pop();raise OSError()
            seen[e]=(h,meta,b);return {"receipt_sha256":h}
        h=r["receipt"];one=append(h,"append/"+h,self.base,writer);self.assertIn("status",one["ms"])
        two=append(h,"append/"+h,self.base,writer);self.assertEqual(two["pg"],two["ms"]);self.assertEqual(seen["pg"],seen["ms"])
    def test_pinned_playground_sample_offline(self):
        path=Path(r"C:\Users\Administrator\Downloads\Text lipit(20261207-065154).txt")
        if not path.exists():self.skipTest("Owner-supplied offline sample unavailable")
        raw=path.read_bytes();self.assertEqual(s.digest(raw),"0dcf1c19cee0fc85ddc317ee19f9c8c4b62dc7a9217288479b1d64dc4d3de574")
        o=json.loads(raw);items,held=m.normalize(o,"range",{"start":"2000-01-01","end":"2099-12-31"})
        self.assertEqual((len(o["data"]),len(items),len(held)),(50,0,50));self.assertTrue(all(v["reason"].startswith("participants absent") for v in held))
        self.assertEqual(o["rate_limit"],{"remaining":179,"resets_in_seconds":3600,"requested_entity":"Fixture"})
        self.assertIn("Football Free Plan",m.plans(o))
