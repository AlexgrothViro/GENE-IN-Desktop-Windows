# SPDX-License-Identifier: GPL-3.0-or-later
from scripts.evidence.evaluate_controls import evaluate


def test_missing_support_finishes_without_inventing_control_comparisons():
    manifest = [dict(batch_id='b', sample_id=s, role=r, library_mode='shotgun',
                     umi_mode='none', r1='r1', r2='r2', expected_target='')
                for s, r in [('sample', 'sample'), ('negative', 'negative_library')]]
    metrics = [dict(batch_id='b', sample_id=s, target='virus', rpm_post_qc='NA',
                    rpm_nonhost='NA', sequence_hashes='') for s in ('sample', 'negative')]
    result = {r['sample_id']: r for r in evaluate(manifest, metrics)}
    assert result['sample']['control_status'] == 'NOT_EVALUATED'
    assert result['sample']['sample_rpm'] == 'NA'
    assert result['sample']['index_hopping'] == 'NOT_EVALUATED'
    assert result['negative']['sample_rpm'] == 'NA'
    assert result['negative']['control_status'] == 'CONTROL_NOT_APPLICABLE'
    metrics[0]['rpm_post_qc'], metrics[1]['rpm_post_qc'] = '100', '5'
    result = {r['sample_id']: r for r in evaluate(manifest, metrics)}
    assert result['sample']['control_status'] == 'CONTROL_BELOW_SAMPLE'
