import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from test_protocol import SAMPLE
from test_api import Session, Response
from test_resilience import io
from custom_components.solplanet_local.protocol import validate, available_fields, ProtocolError
from custom_components.solplanet_local.api import Api
from custom_components.solplanet_local.resilience import CounterGuard
from tools.cleanup_preview import inventory
from custom_components.solplanet_local.migration_plan import plan

class CapabilityTests(unittest.TestCase):
    def test_single_phase(self):
        data = validate(dict(SAMPLE, vac=[2300], iac=[10], vpv=[100], ipv=[100]))
        self.assertIn('falownik_acf1_v',data.values)
        self.assertNotIn('falownik_acf2_v',data.values)
        self.assertEqual(len(data.values),11)
    def test_mppt(self):
        raw = dict(SAMPLE, vpv=[123, 456, 789], ipv=[100, 200, 300])
        data = validate(raw)
        self.assertEqual(data.values['falownik_pv3_a'],3)
        self.assertEqual(available_fields(data.raw)['falownik_pv2_v'].index,1)
    def test_bad_shape(self):
        for d in (dict(vac=[1,2],iac=[1,2]),dict(vpv=[1,2],ipv=[1]),dict(vac=[1],iac=[1,2,3])):
            with self.assertRaises(ProtocolError): validate(dict(SAMPLE,**d))

class SourceTests(unittest.IsolatedAsyncioTestCase):
    async def test_shape_change_rejected(self):
        api=Api('192.168.0.2',Session(Response(SAMPLE), Response(dict(SAMPLE,vac=[1],iac=[1]))))
        await api.sample('TEST')
        with self.assertRaises(ProtocolError): await api.sample('TEST')
        self.assertEqual(len(api.previous.raw['vac']),3)
    async def test_jump_and_restart(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'pv'; now=datetime(2026,1,1,1,4,35,tzinfo=UTC)
            def guard():
                g=CounterGuard(path,'inverter',UTC,io,lambda:now); g.rated_w=6000; return g
            g=guard(); await g.accept(validate(SAMPLE)); g=guard()
            with self.assertRaisesRegex(ProtocolError,'Implausible'):
                await g.accept(validate(dict(SAMPLE,eto=999999)))
            await g.accept(validate(dict(SAMPLE,eto=100315)))
            self.assertEqual(g.baseline['counters']['eto'],100315)
    async def test_v1_upgrade(self):
        import json
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'pv'; path.write_text(json.dumps({'version':1,'source':'inverter','day':'2026-01-01','counters':{'eto':100314,'etd':0}}))
            g=CounterGuard(path,'inverter',UTC,io,lambda:datetime(2026,1,1,1,4,35,tzinfo=UTC)); g.rated_w=6000
            await g.accept(validate(SAMPLE));self.assertIn('counter_at',g.baseline)
            self.assertEqual(g.writes,1)
    async def test_long_gap_legitimate(self):
        with TemporaryDirectory() as tmp:
            now=datetime(2026,1,1,1,4,35,tzinfo=UTC); path=Path(tmp)/'pv'
            g=CounterGuard(path,'inverter',UTC,io,lambda:now);g.rated_w=6000
            await g.accept(validate(SAMPLE)); now+=timedelta(hours=4)
            await g.accept(validate(dict(SAMPLE,tim='20260101050335',eto=100554,etd=240)))
            self.assertEqual(g.baseline['counters']['eto'],100554)

class ToolTests(unittest.TestCase):
    def test_cleanup_narrow(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp); (root/'solplanet-dev').mkdir(); (root/'solplanet-dev/solplanet-local-0.8.0-dev').mkdir()
            (root/'solplanet-local-0.9.0-dev.zip').touch(); (root/'solplanet-other.zip').touch(); (root/'configuration.yaml').touch()
            (root/'solplanet-local-0.7.0-dev.zip').symlink_to(root/'configuration.yaml')
            self.assertEqual(len(inventory(root)),2)
    def test_migration_fail_closed(self):
        result=plan({}, {}, {}, {'sensor.solplanet_local_falownik_suma'})
        self.assertFalse(result['apply_supported']); self.assertFalse(result['mapping']['mapping_ok'])
        self.assertIn('DEV statistic exists: sensor.solplanet_local_falownik_suma',result['blockers'])
