"""User annotations stay outside signed run artifacts; records are append only."""
import json
from datetime import datetime, timezone
from pathlib import Path
import uuid
from scripts.evidence.graded_evidence import grade


def records(service, run_id):
    service._safe_id(run_id, 'run_id')
    root = service.root / 'results/desktop-confirmations' / run_id
    return [json.loads(p.read_text(encoding='utf-8')) for p in sorted(root.glob('*.json'))]


def annotated(service, run_id, record=None):
    result = service.result(run_id)
    if result.get('valid_alpha2') and isinstance(result.get('evidence_v2', {}).get('samples'), list):
        if record is not None:
            raise ValueError('Registre o ensaio externo na análise individual da amostra correspondente.')
        from scripts.evidence.export_evidence import render
        batch = service.artifact(run_id, 'batch_evidence').parent.resolve()
        grades, reports = [], ['# Laudo graduado do lote ' + run_id]
        for sample in result['evidence_v2']['samples']:
            child = (batch / 'samples' / sample['sample_id']).resolve()
            child.relative_to(batch / 'samples')
            evidence = json.loads((child / 'sample_evidence.json').read_text(encoding='utf-8'))
            if evidence['run_id'] != sample['child_run_id']:
                raise ValueError('Identidade da amostra do lote divergente.')
            for candidate in evidence['candidates']:
                grades.append({'sample_id': sample['sample_id'], 'reference_id': candidate['reference_id'], **grade(candidate)})
            reports.append(render(evidence, validated=True, run_dir=child))
        return {'grades': grades, 'confirmations': [], 'report': '\n\n---\n\n'.join(reports)}
    if not result.get('valid_alpha2') or not isinstance(result.get('evidence_v2', {}).get('candidates'), list):
        raise ValueError('Selecione uma análise individual concluída e válida.')
    evidence = result['evidence_v2']
    if record is not None:
        record = {key: record.get(key) for key in ('reference_id', 'method', 'record_id', 'recorded_by')}
        record['recorded_at'] = datetime.now(timezone.utc).isoformat()
        candidates = [c for c in evidence['candidates'] if c['reference_id'] == record['reference_id']]
        if not candidates:
            raise ValueError('Referência não encontrada nesta análise.')
        grade(candidates[0], record)
        if any(len(str(v)) > 500 for v in record.values()):
            raise ValueError('Cada campo deve ter no máximo 500 caracteres.')
        root = service.root / 'results/desktop-confirmations' / run_id
        root.mkdir(parents=True, exist_ok=True)
        target = root / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f') + '-' + uuid.uuid4().hex + '.json')
        with target.open('x', encoding='utf-8') as handle:
            json.dump(record, handle, ensure_ascii=False, indent=2)
            handle.write('\n')
    confirmations = records(service, run_id)
    grades = []
    for candidate in evidence['candidates']:
        matches = [r for r in confirmations if r['reference_id'] == candidate['reference_id']]
        grades.append({'reference_id': candidate['reference_id'],
                       **grade(candidate, matches[-1] if matches else None)})
    from scripts.evidence.export_evidence import render
    run_dir = service.artifact(run_id, 'sample_evidence').parent
    return {'grades': grades, 'confirmations': confirmations,
            'report': render(evidence, validated=True, run_dir=run_dir, confirmations=confirmations)}
