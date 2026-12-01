import unittest
from datetime import datetime, UTC, timedelta
from custom_components.solplanet_local.options import Settings
from custom_components.solplanet_local.polling import choose_interval

class OptionsTests(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(Settings.from_options({}), Settings(True,10,60,True,60))
    def test_partial_and_roundtrip(self):
        settings = Settings.from_options({'meter_enabled':False,'meter_interval':10,'night_interval':120})
        self.assertFalse(settings.meter_enabled)
        self.assertEqual(settings.fast_interval,10)
        self.assertEqual(Settings.from_options(settings.as_dict()),settings)
    def test_invalid(self):
        for options in ({'fast_interval':1},{'night_interval':180},{'meter_interval':0},{'adaptive':1},{'meter_enabled':'false'},{'fast_interval':10.0}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                Settings.from_options(options)
    def test_fixed_and_adaptive(self):
        rise=datetime(2026,1,10,7,tzinfo=UTC); sunset=rise+timedelta(hours=8); now=rise-timedelta(hours=2)
        self.assertEqual(choose_interval(now,rise,sunset,0,fast=15,night=90,adaptive=False),(15,'fixed_interval'))
        self.assertEqual(choose_interval(now,rise,sunset,0,fast=15,night=90),(90,'night_zero_power'))
        self.assertEqual(choose_interval(now,rise,sunset,2,fast=15,night=90),(15,'nonzero_power'))
        self.assertEqual(choose_interval(now,None,sunset,0,fast=15,night=90),(15,'unknown_solar_window'))
