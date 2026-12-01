"""Regression for the observed one-tick overnight lifetime correction."""
import json
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo
from test_protocol import SAMPLE
from test_api import Session, Response
from test_resilience import io
from custom_components.solplanet_local.api import Api
from custom_components.solplanet_local.protocol import validate, ProtocolError, apply_counter_holds
from custom_components.solplanet_local.resilience import CounterGuard

class CorrectionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/'inverter'
        self.path.write_text(json.dumps({'version':1,'source':'inverter','day':'2026-01-10', 'counters':{'eto':100438,'etd':124}, 'counter_at':'2026-01-10T14:17:35+00:00'}))
        self.now = datetime(2026,1,11,7,40,5,tzinfo=UTC)
        self.raw = dict(SAMPLE,tim='20260111084005',pac=204,eto=100437,etd=0,hto=11028)
    def guard(self):
        g=CounterGuard(self.path,'inverter',ZoneInfo('Europe/Warsaw'),io,lambda:self.now)
        g.rated_w=6000
        return g
    async def test_one_tick_incident_and_restart(self):
        g=self.guard()
        api=Api('192.168.0.2',Session(Response(self.raw)),inverter_guard=g)
        api.info={'TEST':{'rate':6000}}
        sample=await api.sample('TEST')
        self.assertEqual(sample.raw['eto'],100437)
        self.assertEqual(sample.values['falownik_suma'],10043.8)
        self.assertEqual(sample.values['falownik_moc'],.204)
        self.assertEqual(sample.values['falownik_dzisiaj'],0)
        self.assertEqual(sample.counter_holds,{'eto':100438})
        self.assertEqual(g.baseline['counters'],{'eto':100438,'etd':0})
        self.assertEqual(g.baseline['day'],'2026-01-11')
        self.assertEqual(api.errors,0)
        g=self.guard()
        self.assertEqual(await g.accept(validate(self.raw)),{'eto':100438})
        self.assertEqual(g.writes,0)
    async def test_recovery_without_double_count(self):
        g=self.guard(); await g.accept(validate(self.raw))
        self.now+=timedelta(minutes=60)
        raw=dict(self.raw,tim='20260111094005',eto=100438,etd=1)
        self.assertEqual(await g.accept(validate(raw)),{})
        self.assertEqual(g.baseline['counters']['eto'],100438)
        self.now+=timedelta(minutes=60)
        self.assertEqual(await g.accept(validate(dict(raw,tim='20260111104005',eto=100439,etd=2))),{})
        self.assertEqual(g.baseline['counters']['eto'],100439)
    async def test_tolerance_does_not_ratchet(self):
        g=self.guard(); await g.accept(validate(self.raw))
        with self.assertRaisesRegex(ProtocolError,'decreased: eto'):
            await g.accept(validate(dict(self.raw,eto=100436)))
        self.assertEqual(g.baseline['counters']['eto'],100438)
    async def test_larger_same_day_daily_decrease_still_rejected(self):
        g=self.guard(); await g.accept(validate(self.raw))
        await g.accept(validate(dict(self.raw,etd=2)))
        with self.assertRaisesRegex(ProtocolError,'decreased: etd'):
            await g.accept(validate(self.raw))
    def test_invalid_hold_rejected(self):
        for holds in ({'eto':100439},{'eto':100437},{'etd':2},{'eto':100438.0}):
            with self.assertRaises(ProtocolError):
                apply_counter_holds(validate(self.raw),holds)
