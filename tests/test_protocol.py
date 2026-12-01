import unittest
from copy import deepcopy
from custom_components.solplanet_local.protocol import *

# Synthetic fixture; no real installation identifiers or lifetime totals.
SAMPLE={'flg':1,'tim':'20260101010335','pac':0,'etd':0,'hto':10997,'eto':100314,'vac':[2300,2290,2310],'tmp':280,'iac':[6,6,6],'vpv':[140,0],'ipv':[0,0],'fac':5000,'err':0}
class ProtocolTests(unittest.TestCase):
    def test_all_15(self):
        self.assertEqual(validate(SAMPLE).values, {'falownik':1,'falownik_moc':0.0,'falownik_suma':10031.4,'falownik_dzisiaj':0.0,'falownik_temperatura':28.0,'falownik_acf1_v':230.0,'falownik_acf2_v':229.0,'falownik_acf3_v':231.0,'falownik_acf1_a':0.6,'falownik_acf2_a':0.6,'falownik_acf3_a':0.6,'falownik_pv1_v':14.0,'falownik_pv1_a':0.0,'falownik_czas_pracy':1099.7,'falownik_awaria':0,'falownik_pv2_v':0.0,'falownik_pv2_a':0.0})
    def test_missing(self):
        for key in SAMPLE:
            with self.subTest(key=key),self.assertRaises(ProtocolError):
                validate({k:v for k,v in SAMPLE.items() if k!=key})
    def test_bad_values(self):
        for key,val in [('eto',None),('eto',False),('eto',-1),('etd',100315),('vac',[1,2]),('ipv',[]),('pac','0'),('tmp',float('nan')),('tim','20260230010000')]:
            with self.subTest(key=key,val=val),self.assertRaises(ProtocolError):
                validate(dict(SAMPLE,**{key:val}))
    def test_daytime(self):
        self.assertEqual(validate(dict(SAMPLE,pac=2801,ipv=[345,0])).values['falownik_moc'],2.801)
        self.assertEqual(validate(dict(SAMPLE,ipv=[345,0])).values['falownik_pv1_a'],3.45)
    def test_lifetime_drop(self):
        with self.assertRaises(ProtocolError):
            check_transition(validate(SAMPLE),validate(dict(SAMPLE,eto=0)))
    def test_day_reset(self):
        a=validate(dict(SAMPLE,etd=123))
        with self.assertRaises(ProtocolError): check_transition(a,validate(SAMPLE))
        check_transition(a,validate(dict(SAMPLE,tim='20260102000000')))
    def test_clock(self):
        with self.assertRaises(ProtocolError): check_transition(validate(SAMPLE),validate(dict(SAMPLE,tim='20260101000000')))
    def test_discovery(self):
        self.assertEqual(list(discover({'inv':[{'isn':'TEST'}]})),['TEST'])
        for data in ({},{'inv':[]},{'inv':[{'isn':'TEST'},{'isn':'TEST'}]}):
            with self.assertRaises(ProtocolError): discover(data)
    def test_json(self):
        for b in (b'[]',b'{"x":NaN}',b'{"x":1,"x":2}',b'bad',b' '* (MAX_BODY+1)):
            with self.assertRaises(ProtocolError): decode(b)
    def test_url(self):
        self.assertEqual(data_url('192.168.0.2','a&b'),'http://192.168.0.2:8484/getdevdata.cgi?device=2&sn=a%26b')
        for h in ('1.1.1.1','127.0.0.1','http://192.168.0.2','192.168.0.2:8484'):
            with self.assertRaises(ProtocolError): info_url(h)
