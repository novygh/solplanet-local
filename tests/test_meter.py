import unittest
from custom_components.solplanet_local.api import Api
from custom_components.solplanet_local.meter import validate_meter, check_meter_transition, meter_enabled
from custom_components.solplanet_local.protocol import ProtocolError
from test_api import Session, Response
from test_protocol import SAMPLE

METER = {'flg':1,'tim':'20260101010435','pac':618,'itd':66,'otd':0,'iet':30163,'oet':405457,'mod':1}

class MeterTests(unittest.TestCase):
    def test_scaling(self):
        self.assertEqual(validate_meter(METER).values, {'grid_power':618,'grid_import_total':3016.3,'grid_export_total':40545.7,'grid_import_today':0.66,'grid_export_today':0.0})
        self.assertEqual(validate_meter(dict(METER,pac=-618)).values['grid_power'],-618)
    def test_bad_fields(self):
        for key,value in [('iet',None),('oet',-1),('pac',True),('flg',0),('tim','invalid'),('itd',1.5)]:
            with self.subTest(key=key), self.assertRaises(ProtocolError): validate_meter(dict(METER,**{key:value}))
    def test_discovery(self):
        self.assertTrue(meter_enabled({'enb':1})); self.assertFalse(meter_enabled({'enb':0}))
        for val in (None,True,'1',2):
            with self.assertRaises(ProtocolError): meter_enabled({'enb':val})
    def test_counter_guards(self):
        prior=validate_meter(METER)
        for changes in ({'iet':0},{'oet':0},{'itd':0},{'tim':'20260101010434'}):
            with self.subTest(changes=changes), self.assertRaises(ProtocolError): check_meter_transition(prior,validate_meter(dict(METER,**changes)))
        check_meter_transition(prior,validate_meter(dict(METER,tim='20260102000001',itd=0)))

class MeterApiTests(unittest.IsolatedAsyncioTestCase):
    async def test_meter_error_isolation_and_recovery(self):
        session=Session(Response(SAMPLE),Response({'enb':1}),Response(METER),Response({},503),Response(SAMPLE),Response(dict(METER,tim='20260101010535',iet=30164)))
        api=Api('192.168.0.2',session)
        first=await api.sample('TEST'); self.assertTrue(await api.probe_meter())
        meter=await api.sample_meter()
        with self.assertRaises(ProtocolError): await api.sample_meter()
        self.assertIs(api.previous,first); self.assertIs(api.meter_previous,meter)
        await api.sample('TEST'); self.assertEqual((await api.sample_meter()).raw['iet'],30164)
        self.assertEqual((api.requests,api.errors,api.meter_requests,api.meter_errors),(6,1,4,1))
        self.assertEqual(session.urls[1][0],'http://192.168.0.2:8484/getdev.cgi?device=3')
        self.assertEqual(session.urls[2][0],'http://192.168.0.2:8484/getdevdata.cgi?device=3')
    async def test_missing_or_disabled(self):
        for response,status,errors in [(Response({},404),'endpoint_not_found',0),(Response({'enb':0}),'disabled',0),(Response({},503),'probe_failed',1),(Response({}),'probe_failed',1)]:
            api=Api('192.168.0.2',Session(response))
            self.assertFalse(await api.probe_meter()); self.assertEqual(api.meter_status,status); self.assertEqual((api.meter_requests,api.meter_errors),(1,errors))
    async def test_stale_meter(self):
        api=Api('192.168.0.2',Session(Response(METER),Response(METER)))
        await api.sample_meter(); api.meter_last_advance-=181
        with self.assertRaises(ProtocolError): await api.sample_meter()
