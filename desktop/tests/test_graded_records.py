import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
spec=importlib.util.spec_from_file_location('graded_records', ROOT/'desktop/linux/graded_records.py')
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class AnnotationTests(unittest.TestCase):
    def test_records_are_separate_append_only_and_validated(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            original=root/'sample_evidence.json'
            original.write_text('{"preserved":true}')
            class Service:
                def __init__(self): self.root=root
                def _safe_id(self, value, label):
                    if value != 'validrun': raise ValueError('invalid run')
                def result(self, run):
                    self._safe_id(run,'run')
                    return {'valid_alpha2':True,'evidence_v2':{'candidates':[{'reference_id':'ref'}]}}
                def artifact(self, *args): return original
            service=Service()
            record=dict(reference_id='ref',method='PCR',record_id='synthetic-test-record',recorded_by='test')
            with patch('scripts.evidence.export_evidence.render',return_value='report'):
                self.assertIsNone(module.annotated(service,'validrun')['grades'][0]['external_confirmation'])
                result=module.annotated(service,'validrun',record)
                self.assertEqual(result['grades'][0]['level'],'CONFIRMADO_EXTERNAMENTE')
                self.assertEqual(len(module.records(service,'validrun')),1)
                module.annotated(service,'validrun',record)
                self.assertEqual(len(module.records(service,'validrun')),2)
                with self.assertRaises(ValueError): module.annotated(service,'validrun',dict(record,method='guess'))
                with self.assertRaises(ValueError): module.annotated(service,'../bad',record)
                self.assertEqual(original.read_text(),'{"preserved":true}')
