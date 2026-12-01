import unittest
from types import SimpleNamespace
from datetime import timedelta
from custom_components.solplanet_local.api import Api
from custom_components.solplanet_local.diagnostics import async_get_config_entry_diagnostics
from test_api import Session, Response
from test_protocol import SAMPLE

class DiagnosticsTests(unittest.IsolatedAsyncioTestCase):
    async def test_counts_and_redaction(self):
        api=Api('192.0.2.1',Session(Response({'inv':[{'isn':'SECRET_SERIAL','model':'Example','msw':'  FW  ' }]}),Response(SAMPLE),Response({'enb':1}),Response({'tim':SAMPLE['tim'],'flg':1,'pac':618,'itd':66,'otd':0,'iet':30163,'oet':405457})))
        await api.identify(); await api.sample('SECRET_SERIAL'); await api.probe_meter(); await api.sample_meter()
        meter=SimpleNamespace(update_interval=timedelta(seconds=60),last_update_success=True)
        co=SimpleNamespace(api=api,serial='SECRET_SERIAL',meter=meter,update_interval=timedelta(seconds=60),last_update_success=True)
        report=await async_get_config_entry_diagnostics(None,SimpleNamespace(runtime_data=co))
        self.assertEqual(report['http_requests_since_setup'],4)
        self.assertEqual(report['inverter']['http_requests_since_setup'],2)
        self.assertEqual(report['meter']['http_requests_since_setup'],2)
        self.assertEqual(report['meter']['last_valid_values']['grid_import_total'],3016.3)
        self.assertEqual(report['firmware']['inverter_reported_fields']['msw'],'FW')
        self.assertIsNone(report['firmware']['dongle_version'])
        self.assertNotIn('SECRET_SERIAL',str(report));self.assertNotIn('192.0.2.1',str(report))
    async def test_missing_meter_and_404(self):
        api=Api('192.0.2.1',Session(Response({'inv':[{'isn':'S'}]}),Response(SAMPLE),Response({},404)))
        await api.identify(); await api.sample('S'); self.assertFalse(await api.probe_meter())
        co=SimpleNamespace(api=api,serial='S',meter=None,update_interval=timedelta(seconds=60),last_update_success=True)
        report=await async_get_config_entry_diagnostics(None,SimpleNamespace(runtime_data=co))
        self.assertEqual(report['meter']['discovery_status'],'endpoint_not_found')
        self.assertEqual(report['meter']['http_requests_since_setup'],1)
        self.assertEqual(report['errors_since_setup'],0)
        self.assertIsNone(report['meter']['last_valid_raw'])
