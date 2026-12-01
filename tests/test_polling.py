import unittest
from datetime import datetime, timedelta, UTC
from custom_components.solplanet_local.polling import choose_interval

class PollingTests(unittest.TestCase):
    def setUp(self):
        self.rise = datetime(2026, 11, 29, 7, tzinfo=UTC)
        self.set = self.rise.replace(hour=15)
    def choose(self, now, power=0):
        return choose_interval(now, self.rise, self.set, power)[0]
    def test_night(self):
        self.assertEqual(self.choose(self.rise-timedelta(hours=2)),60)
        self.assertEqual(self.choose(self.set+timedelta(hours=2)),60)
    def test_day_zero(self):
        self.assertEqual(self.choose(self.rise+timedelta(hours=2)),10)
    def test_buffers(self):
        self.assertEqual(self.choose(self.rise-timedelta(minutes=30)),10)
        self.assertEqual(self.choose(self.set+timedelta(minutes=30)),10)
        self.assertEqual(self.choose(self.rise-timedelta(minutes=31)),60)
    def test_unexpected_nonzero_night(self):
        self.assertEqual(self.choose(self.rise-timedelta(hours=2),50),10)
        self.assertEqual(self.choose(self.rise-timedelta(hours=2),-1),10)
    def test_unknown_sun(self):
        self.assertEqual(choose_interval(self.rise,None,self.set,0)[0],10)
        self.assertEqual(choose_interval(self.rise,self.set,self.rise,0)[0],10)
        self.assertEqual(choose_interval(self.rise,self.rise.replace(tzinfo=None),self.set,0)[0],10)
    def test_unknown_power(self):
        self.assertEqual(self.choose(self.rise-timedelta(hours=2),None),10)
