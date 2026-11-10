"""Explicit reporting interpretation; preserves raw recovery codes and metrics."""
from __future__ import annotations

LEVELS = ('SINAL_POR_SIMILARIDADE', 'ATRIBUIDO_A_REFERENCIA',
          'SUPORTADO_POR_READS', 'CONFIRMADO_EXTERNAMENTE')
REVISION = 'desktop_graded_evidence_v1'


def grade(candidate: dict, confirmation: dict | None = None) -> dict:
    specificity = candidate.get('specificity_status', 'NOT_EVALUATED')
    taxonomy = candidate.get('taxonomic_status', 'NOT_EVALUATED')
    tie = (None if specificity == 'NOT_EVALUATED' and taxonomy == 'NOT_EVALUATED'
           else specificity == 'AMBIGUOUS' or taxonomy == 'AMBIGUOUS')
    level = LEVELS[0]
    reasons = ['Alinhamento recuperado; atribuição limitada ao banco consultado.']
    if specificity == 'TARGET_SPECIFIC' and taxonomy == 'PANEL_TAXON_PREFERRED' and not tie:
        level = LEVELS[1]
        reasons.append('Referência preferida na comparação competitiva rotulada.')
        support = candidate.get('support', {})
        if (support.get('status') == 'SUPPORT_AVAILABLE'
                and support.get('unique_templates') is not None
                and support.get('distinct_starts') is not None
                and support['unique_templates'] >= 2 and support['distinct_starts'] >= 2):
            level = LEVELS[2]
            reasons.append('Pelo menos 2 templates e 2 inícios distintos medidos por remapeamento.')
    external = None
    if confirmation is not None:
        required = ('reference_id', 'method', 'record_id', 'recorded_by', 'recorded_at')
        if (any(not isinstance(confirmation.get(k), str) or not confirmation[k].strip() for k in required)
                or confirmation['method'] not in ('PCR', 'SEQUENCIAMENTO')
                or confirmation['reference_id'] != candidate.get('reference_id')):
            raise ValueError('Confirmação externa exige referência, PCR/SEQUENCIAMENTO, registro, autor e data.')
        external = {k: confirmation[k].strip() for k in required}
        level = LEVELS[3]
        reasons.append('Confirmação externa registrada pelo usuário; o software não verificou o ensaio.')
    return {'level': level, 'tie': tie, 'revision': REVISION,
            'reasons': reasons, 'external_confirmation': external}


def render_grades(data: dict, confirmations: list[dict] | None = None) -> str:
    lines = ['## Evidência graduada', '',
             'Escopo: similaridade → atribuição no painel → suporte por reads → registro externo. Não é diagnóstico clínico.', '',
             '| Referência | Nível | Empate | Motivo |', '|---|---|---|---|']
    def cell(value):
        return str(value).replace('|', '\\|').replace('\n', ' ').replace('\r', ' ')
    candidates = data.get('candidates', [])
    for candidate in candidates:
        matches = [c for c in confirmations or [] if c.get('reference_id') == candidate.get('reference_id')]
        result = grade(candidate, matches[-1] if matches else None)
        lines.append('| ' + ' | '.join(map(cell, [candidate.get('reference_id'), result['level'],
                     'SIM — atribuição ambígua' if result['tie'] else 'Não avaliado' if result['tie'] is None else 'Não observado no painel', '; '.join(result['reasons'])])) + ' |')
    if not candidates:
        lines.append('| — | SEM_SINAL_RECUPERADO | Não avaliado | Nenhum candidato nas condições executadas; não exclui presença. |')
    lines += ['', 'Regra: ' + REVISION + '. Ausência de medição permanece nula/não avaliada.', '',
              'Origem dos critérios: código versionado scripts/evidence/graded_evidence.py. Suporte exige 2 templates e 2 inícios distintos; atribuição exige TARGET_SPECIFIC e PANEL_TAXON_PREFERRED.', '',
              'CONFIRMADO_EXTERNAMENTE exige registro explícito de PCR ou sequenciamento pelo usuário.', '']
    for confirmation in confirmations or []:
        lines.append('Registro externo: ' + cell(confirmation))
    return '\n'.join(lines)
