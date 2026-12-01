# SPDX-License-Identifier: GPL-3.0-or-later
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
    def test_batch_keeps_sample_identity_and_no_signal_without_external_confirmation(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            batch=root/'batch'
            samples=[]
            for sample, candidates in [('positive',[{'reference_id':'ref'}]),('negative',[])]:
                child=batch/'samples'/sample
                child.mkdir(parents=True)
                (child/'sample_evidence.json').write_text(json.dumps({'run_id':'run-'+sample,'candidates':candidates}))
                samples.append({'sample_id':sample,'child_run_id':'run-'+sample})
            (batch/'batch_manifest.tsv').write_text('sample_id\trole\npositive\tsample\nnegative\tnegative_library\n')
            class Service:
                def result(self, run): return {'valid_alpha2':True,'evidence_v2':{'samples':samples}}
                def artifact(self, *args): return batch/'batch_evidence.json'
            with patch('scripts.evidence.export_evidence.render',side_effect=lambda evidence, **kw: evidence['run_id']):
                result=module.annotated(Service(),'batch')
                self.assertEqual(len(result['grades']),1)
                self.assertEqual(result['grades'][0]['sample_id'],'positive')
                self.assertEqual(result['grades'][0]['level'],'SINAL_POR_SIMILARIDADE')
                self.assertIn('run-negative',result['report'])
                self.assertEqual(result['confirmations'],[])
                with self.assertRaises(ValueError): module.annotated(Service(),'batch',{'method':'PCR'})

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
                self.assertEqual(result['grades'][0]['level'],'CONFIRMACAO_EXTERNA_REGISTRADA')
                self.assertEqual(len(module.records(service,'validrun')),1)
                module.annotated(service,'validrun',record)
                self.assertEqual(len(module.records(service,'validrun')),2)
                with self.assertRaises(ValueError): module.annotated(service,'validrun',dict(record,method='guess'))
                with self.assertRaises(ValueError): module.annotated(service,'../bad',record)
                self.assertEqual(original.read_text(),'{"preserved":true}')


class PendingValidationTests(unittest.TestCase):
    def test_pending_validation_is_not_reported_as_an_invalid_run(self):
        class Service:
            def result(self, run): return {'status': 'VALIDATION_PENDING', 'valid_alpha2': False}
        with self.assertRaises(module.ValidationPending):
            module.annotated(Service(), 'run-1')

