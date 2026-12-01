"""Synthetic dual evening correction and safety boundaries."""
import json
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo
from custom_components.solplanet_local.api import Api
from custom_components.solplanet_local.protocol import validate, apply_counter_holds, ProtocolError
from custom_components.solplanet_local.resilience import CounterGuard
from test_protocol import SAMPLE
from test_api import Session, Response
from test_resilience import io

class EveningCorrectionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'inverter'
        self.seed={'version':1,'source':'inverter','day':'2026-01-11',
                   'counters':{'eto':100531,'etd':94},'counter_at':'2026-01-11T14:20:35+00:00',
                   'counter_times':{'eto':'2026-01-11T14:20:35+00:00','etd':'2026-01-11T14:20:35+00:00'}}
        self.path.write_text(json.dumps(self.seed))
        self.now=datetime(2026,1,11,18,55,35,tzinfo=UTC)
        self.raw=dict(SAMPLE,tim='20260111195535',eto=100530,etd=93,pac=0,hto=11039,vpv=[0,0],ipv=[0,0])
    def guard(self):
        g=CounterGuard(self.path,'inverter',ZoneInfo('Europe/Warsaw'),io,lambda:self.now,isolate=True)
        g.rated_w=6000
        return g
    async def test_dual_hold_and_restart(self):
        before=self.path.read_bytes()
        for _ in range(2):
            g=self.guard(); api=Api('192.0.2.1',Session(Response(self.raw)),inverter_guard=g)
            api.info={'LAB':{'rate':6000}}
            result=await api.sample('LAB')
            self.assertEqual(result.counter_holds,{'eto':100531,'etd':94})
            self.assertEqual(result.counter_rejections,{})
            self.assertEqual(result.values['falownik_dzisiaj'],9.4)
            self.assertEqual(result.values['falownik_suma'],10053.1)
            self.assertEqual(result.values['falownik_moc'],0)
            self.assertEqual(result.raw['etd'],93)
            self.assertEqual(result.raw['eto'],100530)
            self.assertEqual(g.writes,0)
            self.assertEqual(self.path.read_bytes(),before)
    async def test_midnight_resets_daily_only(self):
        g=self.guard(); await g.accept(validate(self.raw))
        self.now=datetime(2026,1,11,23,1,5,tzinfo=UTC)
        raw=dict(self.raw,tim='20260112000105',etd=0)
        s=validate(raw); self.assertEqual(await g.accept(s),{'eto':100531})
        self.assertEqual(g.rejections,{})
        self.assertEqual(g.baseline['counters'],{'eto':100531,'etd':0})
        self.assertEqual(apply_counter_holds(s,{'eto':100531}).values['falownik_dzisiaj'],0)
    async def test_no_cumulative_tolerance(self):
        g=self.guard(); await g.accept(validate(self.raw))
        await g.accept(validate(dict(self.raw,eto=100529,etd=92)))
        self.assertEqual(g.rejections,{'eto':'counter_decrease','etd':'counter_decrease'})
        self.assertEqual(g.baseline['counters'],self.seed['counters'])
    async def test_daily_hold_clears_on_catchup(self):
        g=self.guard(); await g.accept(validate(self.raw))
        self.assertEqual(await g.accept(validate(dict(self.raw,etd=94))),{'eto':100531})
        self.assertEqual(await g.accept(validate(dict(self.raw,etd=94,eto=100531))),{})
        self.now+=timedelta(minutes=1)
        self.assertEqual(await g.accept(validate(dict(self.raw,tim='20260111195635',etd=95,eto=100532))),{})
        self.assertEqual(g.baseline['counters'],{'eto':100532,'etd':95})
    async def test_mixed_hold_and_rejection(self):
        g=self.guard(); api=Api('192.0.2.1',Session(Response(dict(self.raw,etd=92,pac=100))),inverter_guard=g)
        api.info={'LAB':{'rate':6000}}
        result=await api.sample('LAB')
        self.assertEqual(result.counter_holds,{'eto':100531})
        self.assertEqual(result.counter_rejections,{'etd':'counter_decrease'})
        self.assertEqual(result.values['falownik_suma'],10053.1)
        self.assertIsNone(result.values['falownik_dzisiaj'])
        self.assertEqual(result.values['falownik_moc'],0.1)
    def test_bad_dual_hold_refused(self):
        for holds in ({'eto':100531,'etd':95},{'etd':94.0},{'iet':1},{'etd':93}):
            with self.assertRaises(ProtocolError):
                apply_counter_holds(validate(self.raw),holds)
