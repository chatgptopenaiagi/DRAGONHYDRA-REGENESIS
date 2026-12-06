import json,math,unittest
from guard import HERE
from gaussian import moments,box_muller,simulation_bounds
from gaussian_bridge import accepted,NAME
from trace_review import check_trace
class Gaussian(unittest.TestCase):
    def test_scaling(self):self.assertEqual(moments(2),(4,32))
    def test_degenerate(self):self.assertEqual(moments(0),(0,0))
    def test_negative_scale(self):
        with self.assertRaises(ValueError):moments(-1)
    def test_nonfinite(self):
        with self.assertRaises(ValueError):moments(float("nan"))
    def test_std_not_variance(self):self.assertNotEqual(math.sqrt(moments(2)[1]),moments(2)[1])
    def test_first_order_omits_curvature(self):
        import sympy as sp
        x=sp.symbols("x");f=x*x
        first=f.subs(x,0)+sp.diff(f,x).subs(x,0)*x
        self.assertEqual(first,0);self.assertNotEqual(first,moments(2)[0])
        self.assertEqual(first+sp.diff(f,x,2)*x*x/2,f)
    def test_square_of_mean_is_wrong(self):self.assertNotEqual(0**2,moments(1)[0])
    def test_one_sql_draw_repeated(self):
        import statistics
        z=box_muller(.17,.26)
        self.assertEqual(statistics.pvariance([z*z]*6),0)
        self.assertNotEqual(statistics.pvariance([z*z]*6),moments(1)[1])
    def test_uniform_not_gaussian(self):
        from fractions import Fraction
        self.assertNotEqual(Fraction(1,5)-Fraction(1,3)**2,moments(1)[1])
    def test_box_muller_distinct_inputs(self):
        self.assertNotEqual(box_muller(.17,.26),box_muller(.17,.17))
        self.assertAlmostEqual(box_muller(math.exp(-.5),0),1)
    def test_zero_uniform_rejected(self):
        with self.assertRaises(ValueError):box_muller(0,.5)
    def test_mc_is_not_exact_arithmetic(self):
        b=simulation_bounds(65536,1)
        self.assertLess(b["mean_lower"],1.005);self.assertLess(1.005,b["mean_upper"])
        self.assertGreater(abs(1.005-1),1e-10)
    def test_mc_variance_se(self):
        b=simulation_bounds(65536,1)
        self.assertAlmostEqual(b["variance_se"]**2,(60-(65533/65535)*4)/65536)
    def test_mc_scale_equivariance(self):
        a,b=[simulation_bounds(65536,s) for s in (1,2)]
        self.assertAlmostEqual(b["mean_upper"],4*a["mean_upper"]);self.assertAlmostEqual(b["variance_se"],16*a["variance_se"])
    def test_trace_contradiction(self):
        r=json.loads((HERE/"observed/trace-review.json").read_bytes());self.assertEqual(check_trace(r["observed"])["mismatched_fixtures"],{"A":[1,2,4],"B":[1,2,3,4]})
    def test_trace_order_even_when_totals_match(self):
        self.assertEqual(check_trace({"A":[9,1,1,1],"B":[9,9,9,1]})["status"],"contradicted")
class ToolPolicy(unittest.TestCase):
    def setUp(self):
        self.call={"id":"call_1","type":"function","function":{"name":NAME,"arguments":'{"experiment":"DHR-GSQ-001"}'}}
    def test_registered(self):self.assertEqual(accepted([self.call],"tool_calls"),"call_1")
    def test_extra_calls(self):
        with self.assertRaises(ValueError):accepted([self.call,self.call],"tool_calls")
    def test_missing_tool(self):
        with self.assertRaises(ValueError):accepted([],"tool_calls")
    def test_null_id(self):
        self.call["id"]=None
        with self.assertRaises(ValueError):accepted([self.call],"tool_calls")
    def test_shell_denied(self):
        self.call["function"]["name"]="exec_shell_command"
        with self.assertRaises(ValueError):accepted([self.call],"tool_calls")
    def test_sql_argument_denied(self):
        self.call["function"]["arguments"]='{"experiment":"DHR-GSQ-001","sql":"SELECT 1"}'
        with self.assertRaises(ValueError):accepted([self.call],"tool_calls")
    def test_incomplete_tool_request(self):
        with self.assertRaises(ValueError):accepted([self.call],"length")
    def test_seed_override_denied(self):
        self.call["function"]["arguments"]='{"experiment":"DHR-GSQ-001","seed":1}'
        with self.assertRaises(ValueError):accepted([self.call],"tool_calls")
