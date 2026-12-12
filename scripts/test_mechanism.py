import unittest,json
from pathlib import Path
from mechanism_core import solve
base=json.loads((Path(__file__).resolve().parents[1]/'mechanism-demo/cycle.json').read_text())
class Cycle(unittest.TestCase):
    def test_roundtrip(self):
        rows=solve(base);self.assertEqual(len(rows),92)
        self.assertAlmostEqual(rows[39]['travel_mm'],26)
        self.assertEqual(rows[-1]['travel_mm'],0)
        self.assertTrue(all(p['travel_mm']==26 for p in rows[40:52]))
    def test_block(self):
        for change in [dict(shaft_limits_deg=[0,270]),dict(slide_limits_mm=[0,24]),dict(rod_mm=10),dict(reset_frames=1),dict(teeth=[0,36]),dict(stages=[dict(name='reset',frames=2,to_deg=0)])]:
            with self.subTest(**change),self.assertRaises(ValueError):solve(dict(base,**change))
    def test_ratio(self):
        rows=solve(dict(base,teeth=[18,40],rod_mm=70))
        self.assertAlmostEqual(rows[39]['output_deg'],18)
        self.assertAlmostEqual(rows[-1]['slider_x'],57)
if __name__=='__main__':unittest.main()
