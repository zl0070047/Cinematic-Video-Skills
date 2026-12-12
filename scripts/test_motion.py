"""Run from kit root with python3 -B scripts/test_motion.py."""
import unittest, runpy
from pathlib import Path
import cv2 as cv, numpy as np
lib=runpy.run_path(str(Path(__file__).resolve().with_name("motion_check.py")))
class LocalMotion(unittest.TestCase):
    def test_gap(self):
        plan=dict(width=120,height=100,fps=24,frames=12,group=6,shots=[dict(id="x",first=2,last=12,manual="watch",regions={})])
        with self.assertRaises(ValueError):lib["config"](plan)
        plan["shots"][0].update(first=1,regions=dict(bad=[0,0,121,30]))
        with self.assertRaises(ValueError):lib["config"](plan)
    def test_static_and_local(self):
        a=np.random.default_rng(97).integers(0,255,(300,420),dtype=np.uint8)
        a=cv.GaussianBlur(a,(5,5),.9)
        pts=cv.goodFeaturesToTrack(a,240,.01,10)
        rigid=np.roll(a,3,axis=1)
        bend=rigid.copy();bend[:,:210]=np.roll(a,7,axis=1)[:,:210]
        self.assertLess(lib["measure"](a,rigid,pts)[1],.25)
        self.assertGreater(lib["measure"](a,bend,pts)[1],1.)
        self.assertIsNone(lib["measure"](a,rigid,None)[1])
if __name__=="__main__":unittest.main()
