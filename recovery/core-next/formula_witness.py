"""Independent mathematical witness for two draw assumptions. All inputs are synthetic."""
import math
import unittest
def draw_witness():
    nu=.68
    empirical_draw=nu/(2+nu)
    # Equal baseline home/away frequencies and a neutral venue isolate rating-strength effects.
    def compare(ratio):
        fixed_draw=empirical_draw
        tie_mass=nu*math.sqrt(ratio)
        responsive_draw=tie_mass/(ratio+1+tie_mass)
        return {'decisive_strength_ratio':ratio,'fixed_frequency_draw':fixed_draw,'davidson_draw':responsive_draw}
    return {'inputs':'synthetic, neutral venue, symmetric baseline win masses','equal':compare(1),'ten_to_one':compare(10)}

class FormulaTests(unittest.TestCase):
    def test_equal_strength(self):
        r=draw_witness()['equal']
        self.assertAlmostEqual(r['fixed_frequency_draw'],r['davidson_draw'])
    def test_rating_gap(self):
        w=draw_witness()
        self.assertAlmostEqual(w['equal']['fixed_frequency_draw'],w['ten_to_one']['fixed_frequency_draw'])
        self.assertGreater(w['ten_to_one']['fixed_frequency_draw']-w['ten_to_one']['davidson_draw'],.08)
    def test_oracle(self):
        r=draw_witness()['ten_to_one']
        self.assertAlmostEqual(r['fixed_frequency_draw'],17/67)
        self.assertAlmostEqual(1/r['davidson_draw']-1,11/(.68*math.sqrt(10)))
if __name__=='__main__':unittest.main()
