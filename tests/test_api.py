import unittest
import json
from custom_components.solplanet_local.api import Api
from custom_components.solplanet_local.protocol import ProtocolError
from test_protocol import SAMPLE

class Response:
    def __init__(self,payload,status=200):
        self.status=status
        self.content=self
        self.body=json.dumps(payload).encode()
    async def iter_chunked(self,n):
        yield self.body
    async def __aenter__(self): return self
    async def __aexit__(self,*args): pass

class Session:
    def __init__(self,*responses): self.responses=list(responses); self.urls=[]
    def get(self,url,**kwargs):
        self.urls.append((url,kwargs))
        return self.responses.pop(0)

class ApiTests(unittest.IsolatedAsyncioTestCase):
    async def test_success_and_failure(self):
        session=Session(Response({'inv':[{'isn':'TEST'}]}),Response(SAMPLE),Response({},503),Response(dict(SAMPLE,eto=0)),Response(dict(SAMPLE,eto=100315,tim='20260101010435')))
        api=Api('192.168.0.2',session)
        self.assertIn('TEST',await api.identify())
        first=await api.sample('TEST')
        for _ in range(2):
            with self.assertRaises(ProtocolError): await api.sample('TEST')
            self.assertIs(api.previous,first)
        self.assertEqual((api.requests,api.errors),(4,2))
        self.assertEqual((await api.sample('TEST')).raw['eto'],100315)
        self.assertEqual((api.requests,api.errors),(5,2))
        self.assertTrue(all(not kw['allow_redirects'] for _,kw in session.urls))
