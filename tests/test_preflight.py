import unittest
from custom_components.solplanet_local.preflight import assess
from custom_components.solplanet_local.protocol import FIELDS

class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.entry={'entry_id':'test','data':{'serial':'TEST'}}
        self.registry={'entities':[], 'deleted_entities':[]}
        self.states={}
        for key, field in FIELDS.items():
            old='sensor.'+key; new='sensor.solplanet_local_'+key
            if field.legacy_unique_id:
                self.registry['entities'].append({'entity_id':old,'platform':'template','unique_id':field.legacy_unique_id})
            self.registry['entities'].append({'entity_id':new,'platform':'solplanet_local','unique_id':'TEST_'+key,'config_entry_id':'test'})
            for eid in [old,new]:
                self.states[eid]={'state':'1','attributes':{'unit_of_measurement':field.unit,'state_class':field.state_class,'device_class':field.device_class}}
    def test_valid(self):
        result=assess(self.registry,self.states,self.entry)
        self.assertTrue(result['mapping_ok']); self.assertEqual(result['count'],15); self.assertFalse(result['apply_supported'])
    def test_wrong_owner(self):
        self.registry['entities'][0]['config_entry_id']='other'
        self.assertFalse(assess(self.registry,self.states,self.entry)['mapping_ok'])
    def test_deleted(self):
        self.registry['deleted_entities'].append({'entity_id':'sensor.falownik'})
        self.assertFalse(assess(self.registry,self.states,self.entry)['mapping_ok'])
    def test_unavailable(self):
        self.states['sensor.falownik_suma']['state']='unavailable'
        self.assertFalse(assess(self.registry,self.states,self.entry)['mapping_ok'])
    def test_metadata(self):
        self.states['sensor.falownik_moc']['attributes']['unit_of_measurement']='W'
        self.assertFalse(assess(self.registry,self.states,self.entry)['mapping_ok'])
