import io
import json
import struct
import unittest
from unittest.mock import Mock
import aiohttp
from custom_components.solplanet_local.api import Api
from custom_components.solplanet_local.protocol import ProtocolError
from custom_components.solplanet_local.recorder_audit import assess_recorder, EXPECTED
from tools.recorder_live import WebSocket
from test_api import Response, Session
from test_protocol import SAMPLE


class RecorderAuditTests(unittest.TestCase):
    def fixture(self):
        meta = [{'statistic_id': eid, 'statistics_unit_of_measurement': fields[0],
                 'unit_class': fields[1], 'has_sum': fields[2], 'has_mean': fields[3],
                 'source': 'recorder'} for eid, fields in EXPECTED.items()]
        return meta, {eid: [{'start': 0}] for eid in EXPECTED}

    def test_reference_pass_never_apply(self):
        m, s = self.fixture()
        result = assess_recorder(m, s, [])
        self.assertTrue(result['metadata_ok'])
        self.assertFalse(result['apply_supported'])

    def test_missing_power_or_wrong_unit(self):
        m, s = self.fixture()
        for bad in (m[:1], [dict(m[0], statistics_unit_of_measurement='Wh'), m[1]]):
            self.assertFalse(assess_recorder(bad, s, [])['metadata_ok'])

    def test_dev_stat_blocks(self):
        m, s = self.fixture()
        m.append(dict(m[0], statistic_id='sensor.dev'))
        self.assertFalse(assess_recorder(m, s, ['sensor.dev'])['metadata_ok'])

    def test_no_samples_blocks(self):
        m, s = self.fixture()
        self.assertFalse(assess_recorder(m, {}, [])['metadata_ok'])


class ErrorHistoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_recovery_retains_error(self):
        api = Api('192.168.0.2', Session(Response({},503), Response(SAMPLE)))
        with self.assertRaises(ProtocolError):
            await api.sample('S')
        await api.sample('S')
        self.assertEqual(api.recent_errors[-1]['reason'], 'http_503')
        self.assertEqual(api.recent_errors[-1]['endpoint'], 'inverter_data')
        self.assertEqual(api.errors, 1)

    async def test_meter_error_counts_and_expected_404(self):
        api = Api('192.168.0.2', Session(Response({},404), Response({},503)))
        self.assertFalse(await api.probe_meter())
        self.assertEqual(len(api.recent_errors), 0)
        with self.assertRaises(ProtocolError):
            await api.sample_meter()
        self.assertEqual((api.errors, api.meter_errors), (1,1))
        self.assertEqual(api.recent_errors[-1]['endpoint'], 'meter_data')

    def test_bounded_redacted_and_counter(self):
        api = Api('192.168.0.2', None)
        for _ in range(21):
            api._record_error('inverter_data', aiohttp.ClientConnectionError('secret URL'))
        api._record_error('inverter_data', ProtocolError('Protected counter decreased: eto'))
        self.assertEqual(len(api.recent_errors), 20)
        self.assertNotIn('secret', str(api.recent_errors))
        self.assertEqual(api.recent_errors[-1]['counter'], 'eto')
        self.assertEqual(api.errors, 22)

    def test_timeout(self):
        api = Api('192.168.0.2', None)
        api._record_error('inverter_data', TimeoutError())
        self.assertEqual(api.recent_errors[-1]['reason'], 'timeout')


class SocketTests(unittest.TestCase):
    def ws(self, raw):
        sock = Mock()
        sock.makefile.return_value = io.BytesIO(raw)
        return WebSocket(sock)

    def test_fragment_and_ping(self):
        ws = self.ws(b'\x01\x05{"a":' + b'\x89\x01x' + b'\x80\x02' + b'1}')
        self.assertEqual(ws.recv(), {'a':1})
        self.assertEqual(ws.sock.sendall.call_count, 1)

    def test_result_mismatch(self):
        payload = json.dumps({'id': 2, 'type':'result','success':True,'result':[]}).encode()
        ws = self.ws(bytes([129,len(payload)]) + payload)
        with self.assertRaisesRegex(RuntimeError, 'command failed'):
            ws.request(1, type='recorder/get_statistics_metadata')

    def test_truncated_and_large_frames(self):
        for raw in (b'\x81\x05x', b'\x81\x7f'+struct.pack('!Q',9*1024*1024)):
            with self.assertRaises(RuntimeError):
                self.ws(raw).recv()
