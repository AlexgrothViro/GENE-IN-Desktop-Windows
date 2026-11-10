import pytest
from scripts.evidence.graded_evidence import grade, render_grades


def test_grades_require_competition_and_measured_independent_support():
    candidate = {'reference_id': 'r'}
    assert grade(candidate)['level'] == 'SINAL_POR_SIMILARIDADE'
    assert grade(candidate)['tie'] is None
    candidate.update(specificity_status='TARGET_SPECIFIC', taxonomic_status='PANEL_TAXON_PREFERRED')
    assert grade(candidate)['level'] == 'ATRIBUIDO_A_REFERENCIA'
    candidate['support'] = {'status': 'NOT_EVALUATED', 'unique_templates': None, 'distinct_starts': None}
    assert grade(candidate)['level'] == 'ATRIBUIDO_A_REFERENCIA'
    candidate['support'] = {'status': 'SUPPORT_AVAILABLE', 'unique_templates': 2, 'distinct_starts': 2}
    assert grade(candidate)['level'] == 'SUPORTADO_POR_READS'
    candidate['taxonomic_status'] = 'AMBIGUOUS'
    assert grade(candidate)['tie'] and grade(candidate)['level'] == 'SINAL_POR_SIMILARIDADE'


def test_confirmation_requires_record_and_never_appears_automatically():
    candidate = {'reference_id': 'r'}
    with pytest.raises(ValueError):
        grade(candidate, {'method': 'PCR'})
    record = dict(reference_id='r', method='PCR', record_id='test-only', recorded_by='test', recorded_at='2026-11-09')
    assert grade(candidate, record)['level'] == 'CONFIRMADO_EXTERNAMENTE'
    assert grade(candidate)['external_confirmation'] is None
    assert 'SEM_SINAL_RECUPERADO' in render_grades({'candidates': []})
