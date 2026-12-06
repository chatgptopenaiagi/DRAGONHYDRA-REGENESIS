from pathlib import Path
import csv,hashlib,io,json,math,sys,tempfile,unittest,uuid
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import db,lab
from storage import HERE,sha
from vault import LocalVault,wipe
from database_cycle import exchange
def obs(k):return json.loads((HERE/"observed"/k).read_bytes())
class Mathematics(unittest.TestCase):
    def test_fixture_hash(self):self.assertEqual(sha(HERE/"fixture.csv"),lab.FIXED)
    def test_definition_hash(self):self.assertEqual(sha(HERE/"definitions.json"),lab.PROTOCOL)
    def test_nan_rejected(self):self.assertIn("x",lab.compare({"x":math.nan},{"x":0}))
    def test_inf_rejected(self):self.assertIn("x",lab.compare({"x":math.inf},{"x":0}))
    def test_missing_abstains(self):self.assertEqual(lab.compare({},{"x":0}),{"x":None})
    def test_numeric_type(self):self.assertEqual(lab.compare({"x":True},{"x":1}),{"x":None})
    def test_wrong_variance_convention(self):
        r=db.safe_result("descriptive",[5,3,2,2.5,math.sqrt(2.5),math.sqrt(2)])
        self.assertEqual(r["status"],"numerical_mismatch")
    def test_fractional_count(self):self.assertEqual(db.safe_result("calibration",[8.01,.2,5/6])["status"],"numerical_mismatch")
    def test_wrong_labels_same_sum(self):
        rows=[(.1,0),(.2,0),(.3,0),(.4,1),(.6,1),(.7,1),(.8,0),(.9,1)]
        self.assertEqual(db.safe_fixture(rows)["status"],"numerical_mismatch")
    def test_fractional_label(self):
        rows=[(.1,.5),(.2,0),(.3,1),(.4,0),(.6,1),(.7,1),(.8,0),(.9,1)]
        self.assertEqual(db.safe_fixture(rows)["status"],"numerical_mismatch")
    def test_integer_tolerance(self):self.assertIn("mc_hits",lab.compare({"mc_hits":1504.0000001},{"mc_hits":1504}))
    def test_symbolic_exact(self):
        rows=obs("science.json")["engines"]
        for k in ("sympy","maxima"):self.assertEqual(rows[k]["values"]["symbolic"],["0","2","1/6"])
    def test_independent_repeatable_stream(self):
        from itertools import accumulate
        states=accumulate(range(4096),lambda s,_:s*16807%2147483647,initial=1729)
        next(states);self.assertEqual(sum(8*s<=3*2147483647 for s in states),1504)
    def test_three_engine_instability(self):
        for k in ("r","scipy","octave"):
            v=obs("science.json")["engines"][k]["translation_probe"]
            self.assertEqual(v["status"],"contradicted");self.assertEqual(v["centered"],2)
    def test_risk_ties(self):
        rows=list(csv.DictReader(io.StringIO(lab.risk_csv(HERE/"fixture.csv").decode())))
        self.assertEqual([float(r["coverage"]) for r in rows],[.25,.5,.75,1])
        self.assertAlmostEqual(float(rows[-1]["brier"]),.2)
    def test_future_shift_does_not_change_early_errors(self):
        original=lab.trend;baseline=lab.trend_reference()
        with patch.object(lab,"trend",lambda t:original(t)+(1000 if t>=19 else 0)):
            revised=lab.trend_reference()
        self.assertEqual(revised["early_mae"],baseline["early_mae"]);self.assertGreater(revised["late_mae"],900)
    def test_strict_exchange(self):
        rows=obs("database.json")["probes"];data,names=exchange(rows)
        self.assertEqual(names,["postgresql","sqlserver"]);self.assertEqual(hashlib.sha256(data).hexdigest(),lab.FIXED)
        rows["postgresql"]["result"]["fixture"]["rows"][0][1]=1
        with self.assertRaises(ValueError):exchange(rows)
    def test_offline_exchange(self):self.assertEqual(exchange({}),((HERE/"fixture.csv").read_bytes(),[]))
    def test_cannot_substitute_exchange(self):
        with tempfile.TemporaryDirectory(dir=HERE/".tmp") as wd:
            dest=Path(wd);(dest/"exchange.csv").write_bytes(b"p,y\n1,0\n")
            with self.assertRaises(ValueError):lab.fixture_source(dest)
class LocalBoundary(unittest.TestCase):
    def test_scope(self):
        with self.assertRaises(ValueError):db.check("elsewhere")
        with self.assertRaises(ValueError):db.check("sqlserver","select 1")
    def test_routine_default(self):
        with patch.object(db,"sql_connect",return_value={"status":"ok"}) as sql:
            db.check("sqlserver");sql.assert_called_once_with("calibration",None,True)
    def test_database_guards_observed(self):
        for k in ("postgresql","sqlserver"):
            self.assertEqual(obs("database.json")["probes"][k]["result"]["routine_guard"],"dedicated_read_role_required")
    def test_vault_targets(self):
        self.assertEqual(LocalVault().target("postgresql"),"PostgreSQL18")
        self.assertNotEqual(LocalVault().target("sqlserver"),"PostgreSQL18")
        with self.assertRaises(ValueError):LocalVault().target("anything")
    def test_fake_vault_roundtrip(self):
        unique=uuid.uuid4();vault=LocalVault(unique)
        try:
            for k in ("postgresql","sqlserver"):vault.save(k,"fixture-user","synthetic-"+k)
            vault.save("postgresql","fixture-user","synthetic-replaced")
            for k,expected in [("postgresql","synthetic-replaced"),("sqlserver","synthetic-sqlserver")]:
                name,data=LocalVault(unique).read(k);self.assertEqual(name,"fixture-user");self.assertEqual(data.decode("utf-16-le"),expected);wipe(data);self.assertFalse(any(data))
            vault.remove("postgresql");self.assertIsNone(vault.read("postgresql"));self.assertIsNotNone(vault.read("sqlserver"))
        finally:
            for k in ("postgresql","sqlserver"):vault.remove(k)
    def test_redacted_adapter_exception(self):
        with patch.object(db,"sql_connect",side_effect=Exception("synthetic-confidential-marker")):
            result=db.check("sqlserver")
        self.assertEqual(result,{"status":"adapter_unavailable"})
    def test_escaped_driver_fields(self):self.assertEqual(db.odbc_escape("a;}b"),"{a;}}b}")
    def test_vendor_discovery_only(self):
        v=obs("microsoft-mcp.json")
        self.assertEqual(v["tool_invocations"],0);self.assertFalse(v["registered_with_codex"])
        self.assertIn("generatedQueryText",v["tools"]["mssql_execute_query"]["schema"]["properties"])
    def test_mcp_no_arbitrary_query(self):
        from inspect import signature
        from db_mcp import sqlserver_calibration,postgresql_calibration
        for f in (sqlserver_calibration,postgresql_calibration):self.assertFalse(signature(f).parameters)
    def test_dacfx_assumption(self):self.assertTrue(obs("ssms.json")["dacfx"]["verified"])
    def test_registry_cards(self):
        from center import GROUPS
        reg=json.loads((HERE/"CAPABILITY-REGISTRY.json").read_bytes())["instruments"]
        ids=[k for v in GROUPS.values() for k in v]
        self.assertEqual(len(ids),len(set(ids)));self.assertEqual(set(ids),set(reg))
    def test_disabled_sql_features(self):
        r=obs("database.json")["probes"]["catalog"]["result"]
        self.assertEqual((r["external_scripts_enabled"],r["polybase_enabled"],r["builtin_admin_disabled"]),(0,0,1))
    def test_credential_window_uses_test_vault_only(self):
        import tkinter as tk
        from credentials import Credentials
        root=tk.Tk();root.withdraw();v=LocalVault(uuid.uuid4())
        try:
            form=Credentials(root,vault=v)
            self.assertTrue(form.password.cget("show"))
            form.user.delete(0,"end");form.user.insert(0,"synthetic-role")
            form.password.insert(0,"synthetic-ui-only");form.save()
            self.assertEqual(form.password.get(),"")
            form.system.set("sqlserver");form.change()
            self.assertEqual(form.password.get(),"");self.assertIsNone(v.read("sqlserver"))
        finally:v.remove("postgresql");v.remove("sqlserver");root.destroy()
    def test_fixed_simulation_held_out_tail(self):
        r=obs("gretl-timeseries.json");self.assertEqual(r["fit_window"],[1,160]);self.assertEqual(r["reserved_window"],[161,180])
        self.assertEqual((r["arima_n"],r["garch_n"]),(160,160))
    def test_native_microsoft_provider(self):
        r=obs("ssms.json");self.assertTrue(r["functional"]["smo"] and r["functional"]["msclient"]);self.assertEqual(r["display_version"],"22.12.1")
    def test_scoped_persistence_across_process(self):
        import subprocess
        key=uuid.uuid4();v=LocalVault(key)
        try:
            v.save("postgresql","fixture-user","synthetic-process")
            code="import sys;from uuid import UUID;sys.path.insert(0,sys.argv[1]);from vault import LocalVault,wipe;u,b=LocalVault(UUID(sys.argv[2])).read('postgresql');ok=(u=='fixture-user' and b.decode('utf-16-le')=='synthetic-process');wipe(b);sys.exit(0 if ok else 1)"
            child=subprocess.run([sys.executable,"-I","-B","-c",code,str(HERE),str(key)],capture_output=True,timeout=6)
            self.assertEqual(child.returncode,0);self.assertEqual(child.stdout,b"")
        finally:v.remove("postgresql")
    def test_original_seal(self):
        seal=json.loads((HERE.parent/"pfo/FIRST-SEAL.json").read_bytes())
        self.assertEqual(seal["model_records"],180);self.assertEqual(seal["forecast_bundles"],18)
        self.assertEqual(seal["sqlite_at_seal_sha256"],sha(HERE.parent/"pfo/live/observatory.sqlite3"))
