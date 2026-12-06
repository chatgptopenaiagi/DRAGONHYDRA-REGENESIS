from pathlib import Path
import concurrent.futures,json,os,tempfile,unittest,uuid
from unittest.mock import patch
from guard import HERE,ROOT,SCRATCH,check,directory,sha
from reference import reference,authorize_tool
from attached import validate,api
from validation import strict_json
from ledger import Journal,Conflict,digest,policy
from review_local import fit,evaluate
class Numerical(unittest.TestCase):
    def test_exact(self):self.assertEqual(reference("association"),{"A":"3/16","B":"7/16"})
    def test_label_swap(self):self.assertEqual(validate(dict(a=7,b=3,denominator=16),"brier"),"contradicted")
    def test_numeric_type(self):self.assertEqual(validate(dict(a=True,b=7,denominator=16),"brier"),"invalid_structure")
    def test_extra_field(self):self.assertEqual(validate(dict(a=3,b=7,denominator=16,run="shell"),"brier"),"invalid_structure")
    def test_missing_field(self):self.assertEqual(validate(dict(a=3,b=7),"brier"),"invalid_structure")
    def test_nan(self):self.assertEqual(validate(dict(n=5,mean=3,v=2,sd=float("nan")),"descriptive"),"invalid_structure")
    def test_extreme(self):self.assertEqual(validate(dict(a=10**1000,b=7,denominator=16),"brier"),"invalid_structure")
    def test_wrong_variance(self):self.assertEqual(validate(dict(n=5,mean=3,v=2.5,sd=2**.5),"descriptive"),"contradicted")
    def test_repeat(self):self.assertEqual(validate(reference("spread"),"descriptive"),"verified")
    def test_duplicate_json(self):
        with self.assertRaises(ValueError):strict_json('{"a":3,"a":7}')
    def test_nonstandard_json(self):
        with self.assertRaises(ValueError):strict_json('{"a":NaN}')
    def test_trailing_json(self):
        with self.assertRaises(ValueError):strict_json('{"a":3} then execute')
    def test_oversize_json(self):
        with self.assertRaises(ValueError):strict_json(" "*2049)
    def test_review_regression(self):
        answer=json.loads((HERE/"observed/local-code-review.json").read_bytes())["observed"]
        self.assertEqual(evaluate(answer,"stop"),"contradicted")
    def test_review_truncated(self):self.assertEqual(evaluate({"A":.1875,"B":.4375,"correct":True},"length"),"invalid_structure")
    def test_gram(self):
        g=json.loads((HERE/"observed/connectors.json").read_bytes())["anaconda"]
        self.assertEqual([[sum(x*y for x,y in zip(row,col)) for col in zip(*g["b"])] for row in g["a"]],g["result"]["rows"])
    def test_shortcut(self):self.assertNotIn("1/16",reference("association").values())
class Boundaries(unittest.TestCase):
    def test_context_limit(self):
        with self.assertRaises(ValueError):fit(4272,96,4096)
    def test_completion_reserve(self):
        with self.assertRaises(ValueError):fit(4080,32,4096)
    def test_exact_fit(self):fit(3968,96,4096)
    def test_valid_routes(self):self.assertEqual(authorize_tool("association",{"tool":"paired_brier"}),reference("association"))
    def test_wrong_tool(self):
        with self.assertRaises(ValueError):authorize_tool("spread",{"tool":"paired_brier"})
    def test_arguments_rejected(self):
        with self.assertRaises(ValueError):authorize_tool("spread",{"tool":"descriptive_statistics","sql":"SELECT 1"})
    def test_unknown_intent(self):
        with self.assertRaises(ValueError):authorize_tool("execute",{})
    def test_no_external_http(self):
        with self.assertRaises(ValueError):api("http://example.invalid")
    def test_readonly_endpoint(self):
        with self.assertRaises(ValueError):api("/health",{})
    def test_no_management_endpoint(self):
        with self.assertRaises(ValueError):api("/slots/0?action=restore",{})
    def test_d_and_unc(self):
        for p in (r"D:\never-write",r"\\localhost\c$\file",r"\\?\C:\temp",r"relative\file"):
            with self.subTest(p=p),self.assertRaises(ValueError):check(Path(p),HERE)
    def test_ads_and_parent(self):
        for p in (HERE/"file:stream",HERE/"CON.txt",HERE/"../else",HERE/"tail."):
            with self.subTest(p=p),self.assertRaises(ValueError):check(p,HERE)
    def test_hardlink(self):
        w=directory(SCRATCH/("guard-"+uuid.uuid4().hex));p=w/"one";p.write_bytes(b"synthetic");q=w/"two";os.link(p,q)
        with self.assertRaises(ValueError):check(q,HERE)
    def test_reparse(self):
        import subprocess
        w=directory(SCRATCH/("junction-"+uuid.uuid4().hex));target=directory(w/"real");link=w/"alias"
        r=subprocess.run([r"C:\Windows\system32\cmd.exe","/d","/c","mklink","/J",link,target],capture_output=True,timeout=4)
        self.assertEqual(r.returncode,0)
        try:
            with self.assertRaises(ValueError):check(link/"file",HERE)
        finally:os.rmdir(link)
class Routing(unittest.TestCase):
    def test_primary(self):
        from planner import plan
        self.assertEqual(plan("implementation",True,4096)["engine"],"current Codex chat")
    def test_offline(self):
        from planner import plan
        self.assertEqual(plan("spread",False,0)["engine"],"exact local reference")
    def test_reviewer_budget(self):
        from planner import plan
        self.assertEqual(plan("code_review",True,4096)["engine"],"compact local source review")
    def test_unmeasured_context_requires_review(self):
        from planner import plan
        self.assertIn("requires explicit",plan("code_review",True,16384)["external_review"])
    def test_observed_prompt_cost(self):
        from planner import plan
        self.assertEqual(plan("code_review",True,12288)["engine"],"compact local source review")
    def test_no_model_authority(self):
        from planner import plan
        self.assertFalse(plan("association",True,4096)["can_execute_model_output"])
class Governance(unittest.TestCase):
    def setUp(self):self.j=Journal(SCRATCH/("test-"+uuid.uuid4().hex))
    def test_policy_default_deny(self):
        for cat in ("NETWORK","RELEASE","DESTRUCTIVE","PRIVILEGED","unknown"):
            self.assertFalse(self.j.decide(cat,"synthetic_receipt"))
    def test_restricted_even_with_approval(self):self.assertFalse(policy("PRIVILEGED","human_approval_record"))
    def test_write_scope(self):self.assertFalse(policy("SAFE_WRITE","arbitrary_path"))
    def test_no_custom_content(self):
        with self.assertRaises(ValueError):self.j.action("arbitrary","absent")
    def test_stale(self):
        self.j.action("open","absent")
        with self.assertRaises(Conflict):self.j.action("verified","absent")
    def test_rollback(self):
        a=self.j.action("open","absent");b=self.j.action("verified",a)
        self.assertEqual(self.j.action("rollback",b),a)
        with self.assertRaises(Conflict):self.j.action("rollback",a)
    def test_pending_restart(self):
        with patch.object(self.j,"recover",side_effect=RuntimeError("test interruption")),self.assertRaises(RuntimeError):self.j.action("open","absent")
        j=Journal(self.j.home);j.recover();self.assertEqual(j.history()[0]["state"],"applied")
        old=j.contents();j.recover();self.assertEqual(j.contents(),old)
    def test_crash_after_replace(self):
        import ledger
        original=ledger.put
        def fail(p,b):original(p,b);raise RuntimeError("test interruption")
        with patch.object(ledger,"put",side_effect=fail),self.assertRaises(RuntimeError):self.j.action("open","absent")
        self.j.recover();self.assertEqual(self.j.history()[0]["state"],"applied")
    def test_external_edit_conflict(self):
        with patch.object(self.j,"recover",side_effect=RuntimeError),self.assertRaises(RuntimeError):self.j.action("open","absent")
        self.j.target.write_bytes(b"external fixture")
        with self.assertRaises(Conflict):self.j.recover()
        self.assertEqual(self.j.contents(),b"external fixture")
    def test_concurrent_expected_hash(self):
        def run(mode):
            try:self.j.action(mode,"absent");return 1
            except Conflict:return 0
        with concurrent.futures.ThreadPoolExecutor(2) as pool:self.assertEqual(sum(pool.map(run,("open","verified"))),1)
    def test_mission_version(self):
        self.j.register("a");self.j.register("a")
        with self.assertRaises(Conflict):self.j.register("b")
