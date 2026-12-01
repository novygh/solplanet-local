import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from custom_components.solplanet_local.api import Api
from custom_components.solplanet_local.resilience import CounterGuard
from custom_components.solplanet_local.options import Settings
from custom_components.solplanet_local.generic_migration import assess_pairs
from custom_components.solplanet_local.migration_plan import plan
from test_api import Session, Response
from test_protocol import SAMPLE
from test_resilience import io, METER

class IsolatedCounterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.now=datetime(2026,1,1,1,4,35,tzinfo=UTC)
    def guard(self,source='inverter',rated=6000):
        g=CounterGuard(Path(self.tmp.name)/source,source,UTC,io,lambda:self.now,isolate=True)
        g.rated_w=rated; return g
    async def test_meter_only_bad_counter_unavailable_then_recovers(self):
        g=self.guard('meter',None)
        bad=dict(METER,iet=METER['iet']-1,oet=METER['oet']+1,pac=-500)
        api=Api('192.168.0.2',Session(Response(METER),Response(bad),Response(dict(bad,iet=METER['iet']))),meter_guard=g)
        await api.sample_meter(); sample=await api.sample_meter()
        self.assertEqual(sample.values['grid_power'],-500)
        self.assertIsNone(sample.values['grid_import_total'])
        self.assertEqual(sample.values['grid_export_total'],bad['oet']/10)
        self.assertEqual(sample.raw['iet'],bad['iet'])
        self.assertEqual(g.baseline['counters']['iet'],METER['iet'])
        self.assertEqual(api.errors,0)
        self.assertEqual(api.recent_counter_anomalies[-1]['counter'],'iet')
        self.assertEqual((await api.sample_meter()).values['grid_import_total'],METER['iet']/10)
    async def test_inverter_large_jump_and_daily_decrease(self):
        g=self.guard(); api=Api('192.168.0.2',Session(Response(dict(SAMPLE,etd=3)),Response(dict(SAMPLE,eto=999999,etd=1,pac=1234))),inverter_guard=g)
        api.info={'S':{'rate':6000}}; await api.sample('S'); s=await api.sample('S')
        self.assertEqual(s.values['falownik_moc'],1.234)
        self.assertIsNone(s.values['falownik_suma']); self.assertIsNone(s.values['falownik_dzisiaj'])
        self.assertEqual(s.counter_rejections,{'eto':'counter_jump','etd':'counter_decrease'})
        self.assertEqual(g.baseline['counters']['eto'],SAMPLE['eto'])
    async def test_meter_jump_limit_opt_in(self):
        g=self.guard('meter',10000)
        api=Api('192.168.0.2',Session(Response(METER),Response(dict(METER,iet=METER['iet']+1000))),meter_guard=g)
        await api.sample_meter(); s=await api.sample_meter()
        self.assertIsNone(s.values['grid_import_total']); self.assertEqual(s.counter_rejections,{'iet':'counter_jump'})
        self.assertEqual(s.values['grid_power'],METER['pac'])
    async def test_per_counter_time_survives_other_writes_and_restart(self):
        g=self.guard('meter',10000)
        from custom_components.solplanet_local.meter import validate_meter
        await g.accept(validate_meter(METER)); first=g.baseline['counter_times']['iet']
        self.now+=timedelta(minutes=5)
        t=self.now.strftime('%Y%m%d%H%M%S')
        await g.accept(validate_meter(dict(METER,tim=t,iet=METER['iet']-1,oet=METER['oet']+1)))
        self.assertEqual(g.baseline['counter_times']['iet'],first)
        g=self.guard('meter',10000); self.now+=timedelta(minutes=30)
        t=self.now.strftime('%Y%m%d%H%M%S')
        await g.accept(validate_meter(dict(METER,tim=t,iet=METER['iet']+60,oet=METER['oet']+1)))
        self.assertNotIn('iet',g.rejections)
        self.assertEqual(g.baseline['counters']['iet'],METER['iet']+60)
    async def test_midnight_daily_reset_independent_of_bad_lifetime(self):
        from custom_components.solplanet_local.meter import validate_meter
        g=self.guard('meter',None); await g.accept(validate_meter(METER))
        self.now+=timedelta(days=1); t=self.now.strftime('%Y%m%d%H%M%S')
        await g.accept(validate_meter(dict(METER,tim=t,iet=0,itd=0,otd=0)))
        self.assertEqual(g.rejections,{'iet':'counter_decrease'})
        self.assertEqual(g.baseline['counters']['itd'],0)
        self.assertEqual(g.baseline['counters']['iet'],METER['iet'])

class MigrationTests(unittest.TestCase):
    def test_recorder_result_integrated_but_apply_still_disabled(self):
        meta=[{'statistic_id':x} for x in ('sensor.falownik_suma','sensor.falownik_moc')]
        result=plan({}, {}, {},recorder={'metadata_ok':True,'metadata':meta,'issues':[]})
        self.assertNotIn('Recorder statistic metadata not verified',result['blockers'])
        self.assertFalse(result['apply_supported'])
        result=plan({}, {}, {},recorder={'metadata_ok':False,'metadata':meta,'issues':['bad']})
        self.assertIn('Recorder metadata or recent statistics audit failed',result['blockers'])
    def test_generic_map_and_conflicts(self):
        a,b='sensor.other_total','sensor.local_total'
        attrs={'unit_of_measurement':'kWh','device_class':'energy','state_class':'total_increasing'}
        reg={'entities':[{'entity_id':a,'platform':'other'},{'entity_id':b,'platform':'solplanet_local','config_entry_id':'E'}]}
        states={k:{'state':'100','attributes':attrs} for k in (a,b)}
        result=assess_pairs({a:b},reg,states,{'entry_id':'E'},[])
        self.assertTrue(result['mapping_ok']);self.assertFalse(result['apply_supported'])
        states[b]['state']='99'
        result=assess_pairs({a:b},reg,states,{'entry_id':'E'},[{'statistic_id':b}])
        self.assertFalse(result['mapping_ok']); self.assertEqual(len(result['rows'][0]['issues']),2)
    def test_max_power_validation(self):
        self.assertEqual(Settings.from_options({}).meter_max_power_w,0)
        self.assertEqual(Settings.from_options({'meter_max_power_w':25000}).meter_max_power_w,25000)
        for bad in (-1, True, 1000001, '20000'):
            with self.assertRaises(ValueError): Settings.from_options({'meter_max_power_w':bad})
