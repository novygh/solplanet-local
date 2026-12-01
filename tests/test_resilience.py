import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo
from unittest.mock import patch
from custom_components.solplanet_local.resilience import CounterGuard, device_instant, backoff_seconds
from custom_components.solplanet_local.protocol import validate, ProtocolError
from custom_components.solplanet_local.meter import validate_meter
from test_protocol import SAMPLE
from test_meter import METER
from test_api import Session, Response
from custom_components.solplanet_local.api import Api

async def io(fn,*args): return fn(*args)

class ClockTests(unittest.TestCase):
    def test_dst_fall(self):
        tz=ZoneInfo('Europe/Warsaw'); local=datetime(2026,10,25,2,30)
        for hour in (0,1):
            now=datetime(2026,10,25,hour,30,tzinfo=UTC)
            self.assertEqual(device_instant(local,now,tz),now)
    def test_nonexistent_spring(self):
        with self.assertRaises(ProtocolError):
            device_instant(datetime(2026,3,29,2,30),datetime(2026,3,29,1,30,tzinfo=UTC),ZoneInfo('Europe/Warsaw'))
    def test_stale_and_future(self):
        now=datetime(2026,1,1,1,0,tzinfo=UTC)
        for offset in (-181,31):
            with self.assertRaises(ProtocolError): device_instant((now+timedelta(seconds=offset)).replace(tzinfo=None),now,UTC)
    def test_backoff(self):
        self.assertEqual([backoff_seconds(10,i) for i in range(7)],[10,20,40,80,160,300,300])
        self.assertEqual(backoff_seconds(120,1000),300)

class GuardTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'pv'; self.now=datetime(2026,1,1,1,4,35,tzinfo=UTC)
    def guard(self,source='inverter',path=None):
        return CounterGuard(path or self.path,source,UTC,io,lambda:self.now)
    async def test_restart_and_recovery(self):
        g=self.guard(); await g.accept(validate(SAMPLE)); g=self.guard()
        with self.assertRaises(ProtocolError): await g.accept(validate(dict(SAMPLE,eto=0)))
        await g.accept(validate(dict(SAMPLE,eto=100315)))
        self.assertEqual(g.baseline['counters']['eto'],100315)
    async def test_write_only_when_changed(self):
        g=self.guard(); await g.accept(validate(SAMPLE)); await g.accept(validate(dict(SAMPLE,pac=100)))
        self.assertEqual(g.writes,1)
    async def test_day_reset(self):
        g=self.guard(); await g.accept(validate(dict(SAMPLE,etd=50)))
        with self.assertRaises(ProtocolError): await g.accept(validate(SAMPLE))
        self.now+=timedelta(days=1); await self.guard().accept(validate(dict(SAMPLE,tim='20260102010435')))
    async def test_corrupt_file(self):
        self.path.write_text('bad')
        with self.assertRaises(ProtocolError): await self.guard().accept(validate(SAMPLE))
        self.assertEqual(self.path.read_text(),'bad')
    async def test_write_failure_blocks_publish(self):
        g=self.guard();api=Api('192.168.0.2',Session(Response(SAMPLE),Response(SAMPLE)),inverter_guard=g)
        with patch.object(g,'_save',side_effect=OSError('disk')):
            with self.assertRaises(ProtocolError): await api.sample('TEST')
        self.assertIsNone(api.previous); self.assertIsNone(g.baseline)
        await api.sample('TEST'); self.assertEqual(g.writes,1)
    async def test_meter_separate(self):
        await self.guard().accept(validate(SAMPLE)); p=self.path.with_name('meter');g=self.guard('meter',p)
        await g.accept(validate_meter(METER));g=self.guard('meter',p)
        for key in ('iet','oet'):
            with self.assertRaises(ProtocolError): await g.accept(validate_meter(dict(METER,**{key:0})))
        await g.accept(validate_meter(METER))
    async def test_backward_utc(self):
        g=self.guard();await g.accept(validate(SAMPLE))
        with self.assertRaises(ProtocolError): await g.accept(validate(dict(SAMPLE,tim='20260101010334')))
    async def test_stale_first_sample(self):
        self.now+=timedelta(minutes=4)
        with self.assertRaises(ProtocolError): await self.guard().accept(validate(SAMPLE))
        self.assertFalse(self.path.exists())
