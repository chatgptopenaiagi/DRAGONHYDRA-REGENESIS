"""Exercise the actual XAMPP/SQL API with an ephemeral private session. No new scientific writes."""
from pathlib import Path
import sys,subprocess,secrets,http.client,json,unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from store import dbcall
class WebAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.token=secrets.token_hex(32);cls.server=subprocess.Popen([sys.executable,"-I","-B",str(HERE/"serve.py")],cwd=HERE,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,creationflags=subprocess.CREATE_NO_WINDOW)
        cls.server.stdin.write(cls.token+"\n");cls.server.stdin.flush()
        ready=cls.server.stdout.readline().strip()
        if ready!="READY":
            cls.server.stdin.close();cls.server.wait(timeout=10);raise RuntimeError(ready)
        status,cls.body=cls.request("view");assert status==200,(status,cls.body[:150]);cls.view=json.loads(cls.body)
        cls.f=next(f for f in cls.view["rows"] if f["names"]==["Hamburger SV","FC Schalke 04"])
    @classmethod
    def tearDownClass(cls):
        cls.server.stdin.close();cls.server.wait(timeout=12);cls.server.stdout.close()
    @classmethod
    def request(cls,api,h="",method="GET",data=None,auth=True,headers=None):
        c=http.client.HTTPConnection("127.0.0.1",80,timeout=12);hdr={"X-DHR-Session":cls.token} if auth else {};hdr.update(headers or {})
        try:
            c.request(method,"/dragonhydra-odds/?api="+api+("&receipt="+h if h else ""),body=data,headers=hdr);r=c.getresponse();return r.status,r.read()
        finally:c.close()
    def test_private(self):self.assertEqual(self.request("view",auth=False)[0],403)
    def test_origin(self):self.assertEqual(self.request("view",headers={"Origin":"https://example.invalid"})[0],403)
    def test_host(self):self.assertEqual(self.request("view",headers={"Host":"other.invalid"})[0],403)
    def test_method(self):self.assertEqual(self.request("view",method="POST")[0],405)
    def test_unknown(self):self.assertEqual(self.request("unregistered")[0],404)
    def test_publication_sha(self):
        p=json.loads((STATE/"active-publication.json").read_bytes());self.assertEqual(digest(self.body),p["publication"]);self.assertEqual(p["head"],self.view["ledger"]["head"])
    def test_health(self):
        code,b=self.request("health");self.assertEqual(code,200);self.assertEqual(json.loads(b)["cache"],"Direct SQL")
    def test_real_verified_audit(self):
        code,b=self.request("audit",self.f["receipt"]);self.assertEqual(code,200,b[:160]);d=json.loads(b)["audit"];self.assertEqual(d["receipt"],self.f["receipt"]);self.assertEqual(sum(x["status"]=="pass" for r in d["models"].values() for x in r.values()),9)
    def test_absent_is_not_healthy(self):
        h=next(x["receipt"] for x in self.view["rows"] if x["receipt"]!=self.f["receipt"]);code,b=self.request("audit",h);self.assertEqual(code,200,b[:160]);data=json.loads(b);self.assertEqual({k:data[k] for k in ("audit","id")},dbcall("ms","latest_audit",receipt=h));self.assertAlmostEqual(data["moments"]["static_poisson"]["visible"]+data["moments"]["static_poisson"]["outside"],1)
    def test_csv_api(self):
        code,b=self.request("csv",self.f["receipt"]);self.assertEqual(code,200,b[:160]);self.assertEqual(b.decode(),self.f["comparison_csv"])
    def test_import_preview(self):
        code,b=self.request("import",self.f["receipt"],"POST",self.f["comparison_csv"].encode());self.assertEqual(code,200,b[:160]);self.assertEqual(json.loads(b)["rows"],10)
    def test_modified_csv(self):
        code,_=self.request("import",self.f["receipt"],"POST",(self.f["comparison_csv"]+"x").encode());self.assertEqual(code,422)
    def test_history_requires_private_window(self):self.assertEqual(self.request("history",auth=False)[0],403)
    def test_historical_catalogue(self):
        status,b=self.request("history&key=menu");self.assertEqual(status,200)
        m=json.loads(b);self.assertEqual(sum(row[4] for row in m["cohorts"]),m["inventory"]["unique_matches"])
        self.assertGreater(m["inventory"]["source_observations"],1000)
    def test_invalid_historical_key(self):self.assertEqual(self.request("history&key=../../dataset")[0],400)
    def test_edition_change_rejected(self):self.assertEqual(self.request("history&key=menu&edition=old")[0],409)
    def test_historical_price_math(self):
        code,b=self.request("history&key=menu");self.assertEqual(code,200);cohort=next(r for r in json.loads(b)["cohorts"] if r[:3]==["England","E0","2024/2025"])
        _,b=self.request("history&key=page-"+cohort[3]+"-0");row=json.loads(b)[0]
        code,b=self.request("history&key=odds-"+row[7]+"-"+str(row[8]));self.assertEqual(code,200);data=json.loads(b)
        self.assertEqual(data["record"],row[8])
        markets=[v for v in data["markets"] if v["normalized"]];self.assertTrue(markets)
        for v in markets:
            inv={k:1/float(v["decimal"][k]) for k in "HDA"}
            self.assertAlmostEqual(v["overround"],sum(inv.values())-1)
            for k in "HDA":self.assertAlmostEqual(v["normalized"][k],inv[k]/sum(inv.values()))
    def test_unknown_fixture(self):self.assertEqual(self.request("csv","0"*64)[0],404)
    def test_both_normalized_stores(self):
        a,b=[dbcall(e,"inspect")["counts"] for e in ("pg","ms")];self.assertEqual(a,b)
        self.assertGreaterEqual(a["sealed_forecasts"],180);self.assertGreater(a["scoreline_grids"],18*3*36);self.assertEqual(a["odds_snapshots"],0)
if __name__=="__main__":unittest.main(verbosity=2)
