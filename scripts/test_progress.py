import unittest
from progress import point_at

class Progress(unittest.TestCase):
    def test_timing(self):
        self.assertEqual(point_at([(0,0),(1,0),(1,3)],.5),(1,1))
    def test_bounds(self):
        self.assertEqual(point_at([(1,0),(3,0)],-1),(1,0))
        self.assertEqual(point_at([(1,0),(3,0)],2),(3,0))
    def test_duplicate(self):
        self.assertEqual(point_at([(2,1)]*2,.4),(2,1))
    def test_invalid(self):
        self.assertRaises(ValueError,point_at,[],0)
        self.assertRaises(ValueError,point_at,[(1,2)],float('nan'))
